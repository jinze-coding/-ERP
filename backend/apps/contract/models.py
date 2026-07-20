from django.db import models
from apps.partner.models import Partner
from apps.common.models import Product


class ContractType(models.TextChoices):
    PURCHASE = 'purchase', '采购合同'
    SALES = 'sales', '销售合同'
    PROCESSING = 'processing', '加工合同'


class ContractStatus(models.TextChoices):
    """采购/销售合同状态"""
    DRAFT = 'draft', '草稿'
    PENDING = 'pending', '待审核'
    APPROVED = 'approved', '审核通过'
    IN_PROGRESS = 'in_progress', '执行中'
    COMPLETED = 'completed', '已完成'
    CANCELLED = 'cancelled', '已作废'


class Contract(models.Model):
    """采购/销售合同"""
    contract_no = models.CharField('合同号', max_length=50, unique=True)
    contract_type = models.CharField('合同类型', max_length=20, choices=ContractType.choices)
    title = models.CharField('合同标题', max_length=300)
    supplier = models.ForeignKey(Partner, verbose_name='供应商', on_delete=models.PROTECT, related_name='sale_contracts')
    customer = models.ForeignKey(Partner, verbose_name='客户', on_delete=models.PROTECT, related_name='purchase_contracts')
    sign_date = models.DateField('签约日期', null=True, blank=True)
    start_date = models.DateField('开始日期', null=True, blank=True)
    end_date = models.DateField('结束日期', null=True, blank=True)
    total_amount = models.DecimalField('合同总金额', max_digits=15, decimal_places=2, default=0)

    # 合同状态（统一状态机）
    status = models.CharField('合同状态', max_length=20, choices=ContractStatus.choices, default=ContractStatus.DRAFT)

    # 新增业务字段
    goods_name = models.CharField('货品名称', max_length=200, blank=True)
    contract_qty = models.DecimalField('合同数量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    unit_price = models.DecimalField('单价', max_digits=10, decimal_places=2, null=True, blank=True)
    pricing_mode = models.CharField('计价方式', max_length=50, blank=True)
    tax_template = models.CharField('税率模板', max_length=50, blank=True)
    qc_template = models.CharField('质检模板', max_length=50, blank=True)
    reward_template = models.CharField('奖惩模板', max_length=50, blank=True)
    prepay_ratio = models.DecimalField('预付款比例(%)', max_digits=5, decimal_places=2, null=True, blank=True)
    tailpay_ratio = models.DecimalField('尾款比例(%)', max_digits=5, decimal_places=2, null=True, blank=True)
    transport_mode = models.CharField('运输方式', max_length=50, blank=True)
    departure_place = models.CharField('发运地', max_length=200, blank=True)
    arrival_station = models.CharField('到站', max_length=200, blank=True)
    unload_place = models.CharField('卸货地点', max_length=200, blank=True)
    effective_date = models.DateField('生效日期', null=True, blank=True)

    # 审批信息（复用同一个status，驳回也在status里）
    approval_status = models.CharField('审批状态', max_length=20, choices=[
        ('pending', '待审批'),
        ('approved', '已审批'),
        ('rejected', '已驳回'),
    ], default='pending', blank=True)
    approval_date = models.DateTimeField('审批时间', null=True, blank=True)
    approver = models.CharField('审批人', max_length=100, blank=True)
    approval_remark = models.TextField('审批备注', blank=True)

    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '合同'
        verbose_name_plural = '合同'
        ordering = ['-created_at']

    ACTION_TARGET_STATUS = {
        'submit': ContractStatus.PENDING,
        'approve': ContractStatus.APPROVED,
        'reject': ContractStatus.DRAFT,
        'activate': ContractStatus.IN_PROGRESS,
        'complete': ContractStatus.COMPLETED,
        'cancel': ContractStatus.CANCELLED,
    }
    STATUS_ACTIONS = {
        ContractStatus.DRAFT: ('revise', 'submit', 'cancel'),
        ContractStatus.PENDING: ('approve', 'reject'),
        ContractStatus.APPROVED: ('activate',),
        ContractStatus.IN_PROGRESS: ('complete', 'cancel'),
        ContractStatus.COMPLETED: (),
        ContractStatus.CANCELLED: (),
    }

    def __str__(self):
        return f"{self.contract_no} - {self.title}"

    def save(self, *args, **kwargs):
        # 触发条件自动更新状态
        if not self.pk:
            # 新建保存 → 草稿（已在默认值处理）
            pass
        super().save(*args, **kwargs)

    def can_transition_to(self, new_status):
        """状态流转校验"""
        return any(
            self.ACTION_TARGET_STATUS.get(action_name) == new_status
            for action_name in self.allowed_actions()
        )

    def allowed_actions(self):
        return list(self.STATUS_ACTIONS.get(self.status, ()))

    def can_perform_action(self, action_name):
        return action_name in self.STATUS_ACTIONS.get(self.status, ())

    def submit_for_approval(self):
        """提交审批：草稿→待审核"""
        if self.status != ContractStatus.DRAFT:
            raise ValueError("只有草稿状态才能提交审批")
        self.status = ContractStatus.PENDING
        self.save(update_fields=['status', 'updated_at'])

    def approve(self):
        """审批通过：待审核→审核通过"""
        if self.status != ContractStatus.PENDING:
            raise ValueError("只有待审核状态才能审批")
        self.status = ContractStatus.APPROVED
        self.approval_status = 'approved'
        self.save(update_fields=['status', 'approval_status', 'updated_at'])

    def reject(self):
        """审批驳回：待审核→草稿"""
        if self.status != ContractStatus.PENDING:
            raise ValueError("只有待审核状态才能驳回")
        self.status = ContractStatus.DRAFT
        self.approval_status = 'rejected'
        self.save(update_fields=['status', 'approval_status', 'updated_at'])

    def activate(self):
        """生成批次后激活：审核通过→执行中"""
        if self.status != ContractStatus.APPROVED:
            raise ValueError("只有审核通过状态才能激活执行")
        self.status = ContractStatus.IN_PROGRESS
        self.save(update_fields=['status', 'updated_at'])

    def complete(self, settlement_completed=False):
        """全部交货+结算完成：执行中→已完成
        - 采购合同：批次完成+结算完成
        - 销售合同：结算完成且履约结束（settlement_completed=True）
        """
        if self.status != ContractStatus.IN_PROGRESS:
            raise ValueError("只有执行中状态才能标记完成")
        # 销售合同：必须结算完成才能完成
        if self.contract_type == 'sales' and not settlement_completed:
            raise ValueError("销售合同必须结算完成且履约结束后才能标记为已完成")
        self.status = ContractStatus.COMPLETED
        self.save(update_fields=['status', 'updated_at'])

    def cancel(self):
        """作废：草稿/执行中→已作废"""
        from core_rules import ContractRules
        if self.status not in [ContractStatus.DRAFT, ContractStatus.IN_PROGRESS]:
            raise ValueError("只有草稿或执行中状态才能作废")
        ContractRules.can_cancel(self)  # 校验下游
        self.status = ContractStatus.CANCELLED
        self.save(update_fields=['status', 'updated_at'])


class ContractClause(models.Model):
    """合同条款"""
    contract = models.ForeignKey(Contract, verbose_name='合同', on_delete=models.CASCADE, related_name='clauses')
    clause_no = models.CharField('条款编号', max_length=20)
    title = models.CharField('条款标题', max_length=200)
    content = models.TextField('条款内容')
    sort_order = models.IntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '合同条款'
        verbose_name_plural = verbose_name
        ordering = ['sort_order']

    def __str__(self):
        return f"{self.contract.contract_no} - {self.title}"


class ContractPaymentStage(models.Model):
    """合同付款阶段"""
    STAGE_STATUS = [
        ('pending', '待付款'), ('paid', '已付款'), ('overdue', '已逾期')
    ]
    contract = models.ForeignKey(Contract, verbose_name='合同', on_delete=models.CASCADE, related_name='payment_stages')
    stage_name = models.CharField('阶段名称', max_length=100)
    stage_order = models.IntegerField('阶段顺序', default=1)
    ratio = models.DecimalField('付款比例(%)', max_digits=5, decimal_places=2)
    amount = models.DecimalField('付款金额', max_digits=15, decimal_places=2, null=True, blank=True)
    due_date = models.DateField('应付日期', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STAGE_STATUS, default='pending')
    paid_date = models.DateField('实际付款日期', null=True, blank=True)
    paid_amount = models.DecimalField('实付金额', max_digits=15, decimal_places=2, null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '合同付款阶段'
        verbose_name_plural = verbose_name
        ordering = ['contract', 'stage_order']

    def __str__(self):
        return f"{self.contract.contract_no} - {self.stage_name}"


class ContractSupplement(models.Model):
    """补充协议"""
    SUPPLEMENT_TYPE = [
        ('price', '价格调整'), ('quantity', '数量变更'),
        ('term', '条款变更'), ('other', '其他')
    ]
    contract = models.ForeignKey(Contract, verbose_name='原合同', on_delete=models.CASCADE, related_name='supplements')
    supplement_no = models.CharField('补充协议号', max_length=50)
    supplement_type = models.CharField('类型', max_length=20, choices=SUPPLEMENT_TYPE)
    title = models.CharField('标题', max_length=300)
    content = models.TextField('内容')
    sign_date = models.DateField('签订日期', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=[
        ('draft', '草稿'), ('approved', '已生效'), ('cancelled', '已作废')
    ], default='draft')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '补充协议'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.contract.contract_no} - {self.supplement_no}"
