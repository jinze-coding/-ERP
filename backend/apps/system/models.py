from django.db import models
from django.contrib.auth.models import User


class Role(models.Model):
    """角色"""
    name = models.CharField('角色名称', max_length=100, unique=True)
    code = models.CharField('角色代码', max_length=50, unique=True)
    permissions = models.JSONField('权限列表', default=list, blank=True)  # ['user.view', 'project.add', ...]
    description = models.TextField('描述', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '角色'
        verbose_name_plural = verbose_name
        ordering = ['code']

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    """用户扩展信息"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField('手机', max_length=20, blank=True)
    department = models.CharField('部门', max_length=100, blank=True)
    employee_no = models.CharField('工号', max_length=50, blank=True)
    roles = models.ManyToManyField(Role, verbose_name='角色', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.user.username


class ApprovalFlow(models.Model):
    """审批流配置"""
    FLOW_STATUS = [('draft','草稿'),('active','生效'),('disabled','禁用')]
    name = models.CharField('流名称', max_length=200)
    flow_type = models.CharField('业务类型', max_length=50)  # settlement/purchase/payment/...
    steps = models.JSONField('审批步骤', default=list, blank=True)
    # steps: [{order:1, role:'财务', approvers:['张三','李四']}, ...]
    status = models.CharField('状态', max_length=20, choices=FLOW_STATUS, default='draft')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '审批流'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.flow_type})"


class SystemConfig(models.Model):
    """系统参数"""
    key = models.CharField('参数键', max_length=100, unique=True)
    value = models.TextField('参数值', blank=True)
    group = models.CharField('分组', max_length=50, blank=True)  # common/settlement/weighing/...
    label = models.CharField('显示名称', max_length=200, blank=True)
    description = models.CharField('描述', max_length=300, blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '系统参数'
        verbose_name_plural = verbose_name
        ordering = ['group', 'key']

    def __str__(self):
        return f"{self.label or self.key} = {self.value[:30]}"


class SerialNumberRule(models.Model):
    """编码规则"""
    entity = models.CharField('业务对象', max_length=50, unique=True)  # contract/project/alert/...
    prefix = models.CharField('前缀', max_length=20, blank=True)
    date_format = models.CharField('日期格式', max_length=20, blank=True)  # YYYYMMDD
    sequence_start = models.IntegerField('起始序号', default=1)
    sequence_width = models.IntegerField('序号宽度', default=4)
    description = models.CharField('描述', max_length=200, blank=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '编码规则'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.entity


class OperationLog(models.Model):
    """操作日志"""
    METHOD_CHOICES = [('GET','查询'),('POST','新增'),('PUT','修改'),('PATCH','部分修改'),('DELETE','删除')]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='operation_logs')
    username = models.CharField('用户名', max_length=100)
    method = models.CharField('请求方法', max_length=10)
    path = models.CharField('请求路径', max_length=300)
    ip_address = models.GenericIPAddressField('IP地址', null=True, blank=True)
    user_agent = models.TextField('User-Agent', blank=True)
    request_body = models.TextField('请求体', blank=True)
    response_status = models.IntegerField('响应状态', null=True, blank=True)
    duration_ms = models.IntegerField('耗时(ms)', null=True, blank=True)
    error_message = models.TextField('错误信息', blank=True)
    created_at = models.DateTimeField('操作时间', auto_now_add=True)

    class Meta:
        verbose_name = '操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.username} {self.method} {self.path} {self.created_at}"


class DataDictionary(models.Model):
    """数据字典"""
    category = models.CharField('分类', max_length=50, db_index=True)
    key = models.CharField('键', max_length=100, db_index=True)
    value = models.CharField('值', max_length=300)
    sort_order = models.IntegerField('排序', default=0)
    is_active = models.BooleanField('启用', default=True)
    remark = models.CharField('备注', max_length=200, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '数据字典'
        verbose_name_plural = verbose_name
        ordering = ['category', 'sort_order', 'key']
        unique_together = ['category', 'key']

    def __str__(self):
        return f"{self.category} - {self.key} = {self.value}"
