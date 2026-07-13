from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('roles', views.RoleViewSet)
router.register('users', views.UserViewSet)
router.register('approval-flows', views.ApprovalFlowViewSet)
router.register('configs', views.SystemConfigViewSet)
router.register('serial-rules', views.SerialNumberRuleViewSet)
router.register('operation-logs', views.OperationLogViewSet)
router.register('data-dictionaries', views.DataDictionaryViewSet)

urlpatterns = [path('', include(router.urls))]
