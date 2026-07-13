from django.contrib import admin
from .models import InspectionRequest, SampleRegistration, InspectionResult, ReportUpload

admin.site.register(InspectionRequest)
admin.site.register(SampleRegistration)
admin.site.register(InspectionResult)
admin.site.register(ReportUpload)
