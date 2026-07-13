from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('products', views.ProductViewSet)
router.register('categories', views.ProductCategoryViewSet)
router.register('units', views.UnitViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
