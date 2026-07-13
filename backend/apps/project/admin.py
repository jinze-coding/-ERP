from django.contrib import admin
from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['project_no', 'project_name', 'purchase_contract', 'status', 'start_date', 'created_at']
    list_filter = ['status', 'start_date']
    search_fields = ['project_no', 'project_name']
