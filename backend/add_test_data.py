# -*- coding: utf-8 -*-
"""按实际模型字段生成测试数据"""
import os, sys, django
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stone_erp.settings')
django.setup()

from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone

print("=== 生成测试数据 ===\n")

# ========== 合作伙伴 ==========
from apps.partner.models import Partner, Vehicle, Driver, Site

supplier1 = Partner.objects.create(
    code='SUP-001', partner_type='supplier', name='内蒙古阿尔山矿业有限公司',
    short_name='阿尔山矿业', contact_person='王建国', phone='13904715533',
    address='内蒙古自治区阿尔山市', is_active=True,
)
supplier2 = Partner.objects.create(
    code='SUP-002', partner_type='supplier', name='山西晋能煤炭销售有限公司',
    short_name='晋能煤炭', contact_person='李志强', phone='13835152288',
    address='山西省太原市', is_active=True,
)
customer1 = Partner.objects.create(
    code='CUS-001', partner_type='customer', name='河北钢铁集团采购有限公司',
    short_name='河北钢铁', contact_person='张海涛', phone='13931178855',
    address='河北省唐山市', is_active=True,
)
customer2 = Partner.objects.create(
    code='CUS-002', partner_type='customer', name='山东钢铁日照有限公司',
    short_name='山钢日照', contact_person='刘德明', phone='13606335566',
    address='山东省日照市', is_active=True,
)
logistics1 = Partner.objects.create(
    code='LOG-001', partner_type='logistics', name='中铁快运股份有限公司',
    short_name='中铁快运', contact_person='赵军', phone='13901002233',
    address='北京市海淀区', is_active=True,
)
# 用于采购合同的占位客户 / 用于销售合同的占位供应商
dummy_customer = Partner.objects.create(
    code='DUMMY-CUS', partner_type='customer', name='待定客户',
    short_name='待定', contact_person='待定', phone='00000000000',
    address='待定', is_active=True,
)
dummy_supplier = Partner.objects.create(
    code='DUMMY-SUP', partner_type='supplier', name='待定供应商',
    short_name='待定', contact_person='待定', phone='00000000000',
    address='待定', is_active=True,
)

site1 = Site.objects.create(name='阿尔山站', site_type='railway', address='内蒙古自治区阿尔山市', contact='李调度', phone='04751234567')
site2 = Site.objects.create(name='张家口站', site_type='railway', address='河北省张家口市', contact='王调度', phone='03131234567')
site3 = Site.objects.create(name='日照港堆场', site_type='port', address='山东省日照市东港区', contact='孙调度', phone='06331234567')

driver1 = Driver.objects.create(name='张伟', id_card_no='150102197505121234', phone='13904715511', license_no='蒙B12345', is_active=True)
driver2 = Driver.objects.create(name='李强', id_card_no='150102198003151234', phone='13804715522', license_no='蒙B12346', is_active=True)
driver3 = Driver.objects.create(name='王勇', id_card_no='130102198510201234', phone='13931178800', license_no='冀B12347', is_active=True)

vehicle1 = Vehicle.objects.create(plate_no='蒙J85236', vehicle_type='railway', capacity=Decimal('3200'), driver=driver1, is_active=True)
vehicle2 = Vehicle.objects.create(plate_no='蒙J85337', vehicle_type='railway', capacity=Decimal('3200'), driver=driver2, is_active=True)
vehicle3 = Vehicle.objects.create(plate_no='冀B78921', vehicle_type='railway', capacity=Decimal('3000'), driver=driver3, is_active=True)

print(f"合作伙伴: {Partner.objects.count()} | 车辆: {Vehicle.objects.count()} | 司机: {Driver.objects.count()} | 站点: {Site.objects.count()}")

# ========== 合同 ==========
from apps.contract.models import Contract

pc1 = Contract.objects.create(
    contract_no='PC-2026-0001', contract_type='purchase', title='铁精粉采购合同',
    supplier=supplier1, customer=dummy_customer,
    goods_name='铁精粉', contract_qty=Decimal('9600'), unit_price=Decimal('680'),
    total_amount=Decimal('6528000'), tax_template='{"rate":13}',
    prepay_ratio=80, tailpay_ratio=20,
    transport_mode='railway', departure_place='阿尔山站', arrival_station='张家口站',
    sign_date=date(2026,3,15), effective_date=date(2026,3,20),
    status='approved',
)
pc2 = Contract.objects.create(
    contract_no='PC-2026-0002', contract_type='purchase', title='主焦煤采购合同',
    supplier=supplier2, customer=dummy_customer,
    goods_name='主焦煤', contract_qty=Decimal('5000'), unit_price=Decimal('1100'),
    total_amount=Decimal('5500000'), tax_template='{"rate":13}',
    prepay_ratio=80, tailpay_ratio=20,
    transport_mode='railway', departure_place='太原站', arrival_station='日照港堆场',
    sign_date=date(2026,3,20), effective_date=date(2026,3,25),
    status='approved',
)
sc1 = Contract.objects.create(
    contract_no='SC-2026-0001', contract_type='sales', title='铁精粉销售合同',
    supplier=dummy_supplier, customer=customer1,
    goods_name='铁精粉', contract_qty=Decimal('9600'), unit_price=Decimal('780'),
    total_amount=Decimal('7488000'), tax_template='{"rate":13}',
    prepay_ratio=80, tailpay_ratio=20,
    transport_mode='railway', departure_place='阿尔山站', arrival_station='张家口站',
    sign_date=date(2026,3,16), effective_date=date(2026,3,22),
    status='approved',
)
sc2 = Contract.objects.create(
    contract_no='SC-2026-0002', contract_type='sales', title='主焦煤销售合同',
    supplier=dummy_supplier, customer=customer2,
    goods_name='主焦煤', contract_qty=Decimal('5000'), unit_price=Decimal('1280'),
    total_amount=Decimal('6400000'), tax_template='{"rate":13}',
    prepay_ratio=80, tailpay_ratio=20,
    transport_mode='railway', departure_place='太原站', arrival_station='日照港堆场',
    sign_date=date(2026,3,21), effective_date=date(2026,3,26),
    status='approved',
)
print(f"合同: {Contract.objects.count()}")

# ========== 批次 ==========
from apps.project.models import Project, TrainGroup, ProjectStatus

batch1 = Project.objects.create(
    project_no='PRJ-2026-0001', project_name='阿尔山-河北钢铁 铁精粉第1批',
    purchase_contract=pc1, sale_contract=sc1,
    is_three_train_batch=False, train_group_count=1,
    receiver_partner=customer1, arrival_station=site2,
    unload_place='河北省唐山市古冶区河北钢铁一炼厂',
    plan_departure_date=date(2026,3,28), plan_arrival_date=date(2026,4,5), plan_unload_date=date(2026,4,6),
    status=ProjectStatus.ARRIVED, actual_qty=Decimal('3180.500'),
    start_date=date(2026,3,25),
)
TrainGroup.objects.create(
    project=batch1, train_group_code='TG-2026-0001-01', train_no='1',
    planned_qty=Decimal('3200'), actual_qty=Decimal('3180.500'),
    departure_time=timezone.make_aware(timezone.datetime(2026,3,28,8,30)),
    arrival_time=timezone.make_aware(timezone.datetime(2026,4,4,16,20)),
    status='completed',
)
batch2 = Project.objects.create(
    project_no='PRJ-2026-0002', project_name='阿尔山-河北钢铁 铁精粉第2批',
    purchase_contract=pc1, sale_contract=sc1,
    is_three_train_batch=False, train_group_count=1,
    receiver_partner=customer1, arrival_station=site2,
    unload_place='河北省唐山市古冶区河北钢铁一炼厂',
    plan_departure_date=date(2026,4,8), plan_arrival_date=date(2026,4,15), plan_unload_date=date(2026,4,16),
    status=ProjectStatus.LOADING, start_date=date(2026,4,5),
)
batch3 = Project.objects.create(
    project_no='PRJ-2026-0003', project_name='晋能-山钢 主焦煤三列车批次',
    purchase_contract=pc2, sale_contract=sc2,
    is_three_train_batch=True, train_group_count=3,
    receiver_partner=customer2, arrival_station=site3,
    unload_place='山东省日照市东港区山钢日照炼焦厂',
    plan_departure_date=date(2026,4,3), plan_arrival_date=date(2026,4,8), plan_unload_date=date(2026,4,9),
    status=ProjectStatus.IN_TRANSIT, start_date=date(2026,4,1),
)
for i in range(1, 4):
    TrainGroup.objects.create(
        project=batch3, train_group_code=f'TG-2026-0003-0{i}', train_no=str(i),
        planned_qty=Decimal('1650'),
        actual_qty=Decimal('1648.300') if i == 1 else None,
        status='completed' if i == 1 else 'in_transit',
    )
print(f"批次: {Project.objects.count()} | 列车组: {TrainGroup.objects.count()}")

# ========== 物流 ==========
from apps.logistics.models import VehicleRequest, TransportTask

vr1 = VehicleRequest.objects.create(
    request_no='VR-2026-0001', project=batch1, contract=pc1,
    request_type='railway', cargo_description='铁精粉', cargo_weight=Decimal('3200'),
    pickup_address='阿尔山站', delivery_address='张家口站',
    required_date=date(2026,3,27), vehicle_requirement='铁路车皮',
    status='approved',
    applicant='调度员甲', submitted_at=timezone.make_aware(timezone.datetime(2026,3,26,9,0)),
    approver='调度主管', approved_at=timezone.make_aware(timezone.datetime(2026,3,26,14,30)),
)
tt1 = TransportTask.objects.create(
    task_no='TSK-2026-0001', contract=pc1, project=batch1,
    origin_site=site1, destination_site=site2,
    load_place='阿尔山站', unload_place=batch1.unload_place,
    vehicle=vehicle1, driver=driver1,
    cargo_description='铁精粉', cargo_weight=Decimal('3180.500'), cargo_quantity=Decimal('3180.500'),
    planned_departure_time=timezone.make_aware(timezone.datetime(2026,3,28,6,0)),
    actual_departure_time=timezone.make_aware(timezone.datetime(2026,3,28,8,30)),
    planned_arrival_time=timezone.make_aware(timezone.datetime(2026,4,4,12,0)),
    actual_arrival_time=timezone.make_aware(timezone.datetime(2026,4,4,16,20)),
    status='completed',
    depart_at=timezone.make_aware(timezone.datetime(2026,3,28,8,30)),
    arrive_at=timezone.make_aware(timezone.datetime(2026,4,4,16,20)),
    completed_at=timezone.make_aware(timezone.datetime(2026,4,4,18,0)),
)
print(f"请车单: {VehicleRequest.objects.count()} | 派车任务: {TransportTask.objects.count()}")

# ========== 单证 ==========
from apps.certificate.models import CertificateRecord, CertificateTemplate, CertificateStatus, CertificateLevel

ct1 = CertificateTemplate.objects.create(name='quality', level=CertificateLevel.BATCH, is_required=True, valid_days=30, is_active=True)
ct2 = CertificateTemplate.objects.create(name='commercial', level=CertificateLevel.BATCH, is_required=True, valid_days=60, is_active=True)
ct3 = CertificateTemplate.objects.create(name='packing', level=CertificateLevel.VEHICLE, is_required=False, valid_days=30, is_active=True)

cert1 = CertificateRecord.objects.create(
    project=batch1, level=CertificateLevel.BATCH, cert_type='quality',
    is_required=True, certificate_no='QC-2026-0001A',
    issuer='国家铁矿石质检中心', issue_date=date(2026,4,3), expire_date=date(2026,5,3),
    file_path='certs/QC-2026-0001A.pdf', file_name='质检报告-批次1.pdf',
    status=CertificateStatus.APPROVED,
    reviewer='质检员A', reviewed_at=timezone.make_aware(timezone.datetime(2026,4,4,10,0)),
    history=[{'action':'upload','operator':'张三','time':'2026-04-03T08:00:00'},{'action':'approve','operator':'质检员A','time':'2026-04-04T10:00:00'}],
)
cert2 = CertificateRecord.objects.create(
    project=batch1, level=CertificateLevel.BATCH, cert_type='commercial',
    is_required=True, certificate_no='INV-2026-0001A',
    issuer='阿尔山矿业', issue_date=date(2026,4,2),
    file_path='certs/INV-2026-0001A.pdf', file_name='商业发票-批次1.pdf',
    status=CertificateStatus.APPROVED,
    reviewer='财务A', reviewed_at=timezone.make_aware(timezone.datetime(2026,4,3,15,0)),
)
cert3 = CertificateRecord.objects.create(
    project=batch1, level=CertificateLevel.VEHICLE, cert_type='packing',
    is_required=False, certificate_no='PK-2026-0001A',
    file_path='certs/PK-2026-0001A.pdf', file_name='装箱单-批次1.pdf',
    status=CertificateStatus.UPLOADED,
)
print(f"单证模板: {CertificateTemplate.objects.count()} | 单证记录: {CertificateRecord.objects.count()}")

# ========== 付款 ==========
from apps.payment.models import PaymentRequest, PaymentRecord, PaymentStatus, PaymentType

pr1 = PaymentRequest.objects.create(
    request_no='PAY-2026-0001', project=batch1, partner=supplier1,
    payment_type=PaymentType.PREPAY, estimated_amount=Decimal('5222400'), ratio=Decimal('80'),
    amount=Decimal('5222400'), purpose='预付款80%',
    bank_name='工商银行', bank_account='62220204010123456789',
    status='paid',
    applicant='财务李', applied_at=timezone.make_aware(timezone.datetime(2026,3,22,9,0)),
    approver='财务主管', approved_at=timezone.make_aware(timezone.datetime(2026,3,22,16,0)),
    plan_pay_date=date(2026,3,25), actual_pay_date=date(2026,3,25),
    bank_flow_no='ICBC62220204010123456789',
)
PaymentRecord.objects.create(
    request=pr1, payment_no='PR-2026-0001',
    project=batch1, partner=supplier1,
    amount=Decimal('5222400'), payment_date=date(2026,3,25),
    payment_method='银行转账', voucher_no='VCH-2026-0001',
    payer_account='62220204010123456789', payer_bank='工商银行',
    remark='铁精粉预付款',
)
pr2 = PaymentRequest.objects.create(
    request_no='PAY-2026-0002', project=batch1, partner=supplier1,
    payment_type=PaymentType.INSTALLMENT, estimated_amount=Decimal('979200'), ratio=Decimal('15'),
    amount=Decimal('979200'), purpose='到货款15%',
    bank_name='工商银行', bank_account='62220204010123456789',
    status='pending',
    applicant='财务李', applied_at=timezone.make_aware(timezone.datetime(2026,4,5,9,0)),
    plan_pay_date=date(2026,4,20),
)
print(f"付款申请: {PaymentRequest.objects.count()} | 付款记录: {PaymentRecord.objects.count()}")

# ========== 过磅 ==========
from apps.weighing.models import WeighingTrip, WeighingRecord, WeighingType, WeighingStatus

wt1 = WeighingTrip.objects.create(
    trip_no='WT-2026-0001', project=batch1, vehicle=vehicle1,
    trip_count=1, status=WeighingStatus.COMPLETED,
    diff_threshold=Decimal('1.000'), net_weight=Decimal('3180.500'),
    tare_site=site1, gross_site=site2, abnormal_flag='N',
)
wr1 = WeighingRecord.objects.create(
    weighing_no='WR-2026-0001', trip=wt1, project=batch1, vehicle=vehicle1,
    weighing_type=WeighingType.TARE, weight=Decimal('1520.000'), site=site1,
    operator='司磅员甲',
    weighing_time=timezone.make_aware(timezone.datetime(2026,3,28,8,0)),
)
wr2 = WeighingRecord.objects.create(
    weighing_no='WR-2026-0002', trip=wt1, project=batch1, vehicle=vehicle1,
    weighing_type=WeighingType.GROSS_ARRIVED, weight=Decimal('4700.500'), site=site2,
    operator='司磅员乙',
    weighing_time=timezone.make_aware(timezone.datetime(2026,4,4,14,30)),
)
print(f"过磅行程: {WeighingTrip.objects.count()} | 过磅记录: {WeighingRecord.objects.count()}")

# ========== 库存 ==========
from apps.warehouse.models import VirtualWarehouse, PhysicalInventory

VirtualWarehouse.objects.create(
    project=batch1, product_name='铁精粉',
    quantity=Decimal('3180.500'), unit_price=Decimal('680'),
    total_amount=Decimal('2162740'), status='transferred', storage_date=date(2026,4,4),
)
PhysicalInventory.objects.create(
    project=batch1, product_name='铁精粉',
    quantity=Decimal('3180.500'), unit_price=Decimal('680'),
    total_amount=Decimal('2162740'), status='available', storage_date=date(2026,4,4),
    location='张家口站堆场A区3号库位',
)
print(f"虚拟仓: {VirtualWarehouse.objects.count()} | 实物仓: {PhysicalInventory.objects.count()}")

# ========== 质检 ==========
from apps.quality.models import InspectionRequest, SampleRegistration, InspectionResult, ReportUpload

iq1 = InspectionRequest.objects.create(
    request_no='IQ-2026-0001', project=batch1,
    request_type='quality', sample_count=3, sample_description='铁精粉样品铁含量水分硫磷检测',
    testing_agency='国家铁矿石质检中心', expected_date=date(2026,4,5),
    status='confirmed',
    applicant='质检员王', submitted_at=timezone.make_aware(timezone.datetime(2026,4,4,9,0)),
    approver='质检主管', approved_at=timezone.make_aware(timezone.datetime(2026,4,4,11,0)),
)
sample1 = SampleRegistration.objects.create(
    registration_no='SR-2026-0001', request=iq1, project=batch1,
    sample_no='S-2026-0001A', sample_name='铁精粉样品A',
    sample_source='批次PRJ-2026-0001随机取样', sample_quantity=Decimal('2.000'),
    sample_status='completed', testing_lab='国家铁矿石质检中心',
    received_at=timezone.make_aware(timezone.datetime(2026,4,4,14,0)),
)
InspectionResult.objects.create(
    sample=sample1, result_no='IR-2026-0001A',
    indicator_name='铁含量(Fe)', indicator_value=Decimal('65.82'),
    indicator_unit='%', standard_range_min=Decimal('65.00'), standard_range_max=Decimal('68.00'),
    is_passed=True, test_method='X荧光光谱法', tester='检测员甲',
    tested_at=timezone.make_aware(timezone.datetime(2026,4,5,16,0)),
    fe_content=Decimal('65.8200'), moisture=Decimal('8.52'),
    sulfur=Decimal('0.1800'), phosphorus=Decimal('0.0250'),
    is_qualified='是', status='verified',
    deduction_amount=Decimal('0'), reward_amount=Decimal('0'), penalty_amount=Decimal('0'),
)
InspectionResult.objects.create(
    sample=sample1, result_no='IR-2026-0001B',
    indicator_name='水分', indicator_value=Decimal('8.52'),
    indicator_unit='%', standard_range_min=Decimal('0'), standard_range_max=Decimal('10.00'),
    is_passed=True, tester='检测员甲',
    tested_at=timezone.make_aware(timezone.datetime(2026,4,5,16,30)),
    moisture=Decimal('8.5200'), is_qualified='是', status='verified',
    deduction_amount=Decimal('0'), reward_amount=Decimal('0'), penalty_amount=Decimal('0'),
)
ReportUpload.objects.create(
    report_no='RP-2026-0001', project=batch1, sample=sample1,
    report_type='quality', report_title='铁精粉质量检测报告',
    report_date=date(2026,4,6),
    file_path='reports/RP-2026-0001.pdf', file_name='铁精粉质检报告-20260406.pdf',
    issuer='国家铁矿石质检中心',
    status='archived', is_settlement_basis=True,
    uploader='质检员王', uploaded_at=timezone.make_aware(timezone.datetime(2026,4,6,9,0)),
    reviewer='质检主管', reviewed_at=timezone.make_aware(timezone.datetime(2026,4,6,14,0)),
)
print(f"送检申请: {InspectionRequest.objects.count()} | 检验结果: {InspectionResult.objects.count()}")

# ========== 结算 ==========
from apps.settlement.models import PurchaseSettlement, SalesSettlement

PurchaseSettlement.objects.create(
    settlement_no='PS-2026-0001', contract=pc1, project=batch1,
    supplier_name='内蒙古阿尔山矿业有限公司',
    settlement_qty=Decimal('3180.500'), settlement_amount=Decimal('2162740.00'),
    tax_amount=Decimal('281156.20'), surcharge=Decimal('0'),
    total_amount=Decimal('2443896.20'), deduction_amount=Decimal('0'),
    already_paid_amount=Decimal('0'), tail_amount=Decimal('2443896.20'),
    final_amount=Decimal('2443896.20'),
    payment_status='partial', status='in_effect',
)
SalesSettlement.objects.create(
    settlement_no='SS-2026-0001', contract=sc1, project=batch1,
    customer_name='河北钢铁集团采购有限公司',
    settlement_qty=Decimal('3180.500'), settlement_amount=Decimal('2480790.00'),
    tax_amount=Decimal('322502.70'), surcharge=Decimal('0'),
    total_amount=Decimal('2803292.70'), deduction_amount=Decimal('0'),
    already_paid_amount=Decimal('0'), tail_amount=Decimal('2803292.70'),
    final_amount=Decimal('2803292.70'),
    payment_status='pending', status='draft',
)
print(f"采购结算: {PurchaseSettlement.objects.count()} | 销售结算: {SalesSettlement.objects.count()}")

print("\n=== 测试数据生成完成 ===")
