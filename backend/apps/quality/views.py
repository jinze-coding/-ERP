from apps.common.permissions import IsSystemAdmin, RolePermission
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.api_utils import generate_business_no
from .models import InspectionRequest, SampleRegistration, InspectionResult, ReportUpload


class InspectionRequestSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = InspectionRequest
        fields = '__all__'
        read_only_fields = [
            'request_no', 'status', 'applicant', 'submitted_at', 'approver',
            'approved_at', 'created_at', 'updated_at',
        ]


class SampleRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SampleRegistration
        fields = '__all__'


class InspectionResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionResult
        fields = '__all__'


class ReportUploadSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = ReportUpload
        fields = '__all__'
        read_only_fields = [
            'report_no', 'status', 'uploader', 'uploaded_at', 'reviewer',
            'reviewed_at', 'created_at', 'updated_at',
        ]


class InspectionRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = InspectionRequest.objects.all()
    serializer_class = InspectionRequestSerializer

    def perform_create(self, serializer):
        serializer.save(request_no=generate_business_no('QC'), applicant=self.request.user.username)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        inspection = self.get_object()
        try:
            inspection.submit()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': '已提交送检'})


class SampleRegistrationViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = SampleRegistration.objects.all()
    serializer_class = SampleRegistrationSerializer


class InspectionResultViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = InspectionResult.objects.all()
    serializer_class = InspectionResultSerializer


class ReportUploadViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ReportUpload.objects.all()
    serializer_class = ReportUploadSerializer

    def perform_create(self, serializer):
        has_file = bool(serializer.validated_data.get('file_path'))
        serializer.save(
            report_no=generate_business_no('QCR'),
            uploader=self.request.user.username,
            uploaded_at=timezone.now() if has_file else None,
            status='uploaded' if has_file else 'pending',
        )

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        report = self.get_object()
        if report.status != 'uploaded':
            return Response({'detail': '只有已上传报告才能审核。'}, status=status.HTTP_400_BAD_REQUEST)
        report.status = 'reviewed'
        report.reviewer = request.user.username
        report.reviewed_at = timezone.now()
        report.review_remark = request.data.get('reason', '')
        report.save(update_fields=['status', 'reviewer', 'reviewed_at', 'review_remark', 'updated_at'])
        return Response({'message': '报告已审核'})
