from decimal import Decimal

from apps.common.api_utils import generate_business_no
from apps.common.pagination import StandardPageNumberPagination
from apps.common.permissions import RolePermission
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.logistics.models import TransportTask
from .models import (
    ArrivalNotice,
    GoodsReceipt,
    HandlingException,
    LoadingPlan,
    UnloadingCondition,
    UnloadingPlan,
)


class ArrivalNoticeSerializer(serializers.ModelSerializer):
    task_no = serializers.CharField(source='task.task_no', read_only=True)
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    destination_site_name = serializers.CharField(source='destination_site.name', read_only=True)

    class Meta:
        model = ArrivalNotice
        fields = '__all__'
        read_only_fields = [
            'notice_no', 'actual_arrival', 'status', 'notify_time', 'notifier',
            'receiver_confirmed', 'receiver_confirmed_at', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            supplied = set(self.initial_data)
            if supplied & {'task', 'project', 'destination_site'}:
                raise serializers.ValidationError({
                    'detail': '到站通知创建后不能改绑运输任务、批次或到站。',
                })
        task = attrs.get('task', getattr(self.instance, 'task', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        if task and task.project_id:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({
                    'project': '批次必须与运输任务所属批次一致。',
                })
            attrs['project'] = task.project
        return attrs


class UnloadingConditionSerializer(serializers.ModelSerializer):
    notice_no = serializers.CharField(source='notice.notice_no', read_only=True)
    task_no = serializers.CharField(source='notice.task.task_no', read_only=True)
    project_no = serializers.CharField(source='notice.project.project_no', read_only=True, default='')
    destination_site_name = serializers.CharField(source='notice.destination_site.name', read_only=True)

    class Meta:
        model = UnloadingCondition
        fields = '__all__'
        read_only_fields = ['check_result', 'checker', 'checked_at']


class LoadingPlanSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    origin_site_name = serializers.CharField(source='origin_site.name', read_only=True)
    task_no = serializers.CharField(source='task.task_no', read_only=True, default='')

    class Meta:
        model = LoadingPlan
        fields = '__all__'
        read_only_fields = [
            'plan_no', 'actual_date', 'actual_weight', 'status', 'loading_start',
            'loading_end', 'signer', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            supplied = set(self.initial_data)
            if supplied & {'task', 'project', 'origin_site'}:
                raise serializers.ValidationError({
                    'detail': '装车计划创建后不能改绑运输任务、批次或站点。',
                })
        task = attrs.get('task', getattr(self.instance, 'task', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        origin_site = attrs.get('origin_site', getattr(self.instance, 'origin_site', None))
        if task:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({'project': '批次必须与运输任务一致。'})
            if origin_site and origin_site.pk != task.origin_site_id:
                raise serializers.ValidationError({'origin_site': '装货站点必须与运输任务一致。'})
            attrs['project'] = task.project
        return attrs


class UnloadingPlanSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    destination_site_name = serializers.CharField(source='destination_site.name', read_only=True)
    arrival_notice_no = serializers.CharField(
        source='arrival_notice.notice_no',
        read_only=True,
        default='',
    )
    task_no = serializers.CharField(source='task.task_no', read_only=True, default='')

    class Meta:
        model = UnloadingPlan
        fields = '__all__'
        read_only_fields = [
            'plan_no', 'actual_date', 'actual_weight', 'status', 'unloading_start',
            'unloading_end', 'receiver_signer', 'site_signer', 'scene_photos',
            'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            supplied = set(self.initial_data)
            if supplied & {'task', 'project', 'arrival_notice', 'destination_site'}:
                raise serializers.ValidationError({
                    'detail': '卸货计划创建后不能改绑运输任务、批次、到站通知或站点。',
                })
        notice = attrs.get('arrival_notice', getattr(self.instance, 'arrival_notice', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        destination = attrs.get(
            'destination_site',
            getattr(self.instance, 'destination_site', None),
        )
        if notice:
            if notice.project_id:
                if project and project.pk != notice.project_id:
                    raise serializers.ValidationError({
                        'project': '批次必须与到站通知所属批次一致。',
                    })
                attrs['project'] = notice.project
            if destination and destination.pk != notice.destination_site_id:
                raise serializers.ValidationError({
                    'destination_site': '卸货站点必须与到站通知的到站一致。',
                })
        task = attrs.get('task', getattr(self.instance, 'task', None))
        if task:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({'project': '批次必须与运输任务一致。'})
            if destination and destination.pk != task.destination_site_id:
                raise serializers.ValidationError({'destination_site': '卸货站点必须与运输任务一致。'})
            if notice and notice.task_id != task.pk:
                raise serializers.ValidationError({'arrival_notice': '到站通知必须属于同一运输任务。'})
            attrs['project'] = task.project
        return attrs


class GoodsReceiptSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    unloading_plan_no = serializers.CharField(
        source='unloading_plan.plan_no',
        read_only=True,
        default='',
    )
    task_no = serializers.CharField(source='task.task_no', read_only=True, default='')

    class Meta:
        model = GoodsReceipt
        fields = '__all__'
        read_only_fields = [
            'receipt_no', 'weight_difference', 'status', 'receipt_date', 'receiver',
            'receiver_confirmed', 'receiver_confirmed_at', 'supplier_confirmed',
            'dispute_reason', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            supplied = set(self.initial_data)
            if supplied & {'task', 'project', 'unloading_plan'}:
                raise serializers.ValidationError({
                    'detail': '收货单创建后不能改绑运输任务、批次或卸货计划。',
                })
        plan = attrs.get('unloading_plan', getattr(self.instance, 'unloading_plan', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        if plan and plan.project_id:
            if project and project.pk != plan.project_id:
                raise serializers.ValidationError({
                    'project': '批次必须与卸货计划所属批次一致。',
                })
            attrs['project'] = plan.project
        task = attrs.get('task', getattr(self.instance, 'task', None))
        if task:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({'project': '批次必须与运输任务一致。'})
            if plan and plan.task_id and plan.task_id != task.pk:
                raise serializers.ValidationError({'unloading_plan': '卸货计划必须属于同一运输任务。'})
            attrs['project'] = task.project
        return attrs


class HandlingExceptionSerializer(serializers.ModelSerializer):
    task_no = serializers.CharField(source='task.task_no', read_only=True, default='')
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')

    class Meta:
        model = HandlingException
        fields = '__all__'
        read_only_fields = [
            'exception_no', 'status', 'reporter', 'handler', 'handled_at',
            'resolution', 'created_at',
        ]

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
        if task:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({'project': '异常批次必须与运输任务一致。'})
            attrs['project'] = task.project
        return attrs


class ArrivalConfirmationSerializer(serializers.Serializer):
    actual_arrival = serializers.DateTimeField(required=False)


class UnloadingConditionCheckSerializer(serializers.Serializer):
    check_result = serializers.ChoiceField(choices=['pass', 'fail'])
    check_value = serializers.CharField(required=False, allow_blank=True, max_length=200)
    remark = serializers.CharField(required=False, allow_blank=True)


class LoadingCompletionSerializer(serializers.Serializer):
    actual_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        min_value=Decimal('0.001'),
        required=True,
    )


class UnloadingCompletionSerializer(LoadingCompletionSerializer):
    receiver_signer = serializers.CharField(max_length=100, allow_blank=False)
    scene_photos = serializers.ListField(
        child=serializers.JSONField(),
        allow_empty=False,
    )


class GoodsReceiptDisputeSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False)


class ExceptionResolutionSerializer(serializers.Serializer):
    resolution = serializers.CharField(allow_blank=False)


class OptionalExceptionResolutionSerializer(serializers.Serializer):
    resolution = serializers.CharField(required=False, allow_blank=True)


class FilteredHandlingViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    exact_filters = {}
    search_fields = []

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for param, lookup in self.exact_filters.items():
            if params.get(param):
                queryset = queryset.filter(**{lookup: params[param]})
        search = params.get('search', '').strip()
        if search:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f'{field}__icontains': search})
            queryset = queryset.filter(query)
        return queryset

    def get_locked_object(self):
        instance = self.get_object()
        return self.get_queryset().select_for_update().get(pk=instance.pk)

    def run_action(self, instance, callback, success_message):
        try:
            callback()
        except ValueError as exc:
            transaction.set_rollback(True)
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.refresh_from_db()
        return Response({
            'message': success_message,
            'record': self.get_serializer(instance).data,
        })


class ArrivalNoticeViewSet(FilteredHandlingViewSet):
    queryset = ArrivalNotice.objects.select_related('task', 'project', 'destination_site')
    serializer_class = ArrivalNoticeSerializer
    exact_filters = {
        'status': 'status',
        'project': 'project_id',
        'task': 'task_id',
        'train_group': 'task__train_group_id',
        'destination_site': 'destination_site_id',
    }
    search_fields = [
        'notice_no', 'task__task_no', 'project__project_no', 'destination_site__name',
    ]

    def perform_create(self, serializer):
        serializer.save(notice_no=generate_business_no('ARR'))

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def notify(self, request, pk=None):
        notice = self.get_locked_object()
        return self.run_action(
            notice,
            lambda: notice.send_notification(request.user.get_username()),
            '到站通知已发送',
        )

    @action(detail=True, methods=['post'], url_path='confirm-arrival')
    @transaction.atomic
    def confirm_arrival(self, request, pk=None):
        payload = ArrivalConfirmationSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        notice = self.get_locked_object()
        return self.run_action(
            notice,
            # 实际确认时间以服务器收到动作的时间为准，客户端同名字段仅兼容接收但不采信。
            lambda: notice.confirm_arrival(),
            '到站已确认',
        )


class UnloadingConditionViewSet(FilteredHandlingViewSet):
    queryset = UnloadingCondition.objects.select_related(
        'notice', 'notice__task', 'notice__project', 'notice__destination_site',
    )
    serializer_class = UnloadingConditionSerializer
    exact_filters = {
        'check_result': 'check_result',
        'notice': 'notice_id',
        'project': 'notice__project_id',
        'task': 'notice__task_id',
        'train_group': 'notice__task__train_group_id',
    }
    search_fields = ['notice__notice_no', 'notice__task__task_no', 'check_item', 'checker']

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def check(self, request, pk=None):
        payload = UnloadingConditionCheckSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        condition = self.get_locked_object()
        data = payload.validated_data
        return self.run_action(
            condition,
            lambda: condition.record_check(
                data['check_result'],
                request.user.get_username(),
                check_value=data.get('check_value'),
                remark=data.get('remark'),
            ),
            '卸货条件检查已登记',
        )


class LoadingPlanViewSet(FilteredHandlingViewSet):
    queryset = LoadingPlan.objects.select_related('task', 'project', 'origin_site')
    serializer_class = LoadingPlanSerializer
    exact_filters = {
        'status': 'status', 'project': 'project_id', 'site': 'origin_site_id',
        'task': 'task_id', 'train_group': 'task__train_group_id',
    }
    search_fields = ['plan_no', 'task__task_no', 'project__project_no', 'origin_site__name', 'vehicle_plate']

    def perform_create(self, serializer):
        serializer.save(plan_no=generate_business_no('LOAD'))

    @action(detail=True, methods=['post'], url_path='start-loading')
    @transaction.atomic
    def start_loading(self, request, pk=None):
        plan = self.get_locked_object()
        return self.run_action(plan, plan.start_loading, '已开始装货')

    @action(detail=True, methods=['post'], url_path='complete-loading')
    @transaction.atomic
    def complete_loading(self, request, pk=None):
        payload = LoadingCompletionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        plan = self.get_locked_object()
        return self.run_action(
            plan,
            lambda: plan.complete_loading(
                request.user.get_username(),
                actual_weight=payload.validated_data.get('actual_weight'),
            ),
            '装货已完成',
        )


class UnloadingPlanViewSet(FilteredHandlingViewSet):
    queryset = UnloadingPlan.objects.select_related(
        'task', 'project', 'destination_site', 'arrival_notice',
    )
    serializer_class = UnloadingPlanSerializer
    exact_filters = {
        'status': 'status', 'project': 'project_id', 'site': 'destination_site_id',
        'task': 'task_id', 'train_group': 'task__train_group_id',
    }
    search_fields = ['plan_no', 'task__task_no', 'project__project_no', 'destination_site__name', 'vehicle_plate']

    def perform_create(self, serializer):
        serializer.save(plan_no=generate_business_no('UNLOAD'))

    @action(detail=True, methods=['post'], url_path='start-unloading')
    @transaction.atomic
    def start_unloading(self, request, pk=None):
        plan = self.get_locked_object()
        return self.run_action(plan, plan.start_unloading, '已开始卸货')

    @action(detail=True, methods=['post'], url_path='complete-unloading')
    @transaction.atomic
    def complete_unloading(self, request, pk=None):
        payload = UnloadingCompletionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        plan = self.get_locked_object()
        data = payload.validated_data
        return self.run_action(
            plan,
            lambda: plan.complete_unloading(
                receiver_signer=data['receiver_signer'],
                site_signer=request.user.get_username(),
                scene_photos=data['scene_photos'],
                actual_weight=data.get('actual_weight'),
            ),
            '卸货已完成',
        )


class GoodsReceiptViewSet(FilteredHandlingViewSet):
    queryset = GoodsReceipt.objects.select_related('task', 'project', 'unloading_plan')
    serializer_class = GoodsReceiptSerializer
    exact_filters = {
        'status': 'status',
        'project': 'project_id',
        'unloading_plan': 'unloading_plan_id',
        'task': 'task_id',
        'train_group': 'task__train_group_id',
    }
    search_fields = ['receipt_no', 'task__task_no', 'project__project_no', 'unloading_plan__plan_no', 'receiver']

    def perform_create(self, serializer):
        serializer.save(receipt_no=generate_business_no('REC'))

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def confirm(self, request, pk=None):
        receipt = self.get_locked_object()
        return self.run_action(
            receipt,
            lambda: receipt.confirm_receipt(request.user.get_username()),
            '收货已确认',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def dispute(self, request, pk=None):
        payload = GoodsReceiptDisputeSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        receipt = self.get_locked_object()
        def raise_dispute():
            reason = payload.validated_data['reason']
            receipt.raise_dispute(request.user.get_username(), reason)
            if receipt.task_id:
                task = TransportTask.objects.select_for_update().get(pk=receipt.task_id)
                if task.status != 'exception':
                    task.enter_exception()
                HandlingException.objects.create(
                    exception_no=generate_business_no('HEX'),
                    task=task,
                    project=task.project,
                    exception_type='other',
                    handling_type='unloading',
                    description=f'收货争议：{reason}',
                    reporter=request.user.get_username(),
                )

        return self.run_action(receipt, raise_dispute, '收货异议已登记')


class HandlingExceptionViewSet(FilteredHandlingViewSet):
    queryset = HandlingException.objects.select_related('task', 'project')
    serializer_class = HandlingExceptionSerializer
    exact_filters = {
        'status': 'status', 'project': 'project_id', 'task': 'task_id',
        'severity': 'severity', 'exception_type': 'exception_type',
    }
    search_fields = [
        'exception_no', 'task__task_no', 'project__project_no',
        'description', 'reporter', 'handler',
    ]

    @transaction.atomic
    def perform_create(self, serializer):
        task = serializer.validated_data.get('task')
        if task:
            task = TransportTask.objects.select_for_update().get(pk=task.pk)
            if task.status != 'exception':
                task.enter_exception()
        serializer.save(
            exception_no=generate_business_no('HEX'),
            reporter=self.request.user.get_username(),
            project=task.project if task else serializer.validated_data['project'],
        )

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '现场异常属于审计记录，不允许删除。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def start(self, request, pk=None):
        record = self.get_locked_object()
        return self.run_action(
            record,
            lambda: record.start_handling(request.user.get_username()),
            '异常已开始处理',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def handle(self, request, pk=None):
        return self.start(request, pk=pk)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def resolve(self, request, pk=None):
        payload = ExceptionResolutionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self.get_locked_object()
        return self.run_action(
            record,
            lambda: record.resolve(
                request.user.get_username(), payload.validated_data['resolution'],
            ),
            '异常已解决，待关闭',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def close(self, request, pk=None):
        payload = OptionalExceptionResolutionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self.get_locked_object()
        return self.run_action(
            record,
            lambda: record.close(
                request.user.get_username(), payload.validated_data.get('resolution', ''),
            ),
            '异常已关闭',
        )
