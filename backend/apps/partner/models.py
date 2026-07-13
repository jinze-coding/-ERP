from django.db import models


class PartnerType(models.TextChoices):
    SUPPLIER = 'supplier', '供应商'
    FIRST_BUYER = 'first_buyer', '第一买家'
    SECOND_BUYER = 'second_buyer', '第二买家'
    LOGISTICS = 'logistics', '物流商'
    RECEIVING_UNIT = 'receiving_unit', '收货单位'
    BOTH = 'both', '供应商/客户'


class Partner(models.Model):
    code = models.CharField('编码', max_length=50, unique=True)
    name = models.CharField('名称', max_length=200)
    short_name = models.CharField('简称', max_length=100, blank=True)
    partner_type = models.CharField('类型', max_length=100, choices=PartnerType.choices, default=PartnerType.SUPPLIER)
    contact_person = models.CharField('联系人', max_length=100, blank=True)
    phone = models.CharField('联系电话', max_length=30, blank=True)
    address = models.CharField('地址', max_length=500, blank=True)
    business_license_no = models.CharField('营业执照号', max_length=50, blank=True)
    tax_no = models.CharField('税号', max_length=50, blank=True)
    bank_name = models.CharField('开户行', max_length=100, blank=True)
    bank_account = models.CharField('银行账号', max_length=50, blank=True)
    region = models.CharField('所属地区', max_length=100, blank=True)
    settlement_method = models.CharField('结算方式', max_length=50, blank=True)
    credit_limit = models.DecimalField('信用额度(元)', max_digits=14, decimal_places=2, default=0)
    qualification_status = models.CharField('资质状态', max_length=20, choices=[
        ('valid', '有效'), ('expired', '已过期'), ('missing', '缺失'), ('none', '未录入'),
    ], default='none')
    vehicle_count = models.IntegerField('车辆数', default=0)
    remark = models.TextField('备注', blank=True)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '合作伙伴'
        verbose_name_plural = verbose_name
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Vehicle(models.Model):
    plate_no = models.CharField('车牌号', max_length=20, unique=True)
    vehicle_type = models.CharField('车型', max_length=50, blank=True)
    capacity = models.DecimalField('载重(吨)', max_digits=10, decimal_places=2, default=0)
    driver = models.ForeignKey('Driver', verbose_name='主驾司机', on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicles_as_main')
    is_active = models.BooleanField('启用', default=True)

    class Meta:
        verbose_name = '车辆'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.plate_no


class Driver(models.Model):
    name = models.CharField('姓名', max_length=100)
    id_card_no = models.CharField('身份证号', max_length=20, unique=True)
    phone = models.CharField('联系电话', max_length=30)
    license_no = models.CharField('驾驶证号', max_length=30, blank=True)
    is_active = models.BooleanField('启用', default=True)

    class Meta:
        verbose_name = '司机'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Escort(models.Model):
    name = models.CharField('姓名', max_length=100)
    id_card_no = models.CharField('身份证号', max_length=20, unique=True)
    phone = models.CharField('联系电话', max_length=30)
    is_active = models.BooleanField('启用', default=True)

    class Meta:
        verbose_name = '押运员'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Site(models.Model):
    name = models.CharField('站点名称', max_length=200)
    site_type = models.CharField('站点类型', max_length=20, choices=[
        ('origin', '发货地'),
        ('transit', '中转站'),
        ('destination', '目的地'),
        ('warehouse', '仓库'),
    ])
    address = models.CharField('地址', max_length=500, blank=True)
    contact = models.CharField('联系人', max_length=100, blank=True)
    phone = models.CharField('联系电话', max_length=30, blank=True)
    remark = models.TextField('备注', blank=True)

    class Meta:
        verbose_name = '物流站点'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name
