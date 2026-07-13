from django.contrib import admin
from .models import WeighingRecord


@admin.register(WeighingRecord)
class WeighingRecordAdmin(admin.ModelAdmin):
    list_display = ['weighing_no', 'project', 'vehicle', 'weighing_type', 'weight', 'weighing_time']
    list_filter = ['weighing_type', 'weighing_time']
    search_fields = ['weighing_no', 'project__project_no']
