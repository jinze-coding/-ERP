from django.contrib import admin
from .models import Alert, AlertHandleRecord


class AlertHandleRecordInline(admin.TabularInline):
    model = AlertHandleRecord
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['alert_no', 'alert_type', 'alert_level', 'title', 'status', 'handler', 'created_at']
    list_filter = ['alert_type', 'alert_level', 'status', 'is_read']
    search_fields = ['alert_no', 'title', 'content']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [AlertHandleRecordInline]


@admin.register(AlertHandleRecord)
class AlertHandleRecordAdmin(admin.ModelAdmin):
    list_display = ['alert', 'handle_type', 'handler', 'created_at']
    readonly_fields = ['created_at']
