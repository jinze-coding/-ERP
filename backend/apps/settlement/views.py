from apps.common.permissions import IsSystemAdmin, RolePermission
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import PurchaseSettlement, SalesSettlement, RewardPunishmentSettlement, TaxAdjustment


class PurchaseSettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseSettlement
        fields = '__all__'
        read_only_fields = ['status', 'approver', 'approved_at', 'created_at', 'updated_at']


class SalesSettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesSettlement
        fields = '__all__'
        read_only_fields = ['status', 'approver', 'approved_at', 'created_at', 'updated_at']


class RewardPunishmentSettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = RewardPunishmentSettlement
        fields = '__all__'


class TaxAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxAdjustment
        fields = '__all__'
        read_only_fields = ['approver', 'approved_at', 'created_at', 'updated_at']


class SettlementActionMixin:
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        settlement = self.get_object()
        try:
            settlement.submit()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': '已提交审批', 'status': settlement.status})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        settlement = self.get_object()
        try:
            settlement.approve(request.user.username)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if request.data.get('reason'):
            settlement.approval_remark = request.data['reason']
            settlement.save(update_fields=['approval_remark', 'updated_at'])
        return Response({'message': '审批通过', 'status': settlement.status})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        settlement = self.get_object()
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        if settlement.status != 'pending':
            return Response({'detail': '只有待审批结算单才能驳回。'}, status=status.HTTP_400_BAD_REQUEST)
        settlement.status = 'rejected'
        settlement.approver = request.user.username
        settlement.approved_at = timezone.now()
        settlement.approval_remark = reason
        settlement.save(update_fields=['status', 'approver', 'approved_at', 'approval_remark', 'updated_at'])
        return Response({'message': '已驳回', 'status': settlement.status})


class PurchaseSettlementViewSet(SettlementActionMixin, viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = PurchaseSettlement.objects.all()
    serializer_class = PurchaseSettlementSerializer


class SalesSettlementViewSet(SettlementActionMixin, viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = SalesSettlement.objects.all()
    serializer_class = SalesSettlementSerializer


class RewardPunishmentSettlementViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = RewardPunishmentSettlement.objects.all()
    serializer_class = RewardPunishmentSettlementSerializer


class TaxAdjustmentViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TaxAdjustment.objects.all()
    serializer_class = TaxAdjustmentSerializer
