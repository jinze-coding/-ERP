from apps.common.permissions import IsSystemAdmin, RolePermission
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.api_utils import generate_business_no
from .models import PaymentRequest, PaymentRecord, ReceivableRecord, FinalSettlement


class PaymentRequestSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    partner_name = serializers.CharField(source='partner.name', read_only=True)

    class Meta:
        model = PaymentRequest
        fields = '__all__'
        read_only_fields = [
            'request_no', 'status', 'applicant', 'applied_at', 'approver',
            'approved_at', 'created_at', 'updated_at',
        ]


class PaymentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentRecord
        fields = '__all__'
        read_only_fields = ['creator', 'created_at']


class ReceivableRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReceivableRecord
        fields = '__all__'
        read_only_fields = ['creator', 'created_at']


class FinalSettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinalSettlement
        fields = '__all__'


class PaymentRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = PaymentRequest.objects.all()
    serializer_class = PaymentRequestSerializer

    def perform_create(self, serializer):
        serializer.save(request_no=generate_business_no('PAY'), applicant=self.request.user.username)

    def _run_action(self, callback, success_message):
        try:
            callback()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': success_message})

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        payment = self.get_object()
        response = self._run_action(payment.submit, '已提交审批')
        if response.status_code == status.HTTP_200_OK:
            payment.applied_at = timezone.now()
            payment.save(update_fields=['applied_at', 'updated_at'])
        return response

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        payment = self.get_object()
        response = self._run_action(lambda: payment.approve(request.user.username), '审批通过')
        if response.status_code == status.HTTP_200_OK:
            payment.approved_at = timezone.now()
            payment.approval_remark = request.data.get('reason', '')
            payment.save(update_fields=['approved_at', 'approval_remark', 'updated_at'])
        return response

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        payment = self.get_object()
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        response = self._run_action(lambda: payment.reject(request.user.username, reason), '已驳回')
        if response.status_code == status.HTTP_200_OK:
            payment.approved_at = timezone.now()
            payment.save(update_fields=['approved_at', 'updated_at'])
        return response


class PaymentRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = PaymentRecord.objects.all()
    serializer_class = PaymentRecordSerializer

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user.username)


class ReceivableRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ReceivableRecord.objects.all()
    serializer_class = ReceivableRecordSerializer

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user.username)


class FinalSettlementViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = FinalSettlement.objects.all()
    serializer_class = FinalSettlementSerializer
