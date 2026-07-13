from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import Warehouse


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = '__all__'


class WarehouseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
