from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project
from apps.warehouse.models import QualityPendingInventory, VirtualWarehouse

from .models import BatchProgressReport, ContractExecutionReport


class ReportApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='report-admin',
            email='report@example.com',
            password='safe-test-password',
        )
        self.supplier = Partner.objects.create(code='REP-SUP', name='报表供应商')
        self.customer = Partner.objects.create(code='REP-CUS', name='报表客户')
        self.purchase_contract = Contract.objects.create(
            contract_no='REP-PUR-001',
            contract_type='purchase',
            title='报表采购合同',
            supplier=self.supplier,
            customer=self.customer,
            goods_name='铁矿石',
            contract_qty=Decimal('9000.000'),
            total_amount=Decimal('9000000.00'),
            status='approved',
        )
        self.sale_contract = Contract.objects.create(
            contract_no='REP-SAL-001',
            contract_type='sales',
            title='报表销售合同',
            supplier=self.supplier,
            customer=self.customer,
            goods_name='铁矿石',
            contract_qty=Decimal('9000.000'),
            total_amount=Decimal('9900000.00'),
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='REP-PROJECT-001',
            project_name='报表测试批次',
            purchase_contract=self.purchase_contract,
            sale_contract=self.sale_contract,
            actual_qty=Decimal('3000.000'),
            status='in_transit',
        )
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='quality',
            status=CertificateStatus.APPROVED,
        )
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='quality',
            status=CertificateStatus.NOT_UPLOADED,
        )
        QualityPendingInventory.objects.create(
            project=self.project,
            product_name='铁矿石',
            quantity=Decimal('3000.000'),
            sample_no='REP-SAMPLE-001',
            status='qualified',
            result='合格',
        )
        VirtualWarehouse.objects.create(
            project=self.project,
            product_name='铁矿石',
            quantity=Decimal('3000.000'),
            unit_price=Decimal('1000.00'),
            total_amount=Decimal('3000000.00'),
            status='pending_settlement',
        )
        self.client.force_authenticate(self.user)

    def test_report_resources_exist_and_return_paginated_data(self):
        paths = [
            '/api/report/document-rate/',
            '/api/report/handling/',
            '/api/report/weighing-diff/',
            '/api/report/quality/',
            '/api/report/reward-penalty/',
            '/api/report/receivable/receivable/',
            '/api/report/receivable/payable/',
            '/api/report/inventory-status/',
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path, {'page_size': 1})
                self.assertEqual(response.status_code, 200, response.data)
                self.assertIn('count', response.data)
                self.assertIn('results', response.data)

    def test_document_rate_and_inventory_rows_are_based_on_real_records(self):
        document_response = self.client.get('/api/report/document-rate/')
        self.assertEqual(document_response.status_code, 200, document_response.data)
        row = document_response.data['results'][0]
        self.assertEqual(row['project_no'], self.project.project_no)
        self.assertEqual(row['total_count'], 2)
        self.assertEqual(row['completed_count'], 1)
        self.assertEqual(row['completion_rate'], '50.00')

        inventory_response = self.client.get(
            '/api/report/inventory-status/',
            {'project': self.project.pk, 'warehouse_type': 'virtual'},
        )
        self.assertEqual(inventory_response.status_code, 200, inventory_response.data)
        self.assertEqual(inventory_response.data['count'], 1)
        self.assertEqual(inventory_response.data['results'][0]['current_qty'], '3000.000')

    def test_persistent_report_filters_and_pagination_are_server_side(self):
        ContractExecutionReport.objects.create(
            contract_no='FILTER-001', contract_type='purchase', status='approved',
        )
        ContractExecutionReport.objects.create(
            contract_no='FILTER-002', contract_type='purchase', status='completed',
        )

        response = self.client.get(
            '/api/report/contract-execution/',
            {'contract_type': 'purchase', 'status': 'approved', 'page_size': 1},
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['contract_no'], 'FILTER-001')

    def test_generate_actions_refresh_contract_and_batch_snapshots(self):
        contract_response = self.client.post('/api/report/contract-execution/generate/')
        self.assertEqual(contract_response.status_code, 200, contract_response.data)
        self.assertEqual(contract_response.data['created'], 2)
        purchase_report = ContractExecutionReport.objects.get(
            contract_no=self.purchase_contract.contract_no,
        )
        self.assertEqual(purchase_report.delivered_quantity, Decimal('3000.000'))
        self.assertEqual(purchase_report.delivery_rate, Decimal('33.33'))

        repeat_response = self.client.post('/api/report/contract-execution/generate/')
        self.assertEqual(repeat_response.status_code, 200, repeat_response.data)
        self.assertEqual(repeat_response.data['created'], 0)
        self.assertEqual(repeat_response.data['updated'], 2)

        batch_response = self.client.post('/api/report/batch-progress/generate/')
        self.assertEqual(batch_response.status_code, 200, batch_response.data)
        report = BatchProgressReport.objects.get(project=self.project)
        self.assertEqual(report.current_status, 'in_transit')
        self.assertGreater(report.progress_rate, Decimal('0'))

    def test_unauthenticated_report_request_is_rejected(self):
        self.client.force_authenticate(user=None)

        response = self.client.get('/api/report/contract-execution/')

        self.assertEqual(response.status_code, 401)
