from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('alerts', views.AlertViewSet)
router.register('handle-records', views.AlertHandleRecordViewSet)

urlpatterns = [path('', include(router.urls))]
