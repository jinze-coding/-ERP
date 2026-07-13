from django.contrib import admin
from .models import ProductCategory, Unit, Product


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'created_at']


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ['name', 'code']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'category', 'unit', 'spec', 'color', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['code', 'name']
