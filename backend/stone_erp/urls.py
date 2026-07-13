from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from apps.common.upload_views import FileUploadView

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        roles = []
        permissions = []
        if profile:
            roles = list(profile.roles.filter(is_active=True).values_list('code', flat=True))
            for role in profile.roles.filter(is_active=True):
                if role.permissions == ['*']:
                    permissions = ['*']
                    break
                permissions.extend(role.permissions or [])
        return Response({
            'username': request.user.username,
            'is_admin': request.user.is_staff,
            'is_superuser': request.user.is_superuser,
            'roles': roles,
            'permissions': list(set(permissions)),
        })
    return Response({'error': '未登录'}, status=401)

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def user_list(request):
    if request.method == 'GET':
        users = User.objects.all().values('id', 'username', 'email', 'is_staff', 'is_active', 'date_joined')
        return Response(list(users))
    else:
        u = User.objects.create_user(request.data['username'], request.data.get('email', ''), request.data['password'])
        return Response({'id': u.id, 'username': u.username})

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
    path('api/system/users/', user_list, name='user_list'),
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
