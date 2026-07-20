from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('trade-chains', views.TradeChainViewSet)
router.register('trade-chain-contracts', views.TradeChainContractViewSet)
router.register('project-contracts', views.ProjectContractViewSet)
router.register('projects', views.ProjectViewSet)
router.register('train-groups', views.TrainGroupViewSet)
router.register('exceptions', views.ProjectExceptionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
