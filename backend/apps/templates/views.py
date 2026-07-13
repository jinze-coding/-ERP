from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import viewsets, serializers
from .models import TaxRateTemplate, QualityTemplate, RewardPunishmentTemplate, SettlementTemplate


class TaxRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxRateTemplate
        fields = '__all__'


class QualityTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = QualityTemplate
        fields = '__all__'


class RewardPunishmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = RewardPunishmentTemplate
        fields = '__all__'


class SettlementTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SettlementTemplate
        fields = '__all__'


class TaxRateViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = TaxRateTemplate.objects.all()
    serializer_class = TaxRateSerializer


class QualityTemplateViewSet(viewsets.ModelViewSet):
    queryset = QualityTemplate.objects.all()
    serializer_class = QualityTemplateSerializer


class RewardPunishmentViewSet(viewsets.ModelViewSet):
    queryset = RewardPunishmentTemplate.objects.all()
    serializer_class = RewardPunishmentSerializer


class SettlementTemplateViewSet(viewsets.ModelViewSet):
    queryset = SettlementTemplate.objects.all()
    serializer_class = SettlementTemplateSerializer
