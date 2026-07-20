from django.contrib import admin
from .models import (
    ContractFinalSettlement,
    FinalSettlement,
    PaymentRecord,
    PaymentRequest,
    ReceivableRecord,
)

admin.site.register(PaymentRequest)
admin.site.register(PaymentRecord)
admin.site.register(ReceivableRecord)
admin.site.register(FinalSettlement)
admin.site.register(ContractFinalSettlement)
