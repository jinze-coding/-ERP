from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('warehouses', views.WarehouseViewSet)
router.register('virtual', views.VirtualWarehouseViewSet)
router.register('in-transit', views.InTransitInventoryViewSet)
router.register('quality-pending', views.QualityPendingInventoryViewSet)
router.register('physical', views.PhysicalInventoryViewSet)
router.register('v2p', views.VirtualToPhysicalTransferViewSet)
router.register('adjustments', views.InventoryAdjustmentViewSet)

urlpatterns = [path('', include(router.urls))]
