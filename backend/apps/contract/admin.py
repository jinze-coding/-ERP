from django.contrib import admin
from .models import Contract, ContractClause, ContractPaymentStage, ContractSupplement


class ContractClauseInline(admin.TabularInline):
    model = ContractClause
    extra = 0


class ContractPaymentStageInline(admin.TabularInline):
    model = ContractPaymentStage
    extra = 0


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ['contract_no', 'title', 'contract_type', 'supplier', 'customer', 'total_amount', 'status', 'sign_date']
    list_filter = ['contract_type', 'status', 'sign_date']
    search_fields = ['contract_no', 'title']
    inlines = [ContractClauseInline, ContractPaymentStageInline]


@admin.register(ContractPaymentStage)
class ContractPaymentStageAdmin(admin.ModelAdmin):
    list_display = ['contract', 'stage_name', 'stage_order', 'ratio', 'amount', 'status', 'due_date']


@admin.register(ContractSupplement)
class ContractSupplementAdmin(admin.ModelAdmin):
    list_display = ['contract', 'supplement_no', 'supplement_type', 'title', 'sign_date', 'status']
    list_filter = ['supplement_type', 'status']
