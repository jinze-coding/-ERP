from django.contrib import admin
from .models import TaxRateTemplate, QualityTemplate, RewardPunishmentTemplate, SettlementTemplate


@admin.register(TaxRateTemplate)
class TaxRateAdmin(admin.ModelAdmin):
    list_display = ['name', 'tax_rate', 'tax_type', 'is_active']


@admin.register(QualityTemplate)
class QualityTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_at']


@admin.register(RewardPunishmentTemplate)
class RewardPunishmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_at']


@admin.register(SettlementTemplate)
class SettlementTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'settlement_method', 'price_unit', 'is_active']
