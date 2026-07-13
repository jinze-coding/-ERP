from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('projects', views.ProjectViewSet)
router.register('exceptions', views.ProjectExceptionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
