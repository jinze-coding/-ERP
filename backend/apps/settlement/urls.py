from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('purchase', views.PurchaseSettlementViewSet)
router.register('sales', views.SalesSettlementViewSet)
router.register('reward-penalty', views.RewardPunishmentSettlementViewSet)
router.register('tax', views.TaxAdjustmentViewSet)

urlpatterns = [path('', include(router.urls))]
