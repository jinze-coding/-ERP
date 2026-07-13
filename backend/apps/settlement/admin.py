from django.contrib import admin
from .models import PurchaseSettlement, SalesSettlement, RewardPunishmentSettlement, TaxAdjustment

admin.site.register(PurchaseSettlement)
admin.site.register(SalesSettlement)
admin.site.register(RewardPunishmentSettlement)
admin.site.register(TaxAdjustment)
