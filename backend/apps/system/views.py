from django.contrib.auth.models import Permission, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.permissions import IsSystemAdmin

from .models import ApprovalFlow, DataDictionary, OperationLog, Role, SerialNumberRule, SystemConfig, UserProfile


MANAGED_PERMISSION_APPS = {
    'alert', 'base_info', 'certificate', 'common', 'contract', 'handling',
    'logistics', 'partner', 'payment', 'project', 'quality', 'report',
    'settlement', 'templates', 'warehouse', 'weighing',
}


def available_role_permissions():
    return Permission.objects.select_related('content_type').filter(
        content_type__app_label__in=MANAGED_PERMISSION_APPS,
    ).order_by('content_type__app_label', 'content_type__model', 'codename')


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name', 'code', 'permissions', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_permissions(self, value):
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise serializers.ValidationError('权限必须是字符串列表。')
        permissions = list(dict.fromkeys(value))
        role_code = self.initial_data.get('code') or getattr(self.instance, 'code', None)
        if '*' in permissions:
            if permissions != ['*'] or role_code != 'system_admin':
                raise serializers.ValidationError('仅系统管理员角色可单独使用全部权限标记。')
            return permissions

        valid_codes = {
            f'{permission.content_type.app_label}.{permission.codename}'
            for permission in available_role_permissions()
        }
        invalid_codes = sorted(set(permissions) - valid_codes)
        if invalid_codes:
            raise serializers.ValidationError(
                f'存在无效或不可配置的权限码: {", ".join(invalid_codes)}'
            )
        return permissions

    def validate(self, attrs):
        if self.instance:
            requested_code = attrs.get('code', self.instance.code)
            if requested_code != self.instance.code:
                raise serializers.ValidationError({'code': '角色代码创建后不可修改。'})
            if self.instance.code == 'system_admin':
                if attrs.get('is_active') is False:
                    raise serializers.ValidationError({'is_active': '系统管理员角色不能停用。'})
                if 'permissions' in attrs and attrs['permissions'] != ['*']:
                    raise serializers.ValidationError({'permissions': '系统管理员必须保留全部权限。'})
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True, default='')
    roles = RoleSerializer(many=True, read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'username', 'email', 'phone', 'department', 'employee_no', 'roles', 'is_active', 'created_at']
        read_only_fields = ['id', 'user', 'roles', 'created_at']


class UserWithProfileSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    profile_fields = serializers.DictField(write_only=True, required=False)
    role_ids = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        many=True,
        write_only=True,
        required=False,
        label='角色ID列表',
    )
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    PROFILE_FIELDS = {'phone', 'department', 'employee_no', 'is_active'}

    class Meta:
        model = User
        fields = ['id', 'username', 'password', 'email', 'is_active', 'profile', 'profile_fields', 'role_ids']
        read_only_fields = ['id']

    def validate_profile_fields(self, value):
        invalid_fields = set(value) - self.PROFILE_FIELDS
        if invalid_fields:
            raise serializers.ValidationError(
                f'不支持的用户扩展字段: {", ".join(sorted(invalid_fields))}'
            )
        return value

    def validate(self, attrs):
        password = attrs.get('password')
        if self.instance is None and not password:
            raise serializers.ValidationError({'password': '新增用户时必须设置密码。'})
        if password:
            candidate = self.instance or User(
                username=attrs.get('username', ''),
                email=attrs.get('email', ''),
            )
            try:
                validate_password(password, user=candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({'password': list(exc.messages)}) from exc
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        profile_data = validated_data.pop('profile_fields', {})
        roles = validated_data.pop('role_ids', [])
        password = validated_data.pop('password')

        user = User(**validated_data)
        user.set_password(password)
        user.save()

        profile = UserProfile.objects.create(user=user, **profile_data)
        profile.roles.set(roles)
        return user

    @transaction.atomic
    def update(self, instance, validated_data):
        profile_supplied = 'profile_fields' in validated_data
        roles_supplied = 'role_ids' in validated_data
        profile_data = validated_data.pop('profile_fields', {})
        roles = validated_data.pop('role_ids', [])
        password = validated_data.pop('password', None)

        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if profile_supplied:
            for field, value in profile_data.items():
                setattr(profile, field, value)
            if profile_data:
                profile.save(update_fields=list(profile_data))
        if roles_supplied:
            profile.roles.set(roles)
        return user


class ApprovalFlowSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalFlow
        fields = ['id', 'name', 'flow_type', 'steps', 'status', 'remark', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'created_at', 'updated_at']


class SystemConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfig
        fields = ['id', 'key', 'value', 'group', 'label', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class SerialNumberRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SerialNumberRule
        fields = ['id', 'entity', 'prefix', 'date_format', 'sequence_start', 'sequence_width', 'description', 'updated_at']
        read_only_fields = ['id', 'updated_at']


class OperationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperationLog
        fields = [
            'id', 'user', 'username', 'method', 'path', 'ip_address', 'user_agent',
            'request_body', 'response_status', 'duration_ms', 'error_message', 'created_at',
        ]
        read_only_fields = fields


class DataDictionarySerializer(serializers.ModelSerializer):
    class Meta:
        model = DataDictionary
        fields = ['id', 'category', 'key', 'value', 'sort_order', 'is_active', 'remark', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class RoleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = Role.objects.all()
    serializer_class = RoleSerializer

    @action(detail=False, methods=['get'], url_path='permission-options')
    def permission_options(self, request):
        options = [{
            'code': '*',
            'name': '全部权限（仅系统管理员）',
            'app_label': '全局',
            'model': 'all',
        }]
        options.extend({
            'code': f'{permission.content_type.app_label}.{permission.codename}',
            'name': permission.name,
            'app_label': permission.content_type.app_label,
            'model': permission.content_type.model,
        } for permission in available_role_permissions())
        return Response(options)

    def perform_destroy(self, instance):
        if instance.code == 'system_admin':
            raise serializers.ValidationError('系统管理员角色不能删除。')
        super().perform_destroy(instance)


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = User.objects.all().order_by('-id')
    serializer_class = UserWithProfileSerializer


class ApprovalFlowViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = ApprovalFlow.objects.all()
    serializer_class = ApprovalFlowSerializer

    def _get_locked_object(self):
        instance = self.get_object()
        return self.get_queryset().select_for_update().get(pk=instance.pk)

    def _transition_status(self, flow, allowed_statuses, target_status, action_label):
        if flow.status not in allowed_statuses:
            return Response(
                {'detail': f'当前状态不允许{action_label}审批流。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        flow.status = target_status
        flow.save(update_fields=['status', 'updated_at'])
        flow.refresh_from_db()
        return Response({
            'message': f'审批流已{action_label}',
            'record': self.get_serializer(flow).data,
        })

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def activate(self, request, pk=None):
        flow = self._get_locked_object()
        return self._transition_status(
            flow,
            {'draft', 'disabled'},
            'active',
            '启用',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def disable(self, request, pk=None):
        flow = self._get_locked_object()
        return self._transition_status(
            flow,
            {'active'},
            'disabled',
            '禁用',
        )


class SystemConfigViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = SystemConfig.objects.all()
    serializer_class = SystemConfigSerializer


class SerialNumberRuleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = SerialNumberRule.objects.all()
    serializer_class = SerialNumberRuleSerializer


class OperationLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = OperationLog.objects.all().order_by('-created_at')
    serializer_class = OperationLogSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        method = self.request.query_params.get('method')
        username = self.request.query_params.get('username')
        path = self.request.query_params.get('path')
        search = self.request.query_params.get('search')
        if method:
            queryset = queryset.filter(method=method.upper())
        if username:
            queryset = queryset.filter(username__icontains=username)
        if path:
            queryset = queryset.filter(path__icontains=path)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(path__icontains=search)
                | Q(method__icontains=search)
            )
        return queryset


class DataDictionaryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSystemAdmin]
    queryset = DataDictionary.objects.all()
    serializer_class = DataDictionarySerializer
