from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import Partner, Vehicle, Driver, Escort, Site


class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = '__all__'


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'


class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = '__all__'


class EscortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Escort
        fields = '__all__'


class SiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Site
        fields = '__all__'


class PartnerViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Partner.objects.all()
    serializer_class = PartnerSerializer


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer


class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.all()
    serializer_class = DriverSerializer


class EscortViewSet(viewsets.ModelViewSet):
    queryset = Escort.objects.all()
    serializer_class = EscortSerializer


class SiteViewSet(viewsets.ModelViewSet):
    queryset = Site.objects.all()
    serializer_class = SiteSerializer
