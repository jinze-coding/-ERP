from django.db import models
from apps.project.models import Project
from apps.partner.models import Partner


class PaymentType(models.TextChoices):
    PREPAY = 'prepay', '预付款'
    INSTALLMENT = 'installment', '进度款'
    FINAL = 'final', '尾款'
    ADVANCE = 'advance', '垫资款'
    OTHER = 'other', '其他'


class PaymentStatus(models.TextChoices):
    """付款申请状态"""
    DRAFT = 'draft', '草稿'
    PENDING = 'pending', '待审批'
    APPROVED = 'approved', '审批通过'
    REJECTED = 'rejected', '审批驳回'
    PAID = 'paid', '已付款'
    CLOSED = 'closed', '已关闭'


class PaymentRequest(models.Model):
    """付款申请"""
    request_no = models.CharField('申请单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='payment_requests', null=True, blank=True)
    partner = models.ForeignKey(Partner, verbose_name='收款方', on_delete=models.PROTECT, related_name='payment_requests')
    payment_type = models.CharField('付款类型', max_length=20, choices=PaymentType.choices, default=PaymentType.INSTALLMENT)
    estimated_amount = models.DecimalField('暂估金额', max_digits=12, decimal_places=2, null=True, blank=True)
    ratio = models.DecimalField('比例(%)', max_digits=5, decimal_places=2, null=True, blank=True)

    amount = models.DecimalField('申请金额', max_digits=15, decimal_places=2)
    purpose = models.CharField('付款用途', max_length=200, blank=True)
    bank_account = models.CharField('收款账户', max_length=50, blank=True)
    bank_name = models.CharField('开户银行', max_length=100, blank=True)

    status = models.CharField('状态', max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.DRAFT)
    applicant = models.CharField('申请人', max_length=100, blank=True)
    applied_at = models.DateTimeField('申请时间', null=True, blank=True)

    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    approval_remark = models.TextField('审批备注', blank=True)
    plan_pay_date = models.DateField('计划付款日期', null=True, blank=True)
    actual_pay_date = models.DateField('实际付款日期', null=True, blank=True)
    bank_flow_no = models.CharField('银行流水号', max_length=50, blank=True)

    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '付款申请'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.request_no} - {self.partner.name} - ¥{self.amount}"

    # ========== 付款申请状态流转 ==========
    FLOW_NEXT = {
        PaymentStatus.DRAFT:     [PaymentStatus.PENDING, PaymentStatus.CLOSED],
        PaymentStatus.PENDING:    [PaymentStatus.APPROVED, PaymentStatus.REJECTED],
        PaymentStatus.APPROVED:  [PaymentStatus.PAID],
        PaymentStatus.REJECTED:   [PaymentStatus.DRAFT],  # 驳回可重新修改
        PaymentStatus.PAID:       [PaymentStatus.CLOSED],
        PaymentStatus.CLOSED:    [],  # 终态
    }

    def can_transition_to(self, new_status):
        return new_status in (self.FLOW_NEXT.get(self.status) or [])

    def submit(self):
        """提交审批：草稿 → 待审批"""
        from core_rules import PaymentRules
        if self.status != PaymentStatus.DRAFT:
            raise ValueError("只有草稿状态才能提交")
        PaymentRules.check_certificate_approved(self)  # 单证审核通过才能提交付款申请
        self.status = PaymentStatus.PENDING
        self.save(update_fields=['status', 'updated_at'])

    def approve(self, approver=''):
        """审批通过：待审批 → 审批通过"""
        if self.status != PaymentStatus.PENDING:
            raise ValueError("只有待审批状态才能审批")
        self.status = PaymentStatus.APPROVED
        self.approver = approver
        self.save(update_fields=['status', 'approver', 'updated_at'])

    def reject(self, approver='', remark=''):
        """审批驳回：待审批 → 审批驳回"""
        if self.status != PaymentStatus.PENDING:
            raise ValueError("只有待审批状态才能驳回")
        self.status = PaymentStatus.REJECTED
        self.approver = approver
        self.approval_remark = remark
        self.save(update_fields=['status', 'approver', 'approval_remark', 'updated_at'])

    def register_payment(self, bank_flow_no='', amount=None):
        """财务执行付款登记：审批通过 → 已付款"""
        from core_rules import PaymentRules
        if self.status != PaymentStatus.APPROVED:
            raise ValueError("必须审批通过后才能执行付款")
        from django.utils import timezone
        pay_amount = amount if amount is not None else float(self.amount or 0)
        PaymentRules.require_bank_flow_on_payment(self, bank_flow_no)  # 规则6
        PaymentRules.cannot_exceed_payable(self, pay_amount)             # 规则5
        self.status = PaymentStatus.PAID
        self.actual_pay_date = timezone.now().date()
        self.bank_flow_no = bank_flow_no
        self.save(update_fields=['status', 'actual_pay_date', 'bank_flow_no', 'updated_at'])

    def close(self):
        """关闭：草稿/已付款 → 已关闭"""
        if self.status not in [PaymentStatus.DRAFT, PaymentStatus.PAID]:
            raise ValueError("只有草稿或已付款状态才能关闭")
        self.status = PaymentStatus.CLOSED
        self.save(update_fields=['status', 'updated_at'])


class PaymentRecord(models.Model):
    """付款登记（实际付款）"""
    payment_no = models.CharField('付款单号', max_length=50, unique=True)
    request = models.ForeignKey(PaymentRequest, verbose_name='关联申请', on_delete=models.SET_NULL, null=True, blank=True, related_name='records')
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='payment_records', null=True, blank=True)
    partner = models.ForeignKey(Partner, verbose_name='收款方', on_delete=models.PROTECT, related_name='payment_records', null=True, blank=True)

    amount = models.DecimalField('付款金额', max_digits=15, decimal_places=2)
    payment_date = models.DateField('付款日期', null=True, blank=True)
    payment_method = models.CharField('付款方式', max_length=30, blank=True,
        choices=[('bank','银行转账'),('cash','现金'),('note','票据'),('other','其他')])
    voucher_no = models.CharField('凭证号', max_length=50, blank=True)

    payer_account = models.CharField('付款账户', max_length=50, blank=True)
    payer_bank = models.CharField('付款银行', max_length=100, blank=True)

    remark = models.TextField('备注', blank=True)
    creator = models.CharField('操作人', max_length=100, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '付款登记'
        verbose_name_plural = verbose_name
        ordering = ['-payment_date']

    def __str__(self):
        return f"{self.payment_no} - {self.partner.name} - ¥{self.amount}"


class ReceivableRecord(models.Model):
    """收款登记"""
    receive_no = models.CharField('收款单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='receivable_records', null=True, blank=True)
    partner = models.ForeignKey(Partner, verbose_name='付款方', on_delete=models.PROTECT, related_name='receivable_records')

    amount = models.DecimalField('收款金额', max_digits=15, decimal_places=2)
    receive_date = models.DateField('收款日期')
    payment_method = models.CharField('收款方式', max_length=30, blank=True,
        choices=[('bank','银行转账'),('cash','现金'),('note','票据'),('other','其他')])
    voucher_no = models.CharField('凭证号', max_length=50, blank=True)

    receiver_account = models.CharField('收款账户', max_length=50, blank=True)
    receiver_bank = models.CharField('收款银行', max_length=100, blank=True)

    remark = models.TextField('备注', blank=True)
    creator = models.CharField('操作人', max_length=100, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '收款登记'
        verbose_name_plural = verbose_name
        ordering = ['-receive_date']

    def __str__(self):
        return f"{self.receive_no} - {self.partner.name} - ¥{self.amount}"


class FinalSettlement(models.Model):
    """尾款计算"""
    settlement_no = models.CharField('结算单号', max_length=50, unique=True)
    project = models.OneToOneField(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='final_settlement')
    contract_amount = models.DecimalField('合同总额', max_digits=15, decimal_places=2)
    received_amount = models.DecimalField('已收款', max_digits=15, decimal_places=2, default=0)
    paid_amount = models.DecimalField('已付款', max_digits=15, decimal_places=2, default=0)
    final_amount = models.DecimalField('尾差金额', max_digits=15, decimal_places=2, default=0,
        help_text='正值=我方应付对方；负值=对方应付我方')
    status = models.CharField('状态', max_length=20,
        choices=[('pending','待确认'),('confirmed','已确认'),('settled','已结清'),('disputed','有争议')],
        default='pending')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '尾款计算'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.settlement_no} - {self.project.project_no} - ¥{self.final_amount}"

    def recalculate(self):
        """规则3：尾款按质检结果、税率、奖惩规则自动调整"""
        from core_rules import PaymentRules
        tail = PaymentRules.calc_tail_amount(self)
        self.final_amount = tail
        self.save(update_fields=['final_amount', 'updated_at'])
        return tail
