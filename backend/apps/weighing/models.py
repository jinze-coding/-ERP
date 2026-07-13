from django.db import models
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

    # ========== 过磅状态流转 ==========
    def weigh_depart(self, tare_weight, tare_site=None, operator=''):
        """出发称重（皮重）：待出发称重 → 已出发称重"""
        if self.status != WeighingStatus.PENDING_DEPART:
            raise ValueError("只有待出发称重状态才能进行出发称重")
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.TARE,
            weight=tare_weight,
            site=tare_site,
            operator=operator,
        )
        self.tare_record = record
        self.status = WeighingStatus.DEPART_WEIGHED
        self.save(update_fields=['tare_record', 'status', 'updated_at'])
        return record

    def arrive_weigh(self, gross_weight, gross_site=None, operator=''):
        """到达称重（毛重）：已出发称重 → 已到达称重 或 差异待处理"""
        if self.status != WeighingStatus.DEPART_WEIGHED:
            raise ValueError("只有已出发称重状态才能进行到达称重")
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.GROSS_ARRIVED,
            weight=gross_weight,
            site=gross_site,
            operator=operator,
        )
        self.gross_record = record
        # 计算差异
        if self.tare_record and gross_weight:
            diff = abs(float(gross_weight) - float(self.tare_record.weight))
            if diff > float(self.diff_threshold):
                self.status = WeighingStatus.DIFF_PENDING
                self.abnormal_flag = 'Y'
            else:
                self.net_weight = gross_weight - self.tare_record.weight
                self.status = WeighingStatus.ARRIVAL_WEIGHED
        else:
            self.status = WeighingStatus.ARRIVAL_WEIGHED
        self.save(update_fields=['gross_record', 'status', 'net_weight', 'abnormal_flag', 'updated_at'])
        return record

    def request_reweigh(self):
        """申请复磅：已到达称重 → 待复磅"""
        if self.status != WeighingStatus.ARRIVAL_WEIGHED:
            raise ValueError("只有已到达称重状态才能申请复磅")
        self.status = WeighingStatus.PENDING_REWEIGH
        self.save(update_fields=['status', 'updated_at'])

    def reweigh_done(self, new_gross_weight, operator=''):
        """复磅完成：待复磅 → 已复磅 → 差异待处理 或 已完成"""
        if self.status != WeighingStatus.PENDING_REWEIGH:
            raise ValueError("只有待复磅状态才能完成复磅")
        from apps.weighing.models import WeighingRecord, WeighingType
        record = WeighingRecord.objects.create(
            trip=self,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type=WeighingType.GROSS_ARRIVED,
            weight=new_gross_weight,
            operator=operator,
            is_reweigh=True,
            original_record=self.gross_record,
        )
        self.gross_record = record
        diff = abs(float(new_gross_weight) - float(self.tare_record.weight))
        if diff > float(self.diff_threshold):
            self.status = WeighingStatus.DIFF_PENDING
            self.abnormal_flag = 'Y'
        else:
            self.net_weight = new_gross_weight - self.tare_record.weight
            self.status = WeighingStatus.REWEIGHED
        self.save(update_fields=['gross_record', 'status', 'net_weight', 'abnormal_flag', 'updated_at'])
        return record

    def resolve_diff(self):
        """差异处理完成：差异待处理 → 已完成（异常关闭后）"""
        if self.status != WeighingStatus.DIFF_PENDING:
            raise ValueError("只有在差异待处理状态才能处理差异")
        self.status = WeighingStatus.COMPLETED
        self.abnormal_flag = 'N'
        self.save(update_fields=['status', 'abnormal_flag', 'updated_at'])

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
        from decimal import Decimal
        project = self.project
        if not project:
            return
        completed_trips = project.weighing_trips.filter(
            status__in=[WeighingStatus.ARRIVAL_WEIGHED, WeighingStatus.REWEIGHED, WeighingStatus.COMPLETED]
        )
        total_net = sum(
            Decimal(str(t.net_weight or 0))
            for t in completed_trips
        )
        project.actual_qty = total_net
        project.save(update_fields=['actual_qty', 'updated_at'])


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
