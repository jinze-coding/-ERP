from django.db import models
from apps.project.models import Project


class CertificateLevel(models.TextChoices):
    CONTRACT = 'contract', '合同级'
    BATCH = 'batch', '批次级'
    VEHICLE = 'vehicle', '单车级'


class CertificateType(models.TextChoices):
    QUALITY = 'quality', '质检证书'
    PHYSICAL = 'physical', '物理性能证书'
    RADIATION = 'radiation', '放射等级证书'
    ORIGIN = 'origin', '产地证书'
    COMMERCIAL = 'commercial', '商业发票'
    PACKING = 'packing', '装箱单'
    CUSTOMS = 'customs', '报关单'
    INSURANCE = 'insurance', '保险单'
    OTHER = 'other', '其他'


class CertificateStatus(models.TextChoices):
    NOT_UPLOADED = 'not_uploaded', '未上传'
    UPLOADED = 'uploaded', '已上传未提交'
    PENDING = 'pending', '待审核'
    APPROVED = 'approved', '审核通过'
    REJECTED = 'rejected', '审核驳回'
    ARCHIVED = 'archived', '已归档'


class CertificateTemplate(models.Model):
    """单证清单配置（模板，非实例）"""
    name = models.CharField('证书类型', max_length=100, choices=CertificateType.choices)
    level = models.CharField('单证级别', max_length=20, choices=CertificateLevel.choices, default=CertificateLevel.BATCH)
    is_required = models.BooleanField('是否必填', default=True)
    valid_days = models.IntegerField('有效期(天)', null=True, blank=True)
    remark = models.TextField('备注', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '单证类型配置'
        verbose_name_plural = '单证类型配置'
        ordering = ['name']

    def __str__(self):
        return f"{self.get_name_display()} {self.get_level_display()} {'必填' if self.is_required else '选填'}"


class CertificateRecord(models.Model):
    """单证记录"""
    project = models.ForeignKey(Project, verbose_name='批次', on_delete=models.CASCADE, related_name='certificates')
    level = models.CharField('单证级别', max_length=20, choices=CertificateLevel.choices, default=CertificateLevel.BATCH)
    cert_type = models.CharField('证书类型', max_length=20, choices=CertificateType.choices)
    is_required = models.BooleanField('是否必填', default=True)
    certificate_no = models.CharField('证书编号', max_length=100, blank=True)

    # 基本信息
    issuer = models.CharField('发证机构', max_length=200, blank=True)
    issue_date = models.DateField('发证日期', null=True, blank=True)
    expire_date = models.DateField('到期日期', null=True, blank=True)

    # 文件
    file_path = models.CharField('文件路径', max_length=500, blank=True)
    file_name = models.CharField('文件名', max_length=200, blank=True)

    # 审核归档
    status = models.CharField('状态', max_length=20, choices=CertificateStatus.choices, default=CertificateStatus.NOT_UPLOADED)
    reviewer = models.CharField('审核人', max_length=100, blank=True)
    reviewed_at = models.DateTimeField('审核时间', null=True, blank=True)
    review_remark = models.TextField('审核备注', blank=True)

    # 归档
    archived_at = models.DateTimeField('归档时间', null=True, blank=True)
    archive_location = models.CharField('归档位置', max_length=200, blank=True)

    # 留痕
    history = models.JSONField('操作历史', default=list, blank=True)

    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '单证记录'
        verbose_name_plural = '单证记录'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.project_no} - {self.get_cert_type_display()}"

    def _add_history(self, action, operator='', remark=''):
        from django.utils import timezone
        hist = self.history or []
        hist.append({
            'action': action,
            'operator': operator,
            'remark': remark,
            'time': timezone.now().isoformat(),
        })
        self.history = hist

    def file_url(self):
        """Rule 5: 文件可预览/下载的URL"""
        path = (self.file_path or '').strip()
        if not path:
            return None
        if path.startswith(('http://', 'https://', '/media/')):
            return path
        return f"/media/{path.lstrip('/')}"

    # ========== 单证状态流转 ==========
    FLOW_NEXT = {
        CertificateStatus.NOT_UPLOADED: CertificateStatus.UPLOADED,
        CertificateStatus.UPLOADED: CertificateStatus.PENDING,
        CertificateStatus.PENDING: [CertificateStatus.APPROVED, CertificateStatus.REJECTED],
        CertificateStatus.REJECTED: CertificateStatus.UPLOADED,
        CertificateStatus.APPROVED: CertificateStatus.ARCHIVED,
        CertificateStatus.ARCHIVED: [],
    }

    def can_transition_to(self, new_status):
        next_val = self.FLOW_NEXT.get(self.status)
        if isinstance(next_val, list):
            return new_status in next_val
        return new_status == next_val

    def _transition_to(self, new_status, operator='', remark=''):
        old = self.status
        self.status = new_status
        self._add_history(f'status_change: {old} -> {new_status}', operator, remark)
        self.save(update_fields=['status', 'history', 'updated_at'])

    def upload(self, file_path='', file_name='', operator=''):
        """上传文件：未上传 → 已上传未提交"""
        if self.status != CertificateStatus.NOT_UPLOADED:
            raise ValueError("只有未上传状态才能执行上传")
        if not file_path or not file_path.strip():
            raise ValueError("请先上传单证文件")
        self.file_path = file_path
        self.file_name = file_name
        self.status = CertificateStatus.UPLOADED
        self._add_history('upload', operator, file_name)
        self.save(update_fields=[
            'file_path', 'file_name', 'status', 'history', 'updated_at',
        ])

    def submit(self, operator=''):
        """提交审核：已上传未提交 → 待审核"""
        from core_rules import CertificateRules
        if self.status != CertificateStatus.UPLOADED:
            raise ValueError("只有已上传未提交状态才能提交审核")
        CertificateRules.can_submit_for_approval(self)
        self._transition_to(CertificateStatus.PENDING, operator)

    def approve(self, reviewer='', remark=''):
        """审核通过：待审核 → 审核通过"""
        if self.status != CertificateStatus.PENDING:
            raise ValueError("只有待审核状态才能审核")
        from django.utils import timezone
        self.status = CertificateStatus.APPROVED
        self.reviewer = reviewer
        self.reviewed_at = timezone.now()
        self.review_remark = remark
        self._add_history('approve', reviewer, remark)
        self.save(update_fields=[
            'status', 'reviewer', 'reviewed_at', 'review_remark',
            'history', 'updated_at',
        ])

    def reject(self, reviewer='', remark=''):
        """审核驳回：待审核 → 审核驳回 → 重新上传"""
        from core_rules import CertificateRules
        if self.status != CertificateStatus.PENDING:
            raise ValueError("只有待审核状态才能驳回")
        CertificateRules.require_reason_on_reject(self, remark)
        from django.utils import timezone
        self.status = CertificateStatus.REJECTED
        self.reviewer = reviewer
        self.reviewed_at = timezone.now()
        self.review_remark = remark
        self._add_history('reject', reviewer, remark)
        self.save(update_fields=['status', 'reviewer', 'reviewed_at', 'review_remark', 'history', 'updated_at'])

    def re_upload(self, file_path='', file_name='', operator=''):
        """重新上传：审核驳回 → 已上传未提交"""
        if self.status != CertificateStatus.REJECTED:
            raise ValueError("只有审核驳回状态才能重新上传")
        if not file_path or not file_path.strip():
            raise ValueError("请先上传新的单证文件")
        old_file_path = self.file_path
        self.file_path = file_path
        self.file_name = file_name
        self.status = CertificateStatus.UPLOADED
        self.reviewer = ''
        self.reviewed_at = None
        self.review_remark = ''
        self._add_history(
            're_upload', operator,
            f'{old_file_path or "-"} -> {file_path}; {file_name}',
        )
        self.save(update_fields=[
            'file_path', 'file_name', 'status', 'reviewer', 'reviewed_at',
            'review_remark', 'history', 'updated_at',
        ])

    def archive(self, operator='', archive_location=''):
        """归档：审核通过 → 已归档"""
        if self.status != CertificateStatus.APPROVED:
            raise ValueError("只有审核通过状态才能归档")
        from django.utils import timezone
        self.archived_at = timezone.now()
        self.archive_location = archive_location
        self.status = CertificateStatus.ARCHIVED
        self._add_history('archive', operator, archive_location)
        self.save(update_fields=[
            'status', 'archived_at', 'archive_location', 'history',
            'updated_at',
        ])
