from urllib.parse import urlencode

from apps.common.permissions import RolePermission, user_has_permission
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.api_utils import generate_business_no
from apps.common.pagination import StandardPageNumberPagination
from apps.partner.models import Driver, Escort, Vehicle
from .models import (
    ArrivalPlan,
    HandlingRecord,
    RailwayPlan,
    TransportException,
    TransportTask,
    TransportTaskStatus,
    VehicleRequest,
    project_has_contract,
)
from .services import (
    STAGE_LABELS,
    assign_task_and_prepare_field_package,
    task_allowed_actions,
    task_blockers,
    task_next_step,
    task_stage,
)


class ActionStateSerializerMixin:
    action_only_fields = {'status'}

    def to_internal_value(self, data):
        supplied = set(data)
        blocked = supplied & self.action_only_fields
        if blocked:
            raise serializers.ValidationError({
                field: '该字段只能通过语义化动作接口修改。'
                for field in sorted(blocked)
            })
        return super().to_internal_value(data)


class TransportTaskSerializer(ActionStateSerializerMixin, serializers.ModelSerializer):
    action_only_fields = {
        'status', 'actual_departure_time', 'actual_arrival_time',
        'loading_start_at', 'loading_finished_at', 'depart_at', 'arrive_at',
        'unloading_finished_at', 'completed_at', 'loading_signer',
        'unloading_signer', 'exception_flag', 'status_before_exception',
        'source_request', 'train_group', 'transport_mode', 'request_sequence',
        'created_at', 'updated_at',
    }
    pending_assign_editable_fields = {
        'vehicle', 'driver', 'escort', 'load_place', 'unload_place',
        'planned_departure_time', 'planned_arrival_time', 'remark',
    }
    active_editable_fields = {'remark'}

    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True, default='')
    vehicle_plate = serializers.CharField(source='vehicle.plate_no', read_only=True, default='')
    driver_name = serializers.CharField(source='driver.name', read_only=True, default='')
    escort_name = serializers.CharField(source='escort.name', read_only=True, default='')
    origin_site_name = serializers.CharField(source='origin_site.name', read_only=True)
    destination_site_name = serializers.CharField(source='destination_site.name', read_only=True)
    source_request_no = serializers.CharField(
        source='source_request.request_no', read_only=True, default='',
    )
    train_group_code = serializers.CharField(
        source='train_group.train_group_code', read_only=True, default='',
    )
    stage = serializers.SerializerMethodField()
    stage_label = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = TransportTask
        fields = '__all__'
        read_only_fields = [
            'status', 'actual_departure_time', 'actual_arrival_time',
            'loading_start_at', 'loading_finished_at', 'depart_at', 'arrive_at',
            'unloading_finished_at', 'completed_at', 'loading_signer',
            'unloading_signer', 'exception_flag', 'status_before_exception',
            'source_request', 'train_group', 'transport_mode', 'request_sequence',
            'created_at', 'updated_at',
        ]

    @staticmethod
    def get_stage(obj):
        return task_stage(obj)

    @staticmethod
    def get_stage_label(obj):
        return STAGE_LABELS.get(task_stage(obj), task_stage(obj))

    def get_allowed_actions(self, obj):
        request = self.context.get('request')
        return task_allowed_actions(obj, request.user) if request else []

    def validate(self, attrs):
        project = attrs.get('project', getattr(self.instance, 'project', None))
        contract = attrs.get('contract', getattr(self.instance, 'contract', None))
        if project and contract and not project_has_contract(project, contract.pk):
            raise serializers.ValidationError({
                'contract': '运输任务合同必须属于所选批次。',
            })
        if self.instance is None:
            return attrs

        supplied = set(self.initial_data)
        if self.instance.status == 'pending_assign':
            blocked = supplied - self.pending_assign_editable_fields
            message = '待分配任务只能修改车辆/司机/押运员、计划时间、装卸地点文本和备注；批次、合同、站点及货物来源字段创建后锁定。'
        elif self.instance.status in {
            'assigned', 'pending_depart', 'in_transit', 'arrived', 'exception',
        }:
            blocked = supplied - self.active_editable_fields
            message = '任务已分配或已进入执行流程，通用修改只允许补充备注，核心字段请使用语义动作。'
        else:
            blocked = supplied
            message = '已完成或已取消的任务不允许通用修改。'
        if blocked:
            raise serializers.ValidationError({
                field: message for field in sorted(blocked)
            })
        return attrs


class HandlingRecordSerializer(serializers.ModelSerializer):
    lifecycle_status = serializers.SerializerMethodField()
    action_only_fields = {
        'operator_name', 'supervisor_name', 'quantity', 'weight',
        'has_exception', 'exception_desc', 'start_at', 'finished_at',
        'signer_name', 'signed_at', 'created_at',
    }

    class Meta:
        model = HandlingRecord
        fields = '__all__'
        read_only_fields = [
            'operator_name', 'supervisor_name', 'quantity', 'weight',
            'has_exception', 'exception_desc', 'start_at', 'finished_at',
            'signer_name', 'signed_at', 'created_at',
        ]

    def to_internal_value(self, data):
        supplied = set(data)
        blocked = supplied & self.action_only_fields
        if blocked:
            raise serializers.ValidationError({
                field: '该字段由服务端身份或语义动作写入，不允许通用 CRUD 伪造。'
                for field in sorted(blocked)
            })
        if self.instance is not None and self.instance.start_at is not None and supplied:
            raise serializers.ValidationError({
                'detail': '作业已开始，装卸记录不允许通用修改。'
            })
        return super().to_internal_value(data)

    @staticmethod
    def get_lifecycle_status(obj):
        if obj.signed_at:
            return 'signed'
        if obj.finished_at:
            return 'completed'
        if obj.start_at:
            return 'started'
        return 'draft'


class HandlingCompletionSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(
        max_digits=15, decimal_places=3, required=False, allow_null=True,
    )
    weight = serializers.DecimalField(
        max_digits=10, decimal_places=3, required=False, allow_null=True,
    )
    cargo_details = serializers.CharField(required=False, allow_blank=True)
    has_exception = serializers.BooleanField(required=False, default=False)
    exception_desc = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        for field in ('quantity', 'weight'):
            value = attrs.get(field)
            if value is not None and value < 0:
                raise serializers.ValidationError({field: '数值不能小于 0。'})
        if attrs.get('has_exception') and not attrs.get('exception_desc', '').strip():
            raise serializers.ValidationError({
                'exception_desc': '存在异常时必须填写异常说明。',
            })
        if not attrs.get('has_exception'):
            attrs['exception_desc'] = ''
        return attrs


class RailwayPlanSerializer(ActionStateSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    contract_no = serializers.CharField(source='contract.contract_no', read_only=True, default='')
    train_group_code = serializers.CharField(
        source='train_group.train_group_code', read_only=True, default='',
    )

    class Meta:
        model = RailwayPlan
        fields = '__all__'
        read_only_fields = [
            'status', 'applicant', 'approver', 'approved_at', 'actual_ship_date',
            'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        project = attrs.get('project', getattr(self.instance, 'project', None))
        contract = attrs.get('contract', getattr(self.instance, 'contract', None))
        train_group = attrs.get(
            'train_group', getattr(self.instance, 'train_group', None),
        )
        if train_group and project is None:
            attrs['project'] = train_group.project
            project = train_group.project
        elif train_group and project and train_group.project_id != project.pk:
            raise serializers.ValidationError({
                'train_group': '列车组必须属于所选批次。',
            })
        if project and contract and not project_has_contract(project, contract.pk):
            raise serializers.ValidationError({
                'contract': '铁路计划合同必须属于所选批次。',
            })
        return attrs


class ArrivalPlanSerializer(ActionStateSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    railway_plan_no = serializers.CharField(source='railway_plan.plan_no', read_only=True, default='')
    train_group = serializers.IntegerField(
        source='railway_plan.train_group_id', read_only=True, allow_null=True,
        default=None,
    )
    train_group_code = serializers.CharField(
        source='railway_plan.train_group.train_group_code', read_only=True,
        default='',
    )
    train_no = serializers.CharField(
        source='railway_plan.train_group.train_no', read_only=True, default='',
    )

    class Meta:
        model = ArrivalPlan
        fields = '__all__'
        read_only_fields = ['status', 'actual_arrival_date', 'created_at', 'updated_at']

    def validate(self, attrs):
        project = attrs.get('project', getattr(self.instance, 'project', None))
        railway_plan = attrs.get(
            'railway_plan', getattr(self.instance, 'railway_plan', None),
        )
        if railway_plan and project is None:
            attrs['project'] = railway_plan.project
        elif railway_plan and project and railway_plan.project_id != project.pk:
            raise serializers.ValidationError({
                'railway_plan': '铁路计划必须属于所选批次。',
            })
        return attrs


class VehicleRequestSerializer(serializers.ModelSerializer):
    server_managed_fields = {
        'request_no', 'status', 'applicant', 'submitted_at', 'approver',
        'approved_at', 'approval_remark', 'created_at', 'updated_at', 'project_no',
    }
    draft_editable_fields = {
        'project', 'contract', 'train_group', 'arrival_plan', 'request_type',
        'requested_trip_count', 'cargo_description',
        'cargo_weight', 'pickup_address', 'delivery_address', 'required_date',
        'vehicle_requirement', 'remark',
    }
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    train_group_code = serializers.CharField(
        source='train_group.train_group_code', read_only=True, default='',
    )
    arrival_plan_no = serializers.CharField(
        source='arrival_plan.plan_no', read_only=True, default='',
    )
    readiness = serializers.SerializerMethodField()

    class Meta:
        model = VehicleRequest
        fields = '__all__'
        read_only_fields = [
            'request_no', 'status', 'applicant', 'submitted_at', 'approver',
            'approved_at', 'approval_remark', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        project = attrs.get('project', getattr(self.instance, 'project', None))
        contract = attrs.get('contract', getattr(self.instance, 'contract', None))
        train_group = attrs.get('train_group', getattr(self.instance, 'train_group', None))
        arrival_plan = attrs.get('arrival_plan', getattr(self.instance, 'arrival_plan', None))
        if train_group and project is None:
            attrs['project'] = train_group.project
            project = train_group.project
        if train_group and project and train_group.project_id != project.pk:
            raise serializers.ValidationError({'train_group': '列车组必须属于所选批次。'})
        if arrival_plan and project is None:
            attrs['project'] = arrival_plan.project
            project = arrival_plan.project
        if arrival_plan and project and arrival_plan.project_id != project.pk:
            raise serializers.ValidationError({'arrival_plan': '到站计划必须属于所选批次。'})
        if project and contract and not project_has_contract(project, contract.pk):
            raise serializers.ValidationError({'contract': '请车合同必须属于所选批次。'})
        if arrival_plan and train_group and arrival_plan.railway_plan_id:
            if (
                arrival_plan.railway_plan.train_group_id
                and arrival_plan.railway_plan.train_group_id != train_group.pk
            ):
                raise serializers.ValidationError({'arrival_plan': '到站计划与所选列车组不一致。'})
        if self.instance is None:
            return attrs
        supplied = set(self.initial_data)
        protected = supplied & self.server_managed_fields
        if protected:
            raise serializers.ValidationError({
                field: '该字段由服务端或语义化动作维护，不允许通用修改。'
                for field in sorted(protected)
            })
        if self.instance.status != 'draft':
            if supplied:
                raise serializers.ValidationError({
                    'detail': '请车申请仅在草稿状态允许通用修改；提交、审批、生成任务后必须使用语义动作。'
                })
            return attrs
        blocked = supplied - self.draft_editable_fields
        if blocked:
            raise serializers.ValidationError({
                field: '该字段不属于请车草稿可编辑范围。'
                for field in sorted(blocked)
            })
        return attrs

    @staticmethod
    def get_readiness(obj):
        from core_rules import VehicleRequestRules

        return VehicleRequestRules.readiness(obj)


class TaskAssignmentSerializer(serializers.Serializer):
    vehicle = serializers.PrimaryKeyRelatedField(queryset=Vehicle.objects.filter(is_active=True))
    driver = serializers.PrimaryKeyRelatedField(queryset=Driver.objects.filter(is_active=True))
    escort = serializers.PrimaryKeyRelatedField(
        queryset=Escort.objects.filter(is_active=True), required=False, allow_null=True,
    )
    planned_departure_time = serializers.DateTimeField(required=False, allow_null=True)
    planned_arrival_time = serializers.DateTimeField(required=False, allow_null=True)


class FieldTaskSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')
    train_group_code = serializers.CharField(source='train_group.train_group_code', read_only=True, default='')
    vehicle_plate = serializers.CharField(source='vehicle.plate_no', read_only=True, default='')
    driver_name = serializers.CharField(source='driver.name', read_only=True, default='')
    origin_site_name = serializers.CharField(source='origin_site.name', read_only=True)
    destination_site_name = serializers.CharField(source='destination_site.name', read_only=True)
    stage = serializers.SerializerMethodField()
    stage_label = serializers.SerializerMethodField()
    next_step = serializers.SerializerMethodField()
    blockers = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = TransportTask
        fields = [
            'id', 'task_no', 'project', 'project_no', 'project_name',
            'train_group', 'train_group_code', 'transport_mode', 'request_sequence',
            'vehicle', 'vehicle_plate', 'driver', 'driver_name',
            'origin_site', 'origin_site_name', 'destination_site',
            'destination_site_name', 'planned_departure_time',
            'planned_arrival_time', 'status', 'stage', 'stage_label',
            'status_before_exception', 'next_step', 'blockers',
            'allowed_actions', 'updated_at',
        ]

    @staticmethod
    def get_stage(obj):
        return task_stage(obj)

    @staticmethod
    def get_stage_label(obj):
        stage = task_stage(obj)
        return STAGE_LABELS.get(stage, stage)

    def get_next_step(self, obj):
        return task_next_step(obj, self.context['request'].user)

    @staticmethod
    def get_blockers(obj):
        return task_blockers(obj)

    def get_allowed_actions(self, obj):
        return task_allowed_actions(obj, self.context['request'].user)


class TransportExceptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportException
        fields = '__all__'
        read_only_fields = ['exception_no', 'status', 'reporter', 'handler', 'resolved_at', 'created_at', 'updated_at']

    def validate(self, attrs):
        task = attrs.get('task', getattr(self.instance, 'task', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        if self.instance:
            if 'task' in attrs and attrs['task'] != self.instance.task:
                raise serializers.ValidationError({
                    'task': '异常建立后不得通过普通修改改绑运输任务。',
                })
            if 'project' in attrs and attrs['project'] != self.instance.project:
                raise serializers.ValidationError({
                    'project': '异常建立后不得通过普通修改改绑批次。',
                })
        if task and task.project_id:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({
                    'project': '异常批次必须与运输任务一致。',
                })
            attrs['project'] = task.project
        return attrs


class TransportTaskViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = TransportTask.objects.select_related(
        'project', 'contract', 'source_request', 'source_request__arrival_plan',
        'source_request__arrival_plan__railway_plan',
        'source_request__arrival_plan__railway_plan__train_group',
        'train_group', 'vehicle', 'driver', 'escort', 'origin_site',
        'destination_site', 'loading_plan', 'unloading_plan', 'goods_receipt',
        'weighing_trip',
    ).prefetch_related('arrival_notices__conditions', 'exceptions', 'handling_exceptions')
    serializer_class = TransportTaskSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('vehicle'):
            queryset = queryset.filter(vehicle_id=params['vehicle'])
        if params.get('driver'):
            queryset = queryset.filter(driver_id=params['driver'])
        if params.get('train_group'):
            queryset = queryset.filter(train_group_id=params['train_group'])
        if params.get('transport_mode'):
            queryset = queryset.filter(transport_mode=params['transport_mode'])
        stage = params.get('stage')
        if stage == 'pending_assign':
            queryset = queryset.filter(status='pending_assign')
        elif stage == 'pending_loading':
            queryset = queryset.filter(status='assigned', loading_plan__status='planned')
        elif stage == 'loading':
            queryset = queryset.filter(
                status='assigned', loading_plan__status__in=['planned', 'loading'],
            )
        elif stage == 'pending_depart_weighing':
            queryset = queryset.filter(status='pending_depart', weighing_trip__tare_record__isnull=True)
        elif stage == 'pending_depart':
            queryset = queryset.filter(status='pending_depart', weighing_trip__tare_record__isnull=False)
        elif stage == 'departure_weighing':
            queryset = queryset.filter(
                status='pending_depart', weighing_trip__tare_record__isnull=True,
            )
        elif stage == 'in_transit':
            queryset = queryset.filter(status='in_transit')
        elif stage == 'transit':
            queryset = queryset.filter(
                Q(status='in_transit')
                | Q(status='pending_depart', weighing_trip__tare_record__isnull=False)
            )
        elif stage == 'pending_arrival_weighing':
            queryset = queryset.filter(status='arrived').exclude(weighing_trip__status='completed')
        elif stage == 'weighing_exception':
            queryset = queryset.filter(status='arrived', weighing_trip__status='diff_pending')
        elif stage == 'arrival_weighing':
            queryset = queryset.filter(status='arrived').exclude(
                weighing_trip__status='completed',
            )
        elif stage == 'pending_unloading':
            queryset = queryset.filter(
                status='arrived', weighing_trip__status='completed',
                unloading_plan__status='planned',
            )
        elif stage == 'unloading':
            queryset = queryset.filter(
                status='arrived', weighing_trip__status='completed',
                unloading_plan__status__in=['planned', 'unloading'],
            )
        elif stage == 'pending_receipt':
            queryset = queryset.filter(
                status='arrived', unloading_plan__status='completed',
                goods_receipt__status='pending',
            )
        elif stage == 'receipt_disputed':
            queryset = queryset.filter(goods_receipt__status='disputed')
        elif stage == 'receipt':
            queryset = queryset.filter(
                status='arrived', unloading_plan__status='completed',
                goods_receipt__status__in=['pending', 'disputed'],
            )
        elif stage == 'verification':
            queryset = queryset.filter(status='pending_assign')
        elif stage == 'downstream':
            queryset = queryset.filter(status='completed')
        elif stage in {'exception', 'completed', 'cancelled'}:
            queryset = queryset.filter(status=stage)
        if params.get('has_exception') in {'1', 'true', 'yes'}:
            queryset = queryset.filter(
                Q(status='exception')
                | Q(exceptions__status__in=['reported', 'handling'])
                | Q(handling_exceptions__status__in=['reported', 'handling'])
                | Q(weighing_trip__status='diff_pending')
                | Q(goods_receipt__status='disputed')
            ).distinct()
        if params.get('overdue') in {'1', 'true', 'yes'}:
            queryset = queryset.filter(
                planned_arrival_time__lt=timezone.now(),
                status__in=['assigned', 'pending_depart', 'in_transit'],
            )
        if params.get('date_from'):
            queryset = queryset.filter(planned_departure_time__date__gte=params['date_from'])
        if params.get('date_to'):
            queryset = queryset.filter(planned_departure_time__date__lte=params['date_to'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(task_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(vehicle__plate_no__icontains=search)
                | Q(driver__name__icontains=search)
                | Q(train_group__train_group_code__icontains=search)
                | Q(source_request__request_no__icontains=search)
                | Q(cargo_description__icontains=search)
            )
        return queryset

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        by_status = {value: 0 for value, _ in TransportTask._meta.get_field('status').choices}
        by_status.update({
            item['status']: item['total']
            for item in queryset.values('status').annotate(total=Count('id'))
        })
        now = timezone.now()
        return Response({
            'total': queryset.count(),
            'by_status': by_status,
            'unassigned_count': queryset.filter(status='pending_assign').count(),
            'in_transit_count': queryset.filter(status='in_transit').count(),
            'exception_count': queryset.filter(
                Q(status='exception')
                | Q(weighing_trip__status='diff_pending')
                | Q(goods_receipt__status='disputed')
            ).distinct().count(),
            'overdue_count': queryset.filter(
                planned_arrival_time__lt=now,
                status__in=['assigned', 'pending_depart', 'in_transit'],
            ).count(),
        })

    @action(detail=False, methods=['get'], url_path='field-summary')
    def field_summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        by_stage = {key: 0 for key in STAGE_LABELS}
        by_status = {value: 0 for value, _ in TransportTask._meta.get_field('status').choices}
        for task in queryset:
            stage = task_stage(task)
            by_stage[stage] = by_stage.get(stage, 0) + 1
            by_status[task.status] = by_status.get(task.status, 0) + 1
        # 异常是任务主状态，收货争议是独立现场待办维度。
        # 一个任务可同时计入异常和收货争议，因此 total 不再求和 by_stage。
        disputed_count = queryset.filter(
            goods_receipt__status='disputed',
        ).distinct().count()
        by_stage['receipt_disputed'] = disputed_count
        exception_count = queryset.filter(
            Q(status=TransportTaskStatus.EXCEPTION)
            | Q(weighing_trip__status='diff_pending')
            | Q(goods_receipt__status='disputed')
        ).distinct().count()
        return Response({
            'total': queryset.count(),
            'by_status': by_status,
            'by_stage': by_stage,
            'stage_labels': STAGE_LABELS,
            'exception_count': exception_count,
            'disputed_count': disputed_count,
        })

    @action(detail=False, methods=['get'], url_path='field-feed')
    def field_feed(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = FieldTaskSerializer(
            page if page is not None else queryset,
            many=True,
            context=self.get_serializer_context(),
        )
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='exception-feed')
    def exception_feed(self, request):
        """将运输异常和现场/称重异常投影为同一个服务端分页工作队列。"""
        from apps.handling.models import HandlingException

        can_view_transport = user_has_permission(
            request.user, 'logistics.view_transportexception',
        )
        can_view_handling = user_has_permission(
            request.user, 'handling.view_handlingexception',
        )
        if not can_view_transport and not can_view_handling:
            return Response(
                {'detail': '当前账号无异常队列查看权限。'},
                status=status.HTTP_403_FORBIDDEN,
            )

        params = request.query_params
        records = []

        def apply_common_filters(queryset, *, handling=False):
            if params.get('status'):
                queryset = queryset.filter(status=params['status'])
            if params.get('project'):
                queryset = queryset.filter(project_id=params['project'])
            if params.get('task'):
                queryset = queryset.filter(task_id=params['task'])
            if params.get('train_group'):
                queryset = queryset.filter(
                    task__train_group_id=params['train_group'],
                )
            if params.get('severity'):
                queryset = queryset.filter(severity=params['severity'])
            if params.get('date_from'):
                queryset = queryset.filter(created_at__date__gte=params['date_from'])
            if params.get('date_to'):
                queryset = queryset.filter(created_at__date__lte=params['date_to'])
            search = params.get('search', '').strip()
            if search:
                query = (
                    Q(exception_no__icontains=search)
                    | Q(task__task_no__icontains=search)
                    | Q(task__vehicle__plate_no__icontains=search)
                    | Q(project__project_no__icontains=search)
                    | Q(description__icontains=search)
                )
                if handling:
                    query |= Q(reporter__icontains=search) | Q(handler__icontains=search)
                queryset = queryset.filter(query)
            return queryset

        if can_view_transport:
            queryset = apply_common_filters(
                TransportException.objects.select_related('task', 'project'),
            )
            for item in queryset:
                records.append({
                    'source': 'transport',
                    'id': item.id,
                    'exception_no': item.exception_no,
                    'task_id': item.task_id,
                    'task_no': item.task.task_no if item.task_id else '',
                    'project_id': item.project_id,
                    'project_no': item.project.project_no if item.project_id else '',
                    'exception_type': item.exception_type,
                    'handling_type': '',
                    'severity': item.severity,
                    'description': item.description,
                    'status': item.status,
                    'occurrence_time': item.occurrence_time or item.created_at,
                    'reporter': item.reporter,
                    'handler': item.handler,
                    'resolution': item.resolution,
                    '_sort_at': item.created_at,
                })

        if can_view_handling:
            queryset = apply_common_filters(
                HandlingException.objects.select_related('task', 'project'),
                handling=True,
            )
            for item in queryset:
                records.append({
                    'source': 'field',
                    'id': item.id,
                    'exception_no': item.exception_no,
                    'task_id': item.task_id,
                    'task_no': item.task.task_no if item.task_id else '',
                    'project_id': item.project_id,
                    'project_no': item.project.project_no,
                    'exception_type': item.exception_type,
                    'handling_type': item.handling_type,
                    'severity': item.severity,
                    'description': item.description,
                    'status': item.status,
                    'occurrence_time': item.created_at,
                    'reporter': item.reporter,
                    'handler': item.handler,
                    'resolution': item.resolution,
                    '_sort_at': item.created_at,
                })

        records.sort(
            key=lambda item: (item['_sort_at'], item['source'], item['id']),
            reverse=True,
        )
        for item in records:
            item.pop('_sort_at', None)
        page = self.paginate_queryset(records)
        if page is not None:
            return self.get_paginated_response(page)
        return Response(records)

    def _section_permissions(self, user):
        return {
            'documents': user_has_permission(user, 'certificate.view_certificaterecord'),
            'finance': user_has_permission(user, 'payment.view_paymentrequest'),
            'arrival_notice': user_has_permission(user, 'handling.view_arrivalnotice'),
            'unloading_conditions': user_has_permission(
                user, 'handling.view_unloadingcondition',
            ),
            'loading': user_has_permission(user, 'handling.view_loadingplan'),
            'unloading': user_has_permission(user, 'handling.view_unloadingplan'),
            'receipt': user_has_permission(user, 'handling.view_goodsreceipt'),
            'weighing': user_has_permission(user, 'weighing.view_weighingtrip'),
            'exceptions': (
                user_has_permission(user, 'logistics.view_transportexception')
                or user_has_permission(user, 'handling.view_handlingexception')
            ),
            'transport_exception_manage': user_has_permission(
                user, 'logistics.change_transportexception',
            ),
            'handling_exception_manage': user_has_permission(
                user, 'handling.change_handlingexception',
            ),
            'quality': user_has_permission(user, 'quality.view_inspectionrequest'),
            'inventory': user_has_permission(user, 'warehouse.view_qualitypendinginventory'),
        }

    @staticmethod
    def _record_data(record, fields):
        if record is None:
            return None
        return {
            field: getattr(record, field)
            for field in fields
        }

    def _field_records(self, task, section_permissions):
        loading = getattr(task, 'loading_plan', None)
        unloading = getattr(task, 'unloading_plan', None)
        receipt = getattr(task, 'goods_receipt', None)
        trip = getattr(task, 'weighing_trip', None)
        notice = task.arrival_notices.exclude(status='cancelled').first()
        records = {}
        if section_permissions['arrival_notice']:
            records['arrival_notice'] = self._record_data(
                notice, ['id', 'notice_no', 'status', 'estimated_arrival', 'actual_arrival'],
            )
        if section_permissions['loading']:
            records['loading_plan'] = self._record_data(
                loading, ['id', 'plan_no', 'status', 'loading_start', 'loading_end', 'actual_weight'],
            )
        if section_permissions['weighing']:
            records['weighing_trip'] = self._record_data(
                trip, ['id', 'trip_no', 'status', 'net_weight', 'abnormal_flag'],
            )
        if section_permissions['unloading']:
            records['unloading_plan'] = self._record_data(
                unloading,
                ['id', 'plan_no', 'status', 'unloading_start', 'unloading_end',
                 'actual_weight', 'scene_photos', 'receiver_signer', 'site_signer'],
            )
        if section_permissions['unloading_conditions']:
            records['unloading_conditions'] = [
                {
                    'id': item.id,
                    'check_item': item.check_item,
                    'check_result': item.check_result,
                    'check_value': item.check_value,
                }
                for item in (notice.conditions.all() if notice else [])
            ]
        if section_permissions['receipt']:
            records['goods_receipt'] = self._record_data(
                receipt,
                ['id', 'receipt_no', 'status', 'declared_weight', 'actual_weight',
                 'weight_difference', 'receiver', 'dispute_reason'],
            )
        return records

    @staticmethod
    def _exception_allowed_actions(status_value, can_manage):
        if not can_manage:
            return []
        if status_value == 'reported':
            return ['start', 'resolve', 'close']
        if status_value == 'handling':
            return ['resolve', 'close']
        if status_value == 'resolved':
            return ['close']
        return []

    def _exception_data(self, task, section_permissions):
        if not section_permissions['exceptions']:
            return []

        records = []
        if user_has_permission(
            self.request.user, 'logistics.view_transportexception',
        ):
            records.extend({
                'source': 'transport',
                'id': item.id,
                'exception_no': item.exception_no,
                'status': item.status,
                'severity': item.severity,
                'description': item.description,
                'resolution': item.resolution,
                'allowed_actions': self._exception_allowed_actions(
                    item.status,
                    section_permissions['transport_exception_manage'],
                ),
            } for item in task.exceptions.all())
        if user_has_permission(
            self.request.user, 'handling.view_handlingexception',
        ):
            records.extend({
                'source': 'field',
                'id': item.id,
                'exception_no': item.exception_no,
                'status': item.status,
                'severity': item.severity,
                'description': item.description,
                'resolution': item.resolution,
                'allowed_actions': self._exception_allowed_actions(
                    item.status,
                    section_permissions['handling_exception_manage'],
                ),
            } for item in task.handling_exceptions.all())
        return records

    @staticmethod
    def _frontend_route(path, **params):
        query = urlencode({
            key: value for key, value in params.items()
            if value is not None and value != ''
        })
        return f'{path}?{query}' if query else path

    def _workbench_relations(self, task):
        """只按真实外键回溯铁路/到站来源，不按批次或列次猜测历史关系。"""
        user = self.request.user
        source_request = task.source_request if task.source_request_id else None
        arrival_plan = (
            source_request.arrival_plan
            if source_request and source_request.arrival_plan_id else None
        )
        railway_plan = (
            arrival_plan.railway_plan
            if arrival_plan and arrival_plan.railway_plan_id else None
        )
        common_context = {
            'project': task.project_id,
            'train_group': task.train_group_id,
        }
        relations = {
            'project': {
                'id': task.project_id,
                'no': task.project.project_no if task.project_id else '',
                'project_no': task.project.project_no if task.project_id else '',
                'name': task.project.project_name if task.project_id else '',
                'project_name': task.project.project_name if task.project_id else '',
                'route': f'/project/{task.project_id}/workbench' if task.project_id else '',
            } if task.project_id and user_has_permission(
                user, 'project.view_project',
            ) else None,
            'contract': {
                'id': task.contract_id,
                'no': task.contract.contract_no if task.contract_id else '',
                'contract_no': task.contract.contract_no if task.contract_id else '',
                'route': f'/contract/{task.contract_id}' if task.contract_id else '',
            } if task.contract_id and user_has_permission(
                user, 'contract.view_contract',
            ) else None,
            'train_group': {
                'id': task.train_group_id,
                'code': task.train_group.train_group_code if task.train_group_id else '',
                'train_group_code': task.train_group.train_group_code if task.train_group_id else '',
                'train_no': task.train_group.train_no if task.train_group_id else '',
                'route': self._frontend_route(
                    '/transport/dispatch', tab='tasks', **common_context,
                ),
            } if task.train_group_id and user_has_permission(
                user, 'project.view_traingroup',
            ) else None,
            'source_request': None,
            'arrival_plan': None,
            'railway_plan': None,
        }
        if source_request and user_has_permission(
            user, 'logistics.view_vehiclerequest',
        ):
            relations['source_request'] = {
                'id': source_request.id,
                'no': source_request.request_no,
                'request_no': source_request.request_no,
                'status': source_request.status,
                'status_label': source_request.get_status_display(),
                'route': self._frontend_route(
                    '/transport/dispatch', tab='requests',
                    search=source_request.request_no, **common_context,
                ),
            }
        if railway_plan and user_has_permission(
            user, 'logistics.view_railwayplan',
        ):
            relations['railway_plan'] = {
                'id': railway_plan.id,
                'no': railway_plan.plan_no,
                'plan_no': railway_plan.plan_no,
                'status': railway_plan.status,
                'status_label': railway_plan.get_status_display(),
                'route': self._frontend_route(
                    '/transport/dispatch', tab='railway',
                    search=railway_plan.plan_no, **common_context,
                ),
                'compatibility_route': self._frontend_route(
                    '/logistics/railway', search=railway_plan.plan_no,
                    **common_context,
                ),
            }
        if arrival_plan and user_has_permission(
            user, 'logistics.view_arrivalplan',
        ):
            arrival_train_id = (
                railway_plan.train_group_id if railway_plan else None
            )
            arrival_context = {
                'project': arrival_plan.project_id,
                'train_group': arrival_train_id,
            }
            relations['arrival_plan'] = {
                'id': arrival_plan.id,
                'no': arrival_plan.plan_no,
                'plan_no': arrival_plan.plan_no,
                'status': arrival_plan.status,
                'status_label': arrival_plan.get_status_display(),
                'railway_plan': arrival_plan.railway_plan_id,
                'train_group': arrival_train_id,
                'route': self._frontend_route(
                    '/transport/dispatch', tab='arrivals',
                    search=arrival_plan.plan_no, **arrival_context,
                ),
                'compatibility_route': self._frontend_route(
                    '/logistics/arrival', search=arrival_plan.plan_no,
                    railway_plan=arrival_plan.railway_plan_id,
                    **arrival_context,
                ),
            }
        return relations

    @staticmethod
    def _request_readiness(task, section_permissions):
        if not task.source_request_id:
            return {'blockers': [], 'warnings': [], 'can_submit': True}

        from core_rules import VehicleRequestRules

        raw = VehicleRequestRules.readiness(task.source_request)
        blockers = [
            {
                'code': f'transport_prerequisite_{index}',
                'message': str(message),
                'blocking': True,
            }
            for index, message in enumerate(raw.get('blockers', []), start=1)
        ]
        warnings = []
        for index, item in enumerate(raw.get('warnings', []), start=1):
            warning = (
                dict(item) if isinstance(item, dict)
                else {
                    'code': f'transport_warning_{index}',
                    'message': str(item),
                    'blocking': False,
                }
            )
            if (
                warning.get('code') == 'documents_unconfirmed'
                and not section_permissions['documents']
            ):
                continue
            if (
                warning.get('code') == 'payment_unconfirmed'
                and not section_permissions['finance']
            ):
                continue
            warnings.append(warning)
        return {
            'blockers': blockers,
            'warnings': warnings,
            'can_submit': bool(raw.get('can_submit', not blockers)),
        }

    def _workbench_data(self, task, *, field_only=False):
        user = self.request.user
        section_permissions = self._section_permissions(user)
        stage = task_stage(task)
        allowed_actions = task_allowed_actions(task, user)
        blockers = task_blockers(task)
        task_data = TransportTaskSerializer(
            task, context=self.get_serializer_context(),
        ).data
        if not section_permissions['loading']:
            for field in ('loading_start_at', 'loading_finished_at', 'loading_signer'):
                task_data.pop(field, None)
        if not section_permissions['unloading']:
            for field in ('unloading_finished_at', 'unloading_signer'):
                task_data.pop(field, None)
        base = {
            'task': task_data,
            'stage': stage,
            'stage_label': STAGE_LABELS.get(stage, stage),
            'next_step': task_next_step(task, user),
            'blockers': blockers,
            'allowed_actions': allowed_actions,
            'section_permissions': section_permissions,
            'records': self._field_records(task, section_permissions),
            'exceptions': self._exception_data(task, section_permissions),
            'downstream': {},
        }
        if task.status == TransportTaskStatus.COMPLETED:
            downstream_context = (
                f'project={task.project_id}'
                f'&train_group={task.train_group_id or ""}'
                f'&task={task.pk}'
            )
            if section_permissions['quality']:
                base['downstream']['quality'] = (
                    f'/quality/request?{downstream_context}'
                )
            if section_permissions['inventory']:
                base['downstream']['inventory'] = (
                    f'/warehouse/quality-pending?{downstream_context}'
                )
        base['field_evidence'] = base['records']
        if field_only:
            return base

        readiness = self._request_readiness(task, section_permissions)
        data = {
            **base,
            'readiness': readiness,
            'relations': self._workbench_relations(task),
        }
        data['upstream'] = data['relations']
        return data

    @action(detail=True, methods=['get'])
    def workbench(self, request, pk=None):
        return Response(self._workbench_data(self.get_object()))

    @action(detail=True, methods=['get'], url_path='field-context')
    def field_context(self, request, pk=None):
        return Response(self._workbench_data(self.get_object(), field_only=True))

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        with transaction.atomic():
            instance = self.get_queryset().select_for_update().get(pk=kwargs['pk'])
            self.check_object_permissions(request, instance)
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '运输任务是履约与审计证据，不允许通用删除。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def _run_transition(self, method_name, target_status, success_message):
        task = self.get_object()
        try:
            with transaction.atomic():
                task = self.get_queryset().select_for_update().get(pk=task.pk)
                if not task.can_transition_to(target_status):
                    raise ValueError(f'当前状态“{task.get_status_display()}”不允许此操作。')
                getattr(task, method_name)()
        except (ValueError, ValidationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': success_message,
            'task': self.get_serializer(task).data,
        })

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        task = self.get_object()
        if request.data:
            payload = TaskAssignmentSerializer(data=request.data)
            payload.is_valid(raise_exception=True)
            values = payload.validated_data
        else:
            if not task.vehicle_id or not task.driver_id:
                return Response(
                    {'detail': '必须提供车辆和司机。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            values = {
                'vehicle': task.vehicle,
                'driver': task.driver,
                'escort': task.escort,
                'planned_departure_time': task.planned_departure_time,
                'planned_arrival_time': task.planned_arrival_time,
            }
        try:
            package = assign_task_and_prepare_field_package(task, **values)
        except (ValueError, ValidationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': '车辆和司机已分配，现场任务包已建立',
            'task': self.get_serializer(package['task']).data,
            'field_package': {
                key: value.id
                for key, value in package.items()
                if key != 'task'
            },
        })

    @action(detail=True, methods=['post'], url_path='complete-loading')
    def complete_loading(self, request, pk=None):
        return self._run_transition('start_loading', 'pending_depart', '装车已完成，任务待出发')

    @action(detail=True, methods=['post'])
    def depart(self, request, pk=None):
        return self._run_transition('depart', 'in_transit', '任务已发车')

    @action(detail=True, methods=['post'])
    def arrive(self, request, pk=None):
        return self._run_transition('arrive', 'arrived', '任务已到达')

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        return self._run_transition('complete', 'completed', '任务已完成')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._run_transition('cancel', 'cancelled', '任务已取消')

    @action(detail=True, methods=['post'], url_path='enter-exception')
    def enter_exception(self, request, pk=None):
        description = str(request.data.get('description', '')).strip()
        if not user_has_permission(request.user, 'logistics.add_transportexception'):
            return Response(
                {'detail': '当前账号无上报运输异常权限。'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not description:
            return Response(
                {'description': ['转入异常必须填写异常说明。']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        exception_type = request.data.get('exception_type', 'other')
        if exception_type not in dict(TransportException.EXCEPTION_TYPE):
            return Response({'exception_type': ['不支持的异常类型。']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                task = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
                task.enter_exception()
                exception = TransportException.objects.create(
                    exception_no=generate_business_no('EXC'),
                    task=task,
                    project=task.project,
                    exception_type=exception_type,
                    description=description,
                    occurrence_time=timezone.now(),
                    reporter=request.user.get_username(),
                )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': '任务已转为异常',
            'task': self.get_serializer(task).data,
            'exception_id': exception.id,
        })

    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        try:
            with transaction.atomic():
                task = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
                task.resume_from_exception()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': '运输任务已恢复',
            'task': self.get_serializer(task).data,
        })

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        return self.resume(request, pk=pk)


class HandlingRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = HandlingRecord.objects.select_related('task', 'site')
    serializer_class = HandlingRecordSerializer

    def perform_create(self, serializer):
        serializer.save(operator_name=self.request.user.username)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        with transaction.atomic():
            instance = self.get_queryset().select_for_update().get(pk=kwargs['pk'])
            self.check_object_permissions(request, instance)
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '装卸记录是现场履约证据，不允许删除。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @staticmethod
    def _reject_action_fields(request, forbidden):
        blocked = set(request.data) & set(forbidden)
        if not blocked:
            return None
        return Response(
            {
                field: '该字段由服务端记录，不允许客户端指定。'
                for field in sorted(blocked)
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        invalid = self._reject_action_fields(
            request,
            {
                'operator_name', 'supervisor_name', 'quantity', 'weight',
                'has_exception', 'exception_desc', 'start_at', 'finished_at',
                'signer_name', 'signed_at',
            },
        )
        if invalid:
            return invalid
        if request.data:
            return Response(
                {'detail': '开始作业动作不接受客户端业务字段。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            record = self.get_queryset().select_for_update().get(pk=pk)
            if record.start_at is not None:
                return Response(
                    {'detail': '该装卸记录已开始。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            record.start_at = timezone.now()
            record.operator_name = request.user.username
            record.save(update_fields=['start_at', 'operator_name'])
        return Response({
            'message': '作业已开始',
            'record': self.get_serializer(record).data,
        })

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        invalid = self._reject_action_fields(
            request,
            {
                'operator_name', 'supervisor_name', 'start_at', 'finished_at',
                'signer_name', 'signed_at',
            },
        )
        if invalid:
            return invalid
        input_serializer = HandlingCompletionSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            record = self.get_queryset().select_for_update().get(pk=pk)
            if record.start_at is None:
                return Response(
                    {'detail': '必须先开始作业，才能完成。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if record.finished_at is not None:
                return Response(
                    {'detail': '该装卸记录已完成。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            values = input_serializer.validated_data
            update_fields = [
                'finished_at', 'supervisor_name', 'has_exception', 'exception_desc',
            ]
            record.finished_at = timezone.now()
            record.supervisor_name = request.user.username
            record.has_exception = values['has_exception']
            record.exception_desc = values['exception_desc']
            for field in ('quantity', 'weight', 'cargo_details'):
                if field in values:
                    setattr(record, field, values[field])
                    update_fields.append(field)
            record.save(update_fields=update_fields)
        return Response({
            'message': '作业已完成',
            'record': self.get_serializer(record).data,
        })

    @action(detail=True, methods=['post'])
    def sign(self, request, pk=None):
        invalid = self._reject_action_fields(request, {'signer_name', 'signed_at'})
        if invalid:
            return invalid
        if request.data:
            return Response(
                {'detail': '签字动作不接受客户端指定签字人或时间。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            record = self.get_queryset().select_for_update().get(pk=pk)
            if record.finished_at is None:
                return Response(
                    {'detail': '必须先完成作业，才能签字。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if record.signed_at is not None:
                return Response(
                    {'detail': '该装卸记录已签字。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            record.signer_name = request.user.username
            record.signed_at = timezone.now()
            record.save(update_fields=['signer_name', 'signed_at'])
        return Response({
            'message': '作业记录已签字',
            'record': self.get_serializer(record).data,
        })


class RailwayPlanViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = RailwayPlan.objects.select_related('project', 'contract', 'train_group')
    serializer_class = RailwayPlanSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('train_group'):
            queryset = queryset.filter(train_group_id=params['train_group'])
        if params.get('date_from'):
            queryset = queryset.filter(planned_ship_date__gte=params['date_from'])
        if params.get('date_to'):
            queryset = queryset.filter(planned_ship_date__lte=params['date_to'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(plan_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(origin_station__icontains=search)
                | Q(destination_station__icontains=search)
                | Q(railway_bill_no__icontains=search)
            )
        return queryset

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        by_status = {value: 0 for value, _ in RailwayPlan.PLAN_STATUS}
        by_status.update({
            item['status']: item['total']
            for item in queryset.values('status').annotate(total=Count('id'))
        })
        data = {
            'total': queryset.count(),
            'by_status': by_status,
        }
        if user_has_permission(request.user, 'logistics.view_arrivalplan'):
            arrival_queryset = ArrivalPlan.objects.filter(railway_plan__in=queryset)
            arrival_by_status = {value: 0 for value, _ in ArrivalPlan.PLAN_STATUS}
            arrival_by_status.update({
                item['status']: item['total']
                for item in arrival_queryset.values('status').annotate(total=Count('id'))
            })
            data.update({
                'arrival_total': arrival_queryset.count(),
                'arrival_by_status': arrival_by_status,
            })
        return Response(data)

    def perform_create(self, serializer):
        serializer.save(applicant=self.request.user.username)

    def _transition(self, expected_statuses, target_status, success_message, updates=None):
        plan = self.get_object()
        with transaction.atomic():
            plan = self.get_queryset().select_for_update().get(pk=plan.pk)
            if plan.status not in expected_statuses:
                return Response(
                    {'detail': f'当前状态“{plan.get_status_display()}”不允许此操作。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            plan.status = target_status
            update_fields = ['status', 'updated_at']
            for field, value in (updates or {}).items():
                setattr(plan, field, value)
                update_fields.append(field)
            plan.save(update_fields=update_fields)
        return Response({
            'message': success_message,
            'plan': self.get_serializer(plan).data,
        })

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        return self._transition(
            {'draft', 'rejected'}, 'submitted', '铁路计划已提交审批',
            {'applicant': request.user.username},
        )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._transition(
            {'submitted'}, 'approved', '铁路计划已批准',
            {'approver': request.user.username, 'approved_at': timezone.now()},
        )

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        return self._transition(
            {'submitted'}, 'rejected', '铁路计划已驳回',
            {
                'approver': request.user.username,
                'approved_at': timezone.now(),
                'remark': reason,
            },
        )

    @action(detail=True, methods=['post'])
    def allocate(self, request, pk=None):
        return self._transition({'approved'}, 'allocated', '铁路计划已配车')

    @action(detail=True, methods=['post'])
    def ship(self, request, pk=None):
        date_field = serializers.DateField()
        try:
            actual_ship_date = date_field.run_validation(
                request.data.get('actual_ship_date', timezone.localdate())
            )
        except serializers.ValidationError as exc:
            return Response({'actual_ship_date': exc.detail}, status=status.HTTP_400_BAD_REQUEST)
        return self._transition(
            {'allocated'}, 'shipped', '铁路计划已发运',
            {'actual_ship_date': actual_ship_date},
        )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._transition(
            {'draft', 'submitted', 'approved', 'allocated'}, 'cancelled', '铁路计划已取消'
        )


class ArrivalPlanViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = ArrivalPlan.objects.select_related(
        'project', 'railway_plan', 'railway_plan__train_group',
    )
    serializer_class = ArrivalPlanSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('railway_plan'):
            queryset = queryset.filter(railway_plan_id=params['railway_plan'])
        if params.get('train_group'):
            queryset = queryset.filter(
                railway_plan__train_group_id=params['train_group'],
            )
        if params.get('date_from'):
            queryset = queryset.filter(
                planned_arrival_date__gte=params['date_from'],
            )
        if params.get('date_to'):
            queryset = queryset.filter(
                planned_arrival_date__lte=params['date_to'],
            )
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(plan_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(destination_station__icontains=search)
            )
        return queryset

    def _transition(self, expected_status, target_status, success_message, updates=None):
        plan = self.get_object()
        with transaction.atomic():
            plan = self.get_queryset().select_for_update().get(pk=plan.pk)
            if plan.status != expected_status:
                return Response(
                    {'detail': f'当前状态“{plan.get_status_display()}”不允许此操作。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            plan.status = target_status
            update_fields = ['status', 'updated_at']
            for field, value in (updates or {}).items():
                setattr(plan, field, value)
                update_fields.append(field)
            plan.save(update_fields=update_fields)
        return Response({
            'message': success_message,
            'plan': self.get_serializer(plan).data,
        })

    @action(detail=True, methods=['post'])
    def arrive(self, request, pk=None):
        date_field = serializers.DateField()
        try:
            actual_arrival_date = date_field.run_validation(
                request.data.get('actual_arrival_date', timezone.localdate())
            )
        except serializers.ValidationError as exc:
            return Response({'actual_arrival_date': exc.detail}, status=status.HTTP_400_BAD_REQUEST)
        return self._transition(
            'pending', 'arrived', '已确认到站',
            {'actual_arrival_date': actual_arrival_date},
        )

    @action(detail=True, methods=['post'], url_path='start-unloading')
    def start_unloading(self, request, pk=None):
        return self._transition('arrived', 'unloading', '已开始卸货')

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        return self._transition('unloading', 'completed', '卸货已完成')


class VehicleRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = VehicleRequest.objects.select_related(
        'project', 'contract', 'train_group', 'arrival_plan',
        'arrival_plan__railway_plan',
    )
    serializer_class = VehicleRequestSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('train_group'):
            queryset = queryset.filter(train_group_id=params['train_group'])
        if params.get('arrival_plan'):
            queryset = queryset.filter(arrival_plan_id=params['arrival_plan'])
        if params.get('request_type'):
            queryset = queryset.filter(request_type=params['request_type'])
        if params.get('date_from'):
            queryset = queryset.filter(required_date__gte=params['date_from'])
        if params.get('date_to'):
            queryset = queryset.filter(required_date__lte=params['date_to'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(request_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(train_group__train_group_code__icontains=search)
                | Q(cargo_description__icontains=search)
                | Q(pickup_address__icontains=search)
                | Q(delivery_address__icontains=search)
            )
        return queryset

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        by_status = {value: 0 for value, _ in VehicleRequest.REQUEST_STATUS}
        by_status.update({
            item['status']: item['total']
            for item in queryset.values('status').annotate(total=Count('id'))
        })
        return Response({
            'total': queryset.count(),
            'by_status': by_status,
            'requested_trip_count': sum(
                queryset.values_list('requested_trip_count', flat=True),
                0,
            ),
            'generated_task_count': TransportTask.objects.filter(
                source_request__in=queryset,
            ).count(),
        })

    def perform_create(self, serializer):
        serializer.save(request_no=generate_business_no('CAR'), applicant=self.request.user.username)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        with transaction.atomic():
            instance = self.get_queryset().select_for_update().get(pk=kwargs['pk'])
            self.check_object_permissions(request, instance)
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            vehicle_request = self.get_queryset().select_for_update().get(pk=kwargs['pk'])
            self.check_object_permissions(request, vehicle_request)
            if vehicle_request.status != 'draft':
                return Response(
                    {'detail': '只有未提交的请车草稿可以删除。'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            vehicle_request.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _run_action(self, callback, success_message, payload=None):
        try:
            with transaction.atomic():
                vehicle_request = self.get_queryset().select_for_update().get(
                    pk=self.get_object().pk,
                )
                result = callback(vehicle_request)
        except ValidationError as exc:
            error_data = getattr(exc, 'message_dict', None) or {'detail': exc.messages}
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        response_data = {'message': success_message}
        if payload:
            response_data.update(payload(result))
        return Response(response_data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        def submit_request(vehicle_request):
            vehicle_request.submit(request.user.get_username())

        return self._run_action(submit_request, '已提交审批')

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        def approve_request(vehicle_request):
            vehicle_request.approve(request.user.username)
            vehicle_request.approved_at = timezone.now()
            vehicle_request.approval_remark = request.data.get('reason', '')
            vehicle_request.save(update_fields=['approved_at', 'approval_remark', 'updated_at'])

        return self._run_action(approve_request, '审批通过')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)

        def reject_request(vehicle_request):
            vehicle_request.reject(request.user.username, reason)
            vehicle_request.approved_at = timezone.now()
            vehicle_request.save(update_fields=['approved_at', 'updated_at'])

        return self._run_action(reject_request, '已驳回')

    @action(detail=True, methods=['post'])
    def revise(self, request, pk=None):
        """已驳回 → 草稿；修订人始终取当前登录用户。"""
        return self._run_action(
            lambda vehicle_request: vehicle_request.revise(
                request.user.get_username(),
            ),
            '已进入修订草稿',
        )

    @action(detail=True, methods=['post'])
    def resubmit(self, request, pk=None):
        """修订草稿 → 待审批；重新记录申请人与提交时间。"""
        return self._run_action(
            lambda vehicle_request: vehicle_request.resubmit(
                request.user.get_username(),
            ),
            '已重新提交审批',
        )

    @action(detail=True, methods=['post'], url_path='generate-task')
    def generate_task(self, request, pk=None):
        return self._run_action(
            lambda vehicle_request: vehicle_request.generate_task(),
            '派车任务已生成',
            lambda task: {'task_id': task.id, 'task_no': task.task_no},
        )

    @action(detail=True, methods=['post'], url_path='generate-tasks')
    def generate_tasks(self, request, pk=None):
        return self._run_action(
            lambda vehicle_request: vehicle_request.generate_tasks(),
            '运输任务已批量生成',
            lambda tasks: {
                'tasks': [
                    {
                        'id': task.id,
                        'task_no': task.task_no,
                        'request_sequence': task.request_sequence,
                    }
                    for task in tasks
                ],
                'task_count': len(tasks),
            },
        )


class TransportExceptionViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = TransportException.objects.select_related('task', 'project')
    serializer_class = TransportExceptionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('task'):
            queryset = queryset.filter(task_id=params['task'])
        if params.get('severity'):
            queryset = queryset.filter(severity=params['severity'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(exception_no__icontains=search)
                | Q(task__task_no__icontains=search)
                | Q(task__vehicle__plate_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(description__icontains=search)
            )
        return queryset

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '运输异常属于审计记录，不允许删除。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @transaction.atomic
    def perform_create(self, serializer):
        task = serializer.validated_data.get('task')
        if task:
            task = TransportTask.objects.select_for_update().get(pk=task.pk)
            if task.status != 'exception':
                task.enter_exception()
        serializer.save(
            exception_no=generate_business_no('EXC'),
            reporter=self.request.user.username,
            project=task.project if task else serializer.validated_data.get('project'),
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def handle(self, request, pk=None):
        exception = self.get_queryset().select_for_update().get(
            pk=self.get_object().pk,
        )
        target_status = request.data.get('status', 'resolved')
        resolution = request.data.get('resolution', '').strip()
        if target_status not in {'handling', 'resolved', 'closed'}:
            return Response({'status': ['不支持的处理状态。']}, status=status.HTTP_400_BAD_REQUEST)
        if target_status in {'resolved', 'closed'} and not resolution:
            return Response({'resolution': ['解决或关闭异常时必须填写处理结果。']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            exception.handle(
                target_status,
                request.user.get_username(),
                resolution,
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'message': '运输异常处理已保存', 'status': exception.status, 'handler': exception.handler})
