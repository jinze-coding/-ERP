from django.contrib import admin
from .models import ContractExecutionReport, BatchProgressReport, SettlementReport, ProfitAnalysisReport

admin.site.register(ContractExecutionReport)
admin.site.register(BatchProgressReport)
admin.site.register(SettlementReport)
admin.site.register(ProfitAnalysisReport)
