"""
Usage: python manage.py seed_partners
"""
from django.core.management.base import BaseCommand
from apps.partner.models import Partner, Vehicle, Driver, Escort, Site


class Command(BaseCommand):
    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('开始创建测试数据...'))

        # ===== Partner types =====
        partners_data = [
            # 供应商
            dict(code='SUP001', name='力拓矿业（澳大利亚）有限公司', short_name='力拓矿业',
                 partner_type='supplier', contact_person='John Smith', phone='+61-2-9280-1234',
                 address='澳大利亚昆士兰州布里斯班市', region='澳大利亚',
                 tax_no='AU12345678', business_license_no='ABN:12345678901',
                 bank_name='Commonwealth Bank', bank_account='BSB:123456 ACC:987654321',
                 settlement_method='月结60天', credit_limit=50000000,
                 qualification_status='valid', is_active=True),
            dict(code='SUP002', name='淡水河谷（巴西）矿业公司', short_name='淡水河谷',
                 partner_type='supplier', contact_person='Carlos Silva', phone='+55-21-3456-7890',
                 address='巴西里约热内卢州里约市', region='巴西',
                 tax_no='BR98765432', business_license_no='CNPJ:12.345.678/0001-90',
                 bank_name='Banco do Brasil', bank_account='AG:1234 CC:56789-0',
                 settlement_method='月结60天', credit_limit=80000000,
                 qualification_status='valid', is_active=True),
            dict(code='SUP003', name='FMG集团（澳大利亚）有限公司', short_name='FMG',
                 partner_type='supplier', contact_person='Elizabeth Wang', phone='+61-8-6218-1234',
                 address='澳大利亚西澳大利亚州珀斯市', region='澳大利亚',
                 tax_no='AU98765432', business_license_no='ABN:12345678902',
                 bank_name='Westpac', bank_account='BSB:123999 ACC:111222333',
                 settlement_method='月结30天', credit_limit=30000000,
                 qualification_status='valid', is_active=True),
            dict(code='SUP004', name='必和必拓矿业（澳大利亚）有限公司', short_name='BHP',
                 partner_type='supplier', contact_person='Mike Johnson', phone='+61-3-9616-1234',
                 address='澳大利亚维多利亚州墨尔本市', region='澳大利亚',
                 tax_no='AU11122233', business_license_no='ABN:12345678903',
                 bank_name='ANZ Bank', bank_account='BSB:456789 ACC:444555666',
                 settlement_method='月结60天', credit_limit=60000000,
                 qualification_status='expired', is_active=True),

            # 第一买家
            dict(code='BUY001', name='中国矿产有限公司', short_name='中国矿产',
                 partner_type='first_buyer', contact_person='张建国', phone='010-8888-1234',
                 address='北京市朝阳区建国门外大街1号', region='北京',
                 tax_no='91110000123456789X', business_license_no='110000123456789',
                 bank_name='中国工商银行北京分行', bank_account='6222 1234 5678 9012 345',
                 settlement_method='月结30天', credit_limit=100000000,
                 qualification_status='valid', is_active=True),
            dict(code='BUY002', name='五矿发展股份有限公司', short_name='五矿发展',
                 partner_type='first_buyer', contact_person='李明辉', phone='021-5888-6666',
                 address='上海市浦东新区世纪大道100号', region='上海',
                 tax_no='91310000123456789Y', business_license_no='310000123456789',
                 bank_name='中国建设银行上海分行', bank_account='6227 0012 3456 7890 123',
                 settlement_method='月结60天', credit_limit=200000000,
                 qualification_status='valid', is_active=True),

            # 第二买家
            dict(code='BUY003', name='河北钢铁集团国际贸易有限公司', short_name='河钢国贸',
                 partner_type='second_buyer', contact_person='王志强', phone='0311-8888-9999',
                 address='河北省石家庄市和平东路477号', region='河北',
                 tax_no='911301001234567Z', business_license_no='130100123456789',
                 bank_name='交通银行石家庄分行', bank_account='6222 6012 3000 1234 567',
                 settlement_method='月结30天', credit_limit=150000000,
                 qualification_status='valid', is_active=True),
            dict(code='BUY004', name='山东钢铁集团国际贸易有限公司', short_name='山钢国贸',
                 partner_type='second_buyer', contact_person='刘德胜', phone='0531-8888-1111',
                 address='山东省济南市历下区龙奥南路8号', region='山东',
                 tax_no='913700001234567W', business_license_no='370100123456789',
                 bank_name='中国银行济南分行', bank_account='6217 9012 3456 7890 111',
                 settlement_method='月结45天', credit_limit=120000000,
                 qualification_status='valid', is_active=True),

            # 收货单位
            dict(code='REC001', name='河北钢铁股份有限公司', short_name='河北钢铁',
                 partner_type='receiving_unit', contact_person='赵立军', phone='0311-6666-8888',
                 address='河北省石家庄市和平东路477号', region='河北',
                 tax_no='911301001234567RV', business_license_no='130100987654321',
                 bank_name='中国工商银行石家庄分行', bank_account='6222 2080 1234 5678 901',
                 settlement_method='月结30天', credit_limit=80000000,
                 qualification_status='valid', is_active=True),
            dict(code='REC002', name='日照钢铁控股集团有限公司', short_name='日钢控股',
                 partner_type='receiving_unit', contact_person='吴海涛', phone='0633-8888-1234',
                 address='山东省日照市东港区海滨二路东首', region='山东',
                 tax_no='913711001234567UV', business_license_no='371100987654321',
                 bank_name='中国建设银行日照分行', bank_account='6227 0012 3456 7890 234',
                 settlement_method='月结30天', credit_limit=60000000,
                 qualification_status='valid', is_active=True),

            # 物流商
            dict(code='LOG001', name='中铁集装箱运输有限责任公司', short_name='中铁集装箱',
                 partner_type='logistics', contact_person='孙立平', phone='010-5188-1234',
                 address='北京市海淀区复兴路6号', region='北京',
                 tax_no='911100001234567LP', business_license_no='110000999888777',
                 bank_name='中国铁路财务公司', bank_account='1200 1234 5678 9012 345',
                 settlement_method='月结30天', credit_limit=20000000,
                 qualification_status='valid', is_active=True),
            dict(code='LOG002', name='中国远洋海运集团有限公司', short_name='中远海运',
                 partner_type='logistics', contact_person='陈宏', phone='021-6588-9999',
                 address='上海市东大名路700号', region='上海',
                 tax_no='913100001234567CM', business_license_no='310000888777666',
                 bank_name='中国银行上海分行', bank_account='6217 8012 3456 7890 555',
                 settlement_method='月结60天', credit_limit=50000000,
                 qualification_status='valid', is_active=True),
            dict(code='LOG003', name='华荣物流有限公司', short_name='华荣物流',
                 partner_type='logistics', contact_person='周海波', phone='022-8888-1234',
                 address='天津港集装箱物流中心A区12号', region='天津',
                 tax_no='911200001234567ZB', business_license_no='120000888777666',
                 bank_name='交通银行天津港支行', bank_account='6222 6013 4567 8901 234',
                 settlement_method='月结30天', credit_limit=10000000,
                 qualification_status='valid', is_active=True),

            # 供应商/客户（兼有）
            dict(code='BOTH001', name='宝武钢铁集团原料有限公司', short_name='宝武原料',
                 partner_type='both', contact_person='黄志刚', phone='021-2668-8888',
                 address='上海市浦东新区世博大道1859号', region='上海',
                 tax_no='913100001234567BW', business_license_no='310000777888999',
                 bank_name='中国工商银行宝山分行', bank_account='6222 1001 2345 6789 012',
                 settlement_method='月结60天', credit_limit=300000000,
                 qualification_status='valid', is_active=True),
        ]

        created_partners = []
        for p in partners_data:
            obj, created = Partner.objects.update_or_create(code=p['code'], defaults=p)
            created_partners.append(obj)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 客商: {obj.code} - {obj.name}')

        # ===== Vehicles =====
        vehicles_data = [
            dict(plate_no='京A12345', vehicle_type='重型货车', capacity=80,
                 driver=Driver.objects.filter(name__contains='张').first(),
                 is_active=True),
            dict(plate_no='京B67890', vehicle_type='重型货车', capacity=80,
                 driver=Driver.objects.filter(name__contains='李').first(),
                 is_active=True),
            dict(plate_no='津C11111', vehicle_type='集装箱', capacity=60,
                 driver=Driver.objects.filter(name__contains='王').first(),
                 is_active=True),
            dict(plate_no='冀D22222', vehicle_type='重型货车', capacity=100,
                 driver=Driver.objects.filter(name__contains='刘').first(),
                 is_active=True),
            dict(plate_no='冀E33333', vehicle_type='重型货车', capacity=100,
                 is_active=True),
            dict(plate_no='鲁F44444', vehicle_type='集装箱', capacity=60,
                 driver=Driver.objects.filter(name__contains='赵').first(),
                 is_active=True),
            dict(plate_no='鲁G55555', vehicle_type='重型货车', capacity=80,
                 is_active=True),
            dict(plate_no='京H66666', vehicle_type='重型货车', capacity=80,
                 is_active=True),
        ]
        for v in vehicles_data:
            obj, created = Vehicle.objects.update_or_create(plate_no=v['plate_no'], defaults=v)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 车辆: {obj.plate_no}')

        # ===== Drivers =====
        drivers_data = [
            dict(name='张海涛', id_card_no='110101198001011234', phone='13800138001', license_no='A21234567890', is_active=True),
            dict(name='李志刚', id_card_no='110101198102022345', phone='13800138002', license_no='A21234567891', is_active=True),
            dict(name='王建新', id_card_no='110101198203033456', phone='13800138003', license_no='A21234567892', is_active=True),
            dict(name='刘永强', id_card_no='110101198304044567', phone='13800138004', license_no='A21234567893', is_active=True),
            dict(name='陈晓峰', id_card_no='110101198405055678', phone='13800138005', license_no='A31234567894', is_active=True),
            dict(name='周大勇', id_card_no='110101198506066789', phone='13800138006', license_no='A31234567895', is_active=True),
            dict(name='吴海龙', id_card_no='110101198607077890', phone='13800138007', license_no='A31234567896', is_active=True),
            dict(name='赵志鹏', id_card_no='110101198708088901', phone='13800138008', license_no='A41234567897', is_active=True),
        ]
        for d in drivers_data:
            obj, created = Driver.objects.update_or_create(id_card_no=d['id_card_no'], defaults=d)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 司机: {obj.name}')

        # ===== Escorts =====
        escorts_data = [
            dict(name='马林', id_card_no='110101199001011201', phone='13900139001', is_active=True),
            dict(name='高峰', id_card_no='110101199102022302', phone='13900139002', is_active=True),
            dict(name='徐强', id_card_no='110101199203033403', phone='13900139003', is_active=True),
        ]
        for e in escorts_data:
            obj, created = Escort.objects.update_or_create(id_card_no=e['id_card_no'], defaults=e)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 押运员: {obj.name}')

        # ===== Sites =====
        sites_data = [
            dict(name='澳大利亚黑德兰港', site_type='origin', address='西澳大利亚州皮尔巴拉地区黑德兰港',
                 contact='Port Authority', phone='+61-8-0000-0001'),
            dict(name='巴西图巴朗港', site_type='origin', address='巴西圣埃斯皮里图州图巴朗港',
                 contact='Vale Port Team', phone='+55-27-0000-0001'),
            dict(name='青岛港前湾港区', site_type='destination', address='山东省青岛市黄岛区前湾港',
                 contact='青岛港调度', phone='0532-8888-0001'),
            dict(name='日照港', site_type='destination', address='山东省日照市东港区海滨二路',
                 contact='日照港调度', phone='0633-8888-0002'),
            dict(name='天津港集装箱码头', site_type='transit', address='天津市滨海新区天津港集装箱码头',
                 contact='天津港集卡', phone='022-8888-0003'),
            dict(name='京唐港', site_type='transit', address='河北省唐山市曹妃甸区',
                 contact='京唐港调度', phone='0315-8888-0004'),
            dict(name='河钢集团料场', site_type='warehouse', address='河北省石家庄市和平东路477号',
                 contact='河钢仓储部', phone='0311-6666-8888'),
            dict(name='日钢原料堆场', site_type='warehouse', address='山东省日照市东港区日钢原料场',
                 contact='日钢仓储部', phone='0633-8888-1234'),
        ]
        for s in sites_data:
            obj, created = Site.objects.update_or_create(name=s['name'], defaults=s)
            action = '创建' if created else '更新'
            self.stdout.write(f'  {action} 站点: {obj.name}')

        self.stdout.write(self.style.SUCCESS(f'\n测试数据创建完成！\n  客商: {len(partners_data)}\n  车辆: {len(vehicles_data)}\n  司机: {len(drivers_data)}\n  押运员: {len(escorts_data)}\n  站点: {len(sites_data)}'))
