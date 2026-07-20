from apps.common.permissions import RolePermission, user_has_permission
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


class DriverLookupSerializer(serializers.ModelSerializer):
    """调度下拉专用的最小司机信息。

    只有查看权限的角色不应通过列表接口获取身份证、电话和驾驶证号。
    司机管理人员具有 change_driver 权限时仍使用完整序列化器。
    """

    class Meta:
        model = Driver
        fields = ['id', 'name', 'is_active']


class EscortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Escort
        fields = '__all__'


class EscortLookupSerializer(serializers.ModelSerializer):
    """调度下拉专用的最小押运员信息。"""

    class Meta:
        model = Escort
        fields = ['id', 'name', 'is_active']


class SiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Site
        fields = '__all__'


class PartnerViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Partner.objects.all()
    serializer_class = PartnerSerializer


class VehicleViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Vehicle.objects.order_by('id')
    serializer_class = VehicleSerializer


class DriverViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Driver.objects.order_by('id')
    serializer_class = DriverSerializer

    def get_serializer_class(self):
        if self.action in {'list', 'retrieve'} and not user_has_permission(
            self.request.user,
            'partner.change_driver',
        ):
            return DriverLookupSerializer
        return super().get_serializer_class()


class EscortViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Escort.objects.order_by('id')
    serializer_class = EscortSerializer

    def get_serializer_class(self):
        if self.action in {'list', 'retrieve'} and not user_has_permission(
            self.request.user,
            'partner.change_escort',
        ):
            return EscortLookupSerializer
        return super().get_serializer_class()


class SiteViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Site.objects.order_by('id')
    serializer_class = SiteSerializer
