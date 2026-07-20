from rest_framework import permissions


def get_user_permission_codes(user):
    """返回当前用户的规范权限集合，并在单次请求内复用查询结果。"""
    if not user.is_authenticated or not user.is_active:
        return set()
    if user.is_superuser:
        return {'*'}
    profile = getattr(user, 'profile', None)
    if not profile or not profile.is_active:
        return set()
    cached = getattr(user, '_erp_permission_codes_cache', None)
    if cached is not None:
        return cached
    roles = list(profile.roles.filter(is_active=True))
    if any(role.code == 'system_admin' for role in roles):
        result = {'*'}
    else:
        result = {
            permission_code
            for role in roles
            for permission_code in (role.permissions or [])
            if permission_code != '*'
        }
    user._erp_permission_codes_cache = result
    return result


def user_has_permission(user, permission_code):
    """检查用户是否拥有精确权限码，并统一处理系统管理员语义。"""
    permission_codes = get_user_permission_codes(user)
    return '*' in permission_codes or permission_code in permission_codes


def _get_model_meta(view):
    """从 ViewSet 获取 model._meta，兼容只有 queryset 的情况"""
    if hasattr(view, 'model') and view.model is not None:
        return view.model._meta
    if hasattr(view, 'queryset') and view.queryset is not None:
        return view.queryset.model._meta
    return None


class IsSystemAdmin(permissions.BasePermission):
    """
    只有有效系统管理员（role.code=system_admin）或 Django 超级用户才能操作。
    """
    message = '仅系统管理员可执行此操作。'

    def has_permission(self, request, view):
        if not request.user.is_authenticated or not request.user.is_active:
            return False
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, 'profile', None)
        if not profile or not profile.is_active:
            return False
        return profile.roles.filter(code='system_admin', is_active=True).exists()


class RolePermission(permissions.BasePermission):
    """
    基于角色权限列表（Role.permissions JSON字段）的权限校验。
    权限代码格式：app_label.action_model，例如 contract.view_contract
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated or not request.user.is_active:
            return False
        meta = _get_model_meta(view)
        if meta is None:
            return False
        model_app_label = meta.app_label
        model_name = meta.model_name
        permission_code_map = getattr(view, 'permission_code_map', {})
        mapped_permission_code = permission_code_map.get(getattr(view, 'action', None))
        if mapped_permission_code:
            return self._check_perm(request.user, mapped_permission_code)
        permission_action_map = getattr(view, 'permission_action_map', {})
        mapped_action = permission_action_map.get(getattr(view, 'action', None))
        if mapped_action:
            required_perm = f'{model_app_label}.{mapped_action}_{model_name}'
            return self._check_perm(request.user, required_perm)
        # GET 请求需要 view 权限
        if request.method in permissions.SAFE_METHODS:
            required_perm = f'{model_app_label}.view_{model_name}'
            return self._check_perm(request.user, required_perm)
        # 自定义业务动作通常改变既有对象，不能按 POST 一律误判为新增权限。
        view_action = getattr(view, 'action', None)
        if request.method == 'POST' and view_action and view_action != 'create':
            required_perm = f'{model_app_label}.change_{model_name}'
            return self._check_perm(request.user, required_perm)
        # 集合 POST/create 需要 add 权限
        if request.method == 'POST':
            required_perm = f'{model_app_label}.add_{model_name}'
            return self._check_perm(request.user, required_perm)
        # PUT/PATCH 需要 change 权限
        if request.method in ('PUT', 'PATCH'):
            required_perm = f'{model_app_label}.change_{model_name}'
            return self._check_perm(request.user, required_perm)
        # DELETE 需要 delete 权限
        if request.method == 'DELETE':
            required_perm = f'{model_app_label}.delete_{model_name}'
            return self._check_perm(request.user, required_perm)
        return True

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)

    def _check_perm(self, user, perm):
        return user_has_permission(user, perm)
