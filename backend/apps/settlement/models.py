from django.db import models
from apps.common.api_utils import generate_business_no
from apps.project.models import Project
from apps.contract.models import Contract


class PurchaseSettlement(models.Model):
    STATUS = [
        ('draft', '草稿'),
        ('pending', '待审批'),
        ('approved', '审批通过'),
        ('in_effect', '已生效'),
        ('partial', '部分收付'),
        ('settled', '已结清'),
        ('closed', '已关闭'),
    ]
    settlement_no = models.CharField('结算单号', max_length=50, unique=True)
    contract = models.ForeignKey(Contract, verbose_name='采购合同', on_delete=models.PROTECT, related_name='purchase_settlements', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='purchase_settlements', null=True, blank=True)
    supplier_name = models.CharField('供应商', max_length=200)
    settlement_qty = models.DecimalField('结算净重(吨)', max_digits=10, decimal_places=3, null=True, blank=True,
        help_text='规则2/3：来自过磅汇总或手动输入')
    settlement_amount = models.DecimalField('结算金额', max_digits=15, decimal_places=2)
    tax_amount = models.DecimalField('税额', max_digits=12, decimal_places=2, default=0)
    surcharge = models.DecimalField('附加费', max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField('结算总额', max_digits=15, decimal_places=2)
    deduction_amount = models.DecimalField('扣款金额', max_digits=12, decimal_places=2, default=0)
    already_paid_amount = models.DecimalField('已付金额', max_digits=12, decimal_places=2, null=True, blank=True)
    tail_amount = models.DecimalField('尾款金额', max_digits=12, decimal_places=2, null=True, blank=True)
    final_amount = models.DecimalField('最终金额', max_digits=15, decimal_places=2)
    payment_status = models.CharField('付款状态', max_length=20, default='unpaid')
    status = models.CharField('状态', max_length=20, choices=STATUS, default='draft')
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    approval_remark = models.TextField('审批备注', blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '采购结算'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.settlement_no

    # ========== 结算状态流转 ==========
    def recalculate(self):
        """规则2/3：草稿状态可重新计算"""
        from core_rules import SettlementRules
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能重新计算")
        self.auto_fill_qty()
        SettlementRules.recalculate_purchase(self)
        self.save()

    def auto_fill_qty(self):
        """从项目过磅汇总自动填充结算净重"""
        if self.project and hasattr(self.project, 'actual_qty') and self.project.actual_qty:
            self.settlement_qty = self.project.actual_qty

    def submit(self):
        """提交审批：草稿 → 待审批"""
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能提交")
        self.status = 'pending'
        self.save(update_fields=['status', 'updated_at'])

    def approve(self, approver=''):
        """审批通过：待审批 → 审批通过 → 已生效"""
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能审批")
        self.status = 'approved'
        self.approver = approver
        from django.utils import timezone
        self.approved_at = timezone.now()
        self.save(update_fields=['status', 'approver', 'approved_at', 'updated_at'])
        # 审批通过即生效
        self.effect()

    def effect(self):
        """生效：审批通过 → 已生效"""
        if self.status not in ['pending', 'approved']:
            raise ValueError("当前状态不能生效")
        self.status = 'in_effect'
        self.save(update_fields=['status', 'updated_at'])

    def record_payment(self, paid_amount):
        """记录收款/付款：已生效 → 部分收付 / 已结清"""
        if self.status not in ['in_effect', 'partial']:
            raise ValueError("只有已生效状态才能记录收款")
        from decimal import Decimal
        paid = Decimal(str(paid_amount))
        current_paid = Decimal(str(self.already_paid_amount or 0))
        self.already_paid_amount = current_paid + paid
        # 判断是否结清
        final = Decimal(str(self.final_amount or 0))
        if self.already_paid_amount >= final:
            self.status = 'settled'
        else:
            self.status = 'partial'
        self.save(update_fields=['already_paid_amount', 'status', 'updated_at'])

    def settle(self):
        """手工结清：→ 已结清"""
        self.status = 'settled'
        self.save(update_fields=['status', 'updated_at'])

    def request_change(self, change_remark=''):
        """
        规则6：已生效结算单修改需走变更流程
        已生效 → 变更申请中（冻结原结算，生成新草稿）
        """
        if self.status not in ['in_effect', 'partial', 'settled']:
            raise ValueError("只有已生效/部分收付/已结清状态才能申请变更")
        if not change_remark or not change_remark.strip():
            raise ValueError("结算单变更必须填写原因")
        # 创建变更记录（克隆当前单据为草稿）
        new_settle = PurchaseSettlement.objects.create(
            settlement_no=generate_business_no('PSET-C'),
            contract=self.contract,
            project=self.project,
            supplier_name=self.supplier_name,
            settlement_qty=self.settlement_qty,
            settlement_amount=self.settlement_amount,
            tax_amount=self.tax_amount,
            surcharge=self.surcharge,
            total_amount=self.total_amount,
            deduction_amount=self.deduction_amount,
            already_paid_amount=self.already_paid_amount,
            tail_amount=self.tail_amount,
            final_amount=self.final_amount,
            payment_status=self.payment_status,
            remark=f"变更自 {self.settlement_no}，原因：{change_remark}",
            status='draft',
        )
        return new_settle

    def close(self):
        """关闭：草稿/已结清 → 已关闭"""
        if self.status not in ['draft', 'settled']:
            raise ValueError("只有草稿或已结清状态才能关闭")
        self.status = 'closed'
        self.save(update_fields=['status', 'updated_at'])


class SalesSettlement(models.Model):
    STATUS = [
        ('draft', '草稿'),
        ('pending', '待审批'),
        ('approved', '审批通过'),
        ('in_effect', '已生效'),
        ('partial', '部分收付'),
        ('settled', '已结清'),
        ('closed', '已关闭'),
    ]
    settlement_no = models.CharField('结算单号', max_length=50, unique=True)
    contract = models.ForeignKey(Contract, verbose_name='销售合同', on_delete=models.PROTECT, related_name='sales_settlements', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='sales_settlements', null=True, blank=True)
    customer_name = models.CharField('客户', max_length=200)
    settlement_qty = models.DecimalField('结算净重(吨)', max_digits=10, decimal_places=3, null=True, blank=True,
        help_text='规则3：来自过磅汇总或手动输入')
    settlement_amount = models.DecimalField('结算金额', max_digits=15, decimal_places=2)
    tax_amount = models.DecimalField('税额', max_digits=12, decimal_places=2, default=0)
    surcharge = models.DecimalField('附加费', max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField('结算总额', max_digits=15, decimal_places=2)
    deduction_amount = models.DecimalField('扣款金额', max_digits=12, decimal_places=2, default=0)
    already_paid_amount = models.DecimalField('已收金额', max_digits=12, decimal_places=2, null=True, blank=True)
    tail_amount = models.DecimalField('尾款金额', max_digits=12, decimal_places=2, null=True, blank=True)
    final_amount = models.DecimalField('最终金额', max_digits=15, decimal_places=2)
    payment_status = models.CharField('收款状态', max_length=20, default='unpaid')
    status = models.CharField('状态', max_length=20, choices=STATUS, default='draft')
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    approval_remark = models.TextField('审批备注', blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '销售结算'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.settlement_no

    # ========== 销售结算状态流转（与采购结算相同） ==========
    def recalculate(self):
        """规则3：草稿状态可重新计算"""
        from core_rules import SettlementRules
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能重新计算")
        self.auto_fill_qty()
        SettlementRules.recalculate_sale(self)
        self.save()

    def auto_fill_qty(self):
        """从项目过磅汇总自动填充结算净重"""
        if self.project and hasattr(self.project, 'actual_qty') and self.project.actual_qty:
            self.settlement_qty = self.project.actual_qty

    def submit(self):
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能提交")
        self.status = 'pending'
        self.save(update_fields=['status', 'updated_at'])

    def approve(self, approver=''):
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能审批")
        self.status = 'approved'
        self.approver = approver
        from django.utils import timezone
        self.approved_at = timezone.now()
        self.save(update_fields=['status', 'approver', 'approved_at', 'updated_at'])
        self.effect()

    def effect(self):
        if self.status not in ['pending', 'approved']:
            raise ValueError("当前状态不能生效")
        self.status = 'in_effect'
        self.save(update_fields=['status', 'updated_at'])

    def record_receipt(self, received_amount):
        if self.status not in ['in_effect', 'partial']:
            raise ValueError("只有已生效或部分收付状态才能记录收款")
        from decimal import Decimal
        received = Decimal(str(received_amount))
        if received <= 0:
            raise ValueError("收款金额必须大于0")
        current = Decimal(str(self.already_paid_amount or 0))
        self.already_paid_amount = current + received
        final = Decimal(str(self.final_amount or 0))
        if self.already_paid_amount >= final:
            self.status = 'settled'
        else:
            self.status = 'partial'
        self.save(update_fields=['already_paid_amount', 'status', 'updated_at'])

    def settle(self):
        self.status = 'settled'
        self.save(update_fields=['status', 'updated_at'])

    def request_change(self, change_remark=''):
        """规则6：已生效结算单修改需走变更流程"""
        if self.status not in ['in_effect', 'partial', 'settled']:
            raise ValueError("只有已生效/部分收付/已结清状态才能申请变更")
        if not change_remark or not change_remark.strip():
            raise ValueError("结算单变更必须填写原因")
        new_settle = SalesSettlement.objects.create(
            settlement_no=generate_business_no('SSET-C'),
            contract=self.contract,
            project=self.project,
            customer_name=self.customer_name,
            settlement_qty=self.settlement_qty,
            settlement_amount=self.settlement_amount,
            tax_amount=self.tax_amount,
            surcharge=self.surcharge,
            total_amount=self.total_amount,
            deduction_amount=self.deduction_amount,
            already_paid_amount=self.already_paid_amount,
            tail_amount=self.tail_amount,
            final_amount=self.final_amount,
            payment_status=self.payment_status,
            remark=f"变更自 {self.settlement_no}，原因：{change_remark}",
            status='draft',
        )
        return new_settle

    def close(self):
        if self.status not in ['draft', 'settled']:
            raise ValueError("只有草稿或已结清状态才能关闭")
        self.status = 'closed'
        self.save(update_fields=['status', 'updated_at'])


class RewardPunishmentSettlement(models.Model):
    TYPE_CHOICES = [('reward', '奖励'), ('penalty', '惩罚'), ('compensation', '赔偿')]
    STATUS = [('draft', '草稿'), ('pending', '待确认'), ('confirmed', '已确认'), ('cancelled', '已取消')]
    settlement_no = models.CharField('结算单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='rp_settlements', null=True, blank=True)
    settlement_type = models.CharField('类型', max_length=20, choices=TYPE_CHOICES)
    reason = models.CharField('奖惩原因', max_length=500)
    amount = models.DecimalField('金额', max_digits=12, decimal_places=2)
    counterparty = models.CharField('对方单位', max_length=200, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='draft')
    confirmed_at = models.DateTimeField('确认时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '奖惩结算'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.settlement_no


class TaxAdjustment(models.Model):
    TYPE_CHOICES = [('increase', '增税'), ('reduction', '减税'), ('refund', '退税')]
    adjustment_no = models.CharField('调整单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, null=True, blank=True)
    contract = models.ForeignKey(Contract, verbose_name='合同', on_delete=models.PROTECT, null=True, blank=True)
    tax_type = models.CharField('税种', max_length=50, blank=True)
    adjustment_type = models.CharField('调整类型', max_length=20, choices=TYPE_CHOICES)
    original_tax_rate = models.DecimalField('原税率', max_digits=6, decimal_places=4, null=True, blank=True)
    new_tax_rate = models.DecimalField('新税率', max_digits=6, decimal_places=4, null=True, blank=True)
    taxable_amount = models.DecimalField('计税金额', max_digits=15, decimal_places=2, null=True, blank=True)
    tax_difference = models.DecimalField('税额差额', max_digits=12, decimal_places=2, null=True, blank=True)
    reason = models.TextField('调整原因', blank=True)
    status = models.CharField('状态', max_length=20, default='draft')
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '税额调整'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.adjustment_no
