from django.db import models
from apps.project.models import Project


class InspectionRequest(models.Model):
    """送检申请"""
    QUALITY_STATUS = [
        ('pending', '待送检'), ('submitted', '已送检'),
        ('pending_report', '待出报告'), ('report_ready', '已出报告'),
        ('confirmed', '已确认'),
    ]
    REQUEST_TYPE = [('quality', '质检'), ('physical', '物理'), ('radiation', '放射'), ('other', '其他')]
    request_no = models.CharField('申请单号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.PROTECT,
        related_name='inspection_requests', null=True, blank=True)
    train_group = models.ForeignKey(
        'project.TrainGroup', verbose_name='列车组', on_delete=models.PROTECT,
        related_name='inspection_requests', null=True, blank=True,
    )
    request_type = models.CharField('申请类型', max_length=20, choices=REQUEST_TYPE, default='quality')
    sample_count = models.IntegerField('样品数量', null=True, blank=True)
    sample_description = models.CharField('样品描述', max_length=500, blank=True)
    testing_agency = models.CharField('检测机构', max_length=200, blank=True)
    expected_date = models.DateField('期望检测日期', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=QUALITY_STATUS, default='pending')
    applicant = models.CharField('申请人', max_length=100, blank=True)
    submitted_at = models.DateTimeField('提交时间', null=True, blank=True)
    approver = models.CharField('审批人', max_length=100, blank=True)
    approved_at = models.DateTimeField('审批时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '送检申请'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.request_no}"

    def submit(self):
        """送检：待送检 → 已送检"""
        if self.status != 'pending':
            raise ValueError("只有待送检状态才能提交")
        self.status = 'submitted'
        from django.utils import timezone
        self.submitted_at = timezone.now()
        self.save(update_fields=['status', 'submitted_at', 'updated_at'])


class SampleRegistration(models.Model):
    """检样登记"""
    STATUS = [('registered', '已登记'), ('sent', '已送检'), ('testing', '检测中'),
              ('completed', '已完成'), ('returned', '已退样')]
    registration_no = models.CharField('登记单号', max_length=50, unique=True)
    request = models.ForeignKey(InspectionRequest, verbose_name='送检申请',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='samples')
    project = models.ForeignKey(Project, verbose_name='批次',
        on_delete=models.PROTECT, related_name='samples', null=True, blank=True)
    sample_no = models.CharField('样品编号', max_length=50)
    sample_name = models.CharField('样品名称', max_length=200)
    sample_source = models.CharField('样品来源', max_length=200, blank=True)
    sampling_time = models.DateTimeField('采样时间', null=True, blank=True)
    sampling_location = models.CharField('采样地点', max_length=200, blank=True)
    sample_quantity = models.DecimalField('样品数量', max_digits=10, decimal_places=3, null=True, blank=True)
    sample_status = models.CharField('样品状态', max_length=20, choices=STATUS, default='registered')
    testing_lab = models.CharField('检测实验室', max_length=200, blank=True)
    lab_contact = models.CharField('实验室联系人', max_length=100, blank=True)
    received_at = models.DateTimeField('实验室接收时间', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '检样登记'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.registration_no}"


class InspectionResult(models.Model):
    """检验结果"""
    RESULT_STATUS = [('pending', '待录入'), ('recorded', '已录入'),
                    ('verified', '已核实'), ('disputed', '有异议')]
    sample = models.ForeignKey(SampleRegistration, verbose_name='样品',
        on_delete=models.CASCADE, related_name='results')
    result_no = models.CharField('结果单号', max_length=50, unique=True)
    indicator_name = models.CharField('指标名称', max_length=100)
    indicator_value = models.DecimalField('指标值', max_digits=10, decimal_places=4, null=True, blank=True)
    indicator_unit = models.CharField('单位', max_length=30, blank=True)
    standard_value = models.CharField('标准值', max_length=100, blank=True)
    standard_range_min = models.DecimalField('标准范围下限', max_digits=10, decimal_places=4, null=True, blank=True)
    standard_range_max = models.DecimalField('标准范围上限', max_digits=10, decimal_places=4, null=True, blank=True)
    is_passed = models.BooleanField('是否合格', null=True, blank=True)
    test_method = models.CharField('检测方法', max_length=200, blank=True)
    tester = models.CharField('检测员', max_length=100, blank=True)
    tested_at = models.DateTimeField('检测时间', null=True, blank=True)
    fe_content = models.DecimalField('铁含量(%)', max_digits=6, decimal_places=4, null=True, blank=True)
    moisture = models.DecimalField('水分(%)', max_digits=6, decimal_places=4, null=True, blank=True)
    sulfur = models.DecimalField('硫(%)', max_digits=6, decimal_places=4, null=True, blank=True)
    phosphorus = models.DecimalField('磷(%)', max_digits=6, decimal_places=4, null=True, blank=True)
    impurity = models.DecimalField('杂质(%)', max_digits=6, decimal_places=4, null=True, blank=True)
    particle_size = models.CharField('粒度', max_length=100, blank=True)
    is_qualified = models.CharField('是否达标', max_length=10, blank=True)
    report_file_url = models.CharField('报告文件', max_length=500, blank=True)
    qc_remark = models.TextField('质检备注', blank=True)
    status = models.CharField('状态', max_length=20, choices=RESULT_STATUS, default='pending')

    # 规则3+4：奖罚金额（自动计算 + 人工调整需填原因）
    deduction_amount = models.DecimalField('扣款金额(元)', max_digits=12, decimal_places=2,
        null=True, blank=True, help_text='质检不合格扣款')
    reward_amount = models.DecimalField('奖励金额(元)', max_digits=12, decimal_places=2,
        null=True, blank=True, help_text='质检达标奖励')
    penalty_amount = models.DecimalField('罚款金额(元)', max_digits=12, decimal_places=2,
        null=True, blank=True, help_text='质检违规罚款')
    adjustment_remark = models.TextField('调整原因', blank=True,
        help_text='规则4：人工调整奖惩金额必须填写原因')

    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '检验结果'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.result_no}"

    def compare_with_contract(self):
        """
        规则2：检验结果与合同基准值自动比对
        从 project.purchase_contract.qc_template 读取基准值，自动判定是否合格
        """
        import json
        project = self.sample.project if self.sample else None
        if not project or not project.purchase_contract:
            return
        qc_template = getattr(project.purchase_contract, 'qc_template', None)
        if not qc_template:
            return
        items = json.loads(qc_template.inspection_items or '{}')
        item_config = items.get(self.indicator_name, {})
        std_min = item_config.get('min')
        std_max = item_config.get('max')
        if std_min is not None and self.indicator_value is not None:
            self.standard_range_min = std_min
        if std_max is not None and self.indicator_value is not None:
            self.standard_range_max = std_max
            self.is_passed = float(std_min or 0) <= float(self.indicator_value) <= float(std_max)
        self.is_qualified = '是' if self.is_passed else '否'
        self.save(update_fields=['is_passed', 'is_qualified',
                                 'standard_range_min', 'standard_range_max', 'updated_at'])

    def auto_calc_reward_penalty(self):
        """规则3：根据奖惩模板自动生成奖罚金额"""
        from core_rules import QualityRules
        project = self.sample.project if self.sample else None
        if not project:
            return
        amounts = QualityRules.auto_calc_reward_penalty(project)
        self.deduction_amount = amounts.get('deduction')
        self.reward_amount = amounts.get('reward')
        self.penalty_amount = amounts.get('penalty')
        self.save(update_fields=['deduction_amount', 'reward_amount', 'penalty_amount', 'updated_at'])

    def adjust_amount(self, field, new_value, adjustment_remark=''):
        """规则4：人工调整奖惩金额必须填写原因"""
        if not adjustment_remark or not adjustment_remark.strip():
            raise ValueError("人工调整奖惩金额必须填写原因")
        setattr(self, field, new_value)
        self.adjustment_remark = (self.adjustment_remark or '') + \
            f"\n[{field}: {new_value}] 原因: {adjustment_remark}"
        self.save(update_fields=[field, 'adjustment_remark', 'updated_at'])


class ReportUpload(models.Model):
    """报告上传"""
    STATUS = [('pending', '待上传'), ('uploaded', '已上传'),
              ('reviewed', '已审核'), ('archived', '已归档')]
    REPORT_TYPE = [('quality', '质检报告'), ('physical', '物性报告'),
                   ('radiation', '放射报告'), ('other', '其他')]
    report_no = models.CharField('报告编号', max_length=50, unique=True)
    project = models.ForeignKey(Project, verbose_name='批次',
        on_delete=models.PROTECT, related_name='quality_reports', null=True, blank=True)
    sample = models.ForeignKey(SampleRegistration, verbose_name='样品',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    report_type = models.CharField('报告类型', max_length=20, choices=REPORT_TYPE, blank=True)
    report_title = models.CharField('报告标题', max_length=200)
    report_date = models.DateField('报告日期', null=True, blank=True)
    file_path = models.CharField('文件路径', max_length=500, blank=True)
    file_name = models.CharField('文件名', max_length=200, blank=True)
    issuer = models.CharField('发证机构', max_length=200, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS, default='pending')
    uploader = models.CharField('上传人', max_length=100, blank=True)
    uploaded_at = models.DateTimeField('上传时间', null=True, blank=True)
    reviewer = models.CharField('审核人', max_length=100, blank=True)
    reviewed_at = models.DateTimeField('审核时间', null=True, blank=True)
    review_remark = models.TextField('审核备注', blank=True)

    # 规则5：检验报告作为结算依据归档
    is_settlement_basis = models.BooleanField('是否结算依据', default=False,
        help_text='规则5：检验报告作为结算依据归档')
    settlement = models.ForeignKey('payment.FinalSettlement', verbose_name='关联结算单',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='quality_reports')

    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '报告上传'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.report_no}"

    def archive_for_settlement(self, settlement_obj=None):
        """
        规则5：检验报告归档为结算依据
        审核通过后，可标记为结算依据并关联结算单
        """
        if self.status != 'reviewed':
            raise ValueError("只有已审核状态才能归档为结算依据")
        self.is_settlement_basis = True
        if settlement_obj:
            self.settlement = settlement_obj
        self.status = 'archived'
        self.save(update_fields=['is_settlement_basis', 'settlement', 'status', 'updated_at'])


class QualityRules:
    """10.8 质检规则"""

    @staticmethod
    def auto_calc_reward_penalty(project):
        """
        规则3：根据奖惩模板自动生成奖罚金额
        返回 {reward, penalty, deduction}
        """
        from decimal import Decimal
        from apps.templates.models import RewardPunishmentTemplate
        result = {'reward': Decimal('0'), 'penalty': Decimal('0'), 'deduction': Decimal('0')}
        if not project or not project.purchase_contract:
            return result
        template = getattr(project.purchase_contract, 'reward_template', None)
        if not template:
            template = RewardPunishmentTemplate.objects.filter(is_active=True).first()
        if not template:
            return result
        import json
        rules = json.loads(template.rules or '{}')
        from apps.quality.models import InspectionResult
        results = InspectionResult.objects.filter(
            sample__project=project,
            status__in=['recorded', 'verified']
        )
        reward_ratio = Decimal(str(rules.get('reward_ratio', 0)))
        penalty_ratio = Decimal(str(rules.get('penalty_ratio', 0)))
        deduction_per_failed = Decimal(str(rules.get('deduction_per_failed', 0)))
        contract_amount = Decimal(str(project.purchase_contract.total_amount or 0))
        failed_count = results.filter(is_passed=False).count()
        total_count = results.count()
        if total_count > 0:
            qualified_rate = (total_count - failed_count) / Decimal(str(total_count))
            reward_threshold = Decimal(str(rules.get('reward_threshold', 0.95)))
            penalty_threshold = Decimal(str(rules.get('penalty_threshold', 0.90)))
            if qualified_rate >= reward_threshold:
                result['reward'] = contract_amount * reward_ratio / Decimal('100')
            elif qualified_rate < penalty_threshold:
                result['penalty'] = contract_amount * penalty_ratio / Decimal('100')
        result['deduction'] = deduction_per_failed * Decimal(str(failed_count))
        return result
