from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('tasks', views.TransportTaskViewSet)
router.register('dispatch-tasks', views.TransportTaskViewSet, basename='dispatch-task')
router.register('handling', views.HandlingRecordViewSet)
router.register('railway', views.RailwayPlanViewSet)
router.register('arrival', views.ArrivalPlanViewSet)
router.register('requests', views.VehicleRequestViewSet)
router.register('exceptions', views.TransportExceptionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
