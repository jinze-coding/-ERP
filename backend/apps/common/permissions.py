from rest_framework import permissions


def _get_model_meta(view):
    """从 ViewSet 获取 model._meta，兼容只有 queryset 的情况"""
    if hasattr(view, 'model') and view.model is not None:
        return view.model._meta
    if hasattr(view, 'queryset') and view.queryset is not None:
        return view.queryset.model._meta
    return None


class IsSystemAdmin(permissions.BasePermission):
    """
    只有系统管理员（role.code=system_admin）才能操作。
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        profile = getattr(request.user, 'profile', None)
        if not profile:
            return False
        return profile.roles.filter(code='system_admin', is_active=True).exists()


class RolePermission(permissions.BasePermission):
    """
    基于角色权限列表（Role.permissions JSON字段）的权限校验。
    权限代码格式：app_label.action_model，例如 contract.view_contract
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        meta = _get_model_meta(view)
        if meta is None:
            return False
        model_app_label = meta.app_label
        model_name = meta.model_name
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
        # Django 超级用户直接过
        if user.is_superuser:
            return True
        profile = getattr(user, 'profile', None)
        if not profile:
            return False
        # 系统管理员角色全部权限
        if profile.roles.filter(code='system_admin', is_active=True).exists():
            return True
        # 遍历用户所有角色是否拥有该权限
        user_perms = set()
        for role in profile.roles.filter(is_active=True):
            if role.permissions == ['*']:
                return True
            user_perms.update(role.permissions or [])
        return perm in user_perms
