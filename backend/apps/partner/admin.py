from django.contrib import admin
from .models import Partner, Vehicle, Driver, Escort, Site


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'partner_type', 'contact_person', 'phone', 'is_active']
    list_filter = ['partner_type', 'is_active']
    search_fields = ['code', 'name']


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['plate_no', 'vehicle_type', 'capacity', 'driver', 'is_active']


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ['name', 'id_card_no', 'phone', 'is_active']


@admin.register(Escort)
class EscortAdmin(admin.ModelAdmin):
    list_display = ['name', 'id_card_no', 'phone', 'is_active']


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ['name', 'site_type', 'address', 'contact', 'phone']
