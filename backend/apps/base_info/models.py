from django.db import models


class Warehouse(models.Model):
    """仓库/货场"""
    name = models.CharField('仓库名称', max_length=200)
    warehouse_type = models.CharField('类型', max_length=20, choices=[
        ('warehouse', '仓库'),
        ('yard', '货场'),
        ('transit', '中转站'),
    ], default='warehouse')
    address = models.CharField('地址', max_length=500, blank=True)
    contact = models.CharField('联系人', max_length=100, blank=True)
    phone = models.CharField('联系电话', max_length=30, blank=True)
    capacity = models.DecimalField('容量(吨)', max_digits=10, decimal_places=2, default=0)
    remark = models.TextField('备注', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '仓库/货场'
        verbose_name_plural = verbose_name
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """货品"""
    code = models.CharField('货品编号', max_length=50, unique=True, blank=True)
    name = models.CharField('货品名称', max_length=200)
    specification = models.CharField('规格', max_length=100, blank=True)
    unit = models.CharField('单位', max_length=20, default='吨')
    default_tax_template = models.CharField('默认税率模板', max_length=50, blank=True)
    default_qc_template = models.CharField('默认质检模板', max_length=50, blank=True)
    default_reward_template = models.CharField('默认奖惩模板', max_length=50, blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '货品'
        verbose_name_plural = verbose_name
        ordering = ['name']

    def __str__(self):
        return f"{self.name} {self.specification}"


class Unit(models.Model):
    """计量单位"""
    name = models.CharField('单位名称', max_length=50)
    code = models.CharField('单位代码', max_length=20, unique=True)
    is_active = models.BooleanField('启用', default=True)

    class Meta:
        verbose_name = '计量单位'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class PriceType(models.Model):
    """价格类型"""
    name = models.CharField('名称', max_length=100)
    code = models.CharField('代码', max_length=50, unique=True)
    description = models.TextField('描述', blank=True)
    is_active = models.BooleanField('启用', default=True)

    class Meta:
        verbose_name = '价格类型'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name
