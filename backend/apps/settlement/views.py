from decimal import Decimal

from apps.common.api_utils import generate_business_no
from apps.common.permissions import RolePermission
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from .models import PurchaseSettlement, SalesSettlement, RewardPunishmentSettlement, TaxAdjustment


class ProtectedFinancialUpdateMixin:
    protected_update_fields = set()

    def validate(self, attrs):
        if self.instance is not None:
            supplied = self.protected_update_fields.intersection(
                getattr(self, 'initial_data', {}),
            )
            if supplied:
                raise serializers.ValidationError({
                    field: '结算核心字段只能通过结算动作接口修改。'
                    for field in sorted(supplied)
                })
        return super().validate(attrs)


class PurchaseSettlementSerializer(ProtectedFinancialUpdateMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True, default='')
    protected_update_fields = {
        'contract', 'project', 'settlement_qty', 'settlement_amount',
        'tax_amount', 'surcharge', 'total_amount', 'deduction_amount',
        'already_paid_amount', 'tail_amount', 'final_amount', 'payment_status',
        'status',
    }
    class Meta:
        model = PurchaseSettlement
        fields = '__all__'
        read_only_fields = ['status', 'approver', 'approved_at', 'created_at', 'updated_at']


class SalesSettlementSerializer(ProtectedFinancialUpdateMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True, default='')
    protected_update_fields = PurchaseSettlementSerializer.protected_update_fields
    class Meta:
        model = SalesSettlement
        fields = '__all__'
        read_only_fields = ['status', 'approver', 'approved_at', 'created_at', 'updated_at']


class RewardPunishmentSettlementSerializer(ProtectedFinancialUpdateMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    protected_update_fields = {'project', 'settlement_type', 'amount', 'status'}

    class Meta:
        model = RewardPunishmentSettlement
        fields = '__all__'
        read_only_fields = ['settlement_no', 'status', 'confirmed_at', 'created_at', 'updated_at']


class RewardPunishmentRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RewardPunishmentSettlement
        fields = ['project', 'settlement_type', 'reason', 'amount', 'counterparty', 'remark']
        extra_kwargs = {'amount': {'min_value': Decimal('0.01')}}


class TaxAdjustmentSerializer(ProtectedFinancialUpdateMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True, default='')
    protected_update_fields = {
        'project', 'contract', 'adjustment_type', 'original_tax_rate',
        'new_tax_rate', 'taxable_amount', 'tax_difference', 'status',
    }

    class Meta:
        model = TaxAdjustment
        fields = '__all__'
        read_only_fields = [
            'adjustment_no', 'tax_difference', 'status', 'approver',
            'approved_at', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is None:
            original = attrs.get('original_tax_rate')
            new = attrs.get('new_tax_rate')
            taxable = attrs.get('taxable_amount')
            if original is None or new is None or taxable is None:
                raise serializers.ValidationError(
                    '原税率、新税率和计税金额均为必填项。',
                )
            if taxable < 0:
                raise serializers.ValidationError({'taxable_amount': '计税金额不能为负数。'})
        return attrs


class TaxAdjustmentRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxAdjustment
        fields = [
            'project', 'contract', 'tax_type', 'adjustment_type',
            'original_tax_rate', 'new_tax_rate', 'taxable_amount',
            'reason', 'remark',
        ]

    def validate(self, attrs):
        instance = self.instance
        original = attrs.get('original_tax_rate', instance.original_tax_rate)
        new = attrs.get('new_tax_rate', instance.new_tax_rate)
        taxable = attrs.get('taxable_amount', instance.taxable_amount)
        if original is None or new is None or taxable is None:
            raise serializers.ValidationError('原税率、新税率和计税金额均为必填项。')
        if taxable < 0:
            raise serializers.ValidationError({'taxable_amount': '计税金额不能为负数。'})
        return attrs


def calculate_tax_difference(original_rate, new_rate, taxable_amount):
    return (
        Decimal(str(taxable_amount))
        * (Decimal(str(new_rate)) - Decimal(str(original_rate)))
        / Decimal('100')
    ).quantize(Decimal('0.01'))


class DraftOnlyDestroyMixin:
    """Only discard drafts that have never entered an approval workflow."""

    workflow_evidence_fields = ('approved_at', 'approver', 'confirmed_at')

    def has_workflow_evidence(self, instance):
        return any(
            bool(getattr(instance, field, None))
            for field in self.workflow_evidence_fields
        )

    def destroy(self, request, *args, **kwargs):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        lookup_value = self.kwargs[lookup_url_kwarg]

        with transaction.atomic():
            queryset = self.filter_queryset(self.get_queryset()).select_for_update()
            instance = get_object_or_404(
                queryset,
                **{self.lookup_field: lookup_value},
            )
            self.check_object_permissions(request, instance)
            if instance.status != 'draft' or self.has_workflow_evidence(instance):
                return Response(
                    {
                        'detail': (
                            '只有从未提交过的草稿结算记录可以删除；'
                            '已进入流程的财务事实必须保留；'
                            '即使驳回或修订为草稿也不能删除。'
                        ),
                    },
                    status=status.HTTP_405_METHOD_NOT_ALLOWED,
                )
            self.perform_destroy(instance)

        return Response(status=status.HTTP_204_NO_CONTENT)


class SettlementActionMixin:
    def _locked_action(self, callback):
        try:
            with transaction.atomic():
                model = self.get_queryset().model
                settlement = model.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                callback(settlement)
        except ValueError as exc:
            return None, Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return settlement, None

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        settlement, error = self._locked_action(lambda item: item.submit())
        if error is not None:
            return error
        return Response({'message': '已提交审批', 'status': settlement.status})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        def approve_settlement(item):
            item.approve(request.user.username)
            if request.data.get('reason'):
                item.approval_remark = request.data['reason']
                item.save(update_fields=['approval_remark', 'updated_at'])

        settlement, error = self._locked_action(approve_settlement)
        if error is not None:
            return error
        return Response({'message': '审批通过', 'status': settlement.status})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)

        def reject_settlement(item):
            if item.status != 'pending':
                raise ValueError('只有待审批结算单才能驳回。')
            # 当前模型无 rejected 状态，按业务蓝图驳回后回到草稿。
            item.status = 'draft'
            item.approver = request.user.username
            item.approved_at = timezone.now()
            item.approval_remark = reason
            item.save(update_fields=[
                'status', 'approver', 'approved_at', 'approval_remark', 'updated_at',
            ])

        settlement, error = self._locked_action(reject_settlement)
        if error is not None:
            return error
        return Response({'message': '已驳回', 'status': settlement.status})

    @action(detail=True, methods=['post'])
    def recalculate(self, request, pk=None):
        settlement, error = self._locked_action(lambda item: item.recalculate())
        if error is not None:
            return error
        return Response({
            'message': '结算单已重新计算',
            'settlement': self.get_serializer(settlement).data,
        })


class PurchaseSettlementViewSet(
    DraftOnlyDestroyMixin,
    SettlementActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = PurchaseSettlement.objects.select_related('project', 'contract').all()
    serializer_class = PurchaseSettlementSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('contract'):
            queryset = queryset.filter(contract_id=self.request.query_params['contract'])
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        if self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        return queryset


class SalesSettlementViewSet(
    DraftOnlyDestroyMixin,
    SettlementActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = SalesSettlement.objects.select_related('project', 'contract').all()
    serializer_class = SalesSettlementSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('contract'):
            queryset = queryset.filter(contract_id=self.request.query_params['contract'])
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        if self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        return queryset


class RewardPunishmentSettlementViewSet(DraftOnlyDestroyMixin, viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = RewardPunishmentSettlement.objects.all()
    serializer_class = RewardPunishmentSettlementSerializer

    def perform_create(self, serializer):
        serializer.save(
            settlement_no=generate_business_no('RPSET'),
            status='draft',
        )

    def _locked_action(self, callback):
        try:
            with transaction.atomic():
                record = RewardPunishmentSettlement.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                callback(record)
        except ValueError as exc:
            return None, Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return record, None

    @action(detail=True, methods=['post'])
    def revise(self, request, pk=None):
        def revise_record(record):
            if record.status != 'draft':
                raise ValueError('只有草稿奖惩结算可以修订。')
            payload = RewardPunishmentRevisionSerializer(
                record, data=request.data, partial=True,
            )
            payload.is_valid(raise_exception=True)
            payload.save()

        record, error = self._locked_action(revise_record)
        if error is not None:
            return error
        return Response(self.get_serializer(record).data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        def submit_record(record):
            if record.status != 'draft':
                raise ValueError('只有草稿奖惩结算可以提交。')
            record.status = 'pending'
            record.save(update_fields=['status', 'updated_at'])

        record, error = self._locked_action(submit_record)
        if error is not None:
            return error
        return Response(self.get_serializer(record).data)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        def confirm_record(record):
            if record.status != 'pending':
                raise ValueError('只有待确认奖惩结算可以确认。')
            record.status = 'confirmed'
            record.confirmed_at = timezone.now()
            record.save(update_fields=['status', 'confirmed_at', 'updated_at'])

        record, error = self._locked_action(confirm_record)
        if error is not None:
            return error
        return Response(self.get_serializer(record).data)


class TaxAdjustmentViewSet(DraftOnlyDestroyMixin, viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TaxAdjustment.objects.all()
    serializer_class = TaxAdjustmentSerializer

    def perform_create(self, serializer):
        data = serializer.validated_data
        serializer.save(
            adjustment_no=generate_business_no('TAXADJ'),
            status='draft',
            tax_difference=calculate_tax_difference(
                data['original_tax_rate'], data['new_tax_rate'], data['taxable_amount'],
            ),
        )

    def _locked_action(self, callback):
        try:
            with transaction.atomic():
                adjustment = TaxAdjustment.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                callback(adjustment)
        except ValueError as exc:
            return None, Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return adjustment, None

    @action(detail=True, methods=['post'])
    def revise(self, request, pk=None):
        def revise_adjustment(adjustment):
            if adjustment.status not in {'draft', 'rejected'}:
                raise ValueError('只有草稿或已驳回税额调整可以修订。')
            payload = TaxAdjustmentRevisionSerializer(
                adjustment, data=request.data, partial=True,
            )
            payload.is_valid(raise_exception=True)
            updated = payload.save(status='draft')
            updated.tax_difference = calculate_tax_difference(
                updated.original_tax_rate, updated.new_tax_rate, updated.taxable_amount,
            )
            updated.save(update_fields=['tax_difference', 'status', 'updated_at'])

        adjustment, error = self._locked_action(revise_adjustment)
        if error is not None:
            return error
        return Response(self.get_serializer(adjustment).data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        def submit_adjustment(adjustment):
            if adjustment.status != 'draft':
                raise ValueError('只有草稿税额调整可以提交审批。')
            if not adjustment.reason.strip():
                raise ValueError('税额调整必须填写调整原因。')
            adjustment.status = 'pending'
            adjustment.save(update_fields=['status', 'updated_at'])

        adjustment, error = self._locked_action(submit_adjustment)
        if error is not None:
            return error
        return Response(self.get_serializer(adjustment).data)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        def approve_adjustment(adjustment):
            if adjustment.status != 'pending':
                raise ValueError('只有待审批税额调整可以审批。')
            adjustment.status = 'approved'
            adjustment.approver = request.user.username
            adjustment.approved_at = timezone.now()
            adjustment.save(update_fields=['status', 'approver', 'approved_at', 'updated_at'])

        adjustment, error = self._locked_action(approve_adjustment)
        if error is not None:
            return error
        return Response(self.get_serializer(adjustment).data)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)

        def reject_adjustment(adjustment):
            if adjustment.status != 'pending':
                raise ValueError('只有待审批税额调整可以驳回。')
            adjustment.status = 'rejected'
            adjustment.approver = request.user.username
            adjustment.approved_at = timezone.now()
            adjustment.remark = f'{adjustment.remark}\n驳回原因：{reason}'.strip()
            adjustment.save(update_fields=[
                'status', 'approver', 'approved_at', 'remark', 'updated_at',
            ])

        adjustment, error = self._locked_action(reject_adjustment)
        if error is not None:
            return error
        return Response(self.get_serializer(adjustment).data)
