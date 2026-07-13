from django.db import models


class ProductCategory(models.Model):
    name = models.CharField('分类名称', max_length=100)
    parent = models.ForeignKey('self', verbose_name='上级分类', on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '产品分类'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Unit(models.Model):
    name = models.CharField('单位名称', max_length=20)
    code = models.CharField('单位代码', max_length=10, unique=True)

    class Meta:
        verbose_name = '计量单位'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Product(models.Model):
    code = models.CharField('产品编号', max_length=50, unique=True)
    name = models.CharField('产品名称', max_length=200)
    category = models.ForeignKey(ProductCategory, verbose_name='产品分类', on_delete=models.PROTECT)
    unit = models.ForeignKey(Unit, verbose_name='计量单位', on_delete=models.PROTECT)
    spec = models.CharField('规格', max_length=200, blank=True)
    color = models.CharField('颜色/花色', max_length=100, blank=True)
    origin = models.CharField('产地', max_length=100, blank=True)
    remark = models.TextField('备注', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '矿石产品'
        verbose_name_plural = verbose_name
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"
