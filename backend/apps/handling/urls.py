from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('arrival-notices', views.ArrivalNoticeViewSet)
router.register('unloading-conditions', views.UnloadingConditionViewSet)
router.register('loading-plans', views.LoadingPlanViewSet)
router.register('unloading-plans', views.UnloadingPlanViewSet)
router.register('goods-receipts', views.GoodsReceiptViewSet)
router.register('exceptions', views.HandlingExceptionViewSet)

urlpatterns = [path('', include(router.urls))]
