from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import ArrivalNotice, UnloadingCondition, LoadingPlan, UnloadingPlan, GoodsReceipt


class ArrivalNoticeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArrivalNotice
        fields = '__all__'


class UnloadingConditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnloadingCondition
        fields = '__all__'


class LoadingPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoadingPlan
        fields = '__all__'


class UnloadingPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnloadingPlan
        fields = '__all__'


class GoodsReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceipt
        fields = '__all__'


class ArrivalNoticeViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ArrivalNotice.objects.all()
    serializer_class = ArrivalNoticeSerializer


class UnloadingConditionViewSet(viewsets.ModelViewSet):
    queryset = UnloadingCondition.objects.all()
    serializer_class = UnloadingConditionSerializer


class LoadingPlanViewSet(viewsets.ModelViewSet):
    queryset = LoadingPlan.objects.all()
    serializer_class = LoadingPlanSerializer


class UnloadingPlanViewSet(viewsets.ModelViewSet):
    queryset = UnloadingPlan.objects.all()
    serializer_class = UnloadingPlanSerializer


class GoodsReceiptViewSet(viewsets.ModelViewSet):
    queryset = GoodsReceipt.objects.all()
    serializer_class = GoodsReceiptSerializer
