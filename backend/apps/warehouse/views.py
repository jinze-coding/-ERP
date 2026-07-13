from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import (
    Warehouse, VirtualWarehouse, InTransitInventory, QualityPendingInventory,
    PhysicalInventory, VirtualToPhysicalTransfer, InventoryAdjustment
)


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = '__all__'


class VirtualWarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = VirtualWarehouse
        fields = '__all__'


class InTransitInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = InTransitInventory
        fields = '__all__'


class QualityPendingInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = QualityPendingInventory
        fields = '__all__'


class PhysicalInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PhysicalInventory
        fields = '__all__'


class VirtualToPhysicalTransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = VirtualToPhysicalTransfer
        fields = '__all__'
        read_only_fields = ['operator', 'created_at']


class InventoryAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryAdjustment
        fields = '__all__'
        read_only_fields = ['operator', 'approver', 'approved_at', 'history', 'created_at', 'updated_at']


class WarehouseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer


class VirtualWarehouseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = VirtualWarehouse.objects.all()
    serializer_class = VirtualWarehouseSerializer


class InTransitInventoryViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = InTransitInventory.objects.all()
    serializer_class = InTransitInventorySerializer


class QualityPendingInventoryViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = QualityPendingInventory.objects.all()
    serializer_class = QualityPendingInventorySerializer


class PhysicalInventoryViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = PhysicalInventory.objects.all()
    serializer_class = PhysicalInventorySerializer


class VirtualToPhysicalTransferViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = VirtualToPhysicalTransfer.objects.all()
    serializer_class = VirtualToPhysicalTransferSerializer

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user.username)

    def perform_update(self, serializer):
        serializer.save(operator=self.request.user.username)


class InventoryAdjustmentViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = InventoryAdjustment.objects.all()
    serializer_class = InventoryAdjustmentSerializer

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user.username)

    def perform_update(self, serializer):
        serializer.save(operator=self.request.user.username)
