from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import Product, ProductCategory, Unit


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = '__all__'


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'


class ProductCategoryViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer


class UnitViewSet(viewsets.ModelViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
