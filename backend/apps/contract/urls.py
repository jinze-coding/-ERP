from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('contracts', views.ContractViewSet)
router.register('clauses', views.ContractClauseViewSet)
router.register('payment-stages', views.ContractPaymentStageViewSet)
router.register('agreements', views.ContractSupplementViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
