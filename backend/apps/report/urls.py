from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('contract-execution', views.ContractExecutionReportViewSet)
router.register('batch-progress', views.BatchProgressReportViewSet)
router.register('settlement', views.SettlementReportViewSet)
router.register('profit-analysis', views.ProfitAnalysisReportViewSet)

urlpatterns = [path('', include(router.urls))]
