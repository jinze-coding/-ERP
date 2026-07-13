from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CertificateTemplate, CertificateRecord


class CertificateTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateTemplate
        fields = '__all__'


class CertificateRecordSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = CertificateRecord
        fields = '__all__'
        read_only_fields = [
            'status', 'reviewer', 'reviewed_at', 'archived_at', 'history',
            'created_at', 'updated_at',
        ]


class CertificateTemplateViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = CertificateTemplate.objects.all()
    serializer_class = CertificateTemplateSerializer


class CertificateRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = CertificateRecord.objects.all()
    serializer_class = CertificateRecordSerializer

    def perform_create(self, serializer):
        record = serializer.save()
        if record.file_path:
            record.upload(record.file_path, record.file_name, self.request.user.username)

    def _run_action(self, callback, success_message):
        try:
            callback()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': success_message})

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        record = self.get_object()
        return self._run_action(lambda: record.submit(request.user.username), '已提交审核')

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        record = self.get_object()
        return self._run_action(lambda: record.approve(request.user.username), '审核通过')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        record = self.get_object()
        reason = request.data.get('reason', '').strip()
        return self._run_action(lambda: record.reject(request.user.username, reason), '已驳回')

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        record = self.get_object()
        return self._run_action(lambda: record.archive(request.user.username), '已归档')
