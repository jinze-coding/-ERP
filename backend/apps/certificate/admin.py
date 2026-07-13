from django.contrib import admin
from .models import CertificateTemplate, CertificateRecord


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_required', 'valid_days', 'is_active']


@admin.register(CertificateRecord)
class CertificateRecordAdmin(admin.ModelAdmin):
    list_display = ['project', 'cert_type', 'status', 'issue_date', 'expire_date', 'status']
