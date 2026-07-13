from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Alert, AlertHandleRecord
from apps.project.models import Project
from django.utils import timezone
import uuid


class AlertHandleRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertHandleRecord
        fields = '__all__'
        read_only_fields = ['handler', 'created_at']


class AlertSerializer(serializers.ModelSerializer):
    handle_records = AlertHandleRecordSerializer(many=True, read_only=True)
    project_name = serializers.CharField(source='project.project_no', read_only=True, default='')

    class Meta:
        model = Alert
        fields = '__all__'
        read_only_fields = ['status', 'handler', 'handle_time', 'resolved_time', 'created_at', 'updated_at']


class AlertViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer

    def perform_create(self, serializer):
        if not serializer.validated_data.get('alert_no'):
            serializer.save(alert_no=f"AL{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:4].upper()}")
        else:
            serializer.save()

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.status == 'resolved' and not instance.resolved_time:
            instance.resolved_time = timezone.now()
            instance.save(update_fields=['resolved_time'])

    @action(detail=True, methods=['post'])
    def handle(self, request, pk=None):
        alert = self.get_object()
        handle_type = request.data.get('handle_type', 'handling')
        content = request.data.get('handle_content', '').strip()
        if handle_type not in {'resolved', 'handling', 'dismissed'}:
            return Response({'handle_type': ['不支持的处理方式。']}, status=status.HTTP_400_BAD_REQUEST)
        if not content:
            return Response({'handle_content': ['必须填写处理说明。']}, status=status.HTTP_400_BAD_REQUEST)
        username = request.user.username
        AlertHandleRecord.objects.create(
            alert=alert,
            handle_type=handle_type,
            handle_content=content,
            handler=username,
        )
        alert.status = handle_type
        alert.handler = username
        alert.handle_time = timezone.now()
        if handle_type == 'resolved':
            alert.resolved_time = timezone.now()
        alert.save(update_fields=['status', 'handler', 'handle_time', 'resolved_time', 'updated_at'])
        return Response({'message': '处理已提交', 'status': alert.status, 'handler': username})


class AlertHandleRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = AlertHandleRecord.objects.all()
    serializer_class = AlertHandleRecordSerializer

    def perform_create(self, serializer):
        serializer.save(handler=self.request.user.username)
