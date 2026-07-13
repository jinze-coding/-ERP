from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import ContractExecutionReport, BatchProgressReport, SettlementReport, ProfitAnalysisReport


class ContractExecutionReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractExecutionReport
        fields = '__all__'


class BatchProgressReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = BatchProgressReport
        fields = '__all__'


class SettlementReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = SettlementReport
        fields = '__all__'


class ProfitAnalysisReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfitAnalysisReport
        fields = '__all__'


class ContractExecutionReportViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ContractExecutionReport.objects.all()
    serializer_class = ContractExecutionReportSerializer


class BatchProgressReportViewSet(viewsets.ModelViewSet):
    queryset = BatchProgressReport.objects.all()
    serializer_class = BatchProgressReportSerializer


class SettlementReportViewSet(viewsets.ModelViewSet):
    queryset = SettlementReport.objects.all()
    serializer_class = SettlementReportSerializer


class ProfitAnalysisReportViewSet(viewsets.ModelViewSet):
    queryset = ProfitAnalysisReport.objects.all()
    serializer_class = ProfitAnalysisReportSerializer
