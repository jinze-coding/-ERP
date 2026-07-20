from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('requests', views.PaymentRequestViewSet)
router.register('records', views.PaymentRecordViewSet)
router.register('receivables', views.ReceivableRecordViewSet)
router.register('settlements', views.FinalSettlementViewSet)
router.register('contract-settlements', views.ContractFinalSettlementViewSet)

urlpatterns = [path('', include(router.urls))]
