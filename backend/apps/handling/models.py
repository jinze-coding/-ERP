from django.db import models
from django.utils import timezone
from apps.project.models import Project
from apps.partner.models import Site
from apps.logistics.models import TransportTask


class ArrivalNotice(models.Model):
    STATUS = [
        ('pending', '待通知'), ('notified', '已通知'),
        ('confirmed', '已确认'), ('cancelled', '已取消'),
    ]
    notice_no = models.CharField('通知单号', max_length=50, unique=True)
    task = models.ForeignKey(TransportTask, verbose_name='运输任务', on_delete=models.CASCADE, related_name='arrival_notices')
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='arrival_notices', null=True, blank=True)
    destination_site = models.ForeignKey(Site, verbose_name='到站', on_delete=models.PROTECT)
    estimated_arrival = models.DateTimeField('预计到达时间', null=True, blank=True)
    actual_arrival = models.DateTimeField('实际到达时间', null=True, blank=True)
    cargo_weight = models.DecimalField('货物重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='pending')
    notify_time = models.DateTimeField('通知时间', null=True, blank=True)
    notifier = models.CharField('通知人', max_length=100, blank=True)
    receiver_contact = models.CharField('收货方联系方式', max_length=200, blank=True)
    receiver_confirmed = models.BooleanField('收货方已确认', default=False)
    receiver_confirmed_at = models.DateTimeField('确认时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '到站通知'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.notice_no}"

    def send_notification(self, notifier):
        if self.status != 'pending':
            raise ValueError("只有待通知状态才能发送到站通知")
        if not notifier:
            raise ValueError("通知人不能为空")
        self.status = 'notified'
        self.notify_time = timezone.now()
        self.notifier = notifier
        self.save(update_fields=['status', 'notify_time', 'notifier', 'updated_at'])

    def confirm_arrival(self, actual_arrival=None):
        if self.status != 'notified':
            raise ValueError("只有已通知状态才能确认到站")
        if self.task.source_request_id and self.task.status != 'arrived':
            raise ValueError("运输任务尚未到达，不能确认到站通知")
        now = timezone.now()
        self.status = 'confirmed'
        self.actual_arrival = actual_arrival or now
        self.receiver_confirmed = True
        self.receiver_confirmed_at = now
        self.save(update_fields=[
            'status', 'actual_arrival', 'receiver_confirmed',
            'receiver_confirmed_at', 'updated_at',
        ])


class UnloadingCondition(models.Model):
    CHECK_RESULT = [('pass', '通过'), ('fail', '不通过'), ('pending', '待检查')]
    notice = models.ForeignKey(ArrivalNotice, verbose_name='到站通知', on_delete=models.CASCADE, related_name='conditions')
    check_item = models.CharField('检查项目', max_length=100)
    check_result = models.CharField('检查结果', max_length=20, choices=CHECK_RESULT, default='pending')
    check_value = models.CharField('检查值', max_length=200, blank=True)
    standard = models.CharField('标准要求', max_length=200, blank=True)
    checker = models.CharField('检查人', max_length=100, blank=True)
    checked_at = models.DateTimeField('检查时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)

    class Meta:
        verbose_name = '卸货条件检查'
        verbose_name_plural = verbose_name
        ordering = ['id']

    def record_check(self, check_result, checker, check_value=None, remark=None):
        if check_result not in {'pass', 'fail'}:
            raise ValueError("检查结果只能为通过或不通过")
        if not checker:
            raise ValueError("检查人不能为空")
        self.check_result = check_result
        self.checker = checker
        self.checked_at = timezone.now()
        update_fields = ['check_result', 'checker', 'checked_at']
        if check_value is not None:
            self.check_value = check_value
            update_fields.append('check_value')
        if remark is not None:
            self.remark = remark
            update_fields.append('remark')
        self.save(update_fields=update_fields)


class LoadingPlan(models.Model):
    STATUS = [('planned', '已计划'), ('loading', '装货中'), ('completed', '已完成'), ('cancelled', '已取消')]
    plan_no = models.CharField('计划编号', max_length=50, unique=True)
    task = models.OneToOneField(
        TransportTask, verbose_name='运输任务', on_delete=models.PROTECT,
        related_name='loading_plan', null=True, blank=True,
    )
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='loading_plans', null=True, blank=True)
    origin_site = models.ForeignKey(Site, verbose_name='装货站点', on_delete=models.PROTECT, related_name='loading_plans')
    planned_date = models.DateField('计划装货日期', null=True, blank=True)
    actual_date = models.DateField('实际装货日期', null=True, blank=True)
    cargo_description = models.CharField('货物描述', max_length=500, blank=True)
    planned_weight = models.DecimalField('计划重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    actual_weight = models.DecimalField('实际重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    vehicle_plate = models.CharField('车牌号', max_length=20, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='planned')
    loading_start = models.DateTimeField('装货开始时间', null=True, blank=True)
    loading_end = models.DateTimeField('装货完成时间', null=True, blank=True)
    signer = models.CharField('签字人', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '装车计划'
        verbose_name_plural = verbose_name
        ordering = ['-planned_date']

    def __str__(self):
        return f"{self.plan_no}"

    def start_loading(self):
        """
        规则1：装车执行前必须存在装车计划
        """
        from core_rules import HandlingRules
        HandlingRules.require_loading_plan(self.project)
        if self.status != 'planned':
            raise ValueError("只有已计划状态才能开始装货")
        if self.task_id and self.task.status != 'assigned':
            raise ValueError("只有已分配的运输任务才能开始装货")
        self.status = 'loading'
        self.loading_start = timezone.now()
        self.save(update_fields=['status', 'loading_start', 'updated_at'])

    def complete_loading(self, signer, actual_weight=None):
        if self.status != 'loading':
            raise ValueError("只有装货中状态才能完成装货")
        if not signer:
            raise ValueError("签字人不能为空")
        self.status = 'completed'
        self.loading_end = timezone.now()
        self.actual_date = timezone.localdate()
        self.signer = signer
        update_fields = [
            'status', 'loading_end', 'actual_date', 'signer', 'updated_at',
        ]
        if actual_weight is not None:
            self.actual_weight = actual_weight
            update_fields.append('actual_weight')
        self.save(update_fields=update_fields)
        if self.task_id:
            self.task.start_loading()


class UnloadingPlan(models.Model):
    STATUS = [('planned', '已计划'), ('unloading', '卸货中'), ('completed', '已完成'), ('cancelled', '已取消')]
    plan_no = models.CharField('计划编号', max_length=50, unique=True)
    task = models.OneToOneField(
        TransportTask, verbose_name='运输任务', on_delete=models.PROTECT,
        related_name='unloading_plan', null=True, blank=True,
    )
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='unloading_plans', null=True, blank=True)
    arrival_notice = models.ForeignKey(ArrivalNotice, verbose_name='到站通知', on_delete=models.SET_NULL, null=True, blank=True, related_name='unloading_plans')
    destination_site = models.ForeignKey(Site, verbose_name='卸货站点', on_delete=models.PROTECT, related_name='unloading_plans')
    planned_date = models.DateField('计划卸货日期', null=True, blank=True)
    actual_date = models.DateField('实际卸货日期', null=True, blank=True)
    cargo_description = models.CharField('货物描述', max_length=500, blank=True)
    planned_weight = models.DecimalField('计划重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    actual_weight = models.DecimalField('实际重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    vehicle_plate = models.CharField('车牌号', max_length=20, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='planned')
    unloading_start = models.DateTimeField('卸货开始时间', null=True, blank=True)
    unloading_end = models.DateTimeField('卸货完成时间', null=True, blank=True)
    receiver_signer = models.CharField('收货方签字', max_length=100, blank=True)
    site_signer = models.CharField('场地方签字', max_length=100, blank=True)
    quality_check_no = models.CharField('质检单号', max_length=50, blank=True)
    scene_photos = models.JSONField('现场照片', default=list, blank=True)  # 规则3：卸货完成前必须采集现场照片
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '卸货计划'
        verbose_name_plural = verbose_name
        ordering = ['-planned_date']

    def __str__(self):
        return f"{self.plan_no}"

    def start_unloading(self):
        if self.status != 'planned':
            raise ValueError("只有已计划状态才能开始卸货")
        from core_rules import HandlingRules
        if self.task_id and self.task.status != 'arrived':
            raise ValueError("运输任务尚未到达，不能开始卸货")
        if self.task_id:
            trip = getattr(self.task, 'weighing_trip', None)
            if not trip or trip.status != 'completed':
                raise ValueError("到达称重、必要复磅及差异处理尚未完成，不能开始卸货")
        if self.arrival_notice_id and self.arrival_notice.status != 'confirmed':
            raise ValueError("到站通知尚未确认，不能开始卸货")
        HandlingRules.check_unloading_conditions(
            self.project,
            notice=self.arrival_notice,
        )
        self.status = 'unloading'
        self.unloading_start = timezone.now()
        self.save(update_fields=['status', 'unloading_start', 'updated_at'])

    def complete_unloading(
        self,
        receiver_signer,
        site_signer,
        scene_photos,
        actual_weight=None,
    ):
        if self.status != 'unloading':
            raise ValueError("只有卸货中状态才能完成卸货")
        from core_rules import HandlingRules
        HandlingRules.require_scene_photos(scene_photos)
        HandlingRules.require_receiver_signer(receiver_signer)
        if not site_signer:
            raise ValueError("场地方签字人不能为空")
        self.status = 'completed'
        self.unloading_end = timezone.now()
        self.actual_date = timezone.localdate()
        self.receiver_signer = receiver_signer
        self.site_signer = site_signer
        self.scene_photos = scene_photos
        update_fields = [
            'status', 'unloading_end', 'actual_date', 'receiver_signer',
            'site_signer', 'scene_photos', 'updated_at',
        ]
        if actual_weight is not None:
            self.actual_weight = actual_weight
            update_fields.append('actual_weight')
        self.save(update_fields=update_fields)
        if self.task_id:
            self.task.unloading_finished_at = self.unloading_end
            self.task.unloading_signer = site_signer
            self.task.save(update_fields=[
                'unloading_finished_at', 'unloading_signer', 'updated_at',
            ])


class GoodsReceipt(models.Model):
    STATUS = [('pending', '待确认'), ('confirmed', '已确认'), ('disputed', '有异议')]
    receipt_no = models.CharField('收货单号', max_length=50, unique=True)
    task = models.OneToOneField(
        TransportTask, verbose_name='运输任务', on_delete=models.PROTECT,
        related_name='goods_receipt', null=True, blank=True,
    )
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='goods_receipts', null=True, blank=True)
    unloading_plan = models.ForeignKey(UnloadingPlan, verbose_name='卸货计划', on_delete=models.SET_NULL, null=True, blank=True, related_name='receipts')
    cargo_description = models.CharField('货物描述', max_length=500, blank=True)
    declared_weight = models.DecimalField('申报重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    actual_weight = models.DecimalField('实收重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    weight_difference = models.DecimalField('重量差(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    quality_check_no = models.CharField('质检单号', max_length=50, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='pending')
    receipt_date = models.DateField('收货日期', null=True, blank=True)
    receiver = models.CharField('收货人', max_length=100, blank=True)
    receiver_confirmed = models.BooleanField('收货方已确认', default=False)
    receiver_confirmed_at = models.DateTimeField('收货方确认时间', null=True, blank=True)
    supplier_confirmed = models.BooleanField('供货方已确认', default=False)
    dispute_reason = models.TextField('异议原因', blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '收货确认'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.receipt_no}"

    def save(self, *args, **kwargs):
        if self.declared_weight is not None and self.actual_weight is not None:
            self.weight_difference = self.actual_weight - self.declared_weight
            update_fields = kwargs.get('update_fields')
            if update_fields is not None and 'weight_difference' not in update_fields:
                kwargs['update_fields'] = [*update_fields, 'weight_difference']
        else:
            self.weight_difference = None
        super().save(*args, **kwargs)

    def confirm_receipt(self, receiver):
        if self.status != 'pending':
            raise ValueError("只有待确认状态才能确认收货")
        if not receiver:
            raise ValueError("收货人不能为空")
        if self.task_id:
            if not self.unloading_plan_id or self.unloading_plan.status != 'completed':
                raise ValueError("卸货计划尚未完成，不能确认收货")
            trip = getattr(self.task, 'weighing_trip', None)
            if not trip or trip.status != 'completed':
                raise ValueError("过磅行程尚未完成，不能确认收货")
            if trip.net_weight is not None:
                self.actual_weight = trip.net_weight
        now = timezone.now()
        self.status = 'confirmed'
        self.receipt_date = timezone.localdate()
        self.receiver = receiver
        self.receiver_confirmed = True
        self.receiver_confirmed_at = now
        self.supplier_confirmed = True
        self.dispute_reason = ''
        update_fields = [
            'status', 'receipt_date', 'receiver', 'receiver_confirmed',
            'receiver_confirmed_at', 'supplier_confirmed', 'dispute_reason',
            'updated_at',
        ]
        if self.actual_weight is not None:
            update_fields.append('actual_weight')
        self.save(update_fields=update_fields)
        if self.task_id:
            self.task.complete()

    def raise_dispute(self, receiver, reason):
        if self.status != 'pending':
            raise ValueError("只有待确认状态才能提出异议")
        reason = (reason or '').strip()
        if not reason:
            raise ValueError("提出异议时必须填写原因")
        if not receiver:
            raise ValueError("收货人不能为空")
        self.status = 'disputed'
        self.receipt_date = timezone.localdate()
        self.receiver = receiver
        self.receiver_confirmed = False
        self.receiver_confirmed_at = None
        self.supplier_confirmed = False
        self.dispute_reason = reason
        self.save(update_fields=[
            'status', 'receipt_date', 'receiver', 'receiver_confirmed',
            'receiver_confirmed_at', 'supplier_confirmed', 'dispute_reason',
            'updated_at',
        ])


class HandlingExceptionType(models.TextChoices):
    LOADING = 'loading', '装货异常'
    UNLOADING = 'unloading', '卸货异常'
    WEIGHING = 'weighing', '过磅异常'
    QUALITY = 'quality', '质检异常'
    SAFETY = 'safety', '安全异常'
    OTHER = 'other', '其他'


class HandlingException(models.Model):
    """规则5：装卸异常单独登记"""
    exception_no = models.CharField('异常编号', max_length=50, unique=True)
    task = models.ForeignKey(
        TransportTask, verbose_name='运输任务', on_delete=models.PROTECT,
        related_name='handling_exceptions', null=True, blank=True,
    )
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='handling_exceptions')
    exception_type = models.CharField('异常类型', max_length=20, choices=HandlingExceptionType.choices)
    handling_type = models.CharField('作业类型', max_length=20, choices=[
        ('loading', '装货'), ('unloading', '卸货'), ('weighing', '过磅'),
    ])
    description = models.TextField('异常描述')
    severity = models.CharField('严重程度', max_length=10, choices=[('low', '轻微'), ('medium', '中等'), ('high', '严重')], default='medium')
    status = models.CharField('处理状态', max_length=20, choices=[
        ('reported', '已上报'), ('handling', '处理中'), ('resolved', '已解决'), ('closed', '已关闭'),
    ], default='reported')
    reporter = models.CharField('上报人', max_length=100, blank=True)
    handler = models.CharField('处理人', max_length=100, blank=True)
    handled_at = models.DateTimeField('处理时间', null=True, blank=True)
    resolution = models.TextField('处理结果', blank=True)
    scene_photos = models.JSONField('现场照片', default=list, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '装卸异常'
        verbose_name_plural = '装卸异常'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.exception_no}"

    def start_handling(self, handler):
        if self.status != 'reported':
            raise ValueError("只有已上报异常可以开始处理")
        self.status = 'handling'
        self.handler = handler
        self.save(update_fields=['status', 'handler'])

    def resolve(self, handler, resolution):
        if self.status not in {'reported', 'handling'}:
            raise ValueError("只有未关闭异常可以解决")
        resolution = (resolution or '').strip()
        if not resolution:
            raise ValueError("解决异常必须填写处理结果")
        self.status = 'resolved'
        self.handler = handler
        self.handled_at = timezone.now()
        self.resolution = resolution
        self.save(update_fields=['status', 'handler', 'handled_at', 'resolution'])

    def close(self, handler, resolution=''):
        if self.status not in {'reported', 'handling', 'resolved'}:
            raise ValueError("异常已经关闭")
        resolution = (resolution or self.resolution or '').strip()
        if not resolution:
            raise ValueError("关闭异常必须填写处理结果")
        self.status = 'closed'
        self.handler = handler
        self.handled_at = timezone.now()
        self.resolution = resolution
        self.save(update_fields=['status', 'handler', 'handled_at', 'resolution'])
