from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('tax-rates', views.TaxRateViewSet)
router.register('quality', views.QualityTemplateViewSet)
router.register('reward-punishment', views.RewardPunishmentViewSet)
router.register('settlement', views.SettlementTemplateViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
