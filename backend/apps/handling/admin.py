from django.contrib import admin
from .models import ArrivalNotice, UnloadingCondition, LoadingPlan, UnloadingPlan, GoodsReceipt

admin.site.register(ArrivalNotice)
admin.site.register(UnloadingCondition)
admin.site.register(LoadingPlan)
admin.site.register(UnloadingPlan)
admin.site.register(GoodsReceipt)
