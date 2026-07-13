from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('partners', views.PartnerViewSet)
router.register('vehicles', views.VehicleViewSet)
router.register('drivers', views.DriverViewSet)
router.register('escorts', views.EscortViewSet)
router.register('sites', views.SiteViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
