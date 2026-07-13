from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers, filters
from .models import WeighingTrip, WeighingRecord


class WeighingRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeighingRecord
        fields = '__all__'
        read_only_fields = ['operator', 'created_at']


class WeighingTripSerializer(serializers.ModelSerializer):
    records = WeighingRecordSerializer(many=True, read_only=True)

    class Meta:
        model = WeighingTrip
        fields = '__all__'


class WeighingTripViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = WeighingTrip.objects.all()
    serializer_class = WeighingTripSerializer


class WeighingRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = WeighingRecord.objects.all()
    serializer_class = WeighingRecordSerializer

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user.username)

    def perform_update(self, serializer):
        serializer.save(operator=self.request.user.username)
