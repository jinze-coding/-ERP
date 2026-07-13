from django.db import models
from apps.project.models import Project


class AlertType(models.TextChoices):
    QUALITY = 'quality', '质量预警'
    DELIVERY = 'delivery', '交货预警'
    PAYMENT = 'payment', '付款预警'
    WEIGHING = 'weighing', '过磅预警'
    TRANSPORT = 'transport', '运输预警'
    CONTRACT = 'contract', '合同预警'
    INVENTORY = 'inventory', '库存预警'
    SAFETY = 'safety', '安全预警'


class AlertLevel(models.TextChoices):
    INFO = 'info', '提示'
    WARNING = 'warning', '警告'
    ERROR = 'error', '严重'
    CRITICAL = 'critical', '紧急'


class AlertStatus(models.TextChoices):
    PENDING = 'pending', '待处理'
    HANDLING = 'handling', '处理中'
    RESOLVED = 'resolved', '已解决'
    DISMISSED = 'dismissed', '已驳回'
    CLOSED = 'closed', '已关闭'


class Alert(models.Model):
    """预警主表"""
    alert_no = models.CharField('预警编号', max_length=50, unique=True)
    alert_type = models.CharField('预警类型', max_length=20, choices=AlertType.choices)
    alert_level = models.CharField('预警级别', max_length=20, choices=AlertLevel.choices)
    title = models.CharField('预警标题', max_length=300)
    content = models.TextField('预警内容', blank=True)
    project = models.ForeignKey(Project, verbose_name='关联批次', on_delete=models.SET_NULL, null=True, blank=True, related_name='alerts')
    source = models.CharField('来源', max_length=100, blank=True)  # 系统/模块名
    status = models.CharField('状态', max_length=20, choices=AlertStatus.choices, default=AlertStatus.PENDING)
    is_read = models.BooleanField('已读', default=False)
    handler = models.CharField('处理人', max_length=100, blank=True)
    handle_time = models.DateTimeField('处理时间', null=True, blank=True)
    resolved_time = models.DateTimeField('解决时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '预警'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.alert_no} - {self.title}"


class AlertHandleRecord(models.Model):
    """预警处理记录"""
    alert = models.ForeignKey(Alert, verbose_name='预警', on_delete=models.CASCADE, related_name='handle_records')
    handle_type = models.CharField('处理方式', max_length=50, blank=True)  # 处理/驳回/升级
    handle_content = models.TextField('处理说明')
    handler = models.CharField('处理人', max_length=100)
    created_at = models.DateTimeField('处理时间', auto_now_add=True)

    class Meta:
        verbose_name = '预警处理记录'
        verbose_name_plural = verbose_name
        ordering = ['created_at']

    def __str__(self):
        return f"{self.alert.alert_no} - {self.created_at}"
