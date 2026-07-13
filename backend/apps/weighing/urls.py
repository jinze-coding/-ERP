from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('records', views.WeighingRecordViewSet)
router.register('trips', views.WeighingTripViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
