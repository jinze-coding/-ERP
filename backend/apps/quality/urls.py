from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('requests', views.InspectionRequestViewSet)
router.register('samples', views.SampleRegistrationViewSet)
router.register('results', views.InspectionResultViewSet)
router.register('reports', views.ReportUploadViewSet)

urlpatterns = [path('', include(router.urls))]
