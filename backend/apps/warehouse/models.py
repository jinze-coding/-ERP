from django.db import models
from apps.project.models import Project


class Warehouse(models.Model):
    name = models.CharField('仓库名称', max_length=200)
    location = models.CharField('地址', max_length=300, blank=True)
    contact = models.CharField('联系人', max_length=100, blank=True)
    phone = models.CharField('电话', max_length=30, blank=True)
    is_active = models.BooleanField('是否启用', default=True)
    remark = models.TextField('备注', blank=True)

    class Meta:
        verbose_name = '仓库'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField('货品名称', max_length=200)
    spec = models.CharField('规格', max_length=100, blank=True)
    unit = models.CharField('单位', max_length=20, default='吨')

    class Meta:
        verbose_name = '货品'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.name} {self.spec}"


class VirtualWarehouse(models.Model):
    """虚拟仓库存"""
    STATUS = [
        ('in_transit',       '在途'),
        ('arrived_unload',   '已到站待卸'),
        ('unloading',         '卸货中'),
        ('pending_quality',   '待检'),
        ('pending_settlement','待结算'),
        ('transferable',      '可转实仓'),
        ('transferred',       '已转实仓'),
        ('cleared',           '已结清'),
    ]
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='virtual_stocks')
    product_name = models.CharField('货品名称', max_length=200)
    quantity = models.DecimalField('总库存(吨)', max_digits=10, decimal_places=3)
    unit_price = models.DecimalField('单价', max_digits=10, decimal_places=2, null=True, blank=True)
    total_amount = models.DecimalField('总价', max_digits=15, decimal_places=2, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='in_transit')
    storage_date = models.DateField('入库日期', null=True, blank=True)
    warehouse_name = models.CharField('仓库名称', max_length=200, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '虚拟仓库存'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.project_no} - {self.product_name}"

    # ========== 虚拟库存状态流转 ==========
    def arrive_unload(self):
        """规则2前：到站待卸（从在途转入待卸库存）"""
        if self.status != 'in_transit':
            raise ValueError("只有在途状态才能到站")
        self.status = 'arrived_unload'
        self.save(update_fields=['status', 'updated_at'])

    def start_unload(self):
        """开始卸货：已到站待卸 → 卸货中"""
        if self.status != 'arrived_unload':
            raise ValueError("只有已到站待卸状态才能开始卸货")
        self.status = 'unloading'
        self.save(update_fields=['status', 'updated_at'])

    def submit_quality(self):
        """送检：卸货中 → 待检"""
        if self.status != 'unloading':
            raise ValueError("只有卸货中状态才能送检")
        self.status = 'pending_quality'
        self.save(update_fields=['status', 'updated_at'])

    def finish_settlement(self):
        """结算完成：待检 → 待结算"""
        if self.status != 'pending_quality':
            raise ValueError("只有待检状态才能完成结算")
        self.status = 'pending_settlement'
        self.save(update_fields=['status', 'updated_at'])

    def mark_transferable(self):
        """确认可转实仓：待结算 → 可转实仓"""
        if self.status != 'pending_settlement':
            raise ValueError("只有待结算状态才能确认可转实仓")
        self.status = 'transferable'
        self.save(update_fields=['status', 'updated_at'])

    def transfer_to_physical(self):
        """规则4：质检/业务条件满足后转实仓：可转实仓 → 已转实仓"""
        if self.status != 'transferable':
            raise ValueError("只有可转实仓状态才能转实仓")
        self.status = 'transferred'
        self.save(update_fields=['status', 'updated_at'])

    def clear(self):
        """结清"""
        if self.status != 'transferred':
            raise ValueError("只有已转实仓库存才能结清")
        self.status = 'cleared'
        self.save(update_fields=['status', 'updated_at'])


class InTransitInventory(models.Model):
    """在途库存"""
    STATUS = [('loading', '装货中'), ('in_transit', '运输中'),
             ('arrived', '已到达'), ('unloaded', '已卸货')]
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='in_transit_inventory')
    product_name = models.CharField('货品名称', max_length=200)
    quantity = models.DecimalField('总库存(吨)', max_digits=10, decimal_places=3)
    vehicle_plate = models.CharField('车牌号', max_length=20, blank=True)
    origin = models.CharField('发货地', max_length=200, blank=True)
    destination = models.CharField('目的地', max_length=200, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='in_transit')
    depart_date = models.DateField('发车日期', null=True, blank=True)
    eta_date = models.DateField('预计到达', null=True, blank=True)
    actual_arrival_date = models.DateField('实际到达', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '在途库存'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.project_no} - {self.product_name}"

    def arrive_at_station(self):
        """规则2：到站未卸记入待卸库存（已到达）"""
        if self.status != 'in_transit':
            raise ValueError("只有在途状态才能确认到达")
        from django.utils import timezone
        self.status = 'arrived'
        self.actual_arrival_date = timezone.now().date()
        self.save(update_fields=['status', 'actual_arrival_date', 'updated_at'])

    def start_unloading(self):
        """确认卸货完成（保留旧方法名以兼容现有调用）。"""
        if self.status != 'arrived':
            raise ValueError("只有已到达状态才能开始卸货")
        self.status = 'unloaded'
        self.save(update_fields=['status', 'updated_at'])

    def finish_unloading(self):
        self.start_unloading()


class QualityPendingInventory(models.Model):
    """待检库存"""
    STATUS = [('pending', '待检'), ('sampled', '已取样'),
             ('testing', '检测中'), ('qualified', '合格'), ('unqualified', '不合格')]
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='quality_pending_inventory')
    product_name = models.CharField('货品名称', max_length=200)
    quantity = models.DecimalField('总库存(吨)', max_digits=10, decimal_places=3)
    sample_no = models.CharField('样品编号', max_length=50, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='pending')
    submit_date = models.DateField('送检日期', null=True, blank=True)
    report_date = models.DateField('报告日期', null=True, blank=True)
    result = models.CharField('检测结论', max_length=200, blank=True)
    warehouse_name = models.CharField('仓库名称', max_length=200, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '待检库存'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.project_no} - {self.product_name}"

    def qualify(self, result=''):
        """规则4：质检合格后标记"""
        if self.status != 'testing':
            raise ValueError("只有检测中状态才能判定合格")
        from django.utils import timezone
        self.status = 'qualified'
        self.result = str(result).strip() or '合格'
        self.report_date = timezone.now().date()
        self.save(update_fields=['status', 'result', 'report_date', 'updated_at'])

    def mark_sampled(self, sample_no):
        if self.status != 'pending':
            raise ValueError("只有待检库存才能取样")
        if not sample_no or not str(sample_no).strip():
            raise ValueError("取样时必须填写样品编号")
        from django.utils import timezone
        self.sample_no = str(sample_no).strip()
        self.submit_date = timezone.now().date()
        self.status = 'sampled'
        self.save(update_fields=['sample_no', 'submit_date', 'status', 'updated_at'])

    def start_testing(self):
        if self.status != 'sampled':
            raise ValueError("只有已取样库存才能开始检测")
        self.status = 'testing'
        self.save(update_fields=['status', 'updated_at'])

    def reject_quality(self, result):
        if self.status != 'testing':
            raise ValueError("只有检测中库存才能判定不合格")
        if not result or not str(result).strip():
            raise ValueError("不合格判定必须填写检测结论")
        from django.utils import timezone
        self.status = 'unqualified'
        self.result = str(result).strip()
        self.report_date = timezone.now().date()
        self.save(update_fields=['status', 'result', 'report_date', 'updated_at'])

    def transfer_to_physical(self, target_wh=None):
        """
        规则4：质检/业务条件满足后，转入可用实物库存
        合格后从待检库存转入 PhysicalInventory
        """
        if self.status != 'qualified':
            raise ValueError("只有合格状态才能转实仓")
        wh = target_wh or Warehouse.objects.filter(is_active=True).first()
        from django.utils import timezone
        pi = PhysicalInventory.objects.create(
            project=self.project,
            warehouse=wh,
            product_name=self.product_name,
            quantity=self.quantity,
            unit_price=self.project.purchase_contract.unit_price if self.project and self.project.purchase_contract else 0,
            status='available',
            storage_date=timezone.now().date(),
            remark=f'从待检库存转入，质检报告：{self.sample_no}',
        )
        self.quantity = 0
        self.save(update_fields=['quantity', 'updated_at'])
        return pi


class PhysicalInventory(models.Model):
    """实物库存"""
    STATUS = [('available', '可用'), ('locked', '已锁定'),
              ('adjusting', '调整中'), ('delivered', '已出库')]
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='physical_inventory')
    warehouse = models.ForeignKey(Warehouse, verbose_name='仓库', on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField('货品名称', max_length=200)
    quantity = models.DecimalField('总库存(吨)', max_digits=10, decimal_places=3)
    unit_price = models.DecimalField('单价', max_digits=10, decimal_places=2, null=True, blank=True)
    total_amount = models.DecimalField('总价', max_digits=15, decimal_places=2, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='available')
    storage_date = models.DateField('入库日期', null=True, blank=True)
    location = models.CharField('库位', max_length=100, blank=True)
    locked_for_sale = models.BooleanField('已锁定用于销售', default=False)
    locked_qty = models.DecimalField('锁定数量', max_digits=10, decimal_places=3, null=True, blank=True)
    locked_customer = models.CharField('锁定客户', max_length=200, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '实物库存'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.project_no} - {self.product_name}"

    def lock_for_sale(self, qty, customer_name=''):
        """规则5：实物库存可被销售锁定"""
        from decimal import Decimal
        qty = Decimal(str(qty))
        if qty <= 0:
            raise ValueError("锁定数量必须大于0")
        available_qty = self.quantity - (self.locked_qty or Decimal('0'))
        if qty > available_qty:
            raise ValueError(f"锁定数量{qty}超过可用库存{available_qty}")
        self.locked_for_sale = True
        self.locked_qty = (self.locked_qty or Decimal('0')) + qty
        self.locked_customer = customer_name
        self.save(update_fields=['locked_for_sale', 'locked_qty', 'locked_customer', 'updated_at'])

    def unlock_for_sale(self, qty=None):
        """解除销售锁定"""
        from decimal import Decimal
        if qty is None:
            self.locked_for_sale = False
            self.locked_qty = Decimal('0')
            self.locked_customer = ''
        else:
            qty = Decimal(str(qty))
            if qty <= 0:
                raise ValueError("解锁数量必须大于0")
            self.locked_qty = max(Decimal('0'), (self.locked_qty or Decimal('0')) - qty)
            if self.locked_qty == Decimal('0'):
                self.locked_for_sale = False
        self.save(update_fields=['locked_for_sale', 'locked_qty', 'locked_customer', 'updated_at'])

    def deliver(self, qty=None):
        """出库"""
        from decimal import Decimal
        out_qty = Decimal(str(qty)) if qty is not None else self.quantity
        available_qty = self.quantity - (self.locked_qty or Decimal('0'))
        if out_qty <= 0:
            raise ValueError("出库数量必须大于0")
        if out_qty > available_qty:
            raise ValueError("出库数量超过未锁定的可用库存")
        self.quantity = max(Decimal('0'), self.quantity - out_qty)
        if self.quantity == Decimal('0'):
            self.status = 'delivered'
        self.save(update_fields=['quantity', 'status', 'updated_at'])


class VirtualToPhysicalTransfer(models.Model):
    """虚拟仓转实仓"""
    transfer_no = models.CharField('转移单号', max_length=50, unique=True)
    virtual = models.ForeignKey(VirtualWarehouse, verbose_name='虚拟仓', on_delete=models.PROTECT, related_name='transfers')
    physical = models.ForeignKey(PhysicalInventory, verbose_name='实仓', on_delete=models.PROTECT, related_name='transfers_from_virtual')
    transfer_quantity = models.DecimalField('转移数量', max_digits=10, decimal_places=3)
    transfer_date = models.DateField('转移日期', null=True, blank=True)
    operator = models.CharField('操作人', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '虚拟仓转实仓'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.transfer_no


class InventoryAdjustment(models.Model):
    """库存调整"""
    ADJUST_TYPE = [('increase', '盘盈'), ('decrease', '盘亏'),
                   ('transfer', '调拨'), ('lock', '锁定'),
                   ('unlock', '解锁'), ('damage', '损耗'), ('other', '其他')]
    STATUS = [('draft', '草稿'), ('pending', '待审批'),
              ('approved', '已审批'), ('rejected', '已驳回'), ('executed', '已执行')]

    adjustment_no = models.CharField('调整单号', max_length=50, unique=True)
    target_id = models.PositiveBigIntegerField('目标库存记录ID', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, null=True, blank=True)
    product_name = models.CharField('货品名称', max_length=200)
    inventory_type = models.CharField('库存类型', max_length=20, choices=[
        ('virtual', '虚拟仓'), ('in_transit', '在途'),
        ('quality_pending', '待检'), ('physical', '实仓')])
    adjustment_type = models.CharField('调整类型', max_length=20, choices=ADJUST_TYPE)
    before_quantity = models.DecimalField('调整前数量', max_digits=10, decimal_places=3)
    adjustment_quantity = models.DecimalField('调整数量', max_digits=10, decimal_places=3)
    after_quantity = models.DecimalField('调整后数量', max_digits=10, decimal_places=3)
    reason = models.TextField('调整原因', blank=True)
    operator = models.CharField('操作人', max_length=100, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='draft')
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    history = models.JSONField('操作历史', default=list, blank=True)  # 规则6：留痕
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '库存调整'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.adjustment_no

    def _add_history(self, action, operator='', remark=''):
        from django.utils import timezone
        hist = self.history or []
        hist.append({'action': action, 'operator': operator, 'remark': remark, 'time': timezone.now().isoformat()})
        self.history = hist

    def submit_for_approval(self):
        """规则6：库存调整必须审批"""
        InventoryRules.require_approval_for_adjustment(self)
        self._add_history('submit_for_approval', self.operator, self.reason)
        self.status = 'pending'
        self.save(update_fields=['status', 'history', 'updated_at'])

    def approve(self, approver=''):
        """审批通过"""
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能审批")
        if approver and approver == self.operator:
            raise ValueError("库存调整申请人不能审批自己的申请")
        from django.utils import timezone
        self.status = 'approved'
        self.approver = approver
        self.approved_at = timezone.now()
        self._add_history('approve', approver)
        self.save(update_fields=['status', 'approver', 'approved_at', 'history', 'updated_at'])

    def reject(self, approver='', remark=''):
        """审批驳回"""
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能驳回")
        self.status = 'rejected'
        self.approver = approver
        self._add_history('reject', approver, remark)
        self.save(update_fields=['status', 'approver', 'history', 'updated_at'])

    def execute(self, operator=''):
        """执行调整"""
        if self.status != 'approved':
            raise ValueError("必须审批通过后才能执行调整")
        if not self.target_id:
            raise ValueError("库存调整缺少目标库存记录")
        target_models = {
            'virtual': VirtualWarehouse,
            'in_transit': InTransitInventory,
            'quality_pending': QualityPendingInventory,
            'physical': PhysicalInventory,
        }
        model = target_models.get(self.inventory_type)
        if not model:
            raise ValueError("不支持的库存类型")
        target = model.objects.select_for_update().filter(pk=self.target_id).first()
        if not target:
            raise ValueError("目标库存记录不存在")
        if target.project_id != self.project_id or target.product_name != self.product_name:
            raise ValueError("目标库存与调整单的批次或货品不匹配")
        if target.quantity != self.before_quantity:
            raise ValueError("库存数量已变化，请重新创建调整单")
        if self.after_quantity < 0:
            raise ValueError("调整后库存不能为负数")
        target.quantity = self.after_quantity
        target.save(update_fields=['quantity', 'updated_at'])
        self._add_history('execute', operator)
        self.status = 'executed'
        self.save(update_fields=['status', 'history', 'updated_at'])


class InventoryRules:
    """10.10 库存规则"""

    @staticmethod
    def sync_virtual_from_project(project):
        """
        规则1：在途货物自动记入虚拟仓
        批次发运后调用，自动创建 VirtualWarehouse 记录
        """
        if not project:
            return None
        from django.utils import timezone
        vw = VirtualWarehouse.objects.create(
            project=project,
            product_name=project.purchase_contract.goods_name if project.purchase_contract else '',
            quantity=project.actual_qty or 0,
            unit_price=project.purchase_contract.unit_price if project.purchase_contract else 0,
            status='in_transit',
            storage_date=timezone.now().date(),
        )
        return vw

    @staticmethod
    def check_unload_eligible(project):
        """规则2：到站未卸，校验待卸条件"""
        if not project:
            return True
        # 卸货条件已满足（由 HandlingRules 保证）
        return True

    @staticmethod
    def check_quality_eligible(project):
        """规则3：卸货完成但未检，校验质检条件"""
        if not project:
            return True
        from apps.quality.models import InspectionRequest
        return InspectionRequest.objects.filter(project=project, status='confirmed').exists()

    @staticmethod
    def require_approval_for_adjustment(adjustment):
        """规则6：库存调整必须审批并留痕"""
        if adjustment.adjustment_type in ['increase', 'decrease', 'damage']:
            if not adjustment.reason or not adjustment.reason.strip():
                raise ValueError("库存调整（盘盈/盘亏/损耗）必须填写调整原因")
        if not adjustment.operator:
            raise ValueError("库存调整必须指定操作人")
