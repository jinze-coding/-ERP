from django.db import models
from apps.project.models import Project


class ContractExecutionReport(models.Model):
    """合同执行报表"""
    contract_no = models.CharField('合同编号', max_length=50, blank=True)
    contract_type = models.CharField('合同类型', max_length=20, blank=True)  # purchase / sales
    product_name = models.CharField('货品', max_length=200, blank=True)
    total_quantity = models.DecimalField('合同总量', max_digits=10, decimal_places=3, null=True, blank=True)
    delivered_quantity = models.DecimalField('已交货量', max_digits=10, decimal_places=3, null=True, blank=True)
    delivery_rate = models.DecimalField('交货率(%)', max_digits=5, decimal_places=2, null=True, blank=True)
    status = models.CharField('执行状态', max_length=20, blank=True)
    report_date = models.DateField('报表日期', auto_now_add=True)

    class Meta:
        verbose_name = '合同执行报表'
        verbose_name_plural = verbose_name
        ordering = ['-report_date']


class BatchProgressReport(models.Model):
    """批次进度报表"""
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='progress_reports')
    progress_rate = models.DecimalField('进度比例(%)', max_digits=5, decimal_places=2, null=True, blank=True)
    current_status = models.CharField('当前状态', max_length=50, blank=True)
    report_date = models.DateField('报表日期', auto_now_add=True)

    class Meta:
        verbose_name = '批次进度报表'
        verbose_name_plural = verbose_name
        ordering = ['-report_date']


class SettlementReport(models.Model):
    """奖惩结算报表"""
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='settlement_reports')
    reward_amount = models.DecimalField('奖励金额', max_digits=12, decimal_places=2, null=True, blank=True)
    penalty_amount = models.DecimalField('惩罚金额', max_digits=12, decimal_places=2, null=True, blank=True)
    net_amount = models.DecimalField('净奖罚额', max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField('状态', max_length=20, blank=True)
    report_date = models.DateField('报表日期', auto_now_add=True)

    class Meta:
        verbose_name = '奖惩结算报表'
        verbose_name_plural = verbose_name
        ordering = ['-report_date']


class ProfitAnalysisReport(models.Model):
    """利润分析报表"""
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT, related_name='profit_reports')
    purchase_amount = models.DecimalField('采购合同额', max_digits=15, decimal_places=2, null=True, blank=True)
    sales_amount = models.DecimalField('销售合同额', max_digits=15, decimal_places=2, null=True, blank=True)
    purchase_tax = models.DecimalField('采购税额', max_digits=12, decimal_places=2, null=True, blank=True)
    sales_tax = models.DecimalField('销售税额', max_digits=12, decimal_places=2, null=True, blank=True)
    purchase_extra = models.DecimalField('采购附加费', max_digits=12, decimal_places=2, null=True, blank=True)
    sales_extra = models.DecimalField('销售附加费', max_digits=12, decimal_places=2, null=True, blank=True)
    reward = models.DecimalField('奖励', max_digits=12, decimal_places=2, null=True, blank=True)
    penalty = models.DecimalField('惩罚', max_digits=12, decimal_places=2, null=True, blank=True)
    profit = models.DecimalField('利润', max_digits=12, decimal_places=2, null=True, blank=True)
    profit_rate = models.DecimalField('利润率(%)', max_digits=6, decimal_places=3, null=True, blank=True)
    report_date = models.DateField('报表日期', auto_now_add=True)

    class Meta:
        verbose_name = '利润分析报表'
        verbose_name_plural = verbose_name
        ordering = ['-report_date']
