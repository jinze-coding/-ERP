from django.contrib import admin
from .models import TransportTask, HandlingRecord


class HandlingRecordInline(admin.TabularInline):
    model = HandlingRecord
    extra = 0


@admin.register(TransportTask)
class TransportTaskAdmin(admin.ModelAdmin):
    list_display = ['task_no', 'contract', 'origin_site', 'destination_site', 'vehicle', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['task_no']
    inlines = [HandlingRecordInline]
