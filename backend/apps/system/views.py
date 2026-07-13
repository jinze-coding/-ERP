from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers, permissions
from .models import Role, UserProfile, ApprovalFlow, SystemConfig, SerialNumberRule, OperationLog, DataDictionary
from django.contrib.auth.models import User


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True, default='')

    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'username', 'email', 'phone', 'department', 'employee_no', 'roles', 'is_active', 'created_at']
        read_only_fields = ['created_at']


class UserWithProfileSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    profile_fields = serializers.DictField(write_only=True, required=False)
    role_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        label='角色ID列表',
    )

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_active', 'profile', 'profile_fields', 'role_ids']
        read_only_fields = ['id']


class ApprovalFlowSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalFlow
        fields = '__all__'


class SystemConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfig
        fields = '__all__'


class SerialNumberRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SerialNumberRule
        fields = '__all__'


class OperationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperationLog
        fields = '__all__'
        read_only_fields = ['created_at']


class DataDictionarySerializer(serializers.ModelSerializer):
    class Meta:
        model = DataDictionary
        fields = '__all__'


class RoleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = Role.objects.all()
    serializer_class = RoleSerializer


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('-id')
    serializer_class = UserWithProfileSerializer

    def perform_create(self, serializer):
        user = serializer.save()
        profile_data = self.request.data.get('profile_fields', {})
        profile = UserProfile.objects.create(user=user, **profile_data)
        role_ids = self.request.data.get('role_ids', [])
        if role_ids:
            profile.roles.set(role_ids)

    def perform_update(self, serializer):
        user = serializer.save()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile_data = self.request.data.get('profile_fields', {})
        for k, v in profile_data.items():
            setattr(profile, k, v)
        profile.save()
        role_ids = self.request.data.get('role_ids', [])
        profile.roles.set(role_ids)


class ApprovalFlowViewSet(viewsets.ModelViewSet):
    queryset = ApprovalFlow.objects.all()
    serializer_class = ApprovalFlowSerializer


class SystemConfigViewSet(viewsets.ModelViewSet):
    queryset = SystemConfig.objects.all()
    serializer_class = SystemConfigSerializer


class SerialNumberRuleViewSet(viewsets.ModelViewSet):
    queryset = SerialNumberRule.objects.all()
    serializer_class = SerialNumberRuleSerializer


class OperationLogViewSet(viewsets.ModelViewSet):
    queryset = OperationLog.objects.all().order_by('-created_at')
    serializer_class = OperationLogSerializer
    pagination_class = None  # 日志量大，不分页


class DataDictionaryViewSet(viewsets.ModelViewSet):
    queryset = DataDictionary.objects.all()
    serializer_class = DataDictionarySerializer
