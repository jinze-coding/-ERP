from decimal import Decimal, InvalidOperation

from django.db import models, transaction
from django.utils import timezone

from apps.common.api_utils import generate_business_no
from apps.project.models import Project
from apps.partner.models import Vehicle, Site


class WeighingType(models.TextChoices):
    TARE = 'tare', '皮重（空车）'
    GROSS_LOADED = 'gross_loaded', '毛重（装货后）'
    GROSS_ARRIVED = 'gross_arrived', '毛重（到货后）'


class WeighingStatus(models.TextChoices):
    """过磅行程状态"""
    PENDING_DEPART = 'pending_depart', '待出发称重'
    DEPART_WEIGHED = 'depart_weighed', '已出发称重'
    PENDING_ARRIVAL = 'pending_arrival', '待到达称重'
    ARRIVAL_WEIGHED = 'arrival_weighed', '已到达称重'
    PENDING_REWEIGH = 'pending_reweigh', '待复磅'
    REWEIGHED = 'reweighed', '已复磅'
    DIFF_PENDING = 'diff_pending', '差异待处理'
    COMPLETED = 'completed', '已完成'


class WeighingTrip(models.Model):
    """过磅行程（一次完整的皮重→毛重过程）"""
    trip_no = models.CharField('行程编号', max_length=50, unique=True)
    transport_task = models.OneToOneField(
        'logistics.TransportTask', verbose_name='运输任务', on_delete=models.PROTECT,
        related_name='weighing_trip', null=True, blank=True,
    )
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='weighing_trips')
    vehicle = models.ForeignKey(Vehicle, verbose_name='车辆', on_delete=models.PROTECT)
    trip_count = models.IntegerField('第几次运输', default=1, help_text='同批次内第几次运输')
    status = models.CharField('状态', max_length=20, choices=WeighingStatus.choices, default=WeighingStatus.PENDING_DEPART)

    # 差异阈值（吨），超过则进入差异待处理
    diff_threshold = models.DecimalField('差异阈值(吨)', max_digits=8, decimal_places=3, default=1.0)

    # 皮重记录
    tare_record = models.OneToOneField('WeighingRecord', verbose_name='皮重记录',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='tare_of_trip')

    # 毛重记录
    gross_record = models.OneToOneField('WeighingRecord', verbose_name='毛重记录',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='gross_of_trip')

    # 净重（自动计算）
    net_weight = models.DecimalField('净重(吨)', max_digits=10, decimal_places=3, null=True, blank=True,
        help_text='毛重 - 皮重')

    # 过磅站点
    tare_site = models.ForeignKey(Site, verbose_name='皮重站点', on_delete=models.SET_NULL, null=True, blank=True, related_name='tare_trips')
    gross_site = models.ForeignKey(Site, verbose_name='毛重站点', on_delete=models.SET_NULL, null=True, blank=True, related_name='gross_trips')

    slip_file_url = models.CharField('磅单附件', max_length=500, blank=True)
    abnormal_flag = models.CharField('异常标记', max_length=1, default='N')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '过磅行程'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.trip_no} - {self.project.project_no} - 第{self.trip_count}次"

    def clean(self):
        from django.core.exceptions import ValidationError

        errors = {}
        if self.transport_task_id:
            if self.project_id != self.transport_task.project_id:
                errors['project'] = '称重行程批次必须与运输任务一致。'
            if self.transport_task.vehicle_id and self.vehicle_id != self.transport_task.vehicle_id:
                errors['vehicle'] = '称重车辆必须与运输任务一致。'
        if errors:
            raise ValidationError(errors)

    # ========== 过磅状态流转 ==========
    @staticmethod
    def _positive_weight(value, label):
        try:
            weight = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError(f"{label}必须是有效数字") from exc
        if weight <= 0:
            raise ValueError(f"{label}必须大于0")
        return weight

    @transaction.atomic
    def weigh_depart(self, tare_weight, tare_site=None, operator=''):
        """出发称重（皮重）：待出发称重 → 已出发称重"""
        if self.status != WeighingStatus.PENDING_DEPART:
            raise ValueError("只有待出发称重状态才能进行出发称重")
        if self.transport_task_id and self.transport_task.status != 'pending_depart':
            raise ValueError("运输任务尚未完成装车，不能进行出发称重")
        tare_weight = self._positive_weight(tare_weight, '皮重')
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            weighing_no=generate_business_no('WG'),
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.TARE,
            weighing_time=timezone.now(),
            weight=tare_weight,
            site=tare_site,
            operator=operator,
        )
        self.tare_record = record
        self.tare_site = tare_site
        self.status = WeighingStatus.DEPART_WEIGHED
        self.save(update_fields=['tare_record', 'tare_site', 'status', 'updated_at'])
        return record

    @transaction.atomic
    def arrive_weigh(self, gross_weight, gross_site=None, operator=''):
        """到达称重（毛重）：已出发称重 → 已到达称重。"""
        if self.status != WeighingStatus.DEPART_WEIGHED:
            raise ValueError("只有已出发称重状态才能进行到达称重")
        if self.transport_task_id and self.transport_task.status != 'arrived':
            raise ValueError("运输任务尚未到达，不能进行到达称重")
        if not self.tare_record_id:
            raise ValueError("缺少皮重记录，不能进行到达称重")
        gross_weight = self._positive_weight(gross_weight, '毛重')
        tare_weight = Decimal(str(self.tare_record.weight))
        if gross_weight <= tare_weight:
            raise ValueError("毛重必须大于皮重")
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            weighing_no=generate_business_no('WG'),
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.GROSS_ARRIVED,
            weighing_time=timezone.now(),
            weight=gross_weight,
            site=gross_site,
            operator=operator,
        )
        self.gross_record = record
        self.gross_site = gross_site
        self.net_weight = gross_weight - tare_weight
        self.status = WeighingStatus.ARRIVAL_WEIGHED
        self.abnormal_flag = 'N'
        self.save(update_fields=[
            'gross_record', 'gross_site', 'status', 'net_weight',
            'abnormal_flag', 'updated_at',
        ])
        return record

    def request_reweigh(self):
        """申请复磅：已到达称重 → 待复磅"""
        if self.status != WeighingStatus.ARRIVAL_WEIGHED:
            raise ValueError("只有已到达称重状态才能申请复磅")
        self.status = WeighingStatus.PENDING_REWEIGH
        self.save(update_fields=['status', 'updated_at'])

    @transaction.atomic
    def reweigh_done(self, new_gross_weight, operator='', site=None):
        """复磅完成：待复磅 → 已复磅 → 差异待处理 或 已完成"""
        if self.status != WeighingStatus.PENDING_REWEIGH:
            raise ValueError("只有待复磅状态才能完成复磅")
        if not self.tare_record_id or not self.gross_record_id:
            raise ValueError("复磅前必须存在原皮重和毛重记录")
        new_gross_weight = self._positive_weight(new_gross_weight, '复磅毛重')
        tare_weight = Decimal(str(self.tare_record.weight))
        if new_gross_weight <= tare_weight:
            raise ValueError("复磅毛重必须大于皮重")
        original_gross = self.gross_record
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            weighing_no=generate_business_no('WG'),
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.GROSS_ARRIVED,
            weighing_time=timezone.now(),
            weight=new_gross_weight,
            site=site or original_gross.site,
            operator=operator,
            is_reweigh=True,
            original_record=original_gross,
        )
        self.gross_record = record
        self.gross_site = record.site
        self.net_weight = new_gross_weight - tare_weight
        diff = abs(new_gross_weight - Decimal(str(original_gross.weight)))
        if diff > Decimal(str(self.diff_threshold)):
            self.status = WeighingStatus.DIFF_PENDING
            self.abnormal_flag = 'Y'
        else:
            self.status = WeighingStatus.REWEIGHED
            self.abnormal_flag = 'N'
        self.save(update_fields=[
            'gross_record', 'gross_site', 'status', 'net_weight',
            'abnormal_flag', 'updated_at',
        ])
        if self.status == WeighingStatus.DIFF_PENDING and self.transport_task_id:
            from apps.handling.models import HandlingException
            from apps.logistics.models import TransportTask

            task = TransportTask.objects.select_for_update().get(
                pk=self.transport_task_id,
            )
            if task.status != 'exception':
                task.enter_exception()
            HandlingException.objects.create(
                exception_no=generate_business_no('HEX'),
                task=task,
                project=task.project,
                exception_type='weighing',
                handling_type='weighing',
                description=(
                    f'复磅毛重与原毛重相差 {diff} 吨，'
                    f'超过阈值 {self.diff_threshold} 吨。'
                ),
                reporter=operator,
            )
        return record

    @transaction.atomic
    def resolve_diff(self, operator=''):
        """差异处理完成：差异待处理 → 已完成（异常关闭后）"""
        if self.status != WeighingStatus.DIFF_PENDING:
            raise ValueError("只有在差异待处理状态才能处理差异")
        if not self.tare_record_id or not self.gross_record_id:
            raise ValueError("缺少有效皮重或毛重记录")
        self.net_weight = Decimal(str(self.gross_record.weight)) - Decimal(str(self.tare_record.weight))
        self.status = WeighingStatus.COMPLETED
        self.abnormal_flag = 'N'
        self.save(update_fields=['net_weight', 'status', 'abnormal_flag', 'updated_at'])
        if self.transport_task_id:
            from apps.handling.models import HandlingException

            active_exceptions = HandlingException.objects.select_for_update().filter(
                task_id=self.transport_task_id,
                exception_type='weighing',
                status__in=['reported', 'handling'],
            )
            for exception in active_exceptions:
                exception.resolve(
                    operator or '系统',
                    '重量差异已处理，本次过磅以有效复磅结果作为现场净重候选。',
                )
        self.sync_to_project()

    @transaction.atomic
    def complete(self):
        """完成：已到达称重 / 已复磅 → 已完成"""
        if self.status not in [WeighingStatus.ARRIVAL_WEIGHED, WeighingStatus.REWEIGHED]:
            raise ValueError("只有在到达称重或已复磅状态才能完成")
        self.status = WeighingStatus.COMPLETED
        self.save(update_fields=['status', 'updated_at'])
        self.sync_to_project()

    def sync_to_project(self):
        """
        规则5：单车净重汇总回写至批次重量汇总
        累加所有已完成 trip 的净重，写入 project.actual_qty
        """
        if not self.project_id:
            return
        with transaction.atomic():
            project = Project.objects.select_for_update().get(pk=self.project_id)
            completed_trips = project.weighing_trips.filter(
                status=WeighingStatus.COMPLETED,
            )
            total_net = sum(
                (Decimal(str(t.net_weight or 0)) for t in completed_trips),
                Decimal('0'),
            )
            project.actual_qty = total_net
            project.save(update_fields=['actual_qty', 'updated_at'])
        self.project.actual_qty = total_net


class WeighingRecord(models.Model):
    """过磅记录"""
    weighing_no = models.CharField('过磅单号', max_length=50, unique=True)
    trip = models.ForeignKey(WeighingTrip, verbose_name='过磅行程', on_delete=models.CASCADE,
        related_name='records', null=True, blank=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='weighing_records', null=True, blank=True)
    vehicle = models.ForeignKey(Vehicle, verbose_name='车辆', on_delete=models.PROTECT)
    weighing_type = models.CharField('过磅类型', max_length=20, choices=WeighingType.choices)
    weighing_time = models.DateTimeField('过磅时间', null=True, blank=True)
    weight = models.DecimalField('重量(吨)', max_digits=10, decimal_places=3, null=True, blank=True)
    site = models.ForeignKey(Site, verbose_name='过磅站点', on_delete=models.SET_NULL, null=True, blank=True)
    operator = models.CharField('操作员', max_length=100, blank=True)
    is_reweigh = models.BooleanField('是否复磅', default=False)
    original_record = models.ForeignKey('WeighingRecord', verbose_name='原记录', on_delete=models.SET_NULL, null=True, blank=True, related_name='reweigh_records')
    slip_file_url = models.CharField('磅单附件', max_length=500, blank=True)
    abnormal_flag = models.CharField('异常标记', max_length=1, default='N')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '过磅记录'
        verbose_name_plural = '过磅记录'
        ordering = ['-weighing_time']

    def __str__(self):
        return f"{self.weighing_no} - {self.get_weighing_type_display()} - {self.weight}吨"
