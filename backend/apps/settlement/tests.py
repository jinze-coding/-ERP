from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project
from apps.quality.models import InspectionResult, SampleRegistration
from apps.settlement.models import (
    PurchaseSettlement,
    RewardPunishmentSettlement,
    SalesSettlement,
    TaxAdjustment,
)


class SettlementCalculationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'settlement-test-user',
            'settlement@example.com',
            'safe-test-password',
        )
        self.supplier = Partner.objects.create(code='SET-SUP', name='结算供应商')
        self.customer = Partner.objects.create(code='SET-CUS', name='结算客户')
        self.purchase_contract = Contract.objects.create(
            contract_no='SET-PURCHASE-001',
            contract_type='purchase',
            title='采购结算合同',
            supplier=self.supplier,
            customer=self.customer,
            unit_price=Decimal('100.00'),
            total_amount=Decimal('1000.00'),
            tax_template='{"rate": 13}',
            status='approved',
        )
        self.sales_contract = Contract.objects.create(
            contract_no='SET-SALES-001',
            contract_type='sales',
            title='销售结算合同',
            supplier=self.supplier,
            customer=self.customer,
            unit_price=Decimal('120.00'),
            total_amount=Decimal('1200.00'),
            tax_template='进口增值税13%',
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='SET-PROJECT-001',
            project_name='结算计算批次',
            purchase_contract=self.purchase_contract,
            sale_contract=self.sales_contract,
            actual_qty=Decimal('10.000'),
        )
        sample = SampleRegistration.objects.create(
            registration_no='SET-SAMPLE-001',
            project=self.project,
            sample_no='SET-SAMPLE-NO',
            sample_name='结算样品',
        )
        InspectionResult.objects.create(
            sample=sample,
            result_no='SET-RESULT-001',
            indicator_name='铁含量',
            status='verified',
            reward_amount=Decimal('10.00'),
            penalty_amount=Decimal('3.00'),
            deduction_amount=Decimal('2.00'),
        )
        self.client.force_authenticate(self.user)

    def make_purchase_settlement(self, settlement_no='PSET-001', **overrides):
        values = {
            'settlement_no': settlement_no,
            'contract': self.purchase_contract,
            'project': self.project,
            'supplier_name': self.supplier.name,
            'settlement_amount': Decimal('0.00'),
            'tax_amount': Decimal('0.00'),
            'surcharge': Decimal('1.00'),
            'total_amount': Decimal('0.00'),
            'deduction_amount': Decimal('0.00'),
            'already_paid_amount': Decimal('100.00'),
            'tail_amount': Decimal('0.00'),
            'final_amount': Decimal('0.00'),
        }
        values.update(overrides)
        return PurchaseSettlement.objects.create(**values)

    def make_sales_settlement(self, settlement_no='SSET-001', **overrides):
        values = {
            'settlement_no': settlement_no,
            'contract': self.sales_contract,
            'project': self.project,
            'customer_name': self.customer.name,
            'settlement_amount': Decimal('1200.00'),
            'tax_amount': Decimal('156.00'),
            'surcharge': Decimal('0.00'),
            'total_amount': Decimal('1356.00'),
            'deduction_amount': Decimal('0.00'),
            'already_paid_amount': Decimal('0.00'),
            'tail_amount': Decimal('1356.00'),
            'final_amount': Decimal('1356.00'),
        }
        values.update(overrides)
        return SalesSettlement.objects.create(**values)

    def make_reward_settlement(self, settlement_no='RPSET-001', **overrides):
        values = {
            'settlement_no': settlement_no,
            'project': self.project,
            'settlement_type': 'reward',
            'reason': '品质奖励',
            'amount': Decimal('20.00'),
        }
        values.update(overrides)
        return RewardPunishmentSettlement.objects.create(**values)

    def make_tax_adjustment(self, adjustment_no='TAXADJ-001', **overrides):
        values = {
            'adjustment_no': adjustment_no,
            'project': self.project,
            'contract': self.purchase_contract,
            'adjustment_type': 'increase',
            'original_tax_rate': Decimal('10.0000'),
            'new_tax_rate': Decimal('13.0000'),
            'taxable_amount': Decimal('1000.00'),
            'tax_difference': Decimal('30.00'),
            'reason': '税率调整',
        }
        values.update(overrides)
        return TaxAdjustment.objects.create(**values)

    def assert_only_draft_can_be_deleted(self, resource_url, protected, draft):
        blocked = self.client.delete(f'{resource_url}{protected.pk}/')

        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertIn('财务事实必须保留', blocked.data['detail'])
        self.assertTrue(type(protected).objects.filter(pk=protected.pk).exists())

        deleted = self.client.delete(f'{resource_url}{draft.pk}/')

        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(type(draft).objects.filter(pk=draft.pk).exists())

    def test_purchase_settlement_delete_preserves_non_draft_and_discards_draft(self):
        protected = self.make_purchase_settlement('PSET-DELETE-PENDING', status='pending')
        draft = self.make_purchase_settlement('PSET-DELETE-DRAFT')

        self.assert_only_draft_can_be_deleted('/api/settlement/purchase/', protected, draft)

    def test_sales_settlement_delete_preserves_non_draft_and_discards_draft(self):
        protected = self.make_sales_settlement('SSET-DELETE-APPROVED', status='approved')
        draft = self.make_sales_settlement('SSET-DELETE-DRAFT')

        self.assert_only_draft_can_be_deleted('/api/settlement/sales/', protected, draft)

    def test_reward_settlement_delete_preserves_non_draft_and_discards_draft(self):
        protected = self.make_reward_settlement('RPSET-DELETE-CONFIRMED', status='confirmed')
        draft = self.make_reward_settlement('RPSET-DELETE-DRAFT')

        self.assert_only_draft_can_be_deleted(
            '/api/settlement/reward-penalty/',
            protected,
            draft,
        )

    def test_tax_adjustment_delete_preserves_non_draft_and_discards_draft(self):
        protected = self.make_tax_adjustment('TAXADJ-DELETE-APPROVED', status='approved')
        draft = self.make_tax_adjustment('TAXADJ-DELETE-DRAFT')

        self.assert_only_draft_can_be_deleted('/api/settlement/tax/', protected, draft)

    def test_rejected_purchase_and_sales_settlements_cannot_be_deleted_as_drafts(self):
        cases = [
            (
                '/api/settlement/purchase/',
                self.make_purchase_settlement('PSET-REJECTED-DELETE', status='pending'),
            ),
            (
                '/api/settlement/sales/',
                self.make_sales_settlement('SSET-REJECTED-DELETE', status='pending'),
            ),
        ]

        for resource_url, settlement in cases:
            with self.subTest(resource_url=resource_url):
                rejected = self.client.post(
                    f'{resource_url}{settlement.pk}/reject/',
                    {'reason': '退回重新核对'},
                    format='json',
                )
                self.assertEqual(rejected.status_code, 200, rejected.data)
                settlement.refresh_from_db()
                self.assertEqual(settlement.status, 'draft')
                self.assertIsNotNone(settlement.approved_at)

                deleted = self.client.delete(f'{resource_url}{settlement.pk}/')
                self.assertEqual(deleted.status_code, 405, deleted.data)
                self.assertIn('从未提交过', deleted.data['detail'])
                self.assertTrue(type(settlement).objects.filter(pk=settlement.pk).exists())

    def test_revised_rejected_tax_adjustment_cannot_be_deleted_as_draft(self):
        adjustment = self.make_tax_adjustment(
            'TAXADJ-REJECTED-DELETE',
            status='pending',
        )
        rejected = self.client.post(
            f'/api/settlement/tax/{adjustment.pk}/reject/',
            {'reason': '税率依据不完整'},
            format='json',
        )
        self.assertEqual(rejected.status_code, 200, rejected.data)

        revised = self.client.post(
            f'/api/settlement/tax/{adjustment.pk}/revise/',
            {'reason': '补齐税率依据'},
            format='json',
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        adjustment.refresh_from_db()
        self.assertEqual(adjustment.status, 'draft')
        self.assertIsNotNone(adjustment.approved_at)

        deleted = self.client.delete(f'/api/settlement/tax/{adjustment.pk}/')
        self.assertEqual(deleted.status_code, 405, deleted.data)
        self.assertIn('从未提交过', deleted.data['detail'])
        self.assertTrue(TaxAdjustment.objects.filter(pk=adjustment.pk).exists())

    def test_purchase_recalculate_parses_json_tax_and_sets_final_amount(self):
        settlement = self.make_purchase_settlement()

        response = self.client.post(
            f'/api/settlement/purchase/{settlement.pk}/recalculate/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        settlement.refresh_from_db()
        self.assertEqual(settlement.settlement_qty, Decimal('10.000'))
        self.assertEqual(settlement.settlement_amount, Decimal('1000.00'))
        self.assertEqual(settlement.tax_amount, Decimal('130.00'))
        self.assertEqual(settlement.total_amount, Decimal('1136.00'))
        self.assertEqual(settlement.final_amount, Decimal('1136.00'))
        self.assertEqual(settlement.tail_amount, Decimal('1036.00'))

    def test_sales_recalculate_accepts_named_percentage_tax(self):
        settlement = SalesSettlement.objects.create(
            settlement_no='SSET-001',
            contract=self.sales_contract,
            project=self.project,
            customer_name=self.customer.name,
            settlement_amount=Decimal('0.00'),
            surcharge=Decimal('0.00'),
            total_amount=Decimal('0.00'),
            already_paid_amount=Decimal('0.00'),
            final_amount=Decimal('0.00'),
        )

        settlement.recalculate()

        settlement.refresh_from_db()
        self.assertEqual(settlement.settlement_amount, Decimal('1200.00'))
        self.assertEqual(settlement.tax_amount, Decimal('156.00'))
        self.assertEqual(settlement.final_amount, Decimal('1361.00'))

    def test_confirmed_adjustments_are_signed_once_in_total_and_tail(self):
        RewardPunishmentSettlement.objects.create(
            settlement_no='RP-REWARD',
            project=self.project,
            settlement_type='reward',
            reason='额外品质奖励',
            amount=Decimal('7.00'),
            status='confirmed',
        )
        RewardPunishmentSettlement.objects.create(
            settlement_no='RP-PENALTY',
            project=self.project,
            settlement_type='penalty',
            reason='履约扣罚',
            amount=Decimal('4.00'),
            status='confirmed',
        )
        TaxAdjustment.objects.create(
            adjustment_no='TAX-REDUCTION',
            project=self.project,
            adjustment_type='reduction',
            tax_difference=Decimal('5.00'),
            status='confirmed',
        )
        settlement = self.make_purchase_settlement('PSET-ADJUSTMENTS')

        settlement.recalculate()

        settlement.refresh_from_db()
        self.assertEqual(settlement.total_amount, Decimal('1134.00'))
        self.assertEqual(settlement.final_amount, Decimal('1134.00'))
        self.assertEqual(settlement.tail_amount, Decimal('1034.00'))

    def test_invalid_tax_template_returns_400_and_rolls_back(self):
        self.purchase_contract.tax_template = '无法识别的税率'
        self.purchase_contract.save(update_fields=['tax_template', 'updated_at'])
        settlement = self.make_purchase_settlement('PSET-INVALID-TAX')

        response = self.client.post(
            f'/api/settlement/purchase/{settlement.pk}/recalculate/',
        )

        self.assertEqual(response.status_code, 400, response.data)
        settlement.refresh_from_db()
        self.assertEqual(settlement.settlement_amount, Decimal('0.00'))
        self.assertEqual(settlement.total_amount, Decimal('0.00'))

    def test_reject_returns_to_draft_instead_of_invalid_status(self):
        settlement = self.make_purchase_settlement(
            'PSET-REJECT',
            status='pending',
        )

        response = self.client.post(
            f'/api/settlement/purchase/{settlement.pk}/reject/',
            {'reason': '重新核对数量'},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        settlement.refresh_from_db()
        self.assertEqual(settlement.status, 'draft')
        self.assertEqual(settlement.approver, self.user.username)
        self.assertEqual(settlement.approval_remark, '重新核对数量')

    def test_change_request_copies_required_amount_fields(self):
        settlement = self.make_purchase_settlement(
            'PSET-CHANGE',
            status='in_effect',
        )

        changed = settlement.request_change('合同补充协议调整')

        self.assertEqual(changed.status, 'draft')
        self.assertEqual(changed.settlement_amount, settlement.settlement_amount)
        self.assertEqual(changed.total_amount, settlement.total_amount)
        self.assertEqual(changed.final_amount, settlement.final_amount)
        self.assertIn(settlement.settlement_no, changed.remark)

    def test_generic_patch_cannot_change_settlement_amount_or_status(self):
        settlement = self.make_purchase_settlement('PSET-PROTECTED')

        response = self.client.patch(
            f'/api/settlement/purchase/{settlement.pk}/',
            {'final_amount': '1.00', 'status': 'settled'},
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        settlement.refresh_from_db()
        self.assertEqual(settlement.final_amount, Decimal('0.00'))
        self.assertEqual(settlement.status, 'draft')

    def test_reward_amount_and_status_use_revision_and_transition_actions(self):
        created = self.client.post('/api/settlement/reward-penalty/', {
            'project': self.project.pk,
            'settlement_no': 'FORGED-RP-NO',
            'settlement_type': 'reward',
            'reason': '品质奖励',
            'amount': '20.00',
            'status': 'confirmed',
        }, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        reward = RewardPunishmentSettlement.objects.get(pk=created.data['id'])
        self.assertTrue(reward.settlement_no.startswith('RPSET-'))
        self.assertEqual(reward.status, 'draft')

        blocked = self.client.patch(
            f'/api/settlement/reward-penalty/{reward.pk}/',
            {'amount': '1.00', 'status': 'confirmed'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)
        revised = self.client.post(
            f'/api/settlement/reward-penalty/{reward.pk}/revise/',
            {'amount': '25.00'},
            format='json',
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        self.assertEqual(
            self.client.post(f'/api/settlement/reward-penalty/{reward.pk}/submit/').status_code,
            200,
        )
        self.assertEqual(
            self.client.post(f'/api/settlement/reward-penalty/{reward.pk}/confirm/').status_code,
            200,
        )
        reward.refresh_from_db()
        self.assertEqual(reward.amount, Decimal('25.00'))
        self.assertEqual(reward.status, 'confirmed')
        self.assertIsNotNone(reward.confirmed_at)

    def test_tax_difference_is_server_calculated_and_status_uses_actions(self):
        created = self.client.post('/api/settlement/tax/', {
            'project': self.project.pk,
            'adjustment_type': 'increase',
            'original_tax_rate': '10.0000',
            'new_tax_rate': '13.0000',
            'taxable_amount': '1000.00',
            'tax_difference': '999.00',
            'reason': '税率调整',
            'status': 'approved',
        }, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        adjustment = TaxAdjustment.objects.get(pk=created.data['id'])
        self.assertTrue(adjustment.adjustment_no.startswith('TAXADJ-'))
        self.assertEqual(adjustment.tax_difference, Decimal('30.00'))
        self.assertEqual(adjustment.status, 'draft')

        blocked = self.client.patch(
            f'/api/settlement/tax/{adjustment.pk}/',
            {'tax_difference': '1.00', 'status': 'approved'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)
        self.assertEqual(
            self.client.post(f'/api/settlement/tax/{adjustment.pk}/submit/').status_code,
            200,
        )
        approved = self.client.post(f'/api/settlement/tax/{adjustment.pk}/approve/')
        self.assertEqual(approved.status_code, 200, approved.data)
        adjustment.refresh_from_db()
        self.assertEqual(adjustment.status, 'approved')
        self.assertEqual(adjustment.approver, self.user.username)
