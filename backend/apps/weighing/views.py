from decimal import Decimal

from apps.common.permissions import IsSystemAdmin, RolePermission
from django.db import transaction
from django.db.models import Q
from rest_framework import status, viewsets, serializers, filters
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.partner.models import Site
from .models import WeighingRecord, WeighingStatus, WeighingTrip


class WeighingRecordSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    vehicle_plate = serializers.CharField(source='vehicle.plate_no', read_only=True, default='')

    class Meta:
        model = WeighingRecord
        fields = '__all__'
        read_only_fields = [
            'weighing_no', 'trip', 'project', 'vehicle', 'weighing_type',
            'weighing_time', 'weight', 'site', 'operator', 'is_reweigh',
            'original_record', 'slip_file_url', 'abnormal_flag', 'remark',
            'created_at',
        ]


class WeighingTripSerializer(serializers.ModelSerializer):
    action_only_fields = {
        'status', 'tare_record', 'gross_record', 'net_weight',
        'tare_site', 'gross_site', 'abnormal_flag',
    }
    immutable_after_create_fields = {
        'transport_task', 'project', 'vehicle', 'trip_count', 'diff_threshold',
    }
    mutable_before_completion_fields = {'slip_file_url', 'remark'}
    mutable_after_completion_fields = {'remark'}

    records = WeighingRecordSerializer(many=True, read_only=True)
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    vehicle_plate = serializers.CharField(source='vehicle.plate_no', read_only=True)

    class Meta:
        model = WeighingTrip
        fields = '__all__'
        read_only_fields = [
            'trip_no', 'status', 'tare_record', 'gross_record', 'net_weight',
            'tare_site', 'gross_site', 'abnormal_flag', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        task = attrs.get(
            'transport_task', getattr(self.instance, 'transport_task', None),
        )
        project = attrs.get('project', getattr(self.instance, 'project', None))
        vehicle = attrs.get('vehicle', getattr(self.instance, 'vehicle', None))
        if task:
            if project and project.pk != task.project_id:
                raise serializers.ValidationError({
                    'project': '称重行程批次必须与运输任务一致。',
                })
            if task.vehicle_id and vehicle and vehicle.pk != task.vehicle_id:
                raise serializers.ValidationError({
                    'vehicle': '称重车辆必须与运输任务一致。',
                })
            attrs['project'] = task.project
            if task.vehicle_id:
                attrs['vehicle'] = task.vehicle
        if self.instance is not None:
            supplied = set(getattr(self, 'initial_data', {}))
            errors = {}
            for field in sorted(supplied & self.action_only_fields):
                errors[field] = '称重结果和状态只能通过称重动作接口修改。'

            changed_fields = set()
            for field, new_value in attrs.items():
                old_value = getattr(self.instance, field)
                if getattr(new_value, 'pk', new_value) != getattr(old_value, 'pk', old_value):
                    changed_fields.add(field)

            for field in sorted(changed_fields & self.immutable_after_create_fields):
                errors[field] = '称重行程创建后不能修改运输任务、批次、车辆、趟次或差异规则。'

            mutable_fields = self.mutable_before_completion_fields
            if self.instance.status == 'completed':
                mutable_fields = self.mutable_after_completion_fields
            writable_model_fields = (
                self.immutable_after_create_fields
                | self.action_only_fields
                | self.mutable_before_completion_fields
            )
            for field in sorted((changed_fields & writable_model_fields) - mutable_fields):
                errors.setdefault(field, '已完成称重行程只允许补充备注。')

            if errors:
                raise serializers.ValidationError({
                    field: message for field, message in errors.items()
                })
        return super().validate(attrs)


class WeighingActionSerializer(serializers.Serializer):
    weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        min_value=Decimal('0.001'),
    )
    site = serializers.PrimaryKeyRelatedField(
        queryset=Site.objects.all(),
        required=False,
        allow_null=True,
    )


class WeighingTripViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = WeighingTrip.objects.all()
    serializer_class = WeighingTripSerializer

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'transport_task', 'project', 'vehicle',
        ).prefetch_related('records')
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        if self.request.query_params.get('status'):
            queryset = queryset.filter(status=self.request.query_params['status'])
        if self.request.query_params.get('task'):
            queryset = queryset.filter(transport_task_id=self.request.query_params['task'])
        if self.request.query_params.get('train_group'):
            queryset = queryset.filter(
                transport_task__train_group_id=self.request.query_params['train_group'],
            )
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(trip_no__icontains=search)
                | Q(project__project_no__icontains=search)
                | Q(vehicle__plate_no__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        from apps.common.api_utils import generate_business_no
        serializer.save(trip_no=generate_business_no('TRIP'))

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        trip = self.get_queryset().select_for_update().get(pk=instance.pk)
        if (
            trip.status != WeighingStatus.PENDING_DEPART
            or trip.tare_record_id
            or trip.gross_record_id
            or trip.records.exists()
        ):
            return Response(
                {'detail': '只有尚未产生称重记录的待出发行程可以删除。'},
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )
        self.perform_destroy(trip)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _locked_action(self, pk, callback):
        try:
            with transaction.atomic():
                trip = WeighingTrip.objects.select_for_update().get(
                    pk=self.get_object().pk,
                )
                result = callback(trip)
        except ValueError as exc:
            return None, None, Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return trip, result, None

    def _weight_action(self, request, callback, success_message):
        payload = WeighingActionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        trip, record, error = self._locked_action(
            self.kwargs.get('pk'),
            lambda locked: callback(locked, payload.validated_data),
        )
        if error is not None:
            return error
        response = {
            'message': success_message,
            'trip': self.get_serializer(trip).data,
        }
        if record is not None:
            response['record'] = WeighingRecordSerializer(record).data
        return Response(response)

    @action(detail=True, methods=['post'], url_path='weigh-depart')
    def weigh_depart(self, request, pk=None):
        return self._weight_action(
            request,
            lambda trip, data: trip.weigh_depart(
                data['weight'],
                tare_site=data.get('site'),
                operator=request.user.username,
            ),
            '出发称重已登记',
        )

    @action(detail=True, methods=['post'], url_path='arrive-weigh')
    def arrive_weigh(self, request, pk=None):
        return self._weight_action(
            request,
            lambda trip, data: trip.arrive_weigh(
                data['weight'],
                gross_site=data.get('site'),
                operator=request.user.username,
            ),
            '到达称重已登记',
        )

    @action(detail=True, methods=['post'], url_path='request-reweigh')
    def request_reweigh(self, request, pk=None):
        trip, _, error = self._locked_action(pk, lambda locked: locked.request_reweigh())
        if error is not None:
            return error
        return Response({'message': '已进入待复磅状态', 'trip': self.get_serializer(trip).data})

    @action(detail=True, methods=['post'])
    def reweigh(self, request, pk=None):
        return self._weight_action(
            request,
            lambda trip, data: trip.reweigh_done(
                data['weight'],
                operator=request.user.username,
                site=data.get('site'),
            ),
            '复磅已登记',
        )

    @action(detail=True, methods=['post'], url_path='resolve-diff')
    def resolve_diff(self, request, pk=None):
        trip, _, error = self._locked_action(
            pk, lambda locked: locked.resolve_diff(request.user.username),
        )
        if error is not None:
            return error
        return Response({'message': '称重差异已处理', 'trip': self.get_serializer(trip).data})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        trip, _, error = self._locked_action(pk, lambda locked: locked.complete())
        if error is not None:
            return error
        return Response({'message': '过磅行程已完成', 'trip': self.get_serializer(trip).data})


class WeighingRecordViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    queryset = WeighingRecord.objects.select_related('project', 'vehicle', 'site').all()
    serializer_class = WeighingRecordSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('project'):
            queryset = queryset.filter(project_id=self.request.query_params['project'])
        if self.request.query_params.get('weighing_type'):
            queryset = queryset.filter(weighing_type=self.request.query_params['weighing_type'])
        return queryset
