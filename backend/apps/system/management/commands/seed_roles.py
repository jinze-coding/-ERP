"""
创建系统预置角色
用法: python manage.py seed_roles
"""
from django.core.management.base import BaseCommand
from apps.system.models import Role


class Command(BaseCommand):
    def handle(self, *args, **options):
        roles = [
            {
                'name': '系统管理员',
                'code': 'system_admin',
                'permissions': ['*'],  # 星号表示全部权限
                'description': '系统管理员，拥有所有权限',
            },
            {
                'name': '业务员',
                'code': 'sales_clerk',
                'permissions': [
                    'contract.view_contract',
                    'contract.add_contract',
                    'contract.change_contract',
                    'project.view_project',
                    'project.add_project',
                    'project.change_project',
                    'certificate.add_certificaterecord',
                    'settlement.view_purchasesettlement',
                    'settlement.view_salessettlement',
                ],
                'description': '业务员，负责合同建立、批次建立、进度跟踪、资料发起、查看结算',
            },
            {
                'name': '单证员',
                'code': 'document_clerk',
                'permissions': [
                    'certificate.view_certificaterecord',
                    'certificate.add_certificaterecord',
                    'certificate.change_certificaterecord',
                    'certificate.delete_certificaterecord',
                    'certificate.view_certificatetemplate',
                ],
                'description': '单证员，负责单证上传、补传、审核流转、缺失项管理',
            },
            {
                'name': '管理层',
                'code': 'management',
                'permissions': [
                    'contract.view_contract',
                    'contract.change_contract',
                    'project.view_project',
                    'settlement.view_purchasesettlement',
                    'settlement.view_salessettlement',
                    'settlement.change_purchasesettlement',
                    'settlement.change_salessettlement',
                    'report.view_contractexecutionreport',
                    'report.view_batchprogressreport',
                    'report.view_settlementreport',
                    'report.view_profitanalysisreport',
                    'payment.view_paymentrequest',
                ],
                'description': '管理层，负责看板查看、审批决策、报表分析',
            },
            {
                'name': '仓库/货场管理员',
                'code': 'warehouse_keeper',
                'permissions': [
                    'warehouse.view_virtualwarehouse',
                    'warehouse.change_virtualwarehouse',
                    'warehouse.view_physicalinventory',
                    'warehouse.change_physicalinventory',
                    'warehouse.view_qualitypendinginventory',
                    'warehouse.change_qualitypendinginventory',
                    'warehouse.view_intransitinventory',
                    'warehouse.view_virtualtophysicaltransfer',
                    'warehouse.add_virtualtophysicaltransfer',
                    'warehouse.view_inventoryadjustment',
                    'warehouse.add_inventoryadjustment',
                ],
                'description': '仓库/货场管理员，负责堆位确认、仓储状态维护、库存归集',
            },
            {
                'name': '财务人员',
                'code': 'finance_staff',
                'permissions': [
                    'payment.view_paymentrequest',
                    'payment.add_paymentrequest',
                    'payment.change_paymentrequest',
                    'payment.view_paymentrecord',
                    'payment.add_paymentrecord',
                    'payment.change_paymentrecord',
                    'payment.view_receivablerecord',
                    'payment.add_receivablerecord',
                    'payment.change_receivablerecord',
                    'payment.view_finalsettlement',
                    'payment.add_finalsettlement',
                    'payment.change_finalsettlement',
                    'settlement.view_purchasesettlement',
                    'settlement.add_purchasesettlement',
                    'settlement.change_purchasesettlement',
                    'settlement.view_salessettlement',
                    'settlement.add_salessettlement',
                    'settlement.change_salessettlement',
                    'settlement.view_rewardpunishmentsettlement',
                    'settlement.change_rewardpunishmentsettlement',
                ],
                'description': '财务人员，负责付款审批、收款登记、尾款结算、应收应付对账',
            },
            {
                'name': '质检人员',
                'code': 'quality_inspector',
                'permissions': [
                    'quality.add_inspectionrequest',
                    'quality.view_inspectionrequest',
                    'quality.change_inspectionrequest',
                    'quality.add_inspectionresult',
                    'quality.view_inspectionresult',
                    'quality.change_inspectionresult',
                    'quality.add_reportupload',
                    'quality.view_reportupload',
                    'quality.change_reportupload',
                    'quality.add_sampleregistration',
                    'quality.view_sampleregistration',
                ],
                'description': '质检人员，负责送检、指标录入、检验报告上传（重要角色）',
            },
            {
                'name': '磅房人员',
                'code': 'weighbridge_operator',
                'permissions': [
                    'weighing.add_weighingrecord',
                    'weighing.view_weighingrecord',
                    'weighing.change_weighingrecord',
                ],
                'description': '磅房人员，负责出发称重、到达称重、复磅录入',
            },
            {
                'name': '现场作业人员',
                'code': 'field_operator',
                'permissions': [
                    'handling.change_loadingplan',
                    'handling.change_unloadingplan',
                    'handling.change_goodsreceipt',
                    'handling.change_unloadingcondition',
                    'handling.change_arrivalnotice',
                    'weighing.add_weighingrecord',
                    'weighing.view_weighingrecord',
                ],
                'description': '现场作业人员，负责装车、卸货、拍照、签收',
            },
            {
                'name': '调度员',
                'code': 'dispatcher',
                'permissions': [
                    'logistics.view_vehiclerequest',
                    'logistics.add_vehiclerequest',
                    'logistics.change_vehiclerequest',
                    'logistics.view_transporttask',
                    'logistics.change_transporttask',
                    'logistics.view_vehicle',
                    'logistics.change_vehicle',
                    'handling.view_loadingplan',
                    'handling.change_loadingplan',
                    'handling.view_unloadingplan',
                    'handling.change_unloadingplan',
                ],
                'description': '调度员，负责请车、派车、车辆调配、装卸安排',
            },
            {
                'name': '物流审核员',
                'code': 'logistics_auditor',
                'permissions': [
                    'logistics.view_railwayplan',
                    'logistics.change_railwayplan',
                    'logistics.view_arrivalplan',
                    'logistics.change_arrivalplan',
                    'logistics.view_vehiclerequest',
                    'logistics.change_vehiclerequest',
                    'logistics.view_transporttask',
                    'logistics.change_transporttask',
                    'handling.view_arrivalnotice',
                    'handling.change_arrivalnotice',
                    'handling.view_unloadingcondition',
                    'handling.change_unloadingcondition',
                    'handling.view_unloadingplan',
                    'handling.change_unloadingplan',
                ],
                'description': '物流审核员/中铁快运核验人员，负责铁路资料核验、到站信息确认、运输环节前置审核',
            },
        ]

        for r in roles:
            obj, created = Role.objects.update_or_create(
                code=r['code'],
                defaults={
                    'name': r['name'],
                    'permissions': r['permissions'],
                    'description': r['description'],
                    'is_active': True,
                }
            )
            action = '创建' if created else '更新'
            self.stdout.write(f'{action}角色: {obj.name} ({obj.code})')

        self.stdout.write(self.style.SUCCESS('角色初始化完成'))
