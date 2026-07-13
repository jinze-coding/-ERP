from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('templates', views.CertificateTemplateViewSet)
router.register('records', views.CertificateRecordViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
