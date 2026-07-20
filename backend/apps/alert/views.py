from apps.common.permissions import RolePermission
from django.db import transaction
from django.db.models import Count, Q
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Alert, AlertHandleRecord
from django.utils import timezone
from apps.common.pagination import StandardPageNumberPagination
import uuid


class AlertHandleRecordSerializer(serializers.ModelSerializer):
    alert_no = serializers.CharField(source='alert.alert_no', read_only=True)
    alert_title = serializers.CharField(source='alert.title', read_only=True)

    class Meta:
        model = AlertHandleRecord
        fields = '__all__'
        read_only_fields = ['handler', 'created_at']


class AlertSerializer(serializers.ModelSerializer):
    handle_records = AlertHandleRecordSerializer(many=True, read_only=True)
    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    project_name = serializers.CharField(source='project.project_name', read_only=True, default='')

    class Meta:
        model = Alert
        fields = '__all__'
        read_only_fields = ['status', 'handler', 'handle_time', 'resolved_time', 'created_at', 'updated_at']


class AlertViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = Alert.objects.select_related('project')
    serializer_class = AlertSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('alert_level') or params.get('level'):
            queryset = queryset.filter(alert_level=params.get('alert_level') or params.get('level'))
        if params.get('alert_type'):
            queryset = queryset.filter(alert_type=params['alert_type'])
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('start_date'):
            queryset = queryset.filter(created_at__date__gte=params['start_date'])
        if params.get('end_date'):
            queryset = queryset.filter(created_at__date__lte=params['end_date'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(alert_no__icontains=search)
                | Q(title__icontains=search)
                | Q(content__icontains=search)
                | Q(project__project_no__icontains=search)
            )
        return queryset

    @action(detail=False, methods=['get'])
    def stats(self, request):
        counts = self.get_queryset().aggregate(
            total=Count('id'),
            critical=Count('id', filter=Q(alert_level='critical')),
            warning=Count('id', filter=Q(alert_level='warning')),
            resolved=Count('id', filter=Q(status='resolved')),
        )
        return Response(counts)

    def perform_create(self, serializer):
        if not serializer.validated_data.get('alert_no'):
            serializer.save(alert_no=f"AL{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:4].upper()}")
        else:
            serializer.save()

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def handle(self, request, pk=None):
        alert = self.get_queryset().select_for_update().get(
            pk=self.get_object().pk,
        )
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


class AlertHandleRecordViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    queryset = AlertHandleRecord.objects.select_related('alert')
    serializer_class = AlertHandleRecordSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('alert'):
            queryset = queryset.filter(alert_id=params['alert'])
        if params.get('handle_type'):
            queryset = queryset.filter(handle_type=params['handle_type'])
        if params.get('handler'):
            queryset = queryset.filter(handler=params['handler'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(alert__alert_no__icontains=search)
                | Q(alert__title__icontains=search)
                | Q(handler__icontains=search)
                | Q(handle_content__icontains=search)
            )
        return queryset
