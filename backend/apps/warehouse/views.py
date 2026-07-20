from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.api_utils import generate_business_no
from apps.common.permissions import RolePermission

from .models import (
    InTransitInventory,
    InventoryAdjustment,
    PhysicalInventory,
    QualityPendingInventory,
    VirtualToPhysicalTransfer,
    VirtualWarehouse,
    Warehouse,
)


class ProtectedMutationSerializerMixin:
    protected_update_fields = set()
    immutable_update_fields = set()
    server_default_fields = {'status'}

    def validate(self, attrs):
        supplied = set(getattr(self, 'initial_data', {}))
        if self.instance is not None:
            blocked = supplied & self.protected_update_fields
            for field in supplied & self.immutable_update_fields:
                incoming = attrs.get(field, serializers.empty)
                if incoming is serializers.empty:
                    blocked.add(field)
                    continue
                model_field = self.Meta.model._meta.get_field(field)
                current = getattr(self.instance, model_field.attname)
                if hasattr(incoming, 'pk'):
                    incoming = incoming.pk
                if incoming != current:
                    blocked.add(field)
            if blocked:
                raise serializers.ValidationError({
                    field: '该字段创建后不能通过通用更新修改。'
                    if field in self.immutable_update_fields
                    else '该字段只能通过库存动作接口修改。'
                    for field in sorted(blocked)
                })
        else:
            blocked = supplied & self.server_default_fields
            if blocked:
                raise serializers.ValidationError({
                    field: '创建时由服务端设置默认值。'
                    for field in sorted(blocked)
                })
        return super().validate(attrs)


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = '__all__'


class VirtualWarehouseSerializer(ProtectedMutationSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    protected_update_fields = {'quantity', 'unit_price', 'total_amount', 'status'}
    immutable_update_fields = {'project', 'product_name', 'warehouse_name'}
    server_default_fields = {'status', 'total_amount'}

    class Meta:
        model = VirtualWarehouse
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class InTransitInventorySerializer(ProtectedMutationSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    protected_update_fields = {'quantity', 'status', 'actual_arrival_date'}
    immutable_update_fields = {'project', 'product_name'}

    class Meta:
        model = InTransitInventory
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class QualityPendingInventorySerializer(ProtectedMutationSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    protected_update_fields = {
        'quantity', 'status', 'sample_no', 'submit_date', 'report_date', 'result',
    }
    immutable_update_fields = {'project', 'product_name', 'warehouse_name'}
    server_default_fields = {'status', 'sample_no', 'submit_date', 'report_date', 'result'}

    class Meta:
        model = QualityPendingInventory
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class PhysicalInventorySerializer(ProtectedMutationSerializerMixin, serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    protected_update_fields = {
        'quantity', 'unit_price', 'total_amount', 'status', 'locked_for_sale',
        'locked_qty', 'locked_customer',
    }
    immutable_update_fields = {'project', 'warehouse', 'product_name'}
    server_default_fields = {
        'status', 'total_amount', 'locked_for_sale', 'locked_qty', 'locked_customer',
    }

    class Meta:
        model = PhysicalInventory
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class VirtualToPhysicalTransferSerializer(serializers.ModelSerializer):
    target_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.filter(is_active=True),
        write_only=True,
    )
    project_no = serializers.CharField(source='virtual.project.project_no', read_only=True)
    product_name = serializers.CharField(source='virtual.product_name', read_only=True)
    remaining_virtual_quantity = serializers.DecimalField(
        source='virtual.quantity',
        max_digits=10,
        decimal_places=3,
        read_only=True,
    )
    warehouse_name = serializers.CharField(source='physical.warehouse.name', read_only=True)

    class Meta:
        model = VirtualToPhysicalTransfer
        fields = [
            'id', 'transfer_no', 'virtual', 'physical', 'target_warehouse',
            'project_no', 'product_name', 'warehouse_name',
            'remaining_virtual_quantity', 'transfer_quantity', 'transfer_date',
            'operator', 'remark', 'created_at',
        ]
        read_only_fields = [
            'id', 'transfer_no', 'physical', 'transfer_date', 'operator', 'created_at',
        ]

    def create(self, validated_data):
        validated_data.pop('target_warehouse', None)
        return super().create(validated_data)


class InventoryAdjustmentSerializer(ProtectedMutationSerializerMixin, serializers.ModelSerializer):
    protected_update_fields = {
        'target_id', 'project', 'product_name', 'inventory_type', 'adjustment_type',
        'before_quantity', 'adjustment_quantity', 'after_quantity', 'status',
    }
    target_label = serializers.SerializerMethodField()

    class Meta:
        model = InventoryAdjustment
        fields = '__all__'
        read_only_fields = [
            'adjustment_no', 'project', 'product_name', 'before_quantity', 'after_quantity', 'status',
            'operator', 'approver', 'approved_at', 'history', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'adjustment_quantity': {'min_value': Decimal('0.001')},
        }

    @staticmethod
    def _target_model(inventory_type):
        return {
            'virtual': VirtualWarehouse,
            'in_transit': InTransitInventory,
            'quality_pending': QualityPendingInventory,
            'physical': PhysicalInventory,
        }.get(inventory_type)

    def get_target_label(self, obj):
        model = self._target_model(obj.inventory_type)
        target = model.objects.filter(pk=obj.target_id).first() if model and obj.target_id else None
        if not target:
            return ''
        return f'{target.project.project_no} - {target.product_name} - {target.quantity}吨'

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is not None:
            return attrs

        inventory_type = attrs.get('inventory_type')
        target_id = attrs.get('target_id')
        model = self._target_model(inventory_type)
        if not model or not target_id:
            raise serializers.ValidationError({'target_id': '必须选择具体的目标库存记录。'})
        target = model.objects.filter(pk=target_id).select_related('project').first()
        if not target:
            raise serializers.ValidationError({'target_id': '目标库存记录不存在。'})

        adjustment_type = attrs.get('adjustment_type')
        if adjustment_type not in {'increase', 'decrease', 'damage'}:
            raise serializers.ValidationError({
                'adjustment_type': '当前调整单只支持盘盈、盘亏和损耗；锁定、解锁及转仓请使用对应动作接口。'
            })
        quantity = attrs.get('adjustment_quantity') or Decimal('0')
        before = target.quantity
        after = before + quantity if adjustment_type == 'increase' else before - quantity
        if after < 0:
            raise serializers.ValidationError({'adjustment_quantity': '调整数量超过当前库存。'})

        attrs.update(
            project=target.project,
            product_name=target.product_name,
            before_quantity=before,
            after_quantity=after,
        )
        return attrs


class LockedActionMixin:
    def get_locked_object(self, pk):
        queryset = self.filter_queryset(self.get_queryset()).select_for_update()
        obj = get_object_or_404(queryset, pk=pk)
        self.check_object_permissions(self.request, obj)
        return obj

    def run_action(self, obj, callback, message):
        try:
            result = callback()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        obj.refresh_from_db()
        payload = {'message': message, 'record': self.get_serializer(obj).data}
        if result is not None and hasattr(result, 'pk'):
            payload['result_id'] = result.pk
        return Response(payload)


class NoInventoryDestroyMixin:
    """库存及调整单是审计记录，不允许通用 DELETE 物理删除。"""

    def destroy(self, request, *args, **kwargs):
        return Response(
            {'detail': '库存记录不能通过通用 DELETE 删除，请使用对应业务动作。'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class WarehouseListFilterMixin:
    project_filter = 'project_id'
    status_filter = 'status'
    search_fields = ()

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if self.project_filter and params.get('project'):
            queryset = queryset.filter(**{self.project_filter: params['project']})
        if self.status_filter and params.get('status'):
            queryset = queryset.filter(**{self.status_filter: params['status']})
        search = params.get('search', '').strip()
        if search and self.search_fields:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f'{field}__icontains': search})
            queryset = queryset.filter(query)
        return queryset


class WarehouseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('is_active') in {'true', 'false'}:
            queryset = queryset.filter(is_active=params['is_active'] == 'true')
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(location__icontains=search)
                | Q(contact__icontains=search)
            )
        return queryset

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        warehouse = Warehouse.objects.select_for_update().get(pk=instance.pk)
        if PhysicalInventory.objects.filter(warehouse=warehouse).exists():
            return Response(
                {
                    'detail': (
                        '该仓库仍被实物库存引用，不能删除；'
                        '请停用仓库或先处理关联库存。'
                    ),
                },
                status=status.HTTP_409_CONFLICT,
            )
        self.perform_destroy(warehouse)
        return Response(status=status.HTTP_204_NO_CONTENT)


class VirtualWarehouseViewSet(
    NoInventoryDestroyMixin, WarehouseListFilterMixin, LockedActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = VirtualWarehouse.objects.select_related('project').all()
    serializer_class = VirtualWarehouseSerializer
    search_fields = ('project__project_no', 'project__project_name', 'product_name', 'warehouse_name')

    def perform_create(self, serializer):
        quantity = serializer.validated_data['quantity']
        unit_price = serializer.validated_data.get('unit_price')
        serializer.save(total_amount=quantity * unit_price if unit_price is not None else None)

    @action(detail=True, methods=['post'], url_path='arrive-unload')
    @transaction.atomic
    def arrive_unload(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.arrive_unload, '已转为到站待卸')

    @action(detail=True, methods=['post'], url_path='start-unload')
    @transaction.atomic
    def start_unload(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.start_unload, '已开始卸货')

    @action(detail=True, methods=['post'], url_path='submit-quality')
    @transaction.atomic
    def submit_quality(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.submit_quality, '已转为待检库存')

    @action(detail=True, methods=['post'], url_path='finish-settlement')
    @transaction.atomic
    def finish_settlement(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.finish_settlement, '已转为待结算')

    @action(detail=True, methods=['post'], url_path='mark-transferable')
    @transaction.atomic
    def mark_transferable(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.mark_transferable, '已确认可转实仓')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def clear(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.clear, '虚拟库存已结清')


class InTransitInventoryViewSet(
    NoInventoryDestroyMixin, WarehouseListFilterMixin, LockedActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = InTransitInventory.objects.select_related('project').all()
    serializer_class = InTransitInventorySerializer
    search_fields = (
        'project__project_no', 'project__project_name', 'product_name',
        'vehicle_plate', 'origin', 'destination',
    )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def arrive(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.arrive_at_station, '已确认到站')

    @action(detail=True, methods=['post'], url_path='finish-unloading')
    @transaction.atomic
    def finish_unloading(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.finish_unloading, '已确认卸货完成')


class QualityPendingInventoryViewSet(
    NoInventoryDestroyMixin, WarehouseListFilterMixin, LockedActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = QualityPendingInventory.objects.select_related('project').all()
    serializer_class = QualityPendingInventorySerializer
    search_fields = ('project__project_no', 'project__project_name', 'product_name', 'sample_no', 'result')

    @action(detail=True, methods=['post'], url_path='mark-sampled')
    @transaction.atomic
    def mark_sampled(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.mark_sampled(request.data.get('sample_no')),
            '取样已登记',
        )

    @action(detail=True, methods=['post'], url_path='start-testing')
    @transaction.atomic
    def start_testing(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(stock, stock.start_testing, '已开始检测')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def qualify(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.qualify(request.data.get('result', '')),
            '已判定合格',
        )

    @action(detail=True, methods=['post'], url_path='reject-quality')
    @transaction.atomic
    def reject_quality(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.reject_quality(request.data.get('result')),
            '已判定不合格',
        )

    @action(detail=True, methods=['post'], url_path='transfer-to-physical')
    @transaction.atomic
    def transfer_to_physical(self, request, pk=None):
        stock = self.get_locked_object(pk)
        warehouse_id = request.data.get('warehouse_id')
        warehouse = Warehouse.objects.filter(pk=warehouse_id, is_active=True).first() if warehouse_id else None
        if warehouse_id and not warehouse:
            return Response({'warehouse_id': ['目标仓库不存在或未启用。']}, status=status.HTTP_400_BAD_REQUEST)
        return self.run_action(
            stock,
            lambda: stock.transfer_to_physical(warehouse),
            '已转入实物库存',
        )


class PhysicalInventoryViewSet(
    NoInventoryDestroyMixin, WarehouseListFilterMixin, LockedActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = PhysicalInventory.objects.select_related('project', 'warehouse').all()
    serializer_class = PhysicalInventorySerializer
    search_fields = (
        'project__project_no', 'project__project_name', 'product_name',
        'warehouse__name', 'location', 'locked_customer',
    )

    def perform_create(self, serializer):
        quantity = serializer.validated_data['quantity']
        unit_price = serializer.validated_data.get('unit_price')
        serializer.save(total_amount=quantity * unit_price if unit_price is not None else None)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def lock(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.lock_for_sale(request.data.get('quantity'), request.data.get('customer_name', '')),
            '库存已锁定',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def unlock(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.unlock_for_sale(request.data.get('quantity')),
            '库存已解锁',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def deliver(self, request, pk=None):
        stock = self.get_locked_object(pk)
        return self.run_action(
            stock,
            lambda: stock.deliver(request.data.get('quantity')),
            '库存已出库',
        )


class VirtualToPhysicalTransferViewSet(
    WarehouseListFilterMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [RolePermission]
    queryset = VirtualToPhysicalTransfer.objects.select_related(
        'virtual__project', 'physical__warehouse',
    ).all()
    serializer_class = VirtualToPhysicalTransferSerializer
    project_filter = 'virtual__project_id'
    status_filter = None
    search_fields = (
        'transfer_no', 'virtual__project__project_no', 'virtual__product_name',
        'physical__warehouse__name', 'operator',
    )

    @transaction.atomic
    def perform_create(self, serializer):
        virtual_id = serializer.validated_data['virtual'].pk
        virtual = VirtualWarehouse.objects.select_for_update().get(pk=virtual_id)
        warehouse = serializer.validated_data['target_warehouse']
        quantity = serializer.validated_data['transfer_quantity']
        if virtual.status != 'transferable':
            raise serializers.ValidationError({'virtual': '只有可转实仓状态的虚拟库存才能转移。'})
        if quantity <= 0 or quantity > virtual.quantity:
            raise serializers.ValidationError({'transfer_quantity': '转移数量必须大于0且不超过虚拟库存。'})

        physical, _ = PhysicalInventory.objects.select_for_update().get_or_create(
            project=virtual.project,
            warehouse=warehouse,
            product_name=virtual.product_name,
            status='available',
            defaults={
                'quantity': Decimal('0'),
                'unit_price': virtual.unit_price,
                'storage_date': timezone.localdate(),
            },
        )
        virtual.quantity -= quantity
        if virtual.quantity == 0:
            virtual.status = 'transferred'
        virtual.save(update_fields=['quantity', 'status', 'updated_at'])
        physical.quantity += quantity
        if physical.unit_price is not None:
            physical.total_amount = physical.quantity * physical.unit_price
        physical.save(update_fields=['quantity', 'total_amount', 'updated_at'])
        serializer.save(
            transfer_no=generate_business_no('V2P'),
            virtual=virtual,
            physical=physical,
            transfer_date=timezone.localdate(),
            operator=self.request.user.username,
        )


class InventoryAdjustmentViewSet(
    NoInventoryDestroyMixin, WarehouseListFilterMixin, LockedActionMixin,
    viewsets.ModelViewSet,
):
    permission_classes = [RolePermission]
    queryset = InventoryAdjustment.objects.select_related('project').all()
    serializer_class = InventoryAdjustmentSerializer
    search_fields = ('adjustment_no', 'project__project_no', 'project__project_name', 'product_name', 'operator')

    def perform_create(self, serializer):
        serializer.save(
            adjustment_no=generate_business_no('ADJ'),
            operator=self.request.user.username,
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def submit(self, request, pk=None):
        adjustment = self.get_locked_object(pk)
        return self.run_action(adjustment, adjustment.submit_for_approval, '库存调整已提交审批')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def approve(self, request, pk=None):
        adjustment = self.get_locked_object(pk)
        return self.run_action(
            adjustment,
            lambda: adjustment.approve(request.user.username),
            '库存调整已审批',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def reject(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'reason': ['驳回时必须填写原因。']}, status=status.HTTP_400_BAD_REQUEST)
        adjustment = self.get_locked_object(pk)
        return self.run_action(
            adjustment,
            lambda: adjustment.reject(request.user.username, reason),
            '库存调整已驳回',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def execute(self, request, pk=None):
        adjustment = self.get_locked_object(pk)
        return self.run_action(
            adjustment,
            lambda: adjustment.execute(request.user.username),
            '库存调整已执行',
        )
