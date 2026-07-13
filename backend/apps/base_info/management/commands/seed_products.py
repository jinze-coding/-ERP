"""
Usage: python manage.py seed_products
"""
from django.core.management.base import BaseCommand
from apps.base_info.models import Product
from apps.common.models import ProductCategory


class Command(BaseCommand):
    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('开始创建货品测试数据...'))

        # 货品分类
        categories = [
            dict(name='铁矿石', remark='铁矿石原矿及精矿'),
            dict(name='球团矿', remark='铁矿球团'),
            dict(name='烧结矿', remark='铁矿烧结产品'),
        ]
        cat_map = {}
        for c in categories:
            obj, created = ProductCategory.objects.update_or_create(name=c['name'], defaults=c)
            cat_map[c['name']] = obj
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 分类: {obj.name}')

        # 货品
        products = [
            # 铁矿石
            dict(code='FE001', name='铁矿石（澳粉）', specification='Fe 62%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE002', name='铁矿石（巴西粉）', specification='Fe 63.5%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE003', name='铁矿石（南非粉）', specification='Fe 60%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE004', name='铁矿石（印度粉）', specification='Fe 58%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE005', name='PB粉（澳大利亚）', specification='Fe 61.5%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE006', name='麦克粉（澳大利亚）', specification='Fe 60.5%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE007', name='杨迪粉（澳大利亚）', specification='Fe 58%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE008', name='卡粉（巴西）', specification='Fe 65%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE009', name='SSFT（南非）', specification='Fe 63%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            dict(code='FE010', name='火箭粉（澳大利亚）', specification='Fe 62.5%', unit='湿吨',
                 default_tax_template='进口增值税13%', default_qc_template='铁矿质检标准',
                 default_reward_template='铁矿奖惩标准', is_active=True),
            # 球团矿
            dict(code='PE001', name='球团矿（智利）', specification='Fe 65%', unit='干吨',
                 default_tax_template='进口增值税13%', default_qc_template='球团质检标准',
                 default_reward_template='球团奖惩标准', is_active=True),
            dict(code='PE002', name='球团矿（巴西）', specification='Fe 64%', unit='干吨',
                 default_tax_template='进口增值税13%', default_qc_template='球团质检标准',
                 default_reward_template='球团奖惩标准', is_active=True),
            dict(code='PE003', name='球团矿（澳大利亚）', specification='Fe 63%', unit='干吨',
                 default_tax_template='进口增值税13%', default_qc_template='球团质检标准',
                 default_reward_template='球团奖惩标准', is_active=True),
            # 烧结矿
            dict(code='SI001', name='烧结矿（一级）', specification='Fe 56%', unit='吨',
                 default_tax_template='国内税13%', default_qc_template='烧结质检标准',
                 default_reward_template='烧结奖惩标准', is_active=True),
            dict(code='SI002', name='烧结矿（二级）', specification='Fe 54%', unit='吨',
                 default_tax_template='国内税13%', default_qc_template='烧结质检标准',
                 default_reward_template='烧结奖惩标准', is_active=True),
        ]

        for p in products:
            obj, created = Product.objects.update_or_create(code=p['code'], defaults=p)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 货品: {obj.code} - {obj.name} ({obj.specification})')

        self.stdout.write(self.style.SUCCESS(
            f'\n货品测试数据完成！\n  分类: {len(categories)}\n  货品: {len(products)}'))
