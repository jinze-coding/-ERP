from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from apps.contract.models import (
    Contract,
    ContractClause,
    ContractPaymentStage,
    ContractStatus,
    ContractSupplement,
)
from apps.partner.models import Partner
from apps.payment.models import (
    ContractFinalSettlement,
    PaymentRecord,
    PaymentRequest,
    ReceivableRecord,
)
from apps.project.models import (
    ContractLinkRole,
    Project,
    ProjectContract,
    TradeChain,
    TradeChainContract,
)
from apps.settlement.models import PurchaseSettlement, SalesSettlement
from apps.system.models import Role, UserProfile


class ContractTransitionTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'contract-test-user',
            'contract@example.com',
            'safe-test-password',
        )
        self.supplier = Partner.objects.create(code='CON-SUP', name='合同供应商')
        self.customer = Partner.objects.create(code='CON-CUS', name='合同客户')
        self.client.force_authenticate(self.user)

    def make_contract(self, contract_no, *, contract_type='purchase', status='draft'):
        return Contract.objects.create(
            contract_no=contract_no,
            contract_type=contract_type,
            title=f'{contract_no}测试合同',
            supplier=self.supplier,
            customer=self.customer,
            total_amount=Decimal('1000.00'),
            status=status,
        )

    def test_cancel_without_downstream_data_no_longer_queries_missing_field(self):
        contract = self.make_contract('CON-CANCEL-OK')

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 200, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.CANCELLED)

    def test_cancel_with_project_returns_business_error_instead_of_500(self):
        contract = self.make_contract('CON-CANCEL-BLOCK', status=ContractStatus.APPROVED)
        Project.objects.create(
            project_no='CON-PROJECT-BLOCK',
            project_name='合同作废阻断批次',
            purchase_contract=contract,
        )
        Contract.objects.filter(pk=contract.pk).update(status=ContractStatus.IN_PROGRESS)

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.IN_PROGRESS)
        self.assertIn('已有关联批次', response.data['detail'])

    def test_cancel_with_only_project_contract_relation_is_blocked(self):
        contract = self.make_contract(
            'CON-CANCEL-PROJECT-LINK',
            status=ContractStatus.IN_PROGRESS,
        )
        legacy_purchase_contract = self.make_contract(
            'CON-PROJECT-LINK-LEGACY-PURCHASE',
        )
        project = Project.objects.create(
            project_no='CON-PROJECT-LINK-BLOCK',
            project_name='仅使用多合同关系的批次',
            purchase_contract=legacy_purchase_contract,
        )
        ProjectContract.objects.create(
            project=project,
            contract=contract,
            role=ContractLinkRole.RAILWAY_LOGISTICS,
        )

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.IN_PROGRESS)
        self.assertIn('已有关联批次', response.data['detail'])

    def test_cancel_with_only_trade_chain_contract_relation_is_blocked(self):
        contract = self.make_contract('CON-CANCEL-CHAIN-LINK')
        trade_chain = TradeChain.objects.create(
            chain_no='CHAIN-CANCEL-BLOCK',
            name='仅关联交易链的合同',
        )
        TradeChainContract.objects.create(
            trade_chain=trade_chain,
            contract=contract,
            role=ContractLinkRole.OTHER,
        )

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.DRAFT)
        self.assertIn('已关联交易链', response.data['detail'])

    def test_cancel_with_direct_payment_request_is_blocked(self):
        contract = self.make_contract('CON-CANCEL-DIRECT-PAYMENT')
        PaymentRequest.objects.create(
            request_no='PAY-CANCEL-BLOCK',
            contract=contract,
            partner=self.supplier,
            amount=Decimal('100.00'),
        )

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.DRAFT)
        self.assertIn('已有付款记录', response.data['detail'])

    def test_cancel_with_contract_final_settlement_is_blocked(self):
        contract = self.make_contract('CON-CANCEL-FINAL-SETTLEMENT')
        legacy_purchase_contract = self.make_contract(
            'CON-FINAL-SETTLEMENT-LEGACY-PURCHASE',
        )
        project = Project.objects.create(
            project_no='CON-FINAL-SETTLEMENT-PROJECT',
            project_name='分合同结算独立关联批次',
            purchase_contract=legacy_purchase_contract,
        )
        ContractFinalSettlement.objects.create(
            settlement_no='CFINAL-CANCEL-BLOCK',
            project=project,
            contract=contract,
            contract_amount=Decimal('1000.00'),
        )

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/cancel/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.DRAFT)
        self.assertIn('已有结算记录', response.data['detail'])

    def test_invalid_transition_returns_400(self):
        contract = self.make_contract('CON-INVALID-TRANSITION')

        response = self.client.post(f'/api/contract/contracts/{contract.pk}/complete/')

        self.assertEqual(response.status_code, 400, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.DRAFT)

    def test_financial_fields_require_draft_revision_action(self):
        contract = self.make_contract('CON-REVISION')

        blocked = self.client.patch(
            f'/api/contract/contracts/{contract.pk}/',
            {'total_amount': '1.00'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)

        revised = self.client.post(
            f'/api/contract/contracts/{contract.pk}/revise/',
            {'total_amount': '1200.00', 'unit_price': '120.00'},
            format='json',
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        contract.refresh_from_db()
        self.assertEqual(contract.total_amount, Decimal('1200.00'))
        self.assertEqual(contract.unit_price, Decimal('120.00'))

    def test_sales_contract_completion_is_derived_from_settlements(self):
        contract = self.make_contract(
            'CON-SALES-COMPLETE',
            contract_type='sales',
            status=ContractStatus.IN_PROGRESS,
        )
        blocked = self.client.post(f'/api/contract/contracts/{contract.pk}/complete/')
        self.assertEqual(blocked.status_code, 400, blocked.data)

        SalesSettlement.objects.create(
            settlement_no='SSET-CONTRACT-COMPLETE',
            contract=contract,
            customer_name=self.customer.name,
            settlement_amount=Decimal('1000.00'),
            total_amount=Decimal('1000.00'),
            final_amount=Decimal('1000.00'),
            status='settled',
        )
        response = self.client.post(f'/api/contract/contracts/{contract.pk}/complete/')

        self.assertEqual(response.status_code, 200, response.data)
        contract.refresh_from_db()
        self.assertEqual(contract.status, ContractStatus.COMPLETED)

    def test_payment_stage_is_not_mutable_through_generic_crud(self):
        contract = self.make_contract('CON-STAGE-PROTECTED')
        stage = ContractPaymentStage.objects.create(
            contract=contract,
            stage_name='预付款',
            ratio=Decimal('80.00'),
            amount=Decimal('800.00'),
        )

        response = self.client.patch(
            f'/api/contract/payment-stages/{stage.pk}/',
            {'amount': '1.00', 'status': 'paid'},
            format='json',
        )

        self.assertEqual(response.status_code, 405)
        stage.refresh_from_db()
        self.assertEqual(stage.amount, Decimal('800.00'))
        self.assertEqual(stage.status, 'pending')

    def test_supplement_status_uses_actions(self):
        contract = self.make_contract('CON-SUPPLEMENT')
        supplement = ContractSupplement.objects.create(
            contract=contract,
            supplement_no='SUP-001',
            supplement_type='term',
            title='交付期限补充协议',
            content='补充协议正文',
        )

        blocked = self.client.patch(
            f'/api/contract/agreements/{supplement.pk}/',
            {'status': 'approved'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)
        activated = self.client.post(
            f'/api/contract/agreements/{supplement.pk}/activate/',
        )
        self.assertEqual(activated.status_code, 200, activated.data)
        supplement.refresh_from_db()
        self.assertEqual(supplement.status, 'approved')


class ContractCenterApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'contract-center-admin',
            'contract-center@example.com',
            'safe-test-password',
        )
        self.client.force_authenticate(self.user)
        self.supplier = Partner.objects.create(code='CENTER-SUP', name='中心供应商')
        self.customer = Partner.objects.create(code='CENTER-CUS', name='中心客户')

    def make_contract(self, contract_no, contract_type='purchase', **kwargs):
        return Contract.objects.create(
            contract_no=contract_no,
            contract_type=contract_type,
            title=f'{contract_no}合同',
            supplier=self.supplier,
            customer=self.customer,
            total_amount=Decimal('1000.00'),
            **kwargs,
        )

    def make_project(self, contract, project_no='CENTER-BATCH'):
        return Project.objects.create(
            project_no=project_no,
            project_name=f'{project_no}批次',
            purchase_contract=contract,
        )

    def test_list_is_lightweight_and_counts_relations_without_duplicates(self):
        contract = self.make_contract('CENTER-LIST')
        chain = TradeChain.objects.create(chain_no='CENTER-CHAIN', name='中心交易链')
        TradeChainContract.objects.create(
            trade_chain=chain,
            contract=contract,
            role=ContractLinkRole.PURCHASE,
        )
        project = self.make_project(contract)
        ProjectContract.objects.create(
            project=project,
            contract=contract,
            role=ContractLinkRole.PURCHASE,
            is_primary=True,
        )
        ContractPaymentStage.objects.create(
            contract=contract,
            stage_name='阶段一',
            ratio=Decimal('30.00'),
        )
        PaymentRequest.objects.create(
            request_no='CENTER-PAY-OPEN',
            contract=contract,
            partner=self.supplier,
            amount=Decimal('300.00'),
        )

        with self.assertNumQueries(2):
            response = self.client.get('/api/contract/contracts/?page_size=20')

        self.assertEqual(response.status_code, 200, response.data)
        row = response.data['results'][0]
        self.assertEqual(row['trade_chain_count'], 1)
        self.assertEqual(row['project_count'], 1)
        self.assertEqual(row['payment_stage_count'], 1)
        self.assertEqual(row['open_payment_request_count'], 1)
        self.assertNotIn('items', row)
        self.assertNotIn('payment_stages', row)
        self.assertNotIn('agreements', row)

    def test_summary_and_contract_filters_cover_all_supported_types(self):
        self.make_contract(
            'CENTER-PURCHASE',
            sign_date='2026-07-01',
            end_date='2026-09-30',
            status=ContractStatus.PENDING,
        )
        self.make_contract(
            'CENTER-SALES', 'sales',
            sign_date='2026-06-01',
            end_date='2026-08-31',
            status=ContractStatus.IN_PROGRESS,
        )
        self.make_contract('CENTER-PROCESSING', 'processing')

        summary = self.client.get(
            '/api/contract/contracts/summary/?status=draft&sign_date_from=2026-06-15',
        )
        self.assertEqual(summary.status_code, 200, summary.data)
        self.assertEqual(summary.data['total'], 1)
        self.assertEqual(summary.data['by_status']['pending'], 1)
        self.assertEqual(summary.data['by_status']['draft'], 0)
        self.assertEqual(summary.data['by_type']['purchase'], 1)
        self.assertEqual(summary.data['by_type']['sales'], 0)
        self.assertEqual(summary.data['by_type']['processing'], 0)

        processing = self.client.get(
            '/api/contract/contracts/?contract_type=processing',
        )
        self.assertEqual(processing.status_code, 200, processing.data)
        self.assertEqual(processing.data['count'], 1)

        invalid_date = self.client.get(
            '/api/contract/contracts/?end_date_from=not-a-date',
        )
        self.assertEqual(invalid_date.status_code, 400, invalid_date.data)
        self.assertIn('end_date_from', invalid_date.data)

    def test_project_and_trade_chain_filters_include_explicit_and_legacy_relations(self):
        contract = self.make_contract('CENTER-FILTER')
        project = self.make_project(contract, 'CENTER-FILTER-BATCH')
        chain = TradeChain.objects.create(
            chain_no='CENTER-FILTER-CHAIN', name='筛选交易链',
        )
        TradeChainContract.objects.create(
            trade_chain=chain, contract=contract, role=ContractLinkRole.PURCHASE,
        )

        by_project = self.client.get(
            f'/api/contract/contracts/?project={project.pk}',
        )
        by_chain = self.client.get(
            f'/api/contract/contracts/?trade_chain={chain.pk}',
        )

        self.assertEqual(by_project.data['count'], 1)
        self.assertEqual(by_chain.data['count'], 1)

    def test_workbench_aggregates_relations_finance_and_settlements_without_receipts(self):
        contract = self.make_contract('CENTER-WORKBENCH')
        project = self.make_project(contract, 'CENTER-WORKBENCH-BATCH')
        ProjectContract.objects.create(
            project=project,
            contract=contract,
            role=ContractLinkRole.PURCHASE,
            planned_qty=Decimal('1200.000'),
            planned_amount=Decimal('1000.00'),
            is_primary=True,
        )
        payment = PaymentRequest.objects.create(
            request_no='CENTER-WORKBENCH-PAY',
            project=project,
            contract=contract,
            partner=self.supplier,
            amount=Decimal('300.00'),
            status='approved',
        )
        PaymentRecord.objects.create(
            payment_no='CENTER-WORKBENCH-RECORD',
            request=payment,
            project=project,
            partner=self.supplier,
            amount=Decimal('125.00'),
        )
        ReceivableRecord.objects.create(
            receive_no='CENTER-RECEIPT',
            project=project,
            partner=self.customer,
            amount=Decimal('999.00'),
            receive_date='2026-07-19',
        )
        ContractFinalSettlement.objects.create(
            settlement_no='CENTER-FINAL',
            project=project,
            contract=contract,
            contract_amount=Decimal('1000.00'),
        )
        PurchaseSettlement.objects.create(
            settlement_no='CENTER-PSET',
            project=project,
            contract=contract,
            supplier_name=self.supplier.name,
            settlement_amount=Decimal('1000.00'),
            total_amount=Decimal('1000.00'),
            final_amount=Decimal('1000.00'),
        )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(
                f'/api/contract/contracts/{contract.pk}/workbench/',
            )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertLessEqual(len(queries), 20)
        self.assertEqual(len(response.data['relations']['projects']), 1)
        self.assertEqual(response.data['finance']['payment_request_count'], 1)
        self.assertEqual(response.data['finance']['requested_amount'], Decimal('300.00'))
        self.assertEqual(response.data['finance']['actual_paid_amount'], Decimal('125.00'))
        self.assertIsNone(response.data['finance']['receivable_amount'])
        self.assertIn('没有合同外键', response.data['finance']['receivable_note'])
        self.assertEqual(response.data['settlements']['purchase']['count'], 1)

    def test_settlement_lists_support_contract_project_and_status_filters(self):
        contract = self.make_contract('CENTER-SETTLEMENT-FILTER')
        project = self.make_project(contract, 'CENTER-SETTLEMENT-FILTER-BATCH')
        PurchaseSettlement.objects.create(
            settlement_no='CENTER-FILTER-PSET',
            project=project,
            contract=contract,
            supplier_name=self.supplier.name,
            settlement_amount=Decimal('1000.00'),
            total_amount=Decimal('1000.00'),
            final_amount=Decimal('1000.00'),
            status='draft',
        )

        response = self.client.get(
            f'/api/settlement/purchase/?contract={contract.pk}'
            f'&project={project.pk}&status=draft',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 1)


class ContractCenterPermissionTests(APITestCase):
    def setUp(self):
        self.supplier = Partner.objects.create(code='PERM-SUP', name='权限供应商')
        self.customer = Partner.objects.create(code='PERM-CUS', name='权限客户')
        self.contract = Contract.objects.create(
            contract_no='PERM-CONTRACT',
            contract_type='purchase',
            title='权限合同',
            supplier=self.supplier,
            customer=self.customer,
        )
        self.clause = ContractClause.objects.create(
            contract=self.contract,
            clause_no='01',
            title='权限条款',
            content='只有精确权限可见',
        )

    def make_user(self, username, permissions):
        user = get_user_model().objects.create_user(
            username, password='safe-test-password',
        )
        role = Role.objects.create(
            name=f'{username}角色', code=f'{username}_role', permissions=permissions,
        )
        profile = UserProfile.objects.create(user=user)
        profile.roles.add(role)
        return user

    def test_anonymous_and_contract_only_viewer_boundaries(self):
        anonymous = self.client.get('/api/contract/contracts/')
        self.assertEqual(anonymous.status_code, 401, anonymous.data)

        viewer = self.make_user('contract-only-viewer', ['contract.view_contract'])
        self.client.force_authenticate(viewer)
        detail = self.client.get(f'/api/contract/contracts/{self.contract.pk}/')
        workbench = self.client.get(
            f'/api/contract/contracts/{self.contract.pk}/workbench/',
        )
        clauses = self.client.get('/api/contract/clauses/')

        self.assertEqual(detail.status_code, 200, detail.data)
        self.assertNotIn('items', detail.data)
        self.assertEqual(workbench.status_code, 200, workbench.data)
        self.assertFalse(workbench.data['section_permissions']['clauses'])
        self.assertNotIn('clauses', workbench.data)
        self.assertEqual(clauses.status_code, 403, clauses.data)

    def test_finance_read_only_permissions_expose_children_but_block_actions(self):
        finance = self.make_user('finance-readonly', [
            'contract.view_contract',
            'contract.view_contractclause',
            'contract.view_contractpaymentstage',
            'contract.view_contractsupplement',
            'payment.view_paymentrequest',
            'payment.view_paymentrecord',
        ])
        self.client.force_authenticate(finance)

        detail = self.client.get(f'/api/contract/contracts/{self.contract.pk}/')
        workbench = self.client.get(
            f'/api/contract/contracts/{self.contract.pk}/workbench/',
        )
        submit = self.client.post(
            f'/api/contract/contracts/{self.contract.pk}/submit/',
        )

        self.assertEqual(detail.status_code, 200, detail.data)
        self.assertIn('items', detail.data)
        self.assertEqual(workbench.status_code, 200, workbench.data)
        self.assertTrue(workbench.data['section_permissions']['clauses'])
        self.assertEqual(submit.status_code, 403, submit.data)

    def test_reject_requires_reason_and_delete_uses_405_and_409_boundaries(self):
        admin = get_user_model().objects.create_superuser(
            'contract-permission-admin',
            'contract-permission@example.com',
            'safe-test-password',
        )
        self.client.force_authenticate(admin)
        self.contract.status = ContractStatus.PENDING
        self.contract.save(update_fields=['status'])

        rejected = self.client.post(
            f'/api/contract/contracts/{self.contract.pk}/reject/', {}, format='json',
        )
        self.assertEqual(rejected.status_code, 400, rejected.data)
        self.assertIn('reason', rejected.data)

        non_draft_delete = self.client.delete(
            f'/api/contract/contracts/{self.contract.pk}/',
        )
        self.assertEqual(non_draft_delete.status_code, 405, non_draft_delete.data)

        self.contract.status = ContractStatus.DRAFT
        self.contract.save(update_fields=['status'])
        chain = TradeChain.objects.create(chain_no='PERM-CHAIN', name='删除冲突链')
        TradeChainContract.objects.create(
            trade_chain=chain,
            contract=self.contract,
            role=ContractLinkRole.PURCHASE,
        )
        conflict = self.client.delete(
            f'/api/contract/contracts/{self.contract.pk}/',
        )
        self.assertEqual(conflict.status_code, 409, conflict.data)
