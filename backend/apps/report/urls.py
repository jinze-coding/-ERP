from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('contract-execution', views.ContractExecutionReportViewSet)
router.register('batch-progress', views.BatchProgressReportViewSet)
router.register('settlement', views.SettlementReportViewSet)
router.register('profit-analysis', views.ProfitAnalysisReportViewSet)
router.register('document-rate', views.DocumentRateReportViewSet, basename='document-rate')
router.register('handling', views.HandlingReportViewSet, basename='handling-report')
router.register('weighing-diff', views.WeighingDiffReportViewSet, basename='weighing-diff-report')
router.register('quality', views.QualityReportViewSet, basename='quality-report')
router.register('reward-penalty', views.SettlementReportViewSet, basename='reward-penalty-report')
router.register('receivable', views.ReceivableReportViewSet, basename='receivable-report')
router.register('inventory-status', views.InventoryStatusReportViewSet, basename='inventory-status-report')

urlpatterns = [path('', include(router.urls))]
