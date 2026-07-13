from django.contrib import admin
from .models import (
    Warehouse, VirtualWarehouse, InTransitInventory, QualityPendingInventory,
    PhysicalInventory, VirtualToPhysicalTransfer, InventoryAdjustment
)

admin.site.register(Warehouse)
admin.site.register(VirtualWarehouse)
admin.site.register(InTransitInventory)
admin.site.register(QualityPendingInventory)
admin.site.register(PhysicalInventory)
admin.site.register(VirtualToPhysicalTransfer)
admin.site.register(InventoryAdjustment)
