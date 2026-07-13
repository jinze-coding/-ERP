from django.contrib import admin
from .models import Role, UserProfile, ApprovalFlow, SystemConfig, SerialNumberRule, OperationLog, DataDictionary


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'code']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'department', 'employee_no', 'is_active']
    list_filter = ['is_active', 'department']
    search_fields = ['user__username', 'phone', 'employee_no']


@admin.register(ApprovalFlow)
class ApprovalFlowAdmin(admin.ModelAdmin):
    list_display = ['name', 'flow_type', 'status', 'created_at']
    list_filter = ['flow_type', 'status']


@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    list_display = ['key', 'label', 'group', 'value', 'is_active']
    list_filter = ['group', 'is_active']
    search_fields = ['key', 'label']


@admin.register(SerialNumberRule)
class SerialNumberRuleAdmin(admin.ModelAdmin):
    list_display = ['entity', 'prefix', 'date_format', 'sequence_width', 'description']
    search_fields = ['entity']


@admin.register(OperationLog)
class OperationLogAdmin(admin.ModelAdmin):
    list_display = ['username', 'method', 'path', 'response_status', 'duration_ms', 'ip_address', 'created_at']
    list_filter = ['method', 'response_status']
    search_fields = ['username', 'path']
    readonly_fields = ['username', 'method', 'path', 'ip_address', 'user_agent', 'request_body', 'response_status', 'duration_ms', 'error_message', 'created_at']
    has_add_permission = False


@admin.register(DataDictionary)
class DataDictionaryAdmin(admin.ModelAdmin):
    list_display = ['category', 'key', 'value', 'sort_order', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['category', 'key', 'value']
