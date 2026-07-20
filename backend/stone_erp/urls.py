from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.common.upload_views import FileUploadView

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    if not request.user.is_authenticated:
        return Response({'error': '未登录'}, status=401)
    if not request.user.is_active:
        return Response({'detail': '当前用户已停用。'}, status=403)

    profile = getattr(request.user, 'profile', None)
    if profile is not None and not profile.is_active and not request.user.is_superuser:
        return Response({'detail': '当前用户档案已停用。'}, status=403)

    active_roles = profile.roles.filter(is_active=True) if profile else []
    roles = list(active_roles.values_list('code', flat=True)) if profile else []
    is_system_admin = request.user.is_superuser or 'system_admin' in roles
    permissions = []
    if is_system_admin:
        permissions = ['*']
        if request.user.is_superuser and 'system_admin' not in roles:
            roles.append('system_admin')
    else:
        for role in active_roles:
            permissions.extend(
                permission
                for permission in (role.permissions or [])
                if permission != '*'
            )
        permissions = sorted(set(permissions))

    return Response({
        'username': request.user.username,
        'is_admin': is_system_admin,
        'is_superuser': request.user.is_superuser,
        'roles': roles,
        'permissions': permissions,
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/me/', me, name='token_me'),
    path('api/files/', FileUploadView.as_view(), name='file_upload'),
    path('api/common/', include('apps.common.urls')),
    path('api/partner/', include('apps.partner.urls')),
    path('api/contract/', include('apps.contract.urls')),
    path('api/logistics/', include('apps.logistics.urls')),
    path('api/payment/', include('apps.payment.urls')),
    path('api/warehouse/', include('apps.warehouse.urls')),
    path('api/project/', include('apps.project.urls')),
    path('api/weighing/', include('apps.weighing.urls')),
    path('api/templates/', include('apps.templates.urls')),
    path('api/base/', include('apps.base_info.urls')),
    path('api/certificate/', include('apps.certificate.urls')),
    path('api/handling/', include('apps.handling.urls')),
    path('api/quality/', include('apps.quality.urls')),
    path('api/settlement/', include('apps.settlement.urls')),
    path('api/report/', include('apps.report.urls')),
    path('api/alert/', include('apps.alert.urls')),
    path('api/system/', include('apps.system.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
