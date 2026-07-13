from django.db import models
from apps.partner.models import Vehicle, Driver, Escort, Site
from apps.contract.models import Contract
from apps.project.models import Project


class TransportTaskStatus(models.TextChoices):
    """派车任务状态"""
    PENDING_ASSIGN = 'pending_assign', '待分配'
    ASSIGNED = 'assigned', '已分配'
    PENDING_DEPART = 'pending_depart', '待出发'
    IN_TRANSIT = 'in_transit', '运输中'
    ARRIVED = 'arrived', '已到达'
    COMPLETED = 'completed', '已完成'
    EXCEPTION = 'exception', '异常中'
    CANCELLED = 'cancelled', '已取消'


class TransportTask(models.Model):
    """运输任务"""
    task_no = models.CharField('任务编号', max_length=50, unique=True)
    contract = models.ForeignKey(Contract, verbose_name='关联合同', on_delete=models.PROTECT, related_name='transport_tasks', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='transport_tasks', null=True, blank=True)
    origin_site = models.ForeignKey(Site, verbose_name='发货站点', on_delete=models.PROTECT, related_name='tasks_from')
    destination_site = models.ForeignKey(Site, verbose_name='目的站点', on_delete=models.PROTECT, related_name='tasks_to')
    vehicle = models.ForeignKey(Vehicle, verbose_name='车辆', on_delete=models.PROTECT, null=True, blank=True)
    driver = models.ForeignKey(Driver, verbose_name='主驾司机', on_delete=models.PROTECT, null=True, blank=True)
    escort = models.ForeignKey(Escort, verbose_name='押运员', on_delete=models.SET_NULL, null=True, blank=True)
    load_place = models.CharField('装货地点', max_length=200, blank=True)
    unload_place = models.CharField('卸货地点', max_length=200, blank=True)
    planned_departure_time = models.DateTimeField('计划出发时间', null=True, blank=True)
    actual_departure_time = models.DateTimeField('实际出发时间', null=True, blank=True)
    planned_arrival_time = models.DateTimeField('计划到达时间', null=True, blank=True)
    actual_arrival_time = models.DateTimeField('实际到达时间', null=True, blank=True)
    exception_flag = models.CharField('异常标记', max_length=1, default='N')
    cargo_description = models.CharField('货物描述', max_length=500, blank=True)
    cargo_weight = models.DecimalField('货物重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    cargo_quantity = models.DecimalField('货物数量', max_digits=15, decimal_places=3, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=TransportTaskStatus.choices, default=TransportTaskStatus.PENDING_ASSIGN)
    loading_start_at = models.DateTimeField('装货开始时间', null=True, blank=True)
    loading_finished_at = models.DateTimeField('装货完成时间', null=True, blank=True)
    depart_at = models.DateTimeField('发车时间', null=True, blank=True)
    arrive_at = models.DateTimeField('到达时间', null=True, blank=True)
    unloading_finished_at = models.DateTimeField('卸货完成时间', null=True, blank=True)
    completed_at = models.DateTimeField('完成时间', null=True, blank=True)
    loading_signer = models.CharField('装货签字人', max_length=100, blank=True)
    unloading_signer = models.CharField('卸货签字人', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '运输任务'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.task_no} - {self.status}"

    # ========== 派车任务状态流转 ==========
    def can_transition_to(self, new_status):
        """任一状态均可进入异常/取消，主线不可跳状态"""
        if new_status in [TransportTaskStatus.EXCEPTION, TransportTaskStatus.CANCELLED]:
            return True
        rules = {
            TransportTaskStatus.PENDING_ASSIGN: [TransportTaskStatus.ASSIGNED],
            TransportTaskStatus.ASSIGNED:       [TransportTaskStatus.PENDING_DEPART, TransportTaskStatus.IN_TRANSIT],
            TransportTaskStatus.PENDING_DEPART:  [TransportTaskStatus.IN_TRANSIT],
            TransportTaskStatus.IN_TRANSIT:      [TransportTaskStatus.ARRIVED],
            TransportTaskStatus.ARRIVED:        [TransportTaskStatus.COMPLETED],
            TransportTaskStatus.COMPLETED:       [],
            TransportTaskStatus.EXCEPTION:        [TransportTaskStatus.PENDING_ASSIGN, TransportTaskStatus.ASSIGNED,
                                                  TransportTaskStatus.IN_TRANSIT, TransportTaskStatus.ARRIVED],
        }
        return new_status in rules.get(self.status, [])

    def assign(self):
        """分配车辆和司机：待分配 → 已分配"""
        if not self.vehicle_id or not self.driver_id:
            raise ValueError("必须先分配车辆和司机才能进入已分配")
        self.status = TransportTaskStatus.ASSIGNED
        self.save(update_fields=['status', 'updated_at'])

    def start_loading(self):
        """装车完成：已分配 → 待出发（装车完成后出发前）"""
        if self.status != TransportTaskStatus.ASSIGNED:
            raise ValueError("只有已分配状态才能开始装车")
        self.status = TransportTaskStatus.PENDING_DEPART
        self.save(update_fields=['status', 'updated_at'])

    def depart(self):
        """出发：待出发 → 运输中（也可装车完成后直接出发）"""
        if self.status not in [TransportTaskStatus.PENDING_DEPART, TransportTaskStatus.ASSIGNED]:
            raise ValueError("只有已分配或待出发状态才能出发")
        self.status = TransportTaskStatus.IN_TRANSIT
        from django.utils import timezone
        self.actual_departure_time = timezone.now()
        self.save(update_fields=['status', 'actual_departure_time', 'updated_at'])

    def arrive(self):
        """到站确认：运输中 → 已到达"""
        if self.status != TransportTaskStatus.IN_TRANSIT:
            raise ValueError("只有在途状态才能确认到站")
        self.status = TransportTaskStatus.ARRIVED
        from django.utils import timezone
        self.actual_arrival_time = timezone.now()
        self.save(update_fields=['status', 'actual_arrival_time', 'updated_at'])

    def complete(self):
        """卸货签收完成：已到达 → 已完成"""
        if self.status != TransportTaskStatus.ARRIVED:
            raise ValueError("只有已到达状态才能完成")
        self.status = TransportTaskStatus.COMPLETED
        from django.utils import timezone
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at', 'updated_at'])

    def enter_exception(self):
        """进入异常：任一状态 → 异常中"""
        self.status = TransportTaskStatus.EXCEPTION
        self.save(update_fields=['status', 'updated_at'])

    def cancel(self):
        """取消：任一状态 → 已取消"""
        self.status = TransportTaskStatus.CANCELLED
        self.save(update_fields=['status', 'updated_at'])


class HandlingRecord(models.Model):
    """装卸记录"""
    task = models.ForeignKey(TransportTask, verbose_name='运输任务', on_delete=models.CASCADE, related_name='handling_records')
    handling_type = models.CharField('作业类型', max_length=20, choices=[
        ('loading', '装货'),
        ('unloading', '卸货'),
        ('transfer', '转运'),
    ])
    site = models.ForeignKey(Site, verbose_name='作业地点', on_delete=models.PROTECT)
    operator_name = models.CharField('作业人', max_length=100)
    supervisor_name = models.CharField('监督人', max_length=100, blank=True)
    cargo_details = models.TextField('货物明细', blank=True)
    quantity = models.DecimalField('作业数量', max_digits=15, decimal_places=3, null=True, blank=True)
    weight = models.DecimalField('作业重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    has_exception = models.BooleanField('是否有异常', default=False)
    exception_desc = models.TextField('异常描述', blank=True)
    start_at = models.DateTimeField('开始时间', null=True, blank=True)
    finished_at = models.DateTimeField('完成时间', null=True, blank=True)
    signer_name = models.CharField('签字人', max_length=100, blank=True)
    signed_at = models.DateTimeField('签字时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '装卸记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.task.task_no} - {self.handling_type}"


class RailwayPlan(models.Model):
    """铁路发运计划"""
    PLAN_STATUS = [
        ('draft', '草稿'), ('submitted', '已申请'),
        ('approved', '已批准'), ('rejected', '已驳回'),
        ('allocated', '已配车'), ('shipped', '已发运'), ('cancelled', '已取消'),
    ]
    plan_no = models.CharField('计划编号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='railway_plans', null=True, blank=True)
    contract = models.ForeignKey(Contract, verbose_name='合同', on_delete=models.PROTECT, related_name='railway_plans', null=True, blank=True)
    origin_station = models.CharField('发站', max_length=100)
    destination_station = models.CharField('到站', max_length=100)
    cargo_type = models.CharField('货物品名', max_length=100, blank=True)
    wagon_count = models.IntegerField('车皮数量', null=True, blank=True)
    wagon_type = models.CharField('车种', max_length=50, blank=True)
    planned_ship_date = models.DateField('计划发运日期', null=True, blank=True)
    actual_ship_date = models.DateField('实际发运日期', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=PLAN_STATUS, default='draft')
    applicant = models.CharField('申请人', max_length=100, blank=True)
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    railway_bill_no = models.CharField('铁路运单号', max_length=50, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '铁路发运计划'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.plan_no} {self.origin_station}→{self.destination_station}"


class ArrivalPlan(models.Model):
    """到站计划"""
    PLAN_STATUS = [
        ('pending', '待到站'), ('arrived', '已到站'),
        ('unloading', '卸货中'), ('completed', '卸货完成'),
    ]
    plan_no = models.CharField('计划编号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='arrival_plans', null=True, blank=True)
    railway_plan = models.ForeignKey(RailwayPlan, verbose_name='铁路发运计划', on_delete=models.SET_NULL, null=True, blank=True, related_name='arrival_plans')
    destination_station = models.CharField('到站', max_length=100)
    wagon_count = models.IntegerField('车皮数量', null=True, blank=True)
    planned_arrival_date = models.DateField('计划到站日期', null=True, blank=True)
    actual_arrival_date = models.DateField('实际到站日期', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=PLAN_STATUS, default='pending')
    notify_receiver = models.BooleanField('是否通知收货方', default=False)
    receiver_contact = models.CharField('收货方联系方式', max_length=200, blank=True)
    unloading_supervisor = models.CharField('卸车负责人', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '到站计划'
        verbose_name_plural = verbose_name
        ordering = ['-planned_arrival_date']

    def __str__(self):
        return f"{self.plan_no} - {self.destination_station}"


class VehicleRequest(models.Model):
    """请车申请"""
    REQUEST_STATUS = [
        ('draft', '草稿'),
        ('pending', '待审批'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
        ('task_generated', '已生成派车任务'),
        ('closed', '已关闭'),
    ]
    REQUEST_TYPE = [
        ('railway', '铁路'), ('highway', '公路'), ('water', '水路'),
    ]
    request_no = models.CharField('申请单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='vehicle_requests', null=True, blank=True)
    contract = models.ForeignKey(Contract, verbose_name='合同', on_delete=models.PROTECT, related_name='vehicle_requests', null=True, blank=True)
    request_type = models.CharField('申请类型', max_length=20, choices=REQUEST_TYPE, default='highway')
    cargo_description = models.CharField('货物描述', max_length=500, blank=True)
    cargo_weight = models.DecimalField('货物重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    pickup_address = models.CharField('装货地址', max_length=200, blank=True)
    delivery_address = models.CharField('卸货地址', max_length=200, blank=True)
    required_date = models.DateField('需求日期', null=True, blank=True)
    vehicle_requirement = models.CharField('车辆要求', max_length=200, blank=True)
    status = models.CharField('状态', max_length=20, choices=REQUEST_STATUS, default='draft')
    applicant = models.CharField('申请人', max_length=100, blank=True)
    submitted_at = models.DateTimeField('提交时间',null=True, blank=True)
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    approval_remark = models.TextField('审批备注', blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '请车申请'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.request_no} - {self.request_type}"

    # ========== 请车申请状态流转 ==========
    FLOW_NEXT = {
        'draft':      ['pending', 'closed'],
        'pending':   ['approved', 'rejected'],
        'approved':  ['task_generated'],
        'rejected':  ['draft'],   # 驳回后可重新修改
        'task_generated': ['closed'],
        'closed':    [],
    }

    def can_transition_to(self, new_status):
        return new_status in (self.FLOW_NEXT.get(self.status) or [])

    def submit(self):
        """提交审批：草稿 → 待审批（需具备请车条件）"""
        from core_rules import VehicleRequestRules
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能提交")
        VehicleRequestRules.can_submit(self)  # 6个请车条件全部校验
        self.status = 'pending'
        self.save(update_fields=['status', 'updated_at'])

    def approve(self, approver=''):
        """审批通过：待审批 → 已通过"""
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能审批")
        self.status = 'approved'
        self.approver = approver
        self.save(update_fields=['status', 'approver', 'updated_at'])

    def reject(self, approver='', remark=''):
        """审批驳回：待审批 → 已驳回"""
        if self.status != 'pending':
            raise ValueError("只有待审批状态才能驳回")
        self.status = 'rejected'
        self.approver = approver
        self.approval_remark = remark
        self.save(update_fields=['status', 'approver', 'approval_remark', 'updated_at'])

    def generate_task(self):
        """生成派车任务：已通过 → 已生成派车任务"""
        if self.status != 'approved':
            raise ValueError("只有已通过状态才能生成派车任务")
        from core_rules import VehicleRequestRules
        task = VehicleRequestRules.auto_generate_task(self)
        task.save()
        self.status = 'task_generated'
        self.save(update_fields=['status', 'updated_at'])
        return task

    def close(self):
        """关闭：草稿/已生成派车任务 → 已关闭"""
        if self.status not in ['draft', 'task_generated']:
            raise ValueError("只有草稿或已生成派车任务状态才能关闭")
        self.status = 'closed'
        self.save(update_fields=['status', 'updated_at'])


class TransportException(models.Model):
    """运输异常"""
    EXCEPTION_TYPE = [
        ('accident', '交通事故'), ('vehicle_breakdown', '车辆故障'),
        ('cargo_damage', '货损'), ('delay', '延误'),
        ('route_change', '路线变更'), ('weather', '天气原因'),
        ('other', '其他'),
    ]
    SEVERITY = [('low', '轻微'), ('medium', '中等'), ('high', '严重')]
    STATUS = [('reported', '已上报'), ('handling', '处理中'), ('resolved', '已解决'), ('closed', '已关闭')]
    exception_no = models.CharField('异常编号', max_length=50, unique=True)
    task = models.ForeignKey(TransportTask, verbose_name='运输任务', on_delete=models.CASCADE, related_name='exceptions', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='transport_exceptions', null=True, blank=True)
    exception_type = models.CharField('异常类型', max_length=30, choices=EXCEPTION_TYPE)
    severity = models.CharField('严重程度', max_length=10, choices=SEVERITY, default='medium')
    description = models.TextField('异常描述')
    occurrence_time = models.DateTimeField('发生时间', null=True, blank=True)
    location = models.CharField('发生地点', max_length=200, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='reported')
    reporter = models.CharField('上报人', max_length=100, blank=True)
    handler = models.CharField('处理人', max_length=100, blank=True)
    resolved_at = models.DateTimeField('解决时间', null=True, blank=True)
    resolution = models.TextField('处理结果', blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '运输异常'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.exception_no} - {self.exception_type}"
