"""
Usage: python manage.py seed_common_products
"""
from django.core.management.base import BaseCommand
from apps.common.models import Product, ProductCategory, Unit


class Command(BaseCommand):
    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('开始创建货品测试数据（common models）...'))

        # 单位
        units = [
            dict(name='湿吨', code='WET_T'),
            dict(name='干吨', code='DRY_T'),
            dict(name='吨', code='T'),
            dict(name='立方米', code='M3'),
        ]
        unit_map = {}
        for u in units:
            obj, created = Unit.objects.update_or_create(code=u['code'], defaults=u)
            unit_map[u['code']] = obj
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 单位: {obj.name}')

        # 分类（无 code 字段，用 name 唯一识别）
        categories = [
            dict(name='铁矿石'),
            dict(name='球团矿'),
            dict(name='烧结矿'),
            dict(name='块矿'),
        ]
        cat_map = {}
        for c in categories:
            obj, created = ProductCategory.objects.update_or_create(name=c['name'], defaults=c)
            cat_map[c['name']] = obj
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 分类: {obj.name}')

        # 货品（common models，有外键 category/unit）
        products = [
            dict(code='FE001', name='铁矿石（澳粉）', spec='Fe 62%', color='红棕色', origin='澳大利亚',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='产地皮尔巴拉地区，主流中高品粉矿', is_active=True),
            dict(code='FE002', name='铁矿石（巴西粉）', spec='Fe 63.5%', color='深灰色', origin='巴西',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='淡水河谷产，高品低杂', is_active=True),
            dict(code='FE003', name='铁矿石（南非粉）', spec='Fe 60%', color='灰褐色', origin='南非',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='SSFT粉，铁含量稳定', is_active=True),
            dict(code='FE004', name='铁矿石（印度粉）', spec='Fe 58%', color='红褐色', origin='印度',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='高铝高硅，性价比较低', is_active=True),
            dict(code='FE005', name='PB粉', spec='Fe 61.5%', color='深红色', origin='澳大利亚',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='必和必拓出品，铝含量较低', is_active=True),
            dict(code='FE006', name='麦克粉', spec='Fe 60.5%', color='暗红色', origin='澳大利亚',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='力拓产，品位稳定', is_active=True),
            dict(code='FE007', name='杨迪粉', spec='Fe 58%', color='黄褐色', origin='澳大利亚',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='力拓产，低品高烧损', is_active=True),
            dict(code='FE008', name='卡粉', spec='Fe 65%', color='黑灰色', origin='巴西',
                 category=cat_map['铁矿石'], unit=unit_map['DRY_T'],
                 remark='淡水河谷高品产品', is_active=True),
            dict(code='FE009', name='SSFT', spec='Fe 63%', color='灰绿色', origin='南非',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='南非半锰矿，锶含量高', is_active=True),
            dict(code='FE010', name='火箭粉', spec='Fe 62.5%', color='棕红色', origin='澳大利亚',
                 category=cat_map['铁矿石'], unit=unit_map['WET_T'],
                 remark='FMG产，性价比较高', is_active=True),
            dict(code='PE001', name='球团矿（智利）', spec='Fe 65%', color='灰黑色', origin='智利',
                 category=cat_map['球团矿'], unit=unit_map['DRY_T'],
                 remark='优质球团，适合高炉', is_active=True),
            dict(code='PE002', name='球团矿（巴西）', spec='Fe 64%', color='灰黑色', origin='巴西',
                 category=cat_map['球团矿'], unit=unit_map['DRY_T'],
                 remark='冷态强度好', is_active=True),
            dict(code='PE003', name='球团矿（澳大利亚）', spec='Fe 63%', color='灰黑色', origin='澳大利亚',
                 category=cat_map['球团矿'], unit=unit_map['DRY_T'],
                 remark='FMG球团品牌', is_active=True),
            dict(code='SI001', name='烧结矿（一级）', spec='Fe 56%', color='黑灰色', origin='国内',
                 category=cat_map['烧结矿'], unit=unit_map['T'],
                 remark='一级品，转鼓指数≥75%', is_active=True),
            dict(code='SI002', name='烧结矿（二级）', spec='Fe 54%', color='黑灰色', origin='国内',
                 category=cat_map['烧结矿'], unit=unit_map['T'],
                 remark='二级品，转鼓指数≥65%', is_active=True),
            dict(code='LU001', name='块矿（纽曼块）', spec='Fe 63%', color='黑褐色', origin='澳大利亚',
                 category=cat_map['块矿'], unit=unit_map['T'],
                 remark='块状铁矿，筛分后入炉', is_active=True),
            dict(code='LU002', name='块矿（罗伊山块）', spec='Fe 62%', color='黑褐色', origin='澳大利亚',
                 category=cat_map['块矿'], unit=unit_map['T'],
                 remark='罗伊山矿权产品', is_active=True),
        ]

        for p in products:
            obj, created = Product.objects.update_or_create(code=p['code'], defaults=p)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 货品: {obj.code} - {obj.name} ({obj.spec})')

        self.stdout.write(self.style.SUCCESS(
            f'\n货品测试数据完成！\n  单位: {len(units)}\n  分类: {len(categories)}\n  货品: {len(products)}'))
