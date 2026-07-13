from django.contrib import admin
from .models import PaymentRequest, PaymentRecord, ReceivableRecord, FinalSettlement

admin.site.register(PaymentRequest)
admin.site.register(PaymentRecord)
admin.site.register(ReceivableRecord)
admin.site.register(FinalSettlement)
