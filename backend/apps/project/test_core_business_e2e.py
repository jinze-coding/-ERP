from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.contract.models import Contract, ContractPaymentStage
from apps.handling.models import (
    ArrivalNotice,
    GoodsReceipt,
    LoadingPlan,
    UnloadingCondition,
    UnloadingPlan,
)
from apps.logistics.models import TransportTask
from apps.partner.models import Driver, Partner, Site, Vehicle
from apps.payment.models import PaymentRequest
from apps.project.models import Project, TrainGroup
from apps.quality.models import InspectionResult
from apps.settlement.models import PurchaseSettlement
from apps.warehouse.models import PhysicalInventory, VirtualWarehouse, Warehouse
from apps.weighing.models import WeighingTrip


class CoreBusinessApiE2ETests(APITestCase):
    """一条可重复的 API 主链回归；不代表 D01-D15 业务口径已确认。"""

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='core-e2e-admin',
            email='core-e2e@example.com',
            password='SafeCoreE2EPass-2026!',
        )
        self.client.force_authenticate(self.user)

        self.supplier = Partner.objects.create(code='E2E-SUP', name='E2E供应商')
        self.customer = Partner.objects.create(code='E2E-CUS', name='E2E客户')
        self.origin = Site.objects.create(name='E2E发货站', site_type='origin')
        self.destination = Site.objects.create(name='E2E到达站', site_type='destination')
        self.driver = Driver.objects.create(
            name='E2E司机',
            id_card_no='E2E-DRIVER-ID-001',
            phone='13800000000',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测E20001',
            capacity=Decimal('35.00'),
            driver=self.driver,
        )
        self.contract = Contract.objects.create(
            contract_no='E2E-CONTRACT-001',
            contract_type='purchase',
            title='核心业务链回归合同',
            supplier=self.supplier,
            customer=self.customer,
            contract_qty=Decimal('20.000'),
            unit_price=Decimal('100.00'),
            total_amount=Decimal('2000.00'),
            tax_template='13%',
            prepay_ratio=Decimal('80.00'),
            departure_place=self.origin.name,
            status='approved',
        )
        self.payment_stage = ContractPaymentStage.objects.create(
            contract=self.contract,
            stage_name='预付款',
            stage_order=1,
            ratio=Decimal('80.00'),
            amount=Decimal('1600.00'),
        )
        self.project = Project.objects.create(
            project_no='E2E-PROJECT-001',
            project_name='核心业务链回归批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
            unload_place='E2E工厂卸货区',
        )
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='commercial',
            is_required=True,
            status=CertificateStatus.APPROVED,
        )
        self.train_group = TrainGroup.objects.create(
            project=self.project,
            train_group_code='E2E-TRAIN-001',
            train_no='T1',
            planned_qty=Decimal('20.000'),
        )
        self.warehouse = Warehouse.objects.create(name='E2E实物仓')

    def assert_status(self, response, expected):
        self.assertEqual(response.status_code, expected, response.data)
        return response

    def test_payment_to_transport_weighing_quality_settlement_and_inventory(self):
        payment_response = self.assert_status(
            self.client.post(
                '/api/payment/requests/',
                {
                    'project': self.project.pk,
                    'contract': self.contract.pk,
                    'payment_stage': self.payment_stage.pk,
                    'partner': self.supplier.pk,
                    'payment_type': 'prepay',
                    'ratio': '80.00',
                    'amount': '1600.00',
                    'purpose': '主链回归预付款',
                    'applicant': 'forged-user',
                    'approver': 'forged-approver',
                    'status': 'paid',
                },
                format='json',
            ),
            201,
        )
        payment = PaymentRequest.objects.get(pk=payment_response.data['id'])
        self.assertEqual(payment.applicant, self.user.username)
        self.assertEqual(payment.status, 'draft')
        self.assert_status(
            self.client.post(f'/api/payment/requests/{payment.pk}/submit/'),
            200,
        )
        self.assert_status(
            self.client.post(f'/api/payment/requests/{payment.pk}/approve/'),
            200,
        )
        self.assert_status(
            self.client.post(
                f'/api/payment/requests/{payment.pk}/register-payment/',
                {'amount': '1600.00', 'bank_flow_no': 'E2E-BANK-FLOW-001'},
                format='json',
            ),
            201,
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'paid')
        self.assertEqual(payment.approver, self.user.username)
        self.assertEqual(payment.records.get().creator, self.user.username)

        request_response = self.assert_status(
            self.client.post(
                '/api/logistics/requests/',
                {
                    'project': self.project.pk,
                    'contract': self.contract.pk,
                    'train_group': self.train_group.pk,
                    'cargo_description': '铁矿石',
                    'cargo_weight': '20.000',
                    'pickup_address': self.origin.name,
                    'delivery_address': self.destination.name,
                    'applicant': 'forged-user',
                    'status': 'task_generated',
                },
                format='json',
            ),
            201,
        )
        request_id = request_response.data['id']
        self.assertEqual(request_response.data['status'], 'draft')
        self.assertEqual(request_response.data['applicant'], self.user.username)
        self.assert_status(self.client.post(f'/api/logistics/requests/{request_id}/submit/'), 200)
        self.assert_status(self.client.post(f'/api/logistics/requests/{request_id}/approve/'), 200)
        task_response = self.assert_status(
            self.client.post(f'/api/logistics/requests/{request_id}/generate-task/'),
            200,
        )
        task_id = task_response.data['task_id']
        self.assert_status(
            self.client.post(
                f'/api/logistics/tasks/{task_id}/assign/',
                {'vehicle': self.vehicle.pk, 'driver': self.driver.pk},
                format='json',
            ),
            200,
        )
        transport_task = TransportTask.objects.get(pk=task_id)
        loading_plan = LoadingPlan.objects.get(task=transport_task)
        unloading_plan = UnloadingPlan.objects.get(task=transport_task)
        notice = ArrivalNotice.objects.get(task=transport_task)
        receipt = GoodsReceipt.objects.get(task=transport_task)
        trip = WeighingTrip.objects.get(transport_task=transport_task)

        self.assert_status(
            self.client.post(f'/api/handling/loading-plans/{loading_plan.pk}/start-loading/'),
            200,
        )
        self.assert_status(
            self.client.post(
                f'/api/handling/loading-plans/{loading_plan.pk}/complete-loading/',
                {'actual_weight': '20.000'},
                format='json',
            ),
            200,
        )
        self.assert_status(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/weigh-depart/',
                {'weight': '10.000', 'site': self.origin.pk},
                format='json',
            ),
            200,
        )
        self.assert_status(self.client.post(f'/api/logistics/tasks/{task_id}/depart/'), 200)
        self.assert_status(self.client.post(f'/api/logistics/tasks/{task_id}/arrive/'), 200)
        self.assert_status(self.client.post(f'/api/handling/arrival-notices/{notice.pk}/notify/'), 200)
        self.assert_status(
            self.client.post(f'/api/handling/arrival-notices/{notice.pk}/confirm-arrival/'),
            200,
        )
        transport_task = TransportTask.objects.get(pk=task_id)
        self.assert_status(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
                {'weight': '30.000', 'site': self.destination.pk},
                format='json',
            ),
            200,
        )
        self.assert_status(self.client.post(f'/api/weighing/trips/{trip.pk}/complete/'), 200)
        condition = UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地和设备',
        )
        self.assert_status(
            self.client.post(
                f'/api/handling/unloading-conditions/{condition.pk}/check/',
                {'check_result': 'pass'},
                format='json',
            ),
            200,
        )
        self.assert_status(
            self.client.post(f'/api/handling/unloading-plans/{unloading_plan.pk}/start-unloading/'),
            200,
        )
        self.assert_status(
            self.client.post(
                f'/api/handling/unloading-plans/{unloading_plan.pk}/complete-unloading/',
                {
                    'actual_weight': '20.000',
                    'receiver_signer': 'E2E收货人',
                    'scene_photos': [{'path': 'uploads/e2e-unloading.jpg'}],
                },
                format='json',
            ),
            200,
        )
        self.assert_status(
            self.client.post(f'/api/handling/goods-receipts/{receipt.pk}/confirm/'),
            200,
        )
        transport_task.refresh_from_db()
        self.assertEqual(transport_task.status, 'completed')
        trip.refresh_from_db()
        self.project.refresh_from_db()
        self.assertEqual(trip.net_weight, Decimal('20.000'))
        self.assertEqual(self.project.actual_qty, Decimal('20.000'))

        inspection_response = self.assert_status(
            self.client.post(
                '/api/quality/requests/',
                {
                    'project': self.project.pk,
                    'request_type': 'quality',
                    'sample_count': 1,
                    'sample_description': '主链回归样品',
                    'applicant': 'forged-user',
                    'status': 'confirmed',
                },
                format='json',
            ),
            201,
        )
        inspection_id = inspection_response.data['id']
        self.assertEqual(inspection_response.data['status'], 'pending')
        self.assertEqual(inspection_response.data['applicant'], self.user.username)
        self.assert_status(self.client.post(f'/api/quality/requests/{inspection_id}/submit/'), 200)

        sample_response = self.assert_status(
            self.client.post(
                '/api/quality/samples/',
                {
                    'request': inspection_id,
                    'sample_no': 'E2E-SAMPLE-001',
                    'sample_name': '铁矿石样品',
                },
                format='json',
            ),
            201,
        )
        sample_id = sample_response.data['id']
        for action_name in ['send', 'start-testing', 'complete']:
            self.assert_status(
                self.client.post(f'/api/quality/samples/{sample_id}/{action_name}/'),
                200,
            )

        result_response = self.assert_status(
            self.client.post(
                '/api/quality/results/',
                {
                    'sample': sample_id,
                    'indicator_name': '铁含量',
                    'indicator_value': '62.5000',
                    'status': 'verified',
                    'tester': 'forged-user',
                    'reward_amount': '999.00',
                },
                format='json',
            ),
            201,
        )
        result_id = result_response.data['id']
        self.assert_status(self.client.post(f'/api/quality/results/{result_id}/complete/'), 200)
        self.assert_status(
            self.client.post(
                f'/api/quality/results/{result_id}/adjust-amount/',
                {'field': 'reward_amount', 'value': '5.00', 'reason': 'E2E人工确认奖励'},
                format='json',
            ),
            200,
        )
        self.assert_status(self.client.post(f'/api/quality/results/{result_id}/verify/'), 200)
        result = InspectionResult.objects.get(pk=result_id)
        self.assertEqual(result.status, 'verified')
        self.assertEqual(result.reward_amount, Decimal('5.00'))
        self.assertEqual(result.tester, self.user.username)

        settlement_response = self.assert_status(
            self.client.post(
                '/api/settlement/purchase/',
                {
                    'settlement_no': 'E2E-PSET-001',
                    'contract': self.contract.pk,
                    'project': self.project.pk,
                    'supplier_name': self.supplier.name,
                    'settlement_amount': '0.00',
                    'tax_amount': '0.00',
                    'surcharge': '0.00',
                    'total_amount': '0.00',
                    'deduction_amount': '0.00',
                    'already_paid_amount': '1600.00',
                    'tail_amount': '0.00',
                    'final_amount': '0.00',
                    'status': 'settled',
                },
                format='json',
            ),
            201,
        )
        settlement_id = settlement_response.data['id']
        self.assertEqual(settlement_response.data['status'], 'draft')
        self.assert_status(
            self.client.post(f'/api/settlement/purchase/{settlement_id}/recalculate/'),
            200,
        )
        self.assert_status(self.client.post(f'/api/settlement/purchase/{settlement_id}/submit/'), 200)
        self.assert_status(self.client.post(f'/api/settlement/purchase/{settlement_id}/approve/'), 200)
        settlement = PurchaseSettlement.objects.get(pk=settlement_id)
        self.assertEqual(settlement.status, 'in_effect')
        self.assertEqual(settlement.settlement_qty, Decimal('20.000'))
        self.assertEqual(settlement.final_amount, Decimal('2265.00'))
        self.assertEqual(settlement.tail_amount, Decimal('665.00'))

        virtual_response = self.assert_status(
            self.client.post(
                '/api/warehouse/virtual/',
                {
                    'project': self.project.pk,
                    'product_name': '铁矿石',
                    'quantity': '20.000',
                    'unit_price': '100.00',
                },
                format='json',
            ),
            201,
        )
        virtual_id = virtual_response.data['id']
        for action_name in [
            'arrive-unload',
            'start-unload',
            'submit-quality',
            'finish-settlement',
            'mark-transferable',
        ]:
            self.assert_status(
                self.client.post(f'/api/warehouse/virtual/{virtual_id}/{action_name}/'),
                200,
            )
        self.assert_status(
            self.client.post(
                '/api/warehouse/v2p/',
                {
                    'virtual': virtual_id,
                    'target_warehouse': self.warehouse.pk,
                    'transfer_quantity': '20.000',
                },
                format='json',
            ),
            201,
        )
        virtual = VirtualWarehouse.objects.get(pk=virtual_id)
        physical = PhysicalInventory.objects.get(
            project=self.project,
            warehouse=self.warehouse,
            product_name='铁矿石',
        )
        self.assertEqual(virtual.quantity, Decimal('0.000'))
        self.assertEqual(virtual.status, 'transferred')
        self.assertEqual(physical.quantity, Decimal('20.000'))
        self.assert_status(self.client.post(f'/api/warehouse/virtual/{virtual_id}/clear/'), 200)
        virtual.refresh_from_db()
        self.assertEqual(virtual.status, 'cleared')
