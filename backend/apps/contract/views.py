from decimal import Decimal

from apps.common.permissions import RolePermission, user_has_permission
from django.db import transaction
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (
    Contract,
    ContractClause,
    ContractPaymentStage,
    ContractStatus,
    ContractSupplement,
)


CONTRACT_CORE_FIELDS = [
    'contract_type', 'title', 'supplier', 'customer', 'sign_date',
    'start_date', 'end_date', 'total_amount', 'goods_name', 'contract_qty',
    'unit_price', 'pricing_mode', 'tax_template', 'qc_template',
    'reward_template', 'prepay_ratio', 'tailpay_ratio', 'transport_mode',
    'departure_place', 'arrival_station', 'unload_place', 'effective_date',
    'remark',
]


class ContractClauseSerializer(serializers.ModelSerializer):
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)

    class Meta:
        model = ContractClause
        fields = '__all__'
        read_only_fields = ['created_at']


class ContractPaymentStageSerializer(serializers.ModelSerializer):
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)
    contract_title = serializers.CharField(source='contract.title', read_only=True)

    class Meta:
        model = ContractPaymentStage
        fields = '__all__'
        read_only_fields = ['status', 'paid_date', 'paid_amount', 'created_at']


class ContractSupplementSerializer(serializers.ModelSerializer):
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)

    class Meta:
        model = ContractSupplement
        fields = '__all__'
        read_only_fields = ['status', 'created_at']

    def validate(self, attrs):
        if self.instance is not None and 'status' in getattr(self, 'initial_data', {}):
            raise serializers.ValidationError({
                'status': '补充协议状态只能通过生效或作废动作修改。',
            })
        return super().validate(attrs)


class ContractListSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    contract_type_label = serializers.CharField(source='get_contract_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    trade_chain_count = serializers.IntegerField(read_only=True)
    project_count = serializers.IntegerField(read_only=True)
    payment_stage_count = serializers.IntegerField(read_only=True)
    open_payment_request_count = serializers.IntegerField(read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Contract
        fields = [
            'id', 'contract_no', 'contract_type', 'contract_type_label',
            'title', 'supplier', 'supplier_name', 'customer', 'customer_name',
            'goods_name', 'contract_qty', 'unit_price', 'total_amount',
            'sign_date', 'start_date', 'end_date', 'status', 'status_label',
            'approval_status', 'trade_chain_count', 'project_count',
            'payment_stage_count', 'open_payment_request_count',
            'allowed_actions', 'created_at', 'updated_at',
        ]

    def get_allowed_actions(self, obj):
        return obj.allowed_actions()


class ContractDetailSerializer(serializers.ModelSerializer):
    items = ContractClauseSerializer(source='clauses', many=True, read_only=True)
    payment_stages = ContractPaymentStageSerializer(many=True, read_only=True)
    agreements = ContractSupplementSerializer(source='supplements', many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    contract_type_label = serializers.CharField(source='get_contract_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Contract
        fields = [
            'id', 'contract_no', *CONTRACT_CORE_FIELDS, 'supplier_name',
            'customer_name', 'contract_type_label', 'status', 'status_label',
            'approval_status', 'approval_date', 'approver', 'approval_remark',
            'created_at', 'updated_at', 'items', 'payment_stages', 'agreements',
            'allowed_actions',
        ]
        read_only_fields = fields

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if not request:
            return
        field_permissions = {
            'items': 'contract.view_contractclause',
            'payment_stages': 'contract.view_contractpaymentstage',
            'agreements': 'contract.view_contractsupplement',
        }
        for field_name, permission_code in field_permissions.items():
            if not user_has_permission(request.user, permission_code):
                self.fields.pop(field_name, None)

    def get_allowed_actions(self, obj):
        return obj.allowed_actions()


class ContractCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = ['id', 'contract_no', *CONTRACT_CORE_FIELDS, 'status']
        read_only_fields = ['id', 'status']


class ContractWorkbenchContractSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    contract_type_label = serializers.CharField(source='get_contract_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Contract
        fields = [
            'id', 'contract_no', *CONTRACT_CORE_FIELDS, 'supplier_name',
            'customer_name', 'contract_type_label', 'status', 'status_label',
            'approval_status', 'approval_date', 'approver', 'approval_remark',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields


class ContractRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = CONTRACT_CORE_FIELDS


def _status_summary(queryset):
    return {
        row['status']: row['total']
        for row in queryset.values('status').annotate(total=Count('id'))
    }


class ContractViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Contract.objects.select_related('supplier', 'customer').all()

    def get_serializer_class(self):
        if self.action == 'list':
            return ContractListSerializer
        if self.action == 'create':
            return ContractCreateSerializer
        if self.action == 'revise':
            return ContractRevisionSerializer
        return ContractDetailSerializer

    @staticmethod
    def _project_count_subquery():
        from apps.project.models import Project

        return Project.objects.filter(
            Q(contract_links__contract_id=OuterRef('pk'))
            | Q(purchase_contract_id=OuterRef('pk'))
            | Q(sale_contract_id=OuterRef('pk'))
        ).order_by().annotate(
            group_key=Value(1),
        ).values('group_key').annotate(
            total=Count('pk', distinct=True),
        ).values('total')

    def _list_queryset(self):
        return self.queryset.annotate(
            trade_chain_count=Count(
                'trade_chain_links__trade_chain', distinct=True,
            ),
            project_count=Coalesce(
                Subquery(self._project_count_subquery(), output_field=IntegerField()),
                Value(0),
            ),
            payment_stage_count=Count('payment_stages', distinct=True),
            open_payment_request_count=Count(
                'payment_requests',
                filter=~Q(payment_requests__status='closed'),
                distinct=True,
            ),
        )

    @staticmethod
    def _validated_fk_param(params, name):
        raw = params.get(name)
        if not raw:
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            raise ValidationError({name: ['必须是有效的整数 ID。']})

    @staticmethod
    def _apply_date_filter(queryset, params, name, lookup):
        raw = params.get(name)
        if not raw:
            return queryset
        value = parse_date(raw)
        if value is None:
            raise ValidationError({name: ['日期格式必须为 YYYY-MM-DD。']})
        return queryset.filter(**{lookup: value})

    def _filter_queryset(self, queryset, *, include_status=True):
        params = self.request.query_params
        contract_type = params.get('contract_type')
        status_value = params.get('status')
        keyword = params.get('search', '').strip()
        if contract_type:
            queryset = queryset.filter(contract_type=contract_type)
        if include_status and status_value:
            if status_value == 'ended':
                queryset = queryset.filter(
                    status__in=[ContractStatus.COMPLETED, ContractStatus.CANCELLED],
                )
            else:
                queryset = queryset.filter(status=status_value)
        if keyword:
            queryset = queryset.filter(
                Q(contract_no__icontains=keyword)
                | Q(title__icontains=keyword)
                | Q(goods_name__icontains=keyword)
                | Q(supplier__name__icontains=keyword)
                | Q(customer__name__icontains=keyword)
            )
        queryset = self._apply_date_filter(
            queryset, params, 'sign_date_from', 'sign_date__gte',
        )
        queryset = self._apply_date_filter(
            queryset, params, 'sign_date_to', 'sign_date__lte',
        )
        queryset = self._apply_date_filter(
            queryset, params, 'end_date_from', 'end_date__gte',
        )
        queryset = self._apply_date_filter(
            queryset, params, 'end_date_to', 'end_date__lte',
        )
        project_id = self._validated_fk_param(params, 'project')
        if project_id is not None:
            queryset = queryset.filter(
                Q(project_links__project_id=project_id)
                | Q(purchase_projects__id=project_id)
                | Q(sale_projects__id=project_id)
            )
        trade_chain_id = self._validated_fk_param(params, 'trade_chain')
        if trade_chain_id is not None:
            queryset = queryset.filter(
                trade_chain_links__trade_chain_id=trade_chain_id,
            )
        return queryset.distinct().order_by('-created_at', '-id')

    def get_queryset(self):
        queryset = self._list_queryset() if self.action == 'list' else self.queryset
        return self._filter_queryset(queryset)

    def update(self, request, *args, **kwargs):
        return Response(
            {
                field_name: ['合同资料只能通过草稿修订动作修改。']
                for field_name in request.data
            } or {'detail': '合同资料只能通过草稿修订动作修改。'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    def _run_transition(self, callback, success_message):
        try:
            with transaction.atomic():
                contract = Contract.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                callback(contract)
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'status': contract.status, 'message': success_message})

    @action(detail=True, methods=['post'])
    def revise(self, request, pk=None):
        try:
            with transaction.atomic():
                contract = Contract.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                if not contract.can_perform_action('revise'):
                    raise ValueError('只有草稿合同可以修订。')
                payload = ContractRevisionSerializer(
                    contract, data=request.data, partial=True,
                )
                payload.is_valid(raise_exception=True)
                payload.save()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ContractDetailSerializer(contract, context={'request': request}).data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        return self._run_transition(
            lambda contract: contract.submit_for_approval(), '已提交审批',
        )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        def approve_contract(contract):
            contract.approve()
            contract.approver = request.user.username
            contract.approval_date = timezone.now()
            contract.approval_remark = request.data.get('reason', '')
            contract.save(update_fields=[
                'approver', 'approval_date', 'approval_remark', 'updated_at',
            ])

        return self._run_transition(approve_contract, '审批通过')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response(
                {'reason': ['驳回时必须填写原因。']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        def reject_contract(contract):
            contract.reject()
            contract.approver = request.user.username
            contract.approval_date = timezone.now()
            contract.approval_remark = reason
            contract.save(update_fields=[
                'approver', 'approval_date', 'approval_remark', 'updated_at',
            ])

        return self._run_transition(reject_contract, '已驳回')

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        return self._run_transition(
            lambda contract: contract.activate(), '已激活执行',
        )

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        def complete_contract(contract):
            settlements = contract.sales_settlements.all()
            settlement_completed = (
                settlements.exists()
                and not settlements.exclude(status='settled').exists()
            )
            contract.complete(settlement_completed=settlement_completed)

        return self._run_transition(complete_contract, '合同已完成')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._run_transition(
            lambda contract: contract.cancel(), '合同已作废',
        )

    @action(detail=True, methods=['get'])
    def can_transition(self, request, pk=None):
        contract = self.get_object()
        labels = dict(ContractStatus.choices)
        return Response({
            'current': contract.status,
            'allowed_actions': contract.allowed_actions(),
            'allowed_transitions': [
                {
                    'value': Contract.ACTION_TARGET_STATUS[action_name],
                    'label': labels[Contract.ACTION_TARGET_STATUS[action_name]],
                }
                for action_name in contract.allowed_actions()
                if action_name in Contract.ACTION_TARGET_STATUS
            ],
        })

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filter_queryset(self.queryset, include_status=False)
        by_status = {value: 0 for value, _ in ContractStatus.choices}
        by_status.update(_status_summary(queryset))
        by_type = {'purchase': 0, 'sales': 0, 'processing': 0}
        by_type.update({
            row['contract_type']: row['total']
            for row in queryset.values('contract_type').annotate(total=Count('id'))
        })
        return Response({
            'total': queryset.count(),
            'by_status': by_status,
            'by_type': by_type,
        })

    @staticmethod
    def _status_counts(queryset):
        return {
            row['status']: row['total']
            for row in queryset.values('status').annotate(total=Count('id'))
        }

    def _section_permissions(self, user):
        permissions = {
            'clauses': 'contract.view_contractclause',
            'payment_stages': 'contract.view_contractpaymentstage',
            'supplements': 'contract.view_contractsupplement',
            'payment_requests': 'payment.view_paymentrequest',
            'payment_records': 'payment.view_paymentrecord',
            'contract_final_settlements': 'payment.view_contractfinalsettlement',
            'purchase_settlements': 'settlement.view_purchasesettlement',
            'sales_settlements': 'settlement.view_salessettlement',
        }
        return {
            section: user_has_permission(user, permission_code)
            for section, permission_code in permissions.items()
        }

    @action(detail=True, methods=['get'])
    def workbench(self, request, pk=None):
        from apps.payment.models import ContractFinalSettlement, PaymentRecord, PaymentRequest
        from apps.project.models import Project, ProjectContract, TradeChainContract
        from apps.settlement.models import PurchaseSettlement, SalesSettlement

        contract = self.get_object()
        permissions = self._section_permissions(request.user)

        chain_links = TradeChainContract.objects.filter(
            contract=contract,
        ).select_related('trade_chain').order_by('sequence', 'id')
        trade_chains = [
            {
                'id': link.trade_chain_id,
                'chain_no': link.trade_chain.chain_no,
                'name': link.trade_chain.name,
                'role': link.role,
                'role_label': link.get_role_display(),
                'sequence': link.sequence,
                'status': link.trade_chain.status,
            }
            for link in chain_links
        ]

        explicit_links = ProjectContract.objects.filter(
            contract=contract,
        ).select_related('project').order_by('project_id', 'id')
        projects = {}
        for link in explicit_links:
            project = link.project
            projects[project.pk] = {
                'id': project.pk,
                'project_no': project.project_no,
                'project_name': project.project_name,
                'role': link.role,
                'role_label': link.get_role_display(),
                'is_primary': link.is_primary,
                'planned_qty': link.planned_qty,
                'planned_amount': link.planned_amount,
                'status': project.status,
            }
        legacy_projects = Project.objects.filter(
            Q(purchase_contract=contract) | Q(sale_contract=contract),
        ).order_by('id')
        for project in legacy_projects:
            if project.pk in projects:
                continue
            is_purchase = project.purchase_contract_id == contract.pk
            projects[project.pk] = {
                'id': project.pk,
                'project_no': project.project_no,
                'project_name': project.project_name,
                'role': 'purchase' if is_purchase else 'sales',
                'role_label': '采购' if is_purchase else '销售',
                'is_primary': True,
                'planned_qty': None,
                'planned_amount': None,
                'status': project.status,
            }

        finance = {'available': False}
        payment_requests = PaymentRequest.objects.filter(contract=contract)
        if permissions['payment_requests'] or permissions['payment_records']:
            finance = {
                'available': True,
                'payment_request_count': payment_requests.count()
                if permissions['payment_requests'] else None,
                'payment_request_by_status': self._status_counts(payment_requests)
                if permissions['payment_requests'] else {},
                'requested_amount': (
                    payment_requests.aggregate(total=Sum('amount'))['total']
                    or Decimal('0')
                ) if permissions['payment_requests'] else None,
                'actual_paid_amount': (
                    PaymentRecord.objects.filter(
                        request__contract=contract,
                    ).aggregate(total=Sum('amount'))['total']
                    or Decimal('0')
                ) if permissions['payment_records'] else None,
            }
        final_settlements = ContractFinalSettlement.objects.filter(contract=contract)
        finance.update({
            'contract_final_settlement_count': final_settlements.count()
            if permissions['contract_final_settlements'] else None,
            'contract_final_settlement_by_status': self._status_counts(final_settlements)
            if permissions['contract_final_settlements'] else {},
            'receivable_amount': None,
            'receivable_note': '收款记录当前没有合同外键，未归集合同级已收金额。',
        })
        finance['available'] = finance['available'] or permissions['contract_final_settlements']

        purchase_settlements = PurchaseSettlement.objects.filter(contract=contract)
        sales_settlements = SalesSettlement.objects.filter(contract=contract)
        settlements = {
            'purchase': {
                'available': permissions['purchase_settlements'],
                'count': purchase_settlements.count()
                if permissions['purchase_settlements'] else None,
                'by_status': self._status_counts(purchase_settlements)
                if permissions['purchase_settlements'] else {},
            },
            'sales': {
                'available': permissions['sales_settlements'],
                'count': sales_settlements.count()
                if permissions['sales_settlements'] else None,
                'by_status': self._status_counts(sales_settlements)
                if permissions['sales_settlements'] else {},
            },
        }

        response_data = {
            'contract': ContractWorkbenchContractSerializer(contract).data,
            'allowed_actions': contract.allowed_actions(),
            'relations': {
                'trade_chains': trade_chains,
                'projects': list(projects.values()),
            },
            'finance': finance,
            'settlements': settlements,
            'section_permissions': permissions,
        }
        if permissions['clauses']:
            response_data['clauses'] = ContractClauseSerializer(
                contract.clauses.all(), many=True,
            ).data
        if permissions['payment_stages']:
            response_data['payment_stages'] = ContractPaymentStageSerializer(
                contract.payment_stages.all(), many=True,
            ).data
        if permissions['supplements']:
            response_data['supplements'] = ContractSupplementSerializer(
                contract.supplements.all(), many=True,
            ).data
        return Response(response_data)

    def destroy(self, request, *args, **kwargs):
        from core_rules import ContractRules

        with transaction.atomic():
            contract = Contract.objects.select_for_update().get(pk=self.get_object().pk)
            if contract.status != ContractStatus.DRAFT:
                return Response(
                    {'detail': '只有草稿合同可以删除。'},
                    status=status.HTTP_405_METHOD_NOT_ALLOWED,
                )
            try:
                ContractRules.can_cancel(contract)
                contract.delete()
            except ValueError as exc:
                return Response(
                    {'detail': str(exc)}, status=status.HTTP_409_CONFLICT,
                )
            except ProtectedError:
                return Response(
                    {'detail': '合同已被下游业务引用，不能删除。'},
                    status=status.HTTP_409_CONFLICT,
                )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContractClauseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ContractClause.objects.select_related('contract').all()
    serializer_class = ContractClauseSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('contract'):
            queryset = queryset.filter(contract_id=self.request.query_params['contract'])
        return queryset


class ContractPaymentStageViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [RolePermission]
    queryset = ContractPaymentStage.objects.select_related('contract').all()
    serializer_class = ContractPaymentStageSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('contract'):
            queryset = queryset.filter(contract_id=self.request.query_params['contract'])
        if self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(stage_name__icontains=search)
                | Q(contract__contract_no__icontains=search)
                | Q(contract__title__icontains=search)
            )
        return queryset


class ContractSupplementViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ContractSupplement.objects.select_related('contract').all()
    serializer_class = ContractSupplementSerializer

    def _change_status(self, target, allowed):
        try:
            with transaction.atomic():
                supplement = ContractSupplement.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                if supplement.status not in allowed:
                    raise ValueError('当前补充协议状态不允许执行该动作。')
                supplement.status = target
                supplement.save(update_fields=['status'])
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(supplement).data)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        return self._change_status('approved', {'draft'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._change_status('cancelled', {'draft', 'approved'})

    def destroy(self, request, *args, **kwargs):
        if self.get_object().status != 'draft':
            return Response(
                {'detail': '只有草稿补充协议可以删除。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)
