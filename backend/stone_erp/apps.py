from django.apps import AppConfig


class StoneErpConfig(AppConfig):
    name = 'stone_erp'
    verbose_name = '矿石ERP'

    def ready(self):
        from django.contrib import admin
        admin.site.site_header = '矿石ERP管理后台'
        admin.site.site_title = '矿石ERP'
