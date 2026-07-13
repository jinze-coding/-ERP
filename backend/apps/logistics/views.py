from apps.common.permissions import IsSystemAdmin, RolePermission
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.api_utils import generate_business_no
from .models import TransportTask, HandlingRecord, RailwayPlan, ArrivalPlan, VehicleRequest, TransportException


class TransportTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportTask
        fields = '__all__'


class HandlingRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = HandlingRecord
        fields = '__all__'


class RailwayPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = RailwayPlan
        fields = '__all__'
        read_only_fields = ['applicant', 'approver', 'approved_at', 'created_at', 'updated_at']


class ArrivalPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArrivalPlan
        fields = '__all__'


class VehicleRequestSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = VehicleRequest
        fields = '__all__'
        read_only_fields = [
            'request_no', 'status', 'applicant', 'submitted_at', 'approver',
            'approved_at', 'created_at', 'updated_at',
        ]


class TransportExceptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportException
        fields = '__all__'
        read_only_fields = ['exception_no', 'status', 'reporter', 'handler', 'resolved_at', 'created_at', 'updated_at']


class TransportTaskViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TransportTask.objects.all()
    serializer_class = TransportTaskSerializer


class HandlingRecordViewSet(viewsets.ModelViewSet):
    queryset = HandlingRecord.objects.all()
    serializer_class = HandlingRecordSerializer


class RailwayPlanViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = RailwayPlan.objects.all()
    serializer_class = RailwayPlanSerializer

    def perform_create(self, serializer):
        serializer.save(applicant=self.request.user.username)

    def perform_update(self, serializer):
        plan = serializer.save()
        if plan.status in ['approved', 'rejected']:
            plan.approver = self.request.user.username
            plan.approved_at = timezone.now()
            plan.save(update_fields=['approver', 'approved_at', 'updated_at'])


class ArrivalPlanViewSet(viewsets.ModelViewSet):
    queryset = ArrivalPlan.objects.all()
    serializer_class = ArrivalPlanSerializer


class VehicleRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = VehicleRequest.objects.all()
    serializer_class = VehicleRequestSerializer

    def perform_create(self, serializer):
        serializer.save(request_no=generate_business_no('CAR'), applicant=self.request.user.username)

    def _run_action(self, callback, success_message, payload=None):
        try:
            result = callback()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        response_data = {'message': success_message}
        if payload:
            response_data.update(payload(result))
        return Response(response_data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        vehicle_request = self.get_object()
        response = self._run_action(vehicle_request.submit, '已提交审批')
        if response.status_code == status.HTTP_200_OK:
            vehicle_request.submitted_at = timezone.now()
            vehicle_request.save(update_fields=['submitted_at', 'updated_at'])
        return response

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        vehicle_request = self.get_object()
        response = self._run_action(lambda: vehicle_request.approve(request.user.username), '审批通过')
        if response.status_code == status.HTTP_200_OK:
            vehicle_request.approved_at = timezone.now()
            vehicle_request.approval_remark = request.data.get('reason', '')
            vehicle_request.save(update_fields=['approved_at', 'approval_remark', 'updated_at'])
        return response

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        vehicle_request = self.get_object()
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        response = self._run_action(lambda: vehicle_request.reject(request.user.username, reason), '已驳回')
        if response.status_code == status.HTTP_200_OK:
            vehicle_request.approved_at = timezone.now()
            vehicle_request.save(update_fields=['approved_at', 'updated_at'])
        return response

    @action(detail=True, methods=['post'], url_path='generate-task')
    def generate_task(self, request, pk=None):
        vehicle_request = self.get_object()
        return self._run_action(
            vehicle_request.generate_task,
            '派车任务已生成',
            lambda task: {'task_id': task.id, 'task_no': task.task_no},
        )


class TransportExceptionViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TransportException.objects.all()
    serializer_class = TransportExceptionSerializer

    def perform_create(self, serializer):
        exception_no = serializer.validated_data.get('exception_no') or generate_business_no('EXC')
        serializer.save(exception_no=exception_no, reporter=self.request.user.username)

    @action(detail=True, methods=['post'])
    def handle(self, request, pk=None):
        exception = self.get_object()
        target_status = request.data.get('status', 'resolved')
        resolution = request.data.get('resolution', '').strip()
        if target_status not in {'handling', 'resolved', 'closed'}:
            return Response({'status': ['不支持的处理状态。']}, status=status.HTTP_400_BAD_REQUEST)
        if target_status in {'resolved', 'closed'} and not resolution:
            return Response({'resolution': ['解决或关闭异常时必须填写处理结果。']}, status=status.HTTP_400_BAD_REQUEST)
        exception.status = target_status
        exception.handler = request.user.username
        exception.resolution = resolution
        exception.resolved_at = timezone.now() if target_status in {'resolved', 'closed'} else None
        exception.save(update_fields=['status', 'handler', 'resolution', 'resolved_at', 'updated_at'])
        return Response({'message': '运输异常处理已保存', 'status': exception.status, 'handler': exception.handler})
