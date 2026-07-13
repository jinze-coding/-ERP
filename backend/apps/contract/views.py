from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q
from .models import Contract, ContractClause, ContractPaymentStage, ContractSupplement, ContractStatus


class ContractClauseSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractClause
        fields = '__all__'


class ContractPaymentStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractPaymentStage
        fields = '__all__'


class ContractSupplementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractSupplement
        fields = '__all__'


class ContractSerializer(serializers.ModelSerializer):
    items = ContractClauseSerializer(many=True, read_only=True)
    payment_stages = ContractPaymentStageSerializer(many=True, read_only=True)
    agreements = ContractSupplementSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)

    class Meta:
        model = Contract
        fields = '__all__'
        read_only_fields = [
            'status', 'approval_status', 'approver', 'approval_date',
            'created_at', 'updated_at',
        ]


class ContractViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        contract_type = self.request.query_params.get('contract_type')
        status = self.request.query_params.get('status')
        keyword = self.request.query_params.get('search')
        if contract_type:
            queryset = queryset.filter(contract_type=contract_type)
        if status:
            queryset = queryset.filter(status=status)
        if keyword:
            queryset = queryset.filter(
                Q(contract_no__icontains=keyword)
                | Q(title__icontains=keyword)
                | Q(supplier__name__icontains=keyword)
                | Q(customer__name__icontains=keyword)
            )
        return queryset

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """提交审批：草稿→待审核"""
        contract = self.get_object()
        contract.submit_for_approval()
        return Response({'status': contract.status, 'message': '已提交审批'})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """审批通过：待审核→审核通过"""
        contract = self.get_object()
        contract.approve()
        contract.approver = request.user.username
        contract.approval_date = timezone.now()
        contract.approval_remark = request.data.get('reason', '')
        contract.save(update_fields=['approver', 'approval_date', 'approval_remark', 'updated_at'])
        return Response({'status': contract.status, 'message': '审批通过'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """审批驳回：待审核→草稿"""
        contract = self.get_object()
        contract.reject()
        contract.approver = request.user.username
        contract.approval_date = timezone.now()
        contract.approval_remark = request.data.get('reason', '')
        contract.save(update_fields=['approver', 'approval_date', 'approval_remark', 'updated_at'])
        return Response({'status': contract.status, 'message': '已驳回'})

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """激活执行：审核通过→执行中（生成批次后调用）"""
        contract = self.get_object()
        contract.activate()
        return Response({'status': contract.status, 'message': '已激活执行'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """完成合同：执行中→已完成"""
        contract = self.get_object()
        contract.complete()
        return Response({'status': contract.status, 'message': '合同已完成'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """作废合同：草稿/执行中→已作废"""
        contract = self.get_object()
        contract.cancel()
        return Response({'status': contract.status, 'message': '合同已作废'})

    @action(detail=True, methods=['get'])
    def can_transition(self, request, pk=None):
        """查询可用的后续状态"""
        contract = self.get_object()
        all_statuses = [s[0] for s in ContractStatus.choices]
        allowed = {
            ContractStatus.DRAFT: [ContractStatus.PENDING, ContractStatus.CANCELLED],
            ContractStatus.PENDING: [ContractStatus.APPROVED, ContractStatus.DRAFT],
            ContractStatus.APPROVED: [ContractStatus.IN_PROGRESS],
            ContractStatus.IN_PROGRESS: [ContractStatus.COMPLETED, ContractStatus.CANCELLED],
            ContractStatus.COMPLETED: [],
            ContractStatus.CANCELLED: [],
        }.get(contract.status, [])
        labels = {s[0]: s[1] for s in ContractStatus.choices}
        return Response({
            'current': contract.status,
            'allowed_transitions': [{'value': s, 'label': labels[s]} for s in allowed]
        })


class ContractClauseViewSet(viewsets.ModelViewSet):
    queryset = ContractClause.objects.all()
    serializer_class = ContractClauseSerializer


class ContractPaymentStageViewSet(viewsets.ModelViewSet):
    queryset = ContractPaymentStage.objects.all()
    serializer_class = ContractPaymentStageSerializer


class ContractSupplementViewSet(viewsets.ModelViewSet):
    queryset = ContractSupplement.objects.all()
    serializer_class = ContractSupplementSerializer
