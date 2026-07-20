from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, DecimalField, Max, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.api_utils import generate_business_no
from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.common.permissions import RolePermission, user_has_permission
from apps.contract.models import Contract, ContractPaymentStage
from apps.partner.models import Partner
from apps.project.models import Project

from .models import (
    ContractFinalSettlement,
    FinalSettlement,
    PaymentRecord,
    PaymentRequest,
    ReceivableRecord,
)


def validate_payment_relations(attrs, instance=None):
    project = attrs.get('project', getattr(instance, 'project', None))
    contract = attrs.get('contract', getattr(instance, 'contract', None))
    payment_stage = attrs.get(
        'payment_stage', getattr(instance, 'payment_stage', None),
    )

    if instance is None and contract is None and project and project.purchase_contract_id:
        contract = project.purchase_contract
        attrs['contract'] = contract
    if payment_stage and contract is None:
        contract = payment_stage.contract
        attrs['contract'] = contract
    if payment_stage and contract and payment_stage.contract_id != contract.pk:
        raise serializers.ValidationError({
            'payment_stage': '付款阶段必须属于所选合同。',
        })
    if project and contract:
        legacy_contract_ids = {
            project.purchase_contract_id,
            project.sale_contract_id,
        }
        is_linked = project.contract_links.filter(contract_id=contract.pk).exists()
        if contract.pk not in legacy_contract_ids and not is_linked:
            raise serializers.ValidationError({
                'contract': '所选合同未关联到该批次。',
            })
    return attrs


PAYMENT_REQUEST_ACTION_PERMISSIONS = {
    'revise': 'payment.add_paymentrequest',
    'submit': 'payment.add_paymentrequest',
    'approve': 'payment.change_paymentrequest',
    'reject': 'payment.change_paymentrequest',
    'register_payment': 'payment.add_paymentrecord',
}

PAYMENT_REQUEST_STATUS_ACTIONS = {
    'draft': ['revise', 'submit'],
    'pending': ['approve', 'reject'],
    'approved': ['register_payment'],
    'rejected': ['revise'],
    'paid': [],
    'closed': [],
}


def payment_request_allowed_actions(payment_request, user):
    if user is None:
        return []
    return [
        action_name
        for action_name in PAYMENT_REQUEST_STATUS_ACTIONS.get(payment_request.status, [])
        if user_has_permission(user, PAYMENT_REQUEST_ACTION_PERMISSIONS[action_name])
    ]


def _query_date(request, name):
    raw_value = request.query_params.get(name)
    if not raw_value:
        return None
    value = parse_date(raw_value)
    if value is None:
        raise serializers.ValidationError({name: ['日期格式应为 YYYY-MM-DD。']})
    return value


def _filter_date_range(queryset, request, field_name, prefix):
    date_from = _query_date(request, f'{prefix}_from')
    date_to = _query_date(request, f'{prefix}_to')
    if date_from:
        queryset = queryset.filter(**{f'{field_name}__gte': date_from})
    if date_to:
        queryset = queryset.filter(**{f'{field_name}__lte': date_to})
    return queryset


def _filter_id(queryset, request, param_name, field_name):
    raw_value = request.query_params.get(param_name)
    if not raw_value:
        return queryset
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        raise serializers.ValidationError({param_name: ['必须为有效整数。']})
    if value <= 0:
        raise serializers.ValidationError({param_name: ['必须为正整数。']})
    return queryset.filter(**{field_name: value})


class PaymentRequestSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    contract_no = serializers.CharField(
        source='contract.contract_no', read_only=True, default='',
    )
    payment_stage_name = serializers.CharField(
        source='payment_stage.stage_name', read_only=True, default='',
    )
    partner_name = serializers.CharField(source='partner.name', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    contract_title = serializers.CharField(source='contract.title', read_only=True, default='')
    payment_type_label = serializers.CharField(
        source='get_payment_type_display', read_only=True,
    )
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    paid_amount = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    record_count = serializers.IntegerField(read_only=True, default=0)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = PaymentRequest
        fields = [
            'id', 'request_no', 'project', 'project_no', 'project_name',
            'contract', 'contract_no', 'contract_title', 'payment_stage',
            'payment_stage_name', 'partner', 'partner_name', 'payment_type',
            'payment_type_label', 'estimated_amount', 'ratio', 'amount',
            'paid_amount', 'remaining_amount', 'record_count', 'purpose',
            'bank_account', 'bank_name', 'status', 'status_label', 'applicant',
            'applied_at', 'approver', 'approved_at', 'approval_remark',
            'plan_pay_date', 'actual_pay_date', 'bank_flow_no', 'remark',
            'created_at', 'updated_at', 'allowed_actions',
        ]
        read_only_fields = [
            'request_no', 'status', 'applicant', 'applied_at', 'approver',
            'approved_at', 'actual_pay_date', 'bank_flow_no',
            'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            protected = {
                'project', 'contract', 'payment_stage', 'partner',
                'payment_type', 'estimated_amount', 'ratio', 'amount',
            }
            supplied = protected.intersection(getattr(self, 'initial_data', {}))
            if supplied:
                raise serializers.ValidationError({
                    field: '付款核心字段只能通过“修订申请”动作修改。'
                    for field in sorted(supplied)
                })
        return validate_payment_relations(super().validate(attrs), self.instance)

    def get_paid_amount(self, obj):
        value = getattr(obj, 'paid_amount_value', None)
        if value is None:
            value = obj.records.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        return value

    def get_remaining_amount(self, obj):
        paid = Decimal(str(self.get_paid_amount(obj) or 0))
        return max(Decimal(str(obj.amount or 0)) - paid, Decimal('0'))

    def get_allowed_actions(self, obj):
        request = self.context.get('request')
        return payment_request_allowed_actions(obj, request.user if request else None)


class PaymentRequestRevisionSerializer(serializers.Serializer):
    project = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.all(), required=False, allow_null=True,
    )
    contract = serializers.PrimaryKeyRelatedField(
        queryset=Contract.objects.all(), required=False, allow_null=True,
    )
    payment_stage = serializers.PrimaryKeyRelatedField(
        queryset=ContractPaymentStage.objects.all(), required=False, allow_null=True,
    )
    partner = serializers.PrimaryKeyRelatedField(
        queryset=Partner.objects.all(), required=False,
    )
    payment_type = serializers.ChoiceField(
        choices=['prepay', 'installment', 'final', 'advance', 'other'],
        required=False,
    )
    estimated_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True,
    )
    ratio = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, allow_null=True,
        min_value=Decimal('0'), max_value=Decimal('100'),
    )
    amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False,
        min_value=Decimal('0.01'),
    )
    purpose = serializers.CharField(max_length=200, required=False, allow_blank=True)
    bank_account = serializers.CharField(max_length=50, required=False, allow_blank=True)
    bank_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    plan_pay_date = serializers.DateField(required=False, allow_null=True)
    remark = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        return validate_payment_relations(attrs, self.context.get('payment_request'))


class PaymentRecordSerializer(serializers.ModelSerializer):
    request_no = serializers.CharField(source='request.request_no', read_only=True, default='')
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    partner_name = serializers.CharField(source='partner.name', read_only=True, default='')
    contract = serializers.IntegerField(source='request.contract_id', read_only=True, default=None)
    contract_no = serializers.CharField(source='request.contract.contract_no', read_only=True, default='')
    payment_stage_name = serializers.CharField(
        source='request.payment_stage.stage_name', read_only=True, default='',
    )
    payment_method_label = serializers.CharField(
        source='get_payment_method_display', read_only=True, default='',
    )

    class Meta:
        model = PaymentRecord
        fields = '__all__'
        read_only_fields = [
            'payment_no', 'request', 'project', 'partner', 'amount',
            'payment_date', 'payment_method', 'voucher_no', 'payer_account',
            'payer_bank', 'remark', 'creator', 'created_at',
        ]


class PaymentExecutionSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False,
        min_value=Decimal('0.01'),
    )
    bank_flow_no = serializers.CharField(max_length=50, allow_blank=False)
    payment_date = serializers.DateField(required=False)
    payment_method = serializers.ChoiceField(
        choices=['bank', 'cash', 'note', 'other'], default='bank',
    )
    voucher_no = serializers.CharField(max_length=50, required=False, allow_blank=True)
    payer_account = serializers.CharField(max_length=50, required=False, allow_blank=True)
    payer_bank = serializers.CharField(max_length=100, required=False, allow_blank=True)
    remark = serializers.CharField(required=False, allow_blank=True)


class ReceivableRecordSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    partner_name = serializers.CharField(source='partner.name', read_only=True, default='')
    payment_method_label = serializers.CharField(
        source='get_payment_method_display', read_only=True, default='',
    )

    class Meta:
        model = ReceivableRecord
        fields = '__all__'
        read_only_fields = ['receive_no', 'creator', 'created_at']


class ReceivableRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReceivableRecord
        fields = [
            'project', 'partner', 'amount', 'receive_date', 'payment_method',
            'voucher_no', 'receiver_account', 'receiver_bank', 'remark',
        ]
        extra_kwargs = {'amount': {'min_value': Decimal('0.01')}}


class FinalSettlementSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = FinalSettlement
        fields = '__all__'
        read_only_fields = [
            'settlement_no', 'project', 'contract_amount', 'received_amount',
            'paid_amount', 'final_amount', 'status', 'created_at', 'updated_at',
        ]


class FinalSettlementGenerateSerializer(serializers.Serializer):
    project = serializers.PrimaryKeyRelatedField(queryset=Project.objects.all())
    remark = serializers.CharField(required=False, allow_blank=True)


class ContractFinalSettlementSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True)
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)
    contract_title = serializers.CharField(source='contract.title', read_only=True)
    contract_type = serializers.CharField(source='contract.contract_type', read_only=True)
    contract_type_label = serializers.CharField(
        source='contract.get_contract_type_display', read_only=True,
    )
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ContractFinalSettlement
        fields = '__all__'
        read_only_fields = ['settlement_no', 'status', 'created_at', 'updated_at']

    def validate(self, attrs):
        project = attrs['project']
        contract = attrs['contract']
        legacy_contract_ids = {
            project.purchase_contract_id,
            project.sale_contract_id,
        }
        if (
            contract.pk not in legacy_contract_ids
            and not project.contract_links.filter(contract=contract).exists()
        ):
            raise serializers.ValidationError({
                'contract': '所选合同未关联到该批次。',
            })
        return attrs


class PaymentRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = PaymentRequest.objects.select_related(
        'project', 'contract', 'payment_stage', 'partner',
    ).all()
    serializer_class = PaymentRequestSerializer
    permission_code_map = {
        'revise': 'payment.add_paymentrequest',
        'submit': 'payment.add_paymentrequest',
        'register_payment': 'payment.add_paymentrecord',
    }

    def _filtered_queryset(self, *, ignore_status=False, annotate_payments=True):
        queryset = super().get_queryset()
        if not ignore_status and self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        if self.request.query_params.get('payment_type'):
            queryset = queryset.filter(payment_type=self.request.query_params['payment_type'])
        queryset = _filter_id(queryset, self.request, 'project', 'project_id')
        queryset = _filter_id(queryset, self.request, 'contract', 'contract_id')
        queryset = _filter_id(queryset, self.request, 'payment_stage', 'payment_stage_id')
        queryset = _filter_id(queryset, self.request, 'partner', 'partner_id')
        queryset = _filter_date_range(
            queryset, self.request, 'plan_pay_date', 'plan_pay_date',
        )
        queryset = _filter_date_range(
            queryset, self.request, 'created_at__date', 'created_at',
        )
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(request_no__icontains=search)
                | Q(purpose__icontains=search)
                | Q(partner__name__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(project__project_name__icontains=search)
                | Q(contract__contract_no__icontains=search)
                | Q(contract__title__icontains=search)
            )
        if annotate_payments:
            queryset = queryset.annotate(
                paid_amount_value=Coalesce(
                    Sum('records__amount'),
                    Value(Decimal('0')),
                    output_field=DecimalField(max_digits=15, decimal_places=2),
                ),
                record_count=Count('records', distinct=True),
            )
        return queryset.order_by('-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    def perform_create(self, serializer):
        serializer.save(
            request_no=generate_business_no('PAY'),
            applicant=self.request.user.username,
        )

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filtered_queryset(
            ignore_status=True, annotate_payments=False,
        )
        status_counts = {
            row['status']: row['total']
            for row in queryset.values('status').annotate(total=Count('id'))
        }
        request_ids = queryset.values('id')
        actual_paid = PaymentRecord.objects.filter(
            request_id__in=request_ids,
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        requested = queryset.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        approved = queryset.filter(status='approved')
        approved_requested = approved.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        approved_paid = PaymentRecord.objects.filter(
            request_id__in=approved.values('id'),
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        today = timezone.localdate()
        open_statuses = ['draft', 'pending', 'approved', 'rejected']
        response = {
            'total': queryset.count(),
            'by_status': {
                status_value: status_counts.get(status_value, 0)
                for status_value in ['draft', 'pending', 'approved', 'rejected', 'paid', 'closed']
            },
            'requested_amount': requested,
            'actual_paid_amount': actual_paid,
            'approved_remaining_amount': max(
                approved_requested - approved_paid, Decimal('0'),
            ),
            'overdue_count': queryset.filter(
                status__in=open_statuses,
                plan_pay_date__lt=today,
            ).count(),
            'due_7d_count': queryset.filter(
                status__in=open_statuses,
                plan_pay_date__gte=today,
                plan_pay_date__lte=today + timedelta(days=7),
            ).count(),
        }
        return Response(response)

    @action(detail=True, methods=['get'])
    def workbench(self, request, pk=None):
        payment_request = self.get_object()
        paid_amount = getattr(payment_request, 'paid_amount_value', Decimal('0'))
        remaining_amount = max(
            Decimal(str(payment_request.amount or 0)) - Decimal(str(paid_amount or 0)),
            Decimal('0'),
        )
        can_view_documents = user_has_permission(
            request.user, 'certificate.view_certificaterecord',
        )
        certificates = CertificateRecord.objects.none()
        if can_view_documents and payment_request.project_id:
            certificates = CertificateRecord.objects.filter(
                project_id=payment_request.project_id,
                is_required=True,
            )
        approved_documents = certificates.filter(
            status__in=[CertificateStatus.APPROVED, CertificateStatus.ARCHIVED],
        ).count()
        required_documents = certificates.count()
        allowed_actions = payment_request_allowed_actions(payment_request, request.user)
        if 'register_payment' in allowed_actions:
            next_step = {
                'key': 'register_payment',
                'label': '登记实际付款',
                'route': f'/payment/record?tab=payment&request={payment_request.id}',
            }
        elif allowed_actions:
            next_step = {
                'key': allowed_actions[0],
                'label': {
                    'revise': '修订付款申请', 'submit': '提交审批',
                    'approve': '审批付款申请', 'reject': '驳回付款申请',
                }.get(allowed_actions[0], allowed_actions[0]),
                'route': f'/payment/request?focus={payment_request.id}',
            }
        elif payment_request.status == 'paid':
            next_step = {
                'key': 'settlement',
                'label': '前往尾款与台账',
                'route': f'/payment/final?project={payment_request.project_id or ""}',
            }
        else:
            next_step = {'key': 'wait', 'label': '等待下一业务动作', 'route': ''}
        return Response({
            'request': self.get_serializer(payment_request).data,
            'allowed_actions': allowed_actions,
            'relations': {
                'project': ({
                    'id': payment_request.project_id,
                    'project_no': payment_request.project.project_no,
                    'project_name': payment_request.project.project_name,
                    'status': payment_request.project.status,
                    'route': f'/project/{payment_request.project_id}/workbench',
                } if payment_request.project_id else None),
                'contract': ({
                    'id': payment_request.contract_id,
                    'contract_no': payment_request.contract.contract_no,
                    'title': payment_request.contract.title,
                    'status': payment_request.contract.status,
                    'route': f'/contract/{payment_request.contract_id}',
                } if payment_request.contract_id else None),
                'payment_stage': ({
                    'id': payment_request.payment_stage_id,
                    'stage_name': payment_request.payment_stage.stage_name,
                    'ratio': payment_request.payment_stage.ratio,
                    'amount': payment_request.payment_stage.amount,
                    'status': payment_request.payment_stage.status,
                } if payment_request.payment_stage_id else None),
            },
            'documents': {
                'available': can_view_documents,
                'scope': 'project',
                'required_count': required_documents if can_view_documents else None,
                'approved_count': approved_documents if can_view_documents else None,
                'blocking_count': (
                    required_documents - approved_documents
                    if can_view_documents else None
                ),
                'complete': (
                    required_documents == approved_documents
                    if can_view_documents else None
                ),
                'route': (
                    f'/document/upload?project={payment_request.project_id}'
                    if can_view_documents and payment_request.project_id else ''
                ),
            },
            'payments': {
                'record_count': getattr(payment_request, 'record_count', 0),
                'paid_amount': paid_amount,
                'remaining_amount': remaining_amount,
                'route': f'/payment/record?tab=payment&request={payment_request.id}',
            },
            'next_step': next_step,
        })

    def _locked_action(self, callback):
        try:
            with transaction.atomic():
                payment = PaymentRequest.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                callback(payment)
        except ValueError as exc:
            return None, Response(
                {'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST,
            )
        return payment, None

    @action(detail=True, methods=['post'])
    def revise(self, request, pk=None):
        payment_request = self.get_object()
        payload = PaymentRequestRevisionSerializer(
            data=request.data,
            partial=True,
            context={'payment_request': payment_request},
        )
        payload.is_valid(raise_exception=True)

        def revise_payment(payment):
            if payment.status not in {'draft', 'rejected'}:
                raise ValueError('只有草稿或已驳回申请才能修订。')
            for field, value in payload.validated_data.items():
                setattr(payment, field, value)
            update_fields = list(payload.validated_data)
            if payment.status == 'rejected':
                payment.status = 'draft'
                update_fields.append('status')
            if update_fields:
                payment.save(update_fields=[*update_fields, 'updated_at'])

        payment, error = self._locked_action(revise_payment)
        if error is not None:
            return error
        return Response(self.get_serializer(payment).data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        def submit_payment(payment):
            payment.submit()
            payment.applied_at = timezone.now()
            payment.save(update_fields=['applied_at', 'updated_at'])

        payment, error = self._locked_action(submit_payment)
        if error is not None:
            return error
        return Response({'message': '已提交审批', 'status': payment.status})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        def approve_payment(payment):
            payment.approve(request.user.username)
            payment.approved_at = timezone.now()
            payment.approval_remark = request.data.get('reason', '')
            payment.save(update_fields=['approved_at', 'approval_remark', 'updated_at'])

        payment, error = self._locked_action(approve_payment)
        if error is not None:
            return error
        return Response({'message': '审批通过', 'status': payment.status})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)

        def reject_payment(payment):
            payment.reject(request.user.username, reason)
            payment.approved_at = timezone.now()
            payment.save(update_fields=['approved_at', 'updated_at'])

        payment, error = self._locked_action(reject_payment)
        if error is not None:
            return error
        return Response({'message': '已驳回', 'status': payment.status})

    @action(detail=True, methods=['post'], url_path='register-payment')
    def register_payment(self, request, pk=None):
        payload = PaymentExecutionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        payment = self.get_object()
        try:
            record = payment.register_payment(
                creator=request.user.username,
                **payload.validated_data,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                'message': '付款登记成功',
                'request_status': payment.status,
                'record': PaymentRecordSerializer(record).data,
            },
            status=status.HTTP_201_CREATED,
        )

    def destroy(self, request, *args, **kwargs):
        payment = self.get_object()
        if payment.status != 'draft':
            return Response(
                {'detail': '只有草稿付款申请可以删除。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


class PaymentRecordViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    queryset = PaymentRecord.objects.select_related(
        'request', 'request__contract', 'request__payment_stage', 'project', 'partner',
    ).all()
    serializer_class = PaymentRecordSerializer

    def _filtered_queryset(self):
        queryset = super().get_queryset()
        queryset = _filter_id(queryset, self.request, 'project', 'project_id')
        queryset = _filter_id(queryset, self.request, 'request', 'request_id')
        queryset = _filter_id(queryset, self.request, 'partner', 'partner_id')
        queryset = _filter_id(queryset, self.request, 'contract', 'request__contract_id')
        queryset = _filter_date_range(
            queryset, self.request, 'payment_date', 'date',
        )
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(payment_no__icontains=search)
                | Q(voucher_no__icontains=search)
                | Q(request__request_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(partner__name__icontains=search)
                | Q(request__contract__contract_no__icontains=search)
            )
        return queryset.order_by('-payment_date', '-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filtered_queryset()
        totals = queryset.aggregate(total=Sum('amount'), count=Count('id'))
        return Response({
            'count': totals['count'] or 0,
            'amount': totals['total'] or Decimal('0'),
        })

    @action(detail=False, methods=['get'])
    def ledger(self, request):
        partner_value = request.query_params.get('partner')
        project_value = request.query_params.get('project')
        search = request.query_params.get('search', '').strip()
        date_from = _query_date(request, 'date_from')
        date_to = _query_date(request, 'date_to')

        payments = PaymentRecord.objects.filter(partner__isnull=False)
        receivables = ReceivableRecord.objects.all()
        if partner_value:
            try:
                partner_id = int(partner_value)
            except (TypeError, ValueError):
                raise serializers.ValidationError({'partner': ['必须为有效整数。']})
            payments = payments.filter(partner_id=partner_id)
            receivables = receivables.filter(partner_id=partner_id)
        if project_value:
            try:
                project_id = int(project_value)
            except (TypeError, ValueError):
                raise serializers.ValidationError({'project': ['必须为有效整数。']})
            payments = payments.filter(project_id=project_id)
            receivables = receivables.filter(project_id=project_id)
        if search:
            partner_search = Q(partner__name__icontains=search) | Q(partner__code__icontains=search)
            payments = payments.filter(partner_search)
            receivables = receivables.filter(partner_search)
        if date_from:
            payments = payments.filter(payment_date__gte=date_from)
            receivables = receivables.filter(receive_date__gte=date_from)
        if date_to:
            payments = payments.filter(payment_date__lte=date_to)
            receivables = receivables.filter(receive_date__lte=date_to)

        merged = {}
        for row in payments.values(
            'partner_id', 'partner__code', 'partner__name', 'partner__partner_type',
        ).annotate(
            paid_amount=Sum('amount'),
            payment_count=Count('id'),
            last_activity=Max('payment_date'),
        ):
            merged[row['partner_id']] = {
                'partner': row['partner_id'],
                'partner_code': row['partner__code'],
                'partner_name': row['partner__name'],
                'partner_type': row['partner__partner_type'],
                'paid_amount': row['paid_amount'] or Decimal('0'),
                'received_amount': Decimal('0'),
                'payment_count': row['payment_count'],
                'receivable_count': 0,
                'last_activity': row['last_activity'],
            }

        includes_receivables = user_has_permission(
            request.user, 'payment.view_receivablerecord',
        )
        if includes_receivables:
            for row in receivables.values(
                'partner_id', 'partner__code', 'partner__name', 'partner__partner_type',
            ).annotate(
                received_amount=Sum('amount'),
                receivable_count=Count('id'),
                last_activity=Max('receive_date'),
            ):
                item = merged.setdefault(row['partner_id'], {
                    'partner': row['partner_id'],
                    'partner_code': row['partner__code'],
                    'partner_name': row['partner__name'],
                    'partner_type': row['partner__partner_type'],
                    'paid_amount': Decimal('0'),
                    'received_amount': Decimal('0'),
                    'payment_count': 0,
                    'receivable_count': 0,
                    'last_activity': row['last_activity'],
                })
                item['received_amount'] = row['received_amount'] or Decimal('0')
                item['receivable_count'] = row['receivable_count']
                if not item['last_activity'] or (
                    row['last_activity'] and row['last_activity'] > item['last_activity']
                ):
                    item['last_activity'] = row['last_activity']

        rows = []
        for item in merged.values():
            item['net_cashflow'] = item['received_amount'] - item['paid_amount']
            item['record_count'] = item['payment_count'] + item['receivable_count']
            rows.append(item)
        rows.sort(key=lambda item: (item['last_activity'] or timezone.localdate()), reverse=True)
        ledger_summary = {
            'partner_count': len(rows),
            'actual_paid_amount': sum(
                (item['paid_amount'] for item in rows), Decimal('0'),
            ),
            'actual_received_amount': sum(
                (item['received_amount'] for item in rows), Decimal('0'),
            ),
        }
        ledger_summary['net_cashflow'] = (
            ledger_summary['actual_received_amount']
            - ledger_summary['actual_paid_amount']
        )
        page = self.paginate_queryset(rows)
        response_rows = page if page is not None else rows
        if page is not None:
            response = self.get_paginated_response(response_rows)
            response.data['includes_receivables'] = includes_receivables
            response.data['summary'] = ledger_summary
            return response
        return Response({
            'results': response_rows,
            'includes_receivables': includes_receivables,
            'summary': ledger_summary,
        })


class ReceivableRecordViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [RolePermission]
    queryset = ReceivableRecord.objects.select_related('project', 'partner').all()
    serializer_class = ReceivableRecordSerializer
    permission_action_map = {'register': 'add'}

    def _filtered_queryset(self):
        queryset = super().get_queryset()
        queryset = _filter_id(queryset, self.request, 'project', 'project_id')
        queryset = _filter_id(queryset, self.request, 'partner', 'partner_id')
        queryset = _filter_date_range(
            queryset, self.request, 'receive_date', 'date',
        )
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(receive_no__icontains=search)
                | Q(voucher_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(partner__name__icontains=search)
            )
        return queryset.order_by('-receive_date', '-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    @action(detail=False, methods=['get'])
    def summary(self, request):
        totals = self._filtered_queryset().aggregate(total=Sum('amount'), count=Count('id'))
        return Response({
            'count': totals['count'] or 0,
            'amount': totals['total'] or Decimal('0'),
        })

    @action(detail=False, methods=['post'])
    @transaction.atomic
    def register(self, request):
        payload = ReceivableRegistrationSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = payload.save(
            receive_no=generate_business_no('REC'),
            creator=request.user.username,
        )
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)


class FinalSettlementViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    queryset = FinalSettlement.objects.select_related('project').all()
    serializer_class = FinalSettlementSerializer
    permission_action_map = {'generate': 'add'}

    def _filtered_queryset(self, *, ignore_status=False):
        queryset = super().get_queryset()
        if not ignore_status and self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        queryset = _filter_id(queryset, self.request, 'project', 'project_id')
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(settlement_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(project__project_name__icontains=search)
            )
        return queryset.order_by('-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filtered_queryset(ignore_status=True)
        status_counts = {
            row['status']: row['total']
            for row in queryset.values('status').annotate(total=Count('id'))
        }
        totals = queryset.aggregate(
            positive_amount=Sum('final_amount', filter=Q(final_amount__gt=0)),
            negative_amount=Sum('final_amount', filter=Q(final_amount__lt=0)),
        )
        return Response({
            'total': queryset.count(),
            'by_status': {
                status_value: status_counts.get(status_value, 0)
                for status_value in ['pending', 'confirmed', 'settled', 'disputed']
            },
            'positive_amount': totals['positive_amount'] or Decimal('0'),
            'negative_amount': totals['negative_amount'] or Decimal('0'),
        })

    @action(detail=False, methods=['post'])
    @transaction.atomic
    def generate(self, request):
        payload = FinalSettlementGenerateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        project = payload.validated_data['project']
        if not project.purchase_contract_id:
            return Response(
                {'project': ['批次未关联采购合同，不能生成尾款结算。']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if FinalSettlement.objects.filter(project=project).exists():
            return Response(
                {'project': ['该批次已存在尾款结算单。']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        settlement = FinalSettlement.objects.create(
            settlement_no=generate_business_no('FINAL'),
            project=project,
            contract_amount=Decimal('0'),
            remark=payload.validated_data.get('remark', ''),
        )
        settlement.recalculate()
        return Response(self.get_serializer(settlement).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def recalculate(self, request, pk=None):
        try:
            with transaction.atomic():
                settlement = FinalSettlement.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                if settlement.status not in {'pending', 'disputed'}:
                    raise ValueError('只有待确认或有争议的结算单才能重算。')
                tail = settlement.recalculate()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': '尾款重算完成',
            'final_amount': tail,
            'settlement': self.get_serializer(settlement).data,
        })

    def _change_status(self, request, allowed, target, reason_required=False):
        reason = request.data.get('reason', '').strip()
        if reason_required and not reason:
            return Response({'reason': ['该动作必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                settlement = FinalSettlement.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                if settlement.status not in allowed:
                    raise ValueError('当前结算状态不允许执行该动作。')
                settlement.status = target
                if reason:
                    settlement.remark = f'{settlement.remark}\n{reason}'.strip()
                settlement.save(update_fields=['status', 'remark', 'updated_at'])
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(settlement).data)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        return self._change_status(request, {'pending'}, 'confirmed')

    @action(detail=True, methods=['post'])
    def dispute(self, request, pk=None):
        return self._change_status(
            request, {'pending', 'confirmed'}, 'disputed', reason_required=True,
        )

    @action(detail=True, methods=['post'])
    def settle(self, request, pk=None):
        return self._change_status(request, {'confirmed'}, 'settled')


class ContractFinalSettlementViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """分合同结算只允许创建和读取；口径确认前不提供自动重算或通用修改。"""

    permission_classes = [RolePermission]
    queryset = ContractFinalSettlement.objects.select_related(
        'project', 'contract',
    ).all()
    serializer_class = ContractFinalSettlementSerializer

    def _filtered_queryset(self, *, ignore_status=False):
        queryset = super().get_queryset()
        queryset = _filter_id(queryset, self.request, 'project', 'project_id')
        queryset = _filter_id(queryset, self.request, 'contract', 'contract_id')
        if not ignore_status and self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(settlement_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(project__project_name__icontains=search)
                | Q(contract__contract_no__icontains=search)
                | Q(contract__title__icontains=search)
            )
        return queryset.order_by('-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filtered_queryset(ignore_status=True)
        status_counts = {
            row['status']: row['total']
            for row in queryset.values('status').annotate(total=Count('id'))
        }
        totals = queryset.aggregate(
            final_amount=Sum('final_amount'),
            paid_amount=Sum('paid_amount'),
            received_amount=Sum('received_amount'),
        )
        return Response({
            'total': queryset.count(),
            'by_status': {
                status_value: status_counts.get(status_value, 0)
                for status_value in ['pending', 'confirmed', 'settled', 'disputed']
            },
            'final_amount': totals['final_amount'] or Decimal('0'),
            'paid_amount': totals['paid_amount'] or Decimal('0'),
            'received_amount': totals['received_amount'] or Decimal('0'),
        })

    def perform_create(self, serializer):
        serializer.save(
            settlement_no=generate_business_no('CFINAL'),
            status='pending',
        )
