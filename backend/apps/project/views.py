from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.common.permissions import RolePermission
from apps.contract.models import Contract, ContractStatus
from rest_framework import permissions, status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import (
    ContractLinkRole,
    Project,
    ProjectContract,
    ProjectException,
    ProjectStatus,
    ProjectStatusHistory,
    TrainGroup,
    TradeChain,
    TradeChainContract,
    TradeChainStatus,
)
from .services import ProjectProjectionService, build_project_timeline


class WorkbenchAccessPermission(permissions.BasePermission):
    """允许已配置业务角色或显式项目查看权限的用户进入聚合工作台。"""

    allowed_role_codes = {
        'system_admin', 'sales_clerk', 'document_clerk', 'logistics_auditor',
        'dispatcher', 'field_operator', 'weighbridge_operator',
        'quality_inspector', 'finance_staff', 'warehouse_keeper', 'management',
    }

    def has_permission(self, request, view):
        if not request.user.is_authenticated or not request.user.is_active:
            return False
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, 'profile', None)
        if not profile or not profile.is_active:
            return False
        for role in profile.roles.filter(is_active=True):
            if role.code in self.allowed_role_codes:
                return True
            if 'project.view_project' in (role.permissions or []):
                return True
        return False


class ProjectExceptionSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = ProjectException
        fields = '__all__'
        read_only_fields = [
            'status', 'handler', 'handled_at', 'resolution', 'created_at',
        ]


class ProjectStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectStatusHistory
        fields = '__all__'
        read_only_fields = [
            'id', 'project', 'event_type', 'from_status', 'to_status',
            'event_time', 'operator', 'remark',
        ]


class TradeChainContractSerializer(serializers.ModelSerializer):
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)
    contract_title = serializers.CharField(source='contract.title', read_only=True)

    class Meta:
        model = TradeChainContract
        fields = '__all__'
        read_only_fields = ['created_at']


class TradeChainSerializer(serializers.ModelSerializer):
    contract_links = TradeChainContractSerializer(many=True, read_only=True)
    project_count = serializers.IntegerField(source='projects.count', read_only=True)

    class Meta:
        model = TradeChain
        fields = '__all__'
        read_only_fields = ['status', 'created_at', 'updated_at']

    def validate(self, attrs):
        if 'status' in getattr(self, 'initial_data', {}):
            raise serializers.ValidationError({
                'status': '交易链状态只能通过启用、完成或取消动作修改。',
            })
        return super().validate(attrs)


class ProjectContractSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True)
    contract_title = serializers.CharField(source='contract.title', read_only=True)

    class Meta:
        model = ProjectContract
        fields = '__all__'
        read_only_fields = ['source', 'created_at']


class ContractBindingInputSerializer(serializers.Serializer):
    contract = serializers.PrimaryKeyRelatedField(queryset=Contract.objects.all())
    role = serializers.ChoiceField(choices=ContractLinkRole.choices)
    planned_qty = serializers.DecimalField(
        max_digits=12, decimal_places=3, required=False, allow_null=True,
    )
    planned_amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False, allow_null=True,
    )
    is_primary = serializers.BooleanField(required=False, default=False)
    remark = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        contract = attrs['contract']
        role = attrs['role']
        expected_type = {
            ContractLinkRole.PURCHASE: 'purchase',
            ContractLinkRole.SALES: 'sales',
            ContractLinkRole.PROCESSING: 'processing',
        }.get(role)
        if expected_type and contract.contract_type != expected_type:
            raise serializers.ValidationError({
                'contract': f'合同类型与“{dict(ContractLinkRole.choices)[role]}”角色不匹配。',
            })
        return attrs


class TrainPlanInputSerializer(serializers.Serializer):
    train_no = serializers.CharField(max_length=10, required=False, allow_blank=True)
    planned_qty = serializers.DecimalField(
        max_digits=10, decimal_places=3, required=False, allow_null=True,
    )
    remark = serializers.CharField(required=False, allow_blank=True, default='')


class ProjectWriteMixin:
    contract_bindings = ContractBindingInputSerializer(many=True, required=False)
    train_plans = TrainPlanInputSerializer(many=True, required=False)

    @staticmethod
    def _normalize_bindings(attrs):
        bindings = list(attrs.pop('contract_bindings', []))
        legacy_purchase = attrs.pop('purchase_contract', None)
        legacy_sale = attrs.pop('sale_contract', None)
        contract_ids = [binding['contract'].id for binding in bindings]
        if len(contract_ids) != len(set(contract_ids)):
            raise serializers.ValidationError({
                'contract_bindings': '同一合同不能在批次中重复关联。',
            })
        if legacy_purchase and legacy_purchase.id not in contract_ids:
            bindings.append({
                'contract': legacy_purchase,
                'role': ContractLinkRole.PURCHASE,
                'is_primary': True,
                'remark': '',
            })
        if legacy_sale and legacy_sale.id not in contract_ids:
            bindings.append({
                'contract': legacy_sale,
                'role': ContractLinkRole.SALES,
                'is_primary': True,
                'remark': '',
            })
        primary_purchase = [
            binding for binding in bindings
            if binding['role'] == ContractLinkRole.PURCHASE and binding.get('is_primary')
        ]
        if len(primary_purchase) != 1:
            raise serializers.ValidationError({
                'contract_bindings': '必须且只能设置一个主采购合同。',
            })
        for role in (ContractLinkRole.PURCHASE, ContractLinkRole.SALES):
            if sum(binding['role'] == role and binding.get('is_primary') for binding in bindings) > 1:
                raise serializers.ValidationError({
                    'contract_bindings': f'{dict(ContractLinkRole.choices)[role]}只能设置一个主合同。',
                })
        return bindings

    @staticmethod
    def _validate_train_plans(train_plans):
        normalized = []
        train_numbers = set()
        for index, plan in enumerate(train_plans, start=1):
            train_no = (plan.get('train_no') or f'T{index:02d}').strip()
            if train_no in train_numbers:
                raise serializers.ValidationError({
                    'train_plans': f'列次序号 {train_no} 重复。',
                })
            train_numbers.add(train_no)
            normalized.append({**plan, 'train_no': train_no})
        return normalized

    @staticmethod
    def _sync_relations(project, bindings, train_plans):
        ProjectContract.objects.bulk_create([
            ProjectContract(project=project, source='manual', **binding)
            for binding in bindings
        ])
        TrainGroup.objects.bulk_create([
            TrainGroup(
                project=project,
                train_group_code=f'{project.project_no}-T{index:02d}',
                train_no=plan['train_no'],
                planned_qty=plan.get('planned_qty'),
                remark=plan.get('remark', ''),
            )
            for index, plan in enumerate(train_plans, start=1)
        ])

    @staticmethod
    def _legacy_contracts(bindings):
        purchase = next(
            binding['contract'] for binding in bindings
            if binding['role'] == ContractLinkRole.PURCHASE and binding.get('is_primary')
        )
        sale_binding = next((
            binding for binding in bindings
            if binding['role'] == ContractLinkRole.SALES and binding.get('is_primary')
        ), None)
        sale = sale_binding['contract'] if sale_binding else None
        return purchase, sale


PROJECT_BASE_WRITE_FIELDS = (
    'project_no', 'project_name', 'trade_chain', 'receiver_partner',
    'arrival_station', 'unload_place', 'plan_departure_date',
    'plan_arrival_date', 'plan_unload_date', 'start_date', 'end_date', 'remark',
)


class ProjectCreateSerializer(ProjectWriteMixin, serializers.ModelSerializer):
    contract_bindings = ContractBindingInputSerializer(many=True, required=False)
    train_plans = TrainPlanInputSerializer(many=True, required=False)
    purchase_contract = serializers.PrimaryKeyRelatedField(
        queryset=Contract.objects.all(), required=False, allow_null=True, write_only=True,
    )
    sale_contract = serializers.PrimaryKeyRelatedField(
        queryset=Contract.objects.all(), required=False, allow_null=True, write_only=True,
    )

    class Meta:
        model = Project
        fields = (*PROJECT_BASE_WRITE_FIELDS, 'purchase_contract', 'sale_contract',
                  'contract_bindings', 'train_plans')

    @transaction.atomic
    def create(self, validated_data):
        bindings = self._normalize_bindings(validated_data)
        train_plans_supplied = 'train_plans' in validated_data
        raw_train_plans = validated_data.pop('train_plans', [])
        if not train_plans_supplied:
            raw_train_plans = [{'train_no': f'T{index:02d}'} for index in range(1, 4)]
        train_plans = self._validate_train_plans(raw_train_plans)
        purchase, sale = self._legacy_contracts(bindings)
        # 草稿允许关联尚未生效的销售合同；旧字段仅在模型允许时同步。
        legacy_sale = sale if sale and sale.status in {
            ContractStatus.APPROVED, ContractStatus.IN_PROGRESS,
        } else None
        project = Project.objects.create(
            **validated_data,
            purchase_contract=purchase,
            sale_contract=legacy_sale,
            train_group_count=len(train_plans),
            is_three_train_batch=len(train_plans) == 3,
        )
        self._sync_relations(project, bindings, train_plans)
        ProjectStatusHistory.objects.create(
            project=project,
            event_type='created',
            to_status=project.status,
            operator=self.context['request'].user.username,
            remark=f'批次 {project.project_no} 创建',
        )
        return project


class ProjectReviseSerializer(ProjectWriteMixin, serializers.ModelSerializer):
    contract_bindings = ContractBindingInputSerializer(many=True, required=False)
    train_plans = TrainPlanInputSerializer(many=True, required=False)

    class Meta:
        model = Project
        fields = (*PROJECT_BASE_WRITE_FIELDS, 'contract_bindings', 'train_plans')
        extra_kwargs = {
            field: {'required': False}
            for field in PROJECT_BASE_WRITE_FIELDS
        }

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status != ProjectStatus.DRAFT:
            raise serializers.ValidationError({'detail': '只有草稿批次可以修订核心信息。'})
        bindings_supplied = 'contract_bindings' in validated_data
        train_plans_supplied = 'train_plans' in validated_data
        bindings = None
        train_plans = None
        if bindings_supplied:
            bindings = self._normalize_bindings(validated_data)
        if train_plans_supplied:
            train_plans = self._validate_train_plans(validated_data.pop('train_plans'))
        if (
            validated_data.get('project_no', instance.project_no) != instance.project_no
            and instance.train_groups.exists()
            and not train_plans_supplied
        ):
            raise serializers.ValidationError({
                'project_no': '修改批次编号时必须同时提交列次计划，以同步列次编号。',
            })
        if train_plans_supplied and any(
            group.railway_plans.exists() or group.inspection_requests.exists()
            for group in instance.train_groups.all()
        ):
            raise serializers.ValidationError({
                'train_plans': '已有铁路计划或送检关系，不能重建列次结构。',
            })
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if bindings_supplied:
            purchase, sale = self._legacy_contracts(bindings)
            instance.purchase_contract = purchase
            instance.sale_contract = sale if sale and sale.status in {
                ContractStatus.APPROVED, ContractStatus.IN_PROGRESS,
            } else None
        if train_plans_supplied:
            instance.train_group_count = len(train_plans) if train_plans else 3
            instance.is_three_train_batch = len(train_plans) == 3
        instance.save()
        if bindings_supplied:
            instance.contract_links.all().delete()
            ProjectContract.objects.bulk_create([
                ProjectContract(project=instance, source='manual', **binding)
                for binding in bindings
            ])
        if train_plans_supplied:
            instance.train_groups.all().delete()
            TrainGroup.objects.bulk_create([
                TrainGroup(
                    project=instance,
                    train_group_code=f'{instance.project_no}-T{index:02d}',
                    train_no=plan['train_no'],
                    planned_qty=plan.get('planned_qty'),
                    remark=plan.get('remark', ''),
                )
                for index, plan in enumerate(train_plans, start=1)
            ])
        return instance


class ProjectUpdateSerializer(serializers.ModelSerializer):
    """通用 PATCH 仅保留非核心说明字段；核心修订统一走 revise。"""

    class Meta:
        model = Project
        fields = ('remark',)


class ProjectDetailSerializer(serializers.ModelSerializer):
    exceptions = ProjectExceptionSerializer(many=True, read_only=True)
    status_history = ProjectStatusHistorySerializer(many=True, read_only=True)
    contract_links = ProjectContractSerializer(many=True, read_only=True)
    trade_chain_no = serializers.CharField(
        source='trade_chain.chain_no', read_only=True, default='',
    )
    purchase_contract_no = serializers.CharField(source='purchase_contract.contract_no', read_only=True)
    sale_contract_no = serializers.CharField(source='sale_contract.contract_no', read_only=True)
    receiver_name = serializers.CharField(source='receiver_partner.name', read_only=True)
    arrival_station_name = serializers.CharField(source='arrival_station.name', read_only=True)

    class Meta:
        model = Project
        fields = '__all__'
        read_only_fields = [
            'status', 'status_before_exception', 'actual_qty',
            'actual_departure_time', 'actual_arrival_time',
            'actual_unload_start_time', 'actual_unload_finish_time',
            'actual_weighing_time', 'actual_quality_time',
            'actual_settlement_time', 'actual_archive_time',
            'created_at', 'updated_at',
        ]


class ProjectListSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    trade_chain_no = serializers.CharField(source='trade_chain.chain_no', read_only=True, default='')
    trade_chain_name = serializers.CharField(source='trade_chain.name', read_only=True, default='')
    contracts = serializers.SerializerMethodField()
    planned_qty = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    stages = serializers.SerializerMethodField()
    next_action = serializers.SerializerMethodField()
    blockers = serializers.SerializerMethodField()
    active_exception_count = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = (
            'id', 'project_no', 'project_name', 'trade_chain', 'trade_chain_no',
            'trade_chain_name', 'contracts', 'status', 'status_label', 'planned_qty',
            'actual_qty', 'plan_departure_date', 'plan_arrival_date', 'progress',
            'stages', 'next_action', 'blockers', 'active_exception_count', 'updated_at',
        )

    def _projection(self, obj):
        return self.context['projections'][obj.id]

    def get_contracts(self, obj):
        return self._projection(obj)['contracts']

    def get_planned_qty(self, obj):
        return self._projection(obj)['planned_qty']

    def get_progress(self, obj):
        return self._projection(obj)['progress']

    def get_stages(self, obj):
        return self._projection(obj)['stages']

    def get_next_action(self, obj):
        return self._projection(obj)['next_action']

    def get_blockers(self, obj):
        return self._projection(obj)['blockers']

    def get_active_exception_count(self, obj):
        return self._projection(obj)['metrics']['exceptions'].get('active', 0)


class TrainGroupSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    railway_plans = serializers.SerializerMethodField()
    inspection_requests = serializers.SerializerMethodField()

    class Meta:
        model = TrainGroup
        fields = (
            'id', 'project', 'project_no', 'train_group_code', 'train_no',
            'planned_qty', 'actual_qty', 'departure_time', 'arrival_time', 'status',
            'remark', 'railway_plans', 'inspection_requests', 'created_at', 'updated_at',
        )
        read_only_fields = (
            'train_group_code', 'actual_qty', 'departure_time', 'arrival_time',
            'status', 'created_at', 'updated_at',
        )

    def get_railway_plans(self, obj):
        return [
            {'id': item.id, 'plan_no': item.plan_no, 'status': item.status,
             'actual_ship_date': item.actual_ship_date}
            for item in obj.railway_plans.all()
        ]

    def get_inspection_requests(self, obj):
        return [
            {'id': item.id, 'request_no': item.request_no, 'status': item.status}
            for item in obj.inspection_requests.all()
        ]


class TradeChainViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TradeChain.objects.prefetch_related('contract_links__contract').all()
    serializer_class = TradeChainSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        return queryset

    def _transition(self, target_status, allowed_statuses, label):
        chain = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        if chain.status not in allowed_statuses:
            return Response(
                {'detail': f'当前交易链状态不允许{label}。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        chain.status = target_status
        chain.save(update_fields=['status', 'updated_at'])
        return Response({
            'message': f'交易链已{label}',
            'record': self.get_serializer(chain).data,
        })

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def activate(self, request, pk=None):
        return self._transition(
            TradeChainStatus.ACTIVE,
            {TradeChainStatus.DRAFT},
            '启用',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):
        return self._transition(
            TradeChainStatus.COMPLETED,
            {TradeChainStatus.ACTIVE},
            '完成',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def cancel(self, request, pk=None):
        return self._transition(
            TradeChainStatus.CANCELLED,
            {TradeChainStatus.DRAFT, TradeChainStatus.ACTIVE},
            '取消',
        )


class TradeChainContractViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TradeChainContract.objects.select_related('trade_chain', 'contract').all()
    serializer_class = TradeChainContractSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('trade_chain'):
            queryset = queryset.filter(
                trade_chain_id=self.request.query_params['trade_chain'],
            )
        if self.request.query_params.get('role'):
            queryset = queryset.filter(role=self.request.query_params['role'])
        return queryset


class ProjectContractViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ProjectContract.objects.select_related('project', 'contract').all()
    serializer_class = ProjectContractSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        if self.request.query_params.get('role'):
            queryset = queryset.filter(role=self.request.query_params['role'])
        return queryset

    @staticmethod
    def _ensure_draft(project):
        if project.status != ProjectStatus.DRAFT:
            raise serializers.ValidationError({
                'project': '已启动批次的合同结构已冻结，请通过合法业务动作继续处理。',
            })

    def perform_create(self, serializer):
        project = serializer.validated_data['project']
        self._ensure_draft(project)
        serializer.save(source='manual')

    def perform_update(self, serializer):
        self._ensure_draft(serializer.instance.project)
        if serializer.validated_data.get('project', serializer.instance.project) != serializer.instance.project:
            raise serializers.ValidationError({'project': '不能把合同关系移动到其他批次。'})
        serializer.save()

    def perform_destroy(self, instance):
        self._ensure_draft(instance.project)
        instance.delete()


class ProjectViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Project.objects.select_related(
        'trade_chain', 'purchase_contract', 'sale_contract',
        'receiver_partner', 'arrival_station',
    ).prefetch_related(
        'contract_links__contract', 'train_groups', 'exceptions', 'status_history',
    ).all()
    serializer_class = ProjectDetailSerializer
    status_labels = dict(Project._meta.get_field('status').choices)
    transition_actions = {
        'submit-doc': 'submit_doc',
        'request-doc-approval': 'approve_doc',
        'approve-doc': 'approve',
        'reject-doc': 'reject',
        'request-payment': 'confirm_payment',
        'confirm-paid': 'pay',
        'request-vehicle': 'request_vehicle',
        'assign-vehicle': 'assign_vehicle',
        'start-loading': 'start_loading',
        'depart': 'depart',
        'start-transit': 'start_transit',
        'arrive': 'arrive',
        'prepare-unload': 'start_unload',
        'start-unload': 'do_unload',
        'finish-unload': 'finish_unload',
        'confirm-weighing': 'confirm_weighing',
        'submit-quality': 'submit_quality',
        'finish-quality': 'finish_quality',
        'settle': 'settle',
        'archive': 'archive',
        'enter-exception': 'enter_exception',
        'resolve-exception': 'resolve_exception',
    }

    def get_permissions(self):
        if self.action in {'workbench_summary', 'workbench', 'timeline'}:
            return [WorkbenchAccessPermission()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'create':
            return ProjectCreateSerializer
        if self.action == 'revise':
            return ProjectReviseSerializer
        if self.action in {'update', 'partial_update'}:
            return ProjectUpdateSerializer
        if self.action == 'list':
            return ProjectListSerializer
        return ProjectDetailSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('trade_chain'):
            queryset = queryset.filter(trade_chain_id=params['trade_chain'])
        if params.get('contract'):
            queryset = queryset.filter(
                Q(contract_links__contract_id=params['contract'])
                | Q(purchase_contract_id=params['contract'])
                | Q(sale_contract_id=params['contract'])
            )
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(project_no__icontains=search)
                | Q(project_name__icontains=search)
                | Q(trade_chain__chain_no__icontains=search)
                | Q(trade_chain__name__icontains=search)
                | Q(contract_links__contract__contract_no__icontains=search)
                | Q(contract_links__contract__title__icontains=search)
            )
        has_exception = params.get('has_exception')
        if has_exception in {'true', '1'}:
            queryset = queryset.filter(exceptions__status__in=['reported', 'handling'])
        elif has_exception in {'false', '0'}:
            queryset = queryset.exclude(exceptions__status__in=['reported', 'handling'])
        return queryset.distinct()

    @staticmethod
    def _projection_map(projects):
        service = ProjectProjectionService(projects)
        return {
            project.id: service.projection_for(project)
            for project in projects
        }

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        projects = list(page if page is not None else queryset)
        context = self.get_serializer_context()
        context['projections'] = self._projection_map(projects)
        serializer = ProjectListSerializer(projects, many=True, context=context)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        project = self.get_queryset().get(pk=project.pk)
        return Response(
            ProjectDetailSerializer(project, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def revise(self, request, pk=None):
        project = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        serializer = ProjectReviseSerializer(
            project,
            data=request.data,
            partial=True,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        project = self.get_queryset().get(pk=project.pk)
        return Response(ProjectDetailSerializer(project, context=self.get_serializer_context()).data)

    @action(detail=False, methods=['get'], url_path='workbench-summary')
    def workbench_summary(self, request):
        projects = list(self.filter_queryset(self.get_queryset())[:100])
        projection_map = self._projection_map(projects)
        items = []
        for project in projects:
            projection = projection_map[project.id]
            items.append({
                'id': project.id,
                'project_no': project.project_no,
                'project_name': project.project_name,
                'status': project.status,
                'status_label': self.status_labels.get(project.status, project.status),
                'actual_qty': project.actual_qty,
                'planned_qty': projection['planned_qty'],
                'plan_departure_date': project.plan_departure_date,
                'plan_arrival_date': project.plan_arrival_date,
                'next_action': projection['next_action'],
                'blockers': projection['blockers'],
                'progress': projection['progress'],
                'stages': projection['stages'],
                'updated_at': project.updated_at,
            })
        return Response({
            'generated_at': timezone.now(),
            'counts': {
                'total': len(items),
                'active': sum(item['status'] not in ['settled', 'archived'] for item in items),
                'blocked': sum(bool(item['blockers']) for item in items),
                'exception': sum(item['status'] == 'exception' for item in items),
            },
            'items': items,
        })

    @action(detail=True, methods=['get'], url_path='workbench')
    def workbench(self, request, pk=None):
        project = self.get_object()
        projection = ProjectProjectionService([project]).projection_for(project)
        return Response({
            'generated_at': timezone.now(),
            'project': ProjectDetailSerializer(
                project, context=self.get_serializer_context(),
            ).data,
            'status_label': self.status_labels.get(project.status, project.status),
            'contracts': projection['contracts'],
            'progress': projection['progress'],
            'next_action': projection['next_action'],
            'blockers': projection['blockers'],
            'stages': projection['stages'],
            'metrics': projection['metrics'],
            'train_groups': list(project.train_groups.values(
                'id', 'train_group_code', 'train_no', 'planned_qty', 'actual_qty',
                'departure_time', 'arrival_time', 'status', 'remark',
            )),
            'timeline': build_project_timeline(project)[:10],
            'exceptions': ProjectExceptionSerializer(project.exceptions.all(), many=True).data,
        })

    @action(detail=True, methods=['get'], url_path='timeline')
    def timeline(self, request, pk=None):
        events = build_project_timeline(self.get_object())
        page = self.paginate_queryset(events)
        if page is not None:
            return self.get_paginated_response(page)
        return Response(events)

    @staticmethod
    def _validate_submit(project):
        errors = {}
        links = list(project.contract_links.select_related('contract'))
        if not project.trade_chain_id:
            errors['trade_chain'] = ['提交前必须关联交易链。']
        primary_purchase = next((
            link for link in links
            if link.role == ContractLinkRole.PURCHASE and link.is_primary
        ), None)
        primary_sale = next((
            link for link in links
            if link.role == ContractLinkRole.SALES and link.is_primary
        ), None)
        if not primary_purchase:
            errors['contract_bindings'] = ['提交前必须设置主采购合同。']
        eligible = {ContractStatus.APPROVED, ContractStatus.IN_PROGRESS}
        if primary_purchase and primary_purchase.contract.status not in eligible:
            errors['contract_bindings'] = ['主采购合同必须处于审核通过或执行中状态。']
        if primary_sale and primary_sale.contract.status not in eligible:
            errors.setdefault('contract_bindings', []).append(
                '主销售合同必须处于审核通过或执行中状态。',
            )
        if project.trade_chain_id:
            chain_contract_ids = set(
                project.trade_chain.contract_links.values_list('contract_id', flat=True),
            )
            missing = [
                link.contract.contract_no
                for link in links
                if link.contract_id not in chain_contract_ids
            ]
            if missing:
                errors['contract_bindings'] = [
                    f'以下批次合同未纳入交易链：{", ".join(missing)}。',
                ]
        if errors:
            raise serializers.ValidationError(errors)
        return primary_purchase, primary_sale

    @action(
        detail=True,
        methods=['post'],
        url_path=r'actions/(?P<transition>[a-z-]+)',
    )
    @transaction.atomic
    def transition(self, request, pk=None, transition=None):
        method_name = self.transition_actions.get(transition)
        if not method_name:
            return Response({'detail': '不支持的批次动作。'}, status=status.HTTP_400_BAD_REQUEST)
        project = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        try:
            if transition == 'submit-doc':
                primary_purchase, primary_sale = self._validate_submit(project)
                project.purchase_contract = primary_purchase.contract
                project.sale_contract = primary_sale.contract if primary_sale else None
                project.save(update_fields=['purchase_contract', 'sale_contract', 'updated_at'])
            if transition == 'resolve-exception':
                getattr(project, method_name)(
                    request.data.get('target_status'), request.user.username,
                )
            else:
                getattr(project, method_name)(request.user.username)
        except serializers.ValidationError as exc:
            return Response(exc.detail, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        project.refresh_from_db()
        return Response({
            'message': '批次状态已更新',
            'status': project.status,
            'project': ProjectDetailSerializer(
                project, context=self.get_serializer_context(),
            ).data,
        })


class TrainGroupViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TrainGroup.objects.select_related('project').prefetch_related(
        'railway_plans', 'inspection_requests',
    ).all()
    serializer_class = TrainGroupSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        return queryset

    @staticmethod
    def _ensure_editable(project, train_group=None):
        if project.status != ProjectStatus.DRAFT:
            raise serializers.ValidationError({
                'project': '只有草稿批次可以维护列次结构。',
            })
        groups = [train_group] if train_group else project.train_groups.all()
        if any(
            group and (group.railway_plans.exists() or group.inspection_requests.exists())
            for group in groups
        ):
            raise serializers.ValidationError({
                'detail': '列次已有铁路计划或送检关系，不能修改或删除。',
            })

    @staticmethod
    def _ensure_unique_train_no(project, train_no, exclude_id=None):
        queryset = project.train_groups.filter(train_no=train_no)
        if exclude_id:
            queryset = queryset.exclude(pk=exclude_id)
        if queryset.exists():
            raise serializers.ValidationError({'train_no': '同一批次内列次序号不能重复。'})

    def perform_create(self, serializer):
        project = serializer.validated_data['project']
        self._ensure_editable(project)
        train_no = serializer.validated_data['train_no']
        self._ensure_unique_train_no(project, train_no)
        index = 1
        while TrainGroup.objects.filter(
            train_group_code=f'{project.project_no}-T{index:02d}',
        ).exists():
            index += 1
        serializer.save(train_group_code=f'{project.project_no}-T{index:02d}')
        project.train_group_count = project.train_groups.count()
        project.is_three_train_batch = project.train_group_count == 3
        project.save(update_fields=['train_group_count', 'is_three_train_batch', 'updated_at'])

    def perform_update(self, serializer):
        instance = serializer.instance
        self._ensure_editable(instance.project, instance)
        project = serializer.validated_data.get('project', instance.project)
        if project != instance.project:
            raise serializers.ValidationError({'project': '不能把列次移动到其他批次。'})
        train_no = serializer.validated_data.get('train_no', instance.train_no)
        self._ensure_unique_train_no(project, train_no, exclude_id=instance.id)
        serializer.save()

    def perform_destroy(self, instance):
        project = instance.project
        self._ensure_editable(project, instance)
        instance.delete()
        project.train_group_count = project.train_groups.count()
        project.is_three_train_batch = project.train_group_count == 3
        project.save(update_fields=['train_group_count', 'is_three_train_batch', 'updated_at'])


class ProjectExceptionViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ProjectException.objects.all()
    serializer_class = ProjectExceptionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('exception_type'):
            queryset = queryset.filter(exception_type=params['exception_type'])
        if params.get('severity'):
            queryset = queryset.filter(severity=params['severity'])
        return queryset

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '批次异常属于审计事实，不能删除。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def perform_create(self, serializer):
        exc = serializer.save()
        ProjectStatusHistory.objects.create(
            project=exc.project,
            event_type='exception_reported',
            to_status=exc.project.status,
            operator=self.request.user.username if self.request else 'system',
            remark=f'异常上报：{exc.get_exception_type_display()} - {exc.description[:50]}',
        )

    def perform_update(self, serializer):
        exc = serializer.save()
        if exc.status == 'resolved':
            ProjectStatusHistory.objects.create(
                project=exc.project,
                event_type='exception_resolved',
                remark=f'异常 {exc.exception_no} 已解决',
            )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def handle(self, request, pk=None):
        exc = self.get_queryset().select_for_update().get(
            pk=self.get_object().pk,
        )
        target_status = request.data.get('status', 'handling')
        resolution = request.data.get('resolution', '').strip()
        if target_status not in {'handling', 'resolved', 'closed'}:
            return Response({'status': ['不支持的处理状态。']}, status=status.HTTP_400_BAD_REQUEST)
        if target_status in {'resolved', 'closed'} and not resolution:
            return Response({'resolution': ['解决或关闭异常时必须填写处理结果。']}, status=status.HTTP_400_BAD_REQUEST)
        exc.status = target_status
        exc.handler = request.user.username
        exc.handled_at = timezone.now()
        exc.resolution = resolution
        exc.save(update_fields=['status', 'handler', 'handled_at', 'resolution'])
        if target_status in {'resolved', 'closed'}:
            ProjectStatusHistory.objects.create(
                project=exc.project,
                event_type='exception_resolved',
                operator=request.user.username,
                remark=f'异常 {exc.exception_no} 已{exc.get_status_display()}：{resolution[:80]}',
            )
        return Response({
            'message': '异常处理已保存',
            'record': self.get_serializer(exc).data,
        })


class ProjectStatusHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    queryset = ProjectStatusHistory.objects.all()
    serializer_class = ProjectStatusHistorySerializer
