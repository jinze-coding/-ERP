from django.db import models
from django.core.exceptions import ValidationError


class ProjectStatus(models.TextChoices):
    DRAFT = 'draft', '草稿'
    PENDING_DOC = 'pending_doc', '待上传资料'
    PENDING_APPROVAL = 'pending_approval', '待审核'
    APPROVED = 'approved', '审核通过'
    PENDING_PAYMENT = 'pending_payment', '待付款'
    PAID = 'paid', '已付款'
    PENDING_VEHICLE = 'pending_vehicle', '待请车'
    VEHICLE_ASSIGNED = 'vehicle_assigned', '已派车'
    LOADING = 'loading', '装车中'
    DEPARTED = 'departed', '已发运'
    IN_TRANSIT = 'in_transit', '在途'
    ARRIVED = 'arrived', '已到站'
    PENDING_UNLOAD = 'pending_unload', '待卸货'
    UNLOADING = 'unloading', '卸货中'
    UNLOADED = 'unloaded', '已卸货'
    PENDING_WEIGHING = 'pending_weighing', '待过磅确认'
    PENDING_QUALITY = 'pending_quality', '待质检'
    PENDING_SETTLEMENT = 'pending_settlement', '待结算'
    SETTLED = 'settled', '已结算'
    ARCHIVED = 'archived', '已归档'
    EXCEPTION = 'exception', '异常处理中'


class Project(models.Model):
    project_no = models.CharField('批次编号', max_length=50, unique=True)
    project_name = models.CharField('批次名称', max_length=300)
    purchase_contract = models.ForeignKey('contract.Contract', verbose_name='采购合同', on_delete=models.PROTECT, related_name='purchase_projects', null=True, blank=True)
    sale_contract = models.ForeignKey('contract.Contract', verbose_name='销售合同', on_delete=models.PROTECT, related_name='sale_projects', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.DRAFT)
    is_three_train_batch = models.BooleanField('是否三列车批次', default=False)
    train_group_count = models.IntegerField('列车组数量', default=3)
    receiver_partner = models.ForeignKey('partner.Partner', verbose_name='收货单位', on_delete=models.SET_NULL, null=True, blank=True, related_name='received_projects')
    arrival_station = models.ForeignKey('partner.Site', verbose_name='到站', on_delete=models.SET_NULL, null=True, blank=True, related_name='arrival_projects')
    unload_place = models.CharField('卸货地点', max_length=200, blank=True)
    plan_departure_date = models.DateField('计划发运日期', null=True, blank=True)
    plan_arrival_date = models.DateField('计划到站日期', null=True, blank=True)
    plan_unload_date = models.DateField('计划卸货日期', null=True, blank=True)
    actual_departure_time = models.DateTimeField('实际发运时间', null=True, blank=True)
    actual_arrival_time = models.DateTimeField('实际到站时间', null=True, blank=True)
    actual_unload_start_time = models.DateTimeField('实际卸货开始时间', null=True, blank=True)
    actual_unload_finish_time = models.DateTimeField('实际卸货完成时间', null=True, blank=True)
    actual_weighing_time = models.DateTimeField('实际过磅时间', null=True, blank=True)
    actual_quality_time = models.DateTimeField('实际质检时间', null=True, blank=True)
    actual_settlement_time = models.DateTimeField('实际结算时间', null=True, blank=True)
    actual_archive_time = models.DateTimeField('实际归档时间', null=True, blank=True)
    status_before_exception = models.CharField('异常前状态', max_length=30, blank=True)
    start_date = models.DateField('开始日期', null=True, blank=True)
    end_date = models.DateField('结束日期', null=True, blank=True)
    actual_qty = models.DecimalField('实际重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True,
        help_text='过磅后自动汇总写入')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '批次'
        verbose_name_plural = '批次'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project_no} - {self.project_name}"

    def clean(self):
        from apps.contract.models import ContractStatus
        if not self.purchase_contract_id:
            raise ValidationError({'purchase_contract': '批次必须关联采购合同'})
        if self.sale_contract_id and self.sale_contract.status != ContractStatus.APPROVED:
            raise ValidationError({'sale_contract': '销售合同未生效'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    FLOW_NEXT = {
        ProjectStatus.DRAFT: ProjectStatus.PENDING_DOC,
        ProjectStatus.PENDING_DOC: ProjectStatus.PENDING_APPROVAL,
        ProjectStatus.PENDING_APPROVAL: ProjectStatus.APPROVED,
        ProjectStatus.APPROVED: ProjectStatus.PENDING_PAYMENT,
        ProjectStatus.PENDING_PAYMENT: ProjectStatus.PAID,
        ProjectStatus.PAID: ProjectStatus.PENDING_VEHICLE,
        ProjectStatus.PENDING_VEHICLE: ProjectStatus.VEHICLE_ASSIGNED,
        ProjectStatus.VEHICLE_ASSIGNED: ProjectStatus.LOADING,
        ProjectStatus.LOADING: ProjectStatus.DEPARTED,
        ProjectStatus.DEPARTED: ProjectStatus.IN_TRANSIT,
        ProjectStatus.IN_TRANSIT: ProjectStatus.ARRIVED,
        ProjectStatus.ARRIVED: ProjectStatus.PENDING_UNLOAD,
        ProjectStatus.PENDING_UNLOAD: ProjectStatus.UNLOADING,
        ProjectStatus.UNLOADING: ProjectStatus.UNLOADED,
        ProjectStatus.UNLOADED: ProjectStatus.PENDING_WEIGHING,
        ProjectStatus.PENDING_WEIGHING: ProjectStatus.PENDING_QUALITY,
        ProjectStatus.PENDING_QUALITY: ProjectStatus.PENDING_SETTLEMENT,
        ProjectStatus.PENDING_SETTLEMENT: ProjectStatus.SETTLED,
        ProjectStatus.SETTLED: ProjectStatus.ARCHIVED,
        ProjectStatus.ARCHIVED: [],
    }

    def can_transition_to(self, new_status):
        if new_status == ProjectStatus.EXCEPTION:
            return True
        if self.status == ProjectStatus.EXCEPTION:
            return new_status in [ProjectStatus.PENDING_APPROVAL, ProjectStatus.APPROVED]
        return new_status == self.FLOW_NEXT.get(self.status)

    def _transition_to(self, new_status):
        if not self.can_transition_to(new_status):
            raise ValueError(f"不允许从 {self.status} 流转到 {new_status}")
        old = self.status
        from django.utils import timezone
        now = timezone.now()
        ts_fields = {
            ProjectStatus.DEPARTED: 'actual_departure_time',
            ProjectStatus.ARRIVED: 'actual_arrival_time',
            ProjectStatus.UNLOADING: 'actual_unload_start_time',
            ProjectStatus.UNLOADED: 'actual_unload_finish_time',
            ProjectStatus.PENDING_WEIGHING: 'actual_weighing_time',
            ProjectStatus.PENDING_QUALITY: 'actual_quality_time',
            ProjectStatus.SETTLED: 'actual_settlement_time',
            ProjectStatus.ARCHIVED: 'actual_archive_time',
        }
        if new_status in ts_fields:
            setattr(self, ts_fields[new_status], now)
        self.status = new_status
        self.save(update_fields=['status', 'updated_at'] + [v for k, v in ts_fields.items() if getattr(self, v, None) is not None])
        ProjectStatusHistory.objects.create(project=self, event_type='status_change', from_status=old, to_status=new_status)

    def can_settle(self):
        return not self.exceptions.filter(status__in=['reported', 'handling']).exists()

    def submit_doc(self): self._transition_to(ProjectStatus.PENDING_DOC)
    def approve_doc(self): self._transition_to(ProjectStatus.PENDING_APPROVAL)
    def approve(self): self._transition_to(ProjectStatus.APPROVED)
    def reject(self): self._transition_to(ProjectStatus.PENDING_APPROVAL)
    def confirm_payment(self): self._transition_to(ProjectStatus.PENDING_PAYMENT)
    def pay(self): self._transition_to(ProjectStatus.PAID)
    def request_vehicle(self): self._transition_to(ProjectStatus.PENDING_VEHICLE)
    def assign_vehicle(self): self._transition_to(ProjectStatus.VEHICLE_ASSIGNED)
    def start_loading(self): self._transition_to(ProjectStatus.LOADING)
    def depart(self): self._transition_to(ProjectStatus.DEPARTED)
    def arrive(self): self._transition_to(ProjectStatus.ARRIVED)
    def start_unload(self): self._transition_to(ProjectStatus.PENDING_UNLOAD)
    def do_unload(self): self._transition_to(ProjectStatus.UNLOADING)
    def finish_unload(self): self._transition_to(ProjectStatus.UNLOADED)
    def confirm_weighing(self): self._transition_to(ProjectStatus.PENDING_WEIGHING)
    def submit_quality(self): self._transition_to(ProjectStatus.PENDING_QUALITY)
    def finish_quality(self): self._transition_to(ProjectStatus.PENDING_SETTLEMENT)
    def settle(self):
        if not self.can_settle():
            raise ValueError("存在未关闭异常")
        self._transition_to(ProjectStatus.SETTLED)
    def archive(self): self._transition_to(ProjectStatus.ARCHIVED)
    def enter_exception(self):
        self.status_before_exception = self.status
        self.save(update_fields=['status_before_exception'])
        self._transition_to(ProjectStatus.EXCEPTION)
    def resolve_exception(self, target_status=None):
        back_to = target_status or self.status_before_exception or ProjectStatus.PENDING_APPROVAL
        self._transition_to(back_to)

    def get_prepay_amount(self, direction='purchase'):
        """
        规则1/2：计算预付款/预收款金额
        direction='purchase'：采购合同，我方付供应商
        direction='sale'：销售合同，客户付我方
        """
        from decimal import Decimal
        from core_rules import PaymentRules
        ptype = 'prepay' if direction == 'purchase' else 'advance'
        amount = PaymentRules.calc_prepay_amount(self, ptype)
        return amount or Decimal('0')


class ExceptionType(models.TextChoices):
    QUALITY = 'quality', '质量问题'
    TRANSPORT = 'transport', '运输异常'
    WEIGHING = 'weighing', '过磅异常'
    DOCUMENT = 'document', '单证异常'
    DAMAGE = 'damage', '货损异常'
    DELAY = 'delay', '延迟异常'
    OTHER = 'other', '其他'


class ProjectException(models.Model):
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='exceptions')
    exception_no = models.CharField('异常编号', max_length=50, unique=True)
    exception_type = models.CharField('异常类型', max_length=20, choices=ExceptionType.choices)
    description = models.TextField('异常描述')
    severity = models.CharField('严重程度', max_length=10, choices=[('low', '轻微'), ('medium', '中等'), ('high', '严重')], default='medium')
    status = models.CharField('处理状态', max_length=20, choices=[('reported', '已上报'), ('handling', '处理中'), ('resolved', '已解决'), ('closed', '已关闭')], default='reported')
    handler = models.CharField('处理人', max_length=100, blank=True)
    handled_at = models.DateTimeField('处理时间', null=True, blank=True)
    resolution = models.TextField('处理结果', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '批次异常'
        verbose_name_plural = '批次异常'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.exception_no}"


class EventType(models.TextChoices):
    CREATED = 'created', '创建'
    STATUS_CHANGE = 'status_change', '状态变更'
    CONTRACT_LINKED = 'contract_linked', '关联合同'
    WEIGHING_RECORDED = 'weighing_recorded', '过磅记录'
    EXCEPTION_REPORTED = 'exception_reported', '异常上报'
    EXCEPTION_RESOLVED = 'exception_resolved', '异常解决'
    DOCUMENT_ATTACHED = 'document_attached', '单证附件'
    PAYMENT_RECORDED = 'payment_recorded', '付款记录'
    TRANSPORT_STARTED = 'transport_started', '运输开始'
    TRANSPORT_ARRIVED = 'transport_arrived', '运输到达'
    COMPLETED = 'completed', '完成'


class ProjectStatusHistory(models.Model):
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='status_history')
    event_type = models.CharField('事件类型', max_length=30, choices=EventType.choices)
    from_status = models.CharField('变更前状态', max_length=30, blank=True)
    to_status = models.CharField('变更后状态', max_length=30, blank=True)
    event_time = models.DateTimeField('事件时间', auto_now=True)
    operator = models.CharField('操作人', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)

    class Meta:
        verbose_name = '批次状态历史'
        verbose_name_plural = '批次状态历史'
        ordering = ['event_time']

    def __str__(self):
        return f"{self.project.project_no} - {self.get_event_type_display()}"


class TrainGroup(models.Model):
    TRAIN_STATUS = [('pending', '待发运'), ('in_transit', '运输中'), ('arrived', '已到站'), ('unloading', '卸货中'), ('completed', '已完成'), ('cancelled', '已取消')]
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='train_groups')
    train_group_code = models.CharField('列车组编号', max_length=50, unique=True)
    train_no = models.CharField('列车序号', max_length=10)
    planned_qty = models.DecimalField('计划数量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    actual_qty = models.DecimalField('实际数量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    departure_time = models.DateTimeField('发运时间', null=True, blank=True)
    arrival_time = models.DateTimeField('到站时间', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=TRAIN_STATUS, default='pending')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '列车组'
        verbose_name_plural = '列车组'
        ordering = ['train_no']

    def __str__(self):
        return f"{self.project.project_no} - {self.train_group_code}"
