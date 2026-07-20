from django.core.exceptions import ValidationError
from django.db import models, transaction
from apps.partner.models import Vehicle, Driver, Escort, Site
from apps.contract.models import Contract
from apps.project.models import Project


def project_has_contract(project, contract_id):
    """兼容旧采销外键与新批次合同绑定，避免运输单据串到其他批次的合同。"""
    if project is None or contract_id is None:
        return True
    if contract_id in {project.purchase_contract_id, project.sale_contract_id}:
        return True
    return project.contract_links.filter(contract_id=contract_id).exists()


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
    source_request = models.ForeignKey(
        'VehicleRequest', verbose_name='来源请车申请', on_delete=models.PROTECT,
        related_name='transport_tasks', null=True, blank=True,
    )
    train_group = models.ForeignKey(
        'project.TrainGroup', verbose_name='列车组', on_delete=models.PROTECT,
        related_name='transport_tasks', null=True, blank=True,
    )
    transport_mode = models.CharField(
        '运输方式', max_length=20,
        choices=[('railway', '铁路'), ('highway', '公路'), ('water', '水路')],
        default='highway',
    )
    request_sequence = models.PositiveIntegerField('申请内趟次序号', null=True, blank=True)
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
    status_before_exception = models.CharField(
        '异常前状态', max_length=20, choices=TransportTaskStatus.choices, blank=True,
    )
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
        constraints = [
            models.UniqueConstraint(
                fields=['source_request', 'request_sequence'],
                name='uniq_transport_request_sequence',
            ),
        ]

    def __str__(self):
        return f"{self.task_no} - {self.status}"

    def clean(self):
        errors = {}
        if self.project_id and self.contract_id:
            if not project_has_contract(self.project, self.contract_id):
                errors['contract'] = '运输任务合同必须属于所选批次。'
        if self.train_group_id and self.project_id:
            if self.train_group.project_id != self.project_id:
                errors['train_group'] = '列车组必须属于运输任务所选批次。'
        if self.source_request_id:
            source = self.source_request
            if self.project_id != source.project_id:
                errors['source_request'] = '来源请车申请必须与运输任务属于同一批次。'
            if source.contract_id and self.contract_id != source.contract_id:
                errors['contract'] = '运输任务合同必须与来源请车申请一致。'
            if source.train_group_id and self.train_group_id != source.train_group_id:
                errors['train_group'] = '运输任务列车组必须与来源请车申请一致。'
            if self.transport_mode != source.request_type:
                errors['transport_mode'] = '运输方式必须与来源请车申请类型一致。'
            if not self.request_sequence:
                errors['request_sequence'] = '来源申请生成的任务必须填写申请内趟次序号。'
        if self.request_sequence is not None and self.request_sequence < 1:
            errors['request_sequence'] = '趟次序号必须为正整数。'
        if errors:
            raise ValidationError(errors)

    # ========== 派车任务状态流转 ==========
    def can_transition_to(self, new_status):
        """主线不可跳状态，已完成/已取消任务不可再进入异常或取消。"""
        if new_status == TransportTaskStatus.EXCEPTION:
            return self.status not in {
                TransportTaskStatus.COMPLETED,
                TransportTaskStatus.CANCELLED,
                TransportTaskStatus.EXCEPTION,
            }
        if new_status == TransportTaskStatus.CANCELLED:
            return self.status not in {
                TransportTaskStatus.COMPLETED,
                TransportTaskStatus.CANCELLED,
            }
        rules = {
            TransportTaskStatus.PENDING_ASSIGN: [TransportTaskStatus.ASSIGNED],
            TransportTaskStatus.ASSIGNED:       [TransportTaskStatus.PENDING_DEPART, TransportTaskStatus.IN_TRANSIT],
            TransportTaskStatus.PENDING_DEPART:  [TransportTaskStatus.IN_TRANSIT],
            TransportTaskStatus.IN_TRANSIT:      [TransportTaskStatus.ARRIVED],
            TransportTaskStatus.ARRIVED:        [TransportTaskStatus.COMPLETED],
            TransportTaskStatus.COMPLETED:       [],
            TransportTaskStatus.EXCEPTION:        [],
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
        linked_plan = getattr(self, 'loading_plan', None)
        if linked_plan is None:
            raise ValueError("缺少关联装车计划，历史任务需先完成现场任务包补录")
        if linked_plan.status != 'completed':
            raise ValueError("关联装车计划尚未完成，不能将任务转为待出发")
        self.status = TransportTaskStatus.PENDING_DEPART
        self.save(update_fields=['status', 'updated_at'])

    def depart(self):
        """出发：待出发 → 运输中（也可装车完成后直接出发）"""
        if self.status != TransportTaskStatus.PENDING_DEPART:
            raise ValueError("只有待出发状态才能发车")
        trip = getattr(self, 'weighing_trip', None)
        if trip is None:
            raise ValueError("缺少关联过磅行程，历史任务需先完成现场任务包补录")
        if not trip.tare_record_id:
            raise ValueError("尚未完成出发称重，不能发车")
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
        loading_plan = getattr(self, 'loading_plan', None)
        unloading_plan = getattr(self, 'unloading_plan', None)
        receipt = getattr(self, 'goods_receipt', None)
        trip = getattr(self, 'weighing_trip', None)
        missing = [
            label for record, label in (
                (loading_plan, '装车计划'),
                (trip, '过磅行程'),
                (unloading_plan, '卸货计划'),
                (receipt, '收货单'),
            )
            if record is None
        ]
        if missing:
            raise ValueError(
                f"历史任务现场任务包不完整（缺少：{'/'.join(missing)}），"
                "必须先完成显式补录与复核，不得直接完成。"
            )
        if loading_plan.status != 'completed':
            raise ValueError("装车计划尚未完成")
        if trip.status != 'completed':
            raise ValueError("过磅行程尚未完成")
        if unloading_plan.status != 'completed':
            raise ValueError("卸货计划尚未完成")
        if receipt.status != 'confirmed':
            raise ValueError("收货尚未确认")
        if self.has_active_exceptions():
            raise ValueError("仍有未关闭异常，不能完成运输任务")
        self.status = TransportTaskStatus.COMPLETED
        from django.utils import timezone
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at', 'updated_at'])

    def enter_exception(self):
        """进入异常：任一状态 → 异常中"""
        if not self.can_transition_to(TransportTaskStatus.EXCEPTION):
            raise ValueError("当前任务状态不允许进入异常")
        self.status_before_exception = self.status
        self.status = TransportTaskStatus.EXCEPTION
        self.exception_flag = 'Y'
        self.save(update_fields=['status_before_exception', 'status', 'exception_flag', 'updated_at'])

    def has_active_exceptions(self):
        logistics_open = self.exceptions.filter(
            status__in=['reported', 'handling', 'resolved'],
        ).exists()
        handling_open = self.handling_exceptions.filter(
            status__in=['reported', 'handling', 'resolved'],
        ).exists()
        return logistics_open or handling_open

    @transaction.atomic
    def resume_from_exception(self):
        if self.status != TransportTaskStatus.EXCEPTION:
            raise ValueError("只有异常中的任务可以恢复")
        if self.has_active_exceptions():
            raise ValueError("仍有未关闭异常，不能恢复任务")
        target = self.status_before_exception or TransportTaskStatus.PENDING_ASSIGN
        if target in {
            TransportTaskStatus.EXCEPTION,
            TransportTaskStatus.COMPLETED,
            TransportTaskStatus.CANCELLED,
        }:
            raise ValueError("异常前状态无效，不能自动恢复")
        self.status = target
        self.status_before_exception = ''
        self.exception_flag = 'N'
        self.save(update_fields=['status', 'status_before_exception', 'exception_flag', 'updated_at'])
        receipt = getattr(self, 'goods_receipt', None)
        if (
            target == TransportTaskStatus.ARRIVED
            and receipt is not None
            and receipt.status == 'disputed'
        ):
            # 争议内容和处理结论保留在收货单及异常记录中；恢复后回到待确认，
            # 允许现场按处理结果重新执行签收，而不是停留在无动作的争议状态。
            receipt.status = 'pending'
            receipt.save(update_fields=['status', 'updated_at'])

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
    train_group = models.ForeignKey(
        'project.TrainGroup', verbose_name='列车组', on_delete=models.PROTECT,
        related_name='railway_plans', null=True, blank=True,
    )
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
    train_group = models.ForeignKey(
        'project.TrainGroup', verbose_name='列车组', on_delete=models.PROTECT,
        related_name='vehicle_requests', null=True, blank=True,
    )
    arrival_plan = models.ForeignKey(
        ArrivalPlan, verbose_name='来源到站计划', on_delete=models.PROTECT,
        related_name='vehicle_requests', null=True, blank=True,
    )
    request_type = models.CharField('申请类型', max_length=20, choices=REQUEST_TYPE, default='highway')
    requested_trip_count = models.PositiveIntegerField('计划汽车趟次数', default=1)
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

    def clean(self):
        errors = {}
        if not self.project_id:
            errors['project'] = '请车申请必须关联批次。'
        if self.project_id and self.contract_id:
            if not project_has_contract(self.project, self.contract_id):
                errors['contract'] = '请车合同必须属于所选批次。'
        if self.requested_trip_count < 1:
            errors['requested_trip_count'] = '计划趟次数必须为正整数。'
        if self.train_group_id and self.project_id:
            if self.train_group.project_id != self.project_id:
                errors['train_group'] = '列车组必须属于请车申请所选批次。'
        if self.arrival_plan_id:
            arrival = self.arrival_plan
            if self.project_id and arrival.project_id != self.project_id:
                errors['arrival_plan'] = '到站计划必须属于请车申请所选批次。'
            arrival_train_id = (
                arrival.railway_plan.train_group_id
                if arrival.railway_plan_id else None
            )
            if self.train_group_id and arrival_train_id and self.train_group_id != arrival_train_id:
                errors['arrival_plan'] = '到站计划必须与所选列车组一致。'
        if errors:
            raise ValidationError(errors)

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

    def submit(self, applicant=''):
        """提交审批：草稿 → 待审批（需具备请车条件）"""
        from core_rules import VehicleRequestRules
        from django.utils import timezone
        if self.status != 'draft':
            raise ValueError("只有草稿状态才能提交")
        # 仅强校验已确认的确定性条件；D04/D11 未确认前，单证和资金只作人工提示。
        VehicleRequestRules.can_submit(self)
        self.status = 'pending'
        self.applicant = applicant
        self.submitted_at = timezone.now()
        self.save(update_fields=['status', 'applicant', 'submitted_at', 'updated_at'])

    def revise(self, applicant=''):
        """驳回申请进入可修订草稿，保留上一轮审批结果供追溯。"""
        if self.status != 'rejected':
            raise ValueError("只有已驳回请车申请才能进入修订")
        self.status = 'draft'
        self.applicant = applicant
        self.save(update_fields=['status', 'applicant', 'updated_at'])

    def resubmit(self, applicant=''):
        """修订完成后再次提交，由服务端记录当前操作人和时间。"""
        if self.status != 'draft' or not (self.approver or self.approval_remark):
            raise ValueError("只有已驳回并进入修订的草稿才能重新提交")
        self.submit(applicant)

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

    def generate_tasks(self):
        """按申请趟次数批量生成运输任务。"""
        from core_rules import VehicleRequestRules

        if not self.pk:
            raise ValueError("请车申请尚未保存")
        with transaction.atomic():
            locked = VehicleRequest.objects.select_for_update().get(pk=self.pk)
            if locked.status != 'approved':
                raise ValueError("只有已通过状态才能生成派车任务")
            tasks = []
            for sequence in range(1, locked.requested_trip_count + 1):
                task = VehicleRequestRules.auto_generate_task(locked, sequence=sequence)
                task.full_clean()
                task.save()
                tasks.append(task)
            locked.status = 'task_generated'
            locked.save(update_fields=['status', 'updated_at'])
        self.status = locked.status
        return tasks

    def generate_task(self):
        """兼容旧单任务接口；批量申请必须使用 generate-tasks。"""
        if self.requested_trip_count != 1:
            raise ValueError("计划趟次数大于1，请使用批量生成任务接口")
        return self.generate_tasks()[0]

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

    def handle(self, target_status, handler, resolution=''):
        """按单向状态机处理异常，关闭后不得回退。"""
        transitions = {
            'reported': {'handling', 'resolved', 'closed'},
            'handling': {'resolved', 'closed'},
            'resolved': {'closed'},
            'closed': set(),
        }
        if target_status not in transitions.get(self.status, set()):
            raise ValueError(
                f'当前异常状态“{self.get_status_display()}”不允许转为“'
                f'{dict(self.STATUS).get(target_status, target_status)}”。'
            )
        resolution = (resolution or '').strip()
        if target_status in {'resolved', 'closed'} and not resolution:
            raise ValueError("解决或关闭异常时必须填写处理结果。")
        from django.utils import timezone

        self.status = target_status
        self.handler = handler
        self.resolution = resolution
        self.resolved_at = (
            timezone.now() if target_status in {'resolved', 'closed'} else None
        )
        self.save(update_fields=[
            'status', 'handler', 'resolution', 'resolved_at', 'updated_at',
        ])
