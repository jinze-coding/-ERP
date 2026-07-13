from django.db import models


class TaxRateTemplate(models.Model):
    """税率模板"""
    name = models.CharField('模板名称', max_length=100)
    tax_rate = models.DecimalField('税率(%)', max_digits=5, decimal_places=2)
    tax_type = models.CharField('税种', max_length=20, choices=[
        ('vat', '增值税'),
        ('customs', '关税'),
        ('other', '其他'),
    ], default='vat')
    remark = models.TextField('备注', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '税率模板'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.name} ({self.tax_rate}%)"


class QualityTemplate(models.Model):
    """质检模板"""
    name = models.CharField('模板名称', max_length=200)
    inspection_items = models.TextField('检验项目（JSON格式）', blank=True,
        help_text='格式：[{"item":"外观","standard":"无裂纹","method":"目测"},{"item":"尺寸","standard":"±2mm","method":"卡尺"}]')
    grade_levels = models.TextField('等级标准（JSON格式）', blank=True,
        help_text='格式：[{"grade":"A级","min_weight":10,"description":"优等"}]')
    is_active = models.BooleanField('启用', default=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '质检模板'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class RewardPunishmentTemplate(models.Model):
    """奖惩模板"""
    name = models.CharField('模板名称', max_length=200)
    rules = models.TextField('奖惩规则（JSON格式）', blank=True,
        help_text='格式：[{"type":"reward","condition":"提前1天","amount":500},{"type":"punishment","condition":"延迟1天","amount":200}]')
    is_active = models.BooleanField('启用', default=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '奖惩模板'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class SettlementTemplate(models.Model):
    """结算模板"""
    name = models.CharField('模板名称', max_length=200)
    payment_stages = models.TextField('付款阶段（JSON格式）', blank=True,
        help_text='格式：[{"stage":1,"name":"预付款","ratio":80,"trigger":"sign"},{"stage":2,"name":"到货款","ratio":20,"trigger":"arrive"}]')
    settlement_method = models.CharField('结算方式', max_length=20, choices=[
        ('by_weight', '按重量'),
        ('by_quantity', '按数量'),
        ('by_contract', '按合同总价'),
    ], default='by_weight')
    price_unit = models.CharField('计价单位', max_length=20, choices=[
        ('ton', '元/吨'),
        ('piece', '元/块'),
        ('m2', '元/平方米'),
        ('lump', '总价'),
    ], default='ton')
    is_active = models.BooleanField('启用', default=True)
    remark = models.TextField('备注', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '结算模板'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name
