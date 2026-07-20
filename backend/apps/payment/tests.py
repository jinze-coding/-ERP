from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.contract.models import Contract, ContractPaymentStage
from apps.partner.models import Partner
from apps.payment.models import (
    FinalSettlement,
    ContractFinalSettlement,
    PaymentRecord,
    PaymentRequest,
    PaymentStatus,
    ReceivableRecord,
)
from apps.project.models import Project
from apps.quality.models import InspectionResult, SampleRegistration
from apps.system.models import Role, UserProfile


class PaymentIdentityTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('finance-user', 'finance@example.com', 'safe-test-password')
        self.partner = Partner.objects.create(code='PAY-TEST', name='测试收款方')
        self.client.force_authenticate(self.user)

    def test_create_ignores_forged_identity_and_status(self):
        response = self.client.post('/api/payment/requests/', {
            'partner': self.partner.id,
            'payment_type': 'prepay',
            'amount': '800000.00',
            'purpose': '80%预付款',
            'applicant': 'forged-user',
            'approver': 'admin',
            'status': 'paid',
        }, format='json')

        self.assertEqual(response.status_code, 201, response.data)
        payment = PaymentRequest.objects.get(pk=response.data['id'])
        self.assertEqual(payment.applicant, self.user.username)
        self.assertEqual(payment.approver, '')
        self.assertEqual(payment.status, 'draft')
        self.assertTrue(payment.request_no.startswith('PAY-'))


class PaymentWorkflowTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'payment-workflow-user',
            'payment-workflow@example.com',
            'safe-test-password',
        )
        self.supplier = Partner.objects.create(code='PAY-SUP', name='付款流程供应商')
        self.customer = Partner.objects.create(code='PAY-CUS', name='付款流程客户')
        self.contract = Contract.objects.create(
            contract_no='PAY-CONTRACT-001',
            contract_type='purchase',
            title='付款流程合同',
            supplier=self.supplier,
            customer=self.customer,
            total_amount=Decimal('1000.00'),
            unit_price=Decimal('100.00'),
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='PAY-PROJECT-001',
            project_name='付款流程批次',
            purchase_contract=self.contract,
        )
        self.client.force_authenticate(self.user)

    def test_required_not_uploaded_certificate_blocks_submit(self):
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='commercial',
            is_required=True,
            status=CertificateStatus.NOT_UPLOADED,
        )
        payment = PaymentRequest.objects.create(
            request_no='PAY-REQ-CERT',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('800.00'),
        )

        response = self.client.post(f'/api/payment/requests/{payment.pk}/submit/')

        self.assertEqual(response.status_code, 400, response.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.DRAFT)
        self.assertIn('必传单证未审核通过', response.data['detail'])

    def test_register_payment_is_atomic_and_marks_request_paid_when_fully_paid(self):
        payment = PaymentRequest.objects.create(
            request_no='PAY-REQ-EXEC',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('100.00'),
            status=PaymentStatus.APPROVED,
        )

        first = self.client.post(
            f'/api/payment/requests/{payment.pk}/register-payment/',
            {'amount': '40.00', 'bank_flow_no': 'FLOW-001'},
            format='json',
        )
        self.assertEqual(first.status_code, 201, first.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.APPROVED)

        second = self.client.post(
            f'/api/payment/requests/{payment.pk}/register-payment/',
            {'amount': '60.00', 'bank_flow_no': 'FLOW-002'},
            format='json',
        )
        self.assertEqual(second.status_code, 201, second.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PAID)
        self.assertEqual(payment.records.count(), 2)
        self.assertEqual(
            sum((record.amount for record in payment.records.all()), Decimal('0')),
            Decimal('100.00'),
        )
        self.assertEqual(payment.bank_flow_no, 'FLOW-002')

    def test_overpayment_returns_400_without_creating_record(self):
        payment = PaymentRequest.objects.create(
            request_no='PAY-REQ-OVER',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('100.00'),
            status=PaymentStatus.APPROVED,
        )

        response = self.client.post(
            f'/api/payment/requests/{payment.pk}/register-payment/',
            {'amount': '100.01', 'bank_flow_no': 'FLOW-OVER'},
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.APPROVED)
        self.assertFalse(payment.records.exists())

    def test_amount_cannot_be_patched_and_draft_revision_uses_action(self):
        payment = PaymentRequest.objects.create(
            request_no='PAY-REQ-REVISION',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('100.00'),
        )

        blocked = self.client.patch(
            f'/api/payment/requests/{payment.pk}/',
            {'amount': '10.00'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)

        revised = self.client.post(
            f'/api/payment/requests/{payment.pk}/revise/',
            {'amount': '120.00', 'purpose': '修订后的付款用途'},
            format='json',
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        payment.refresh_from_db()
        self.assertEqual(payment.amount, Decimal('120.00'))
        self.assertEqual(payment.purpose, '修订后的付款用途')

    def test_payment_records_are_immutable_and_only_created_by_request_action(self):
        payment = PaymentRequest.objects.create(
            request_no='PAY-REQ-IMMUTABLE',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('100.00'),
            status=PaymentStatus.APPROVED,
        )

        direct = self.client.post('/api/payment/records/', {
            'request': payment.pk,
            'amount': '100.00',
            'voucher_no': 'BYPASS-001',
        }, format='json')
        self.assertEqual(direct.status_code, 405)

        registered = self.client.post(
            f'/api/payment/requests/{payment.pk}/register-payment/',
            {'amount': '100.00', 'bank_flow_no': 'FLOW-IMMUTABLE'},
            format='json',
        )
        self.assertEqual(registered.status_code, 201, registered.data)
        record_id = registered.data['record']['id']
        self.assertEqual(
            self.client.patch(
                f'/api/payment/records/{record_id}/', {'amount': '1.00'}, format='json',
            ).status_code,
            405,
        )
        self.assertEqual(self.client.delete(f'/api/payment/records/{record_id}/').status_code, 405)

    def test_receivable_registration_is_action_only_and_immutable(self):
        payload = {
            'project': self.project.pk,
            'partner': self.customer.pk,
            'amount': '88.00',
            'receive_date': '2026-07-14',
            'payment_method': 'bank',
            'voucher_no': 'REC-FLOW-001',
        }
        self.assertEqual(
            self.client.post('/api/payment/receivables/', payload, format='json').status_code,
            405,
        )

        registered = self.client.post(
            '/api/payment/receivables/register/', payload, format='json',
        )
        self.assertEqual(registered.status_code, 201, registered.data)
        record = ReceivableRecord.objects.get(pk=registered.data['id'])
        self.assertEqual(record.amount, Decimal('88.00'))
        self.assertEqual(record.creator, self.user.username)
        self.assertEqual(
            self.client.patch(
                f'/api/payment/receivables/{record.pk}/', {'amount': '1.00'}, format='json',
            ).status_code,
            405,
        )

    def test_final_settlement_is_generated_calculated_and_confirmed_by_actions(self):
        generated = self.client.post(
            '/api/payment/settlements/generate/',
            {'project': self.project.pk},
            format='json',
        )
        self.assertEqual(generated.status_code, 201, generated.data)
        settlement = FinalSettlement.objects.get(pk=generated.data['id'])
        self.assertEqual(settlement.contract_amount, Decimal('1000.00'))
        self.assertEqual(settlement.final_amount, Decimal('1000.00'))

        self.assertEqual(
            self.client.patch(
                f'/api/payment/settlements/{settlement.pk}/',
                {'final_amount': '1.00', 'status': 'settled'},
                format='json',
            ).status_code,
            405,
        )
        confirmed = self.client.post(
            f'/api/payment/settlements/{settlement.pk}/confirm/', {}, format='json',
        )
        self.assertEqual(confirmed.status_code, 200, confirmed.data)
        settlement.refresh_from_db()
        self.assertEqual(settlement.status, 'confirmed')

    def test_final_settlement_recalculate_uses_real_quality_model(self):
        PaymentRecord.objects.create(
            payment_no='PAY-REC-TAIL',
            project=self.project,
            partner=self.supplier,
            amount=Decimal('200.00'),
            payment_date=date(2026, 7, 14),
        )
        ReceivableRecord.objects.create(
            receive_no='REC-TAIL',
            project=self.project,
            partner=self.customer,
            amount=Decimal('100.00'),
            receive_date=date(2026, 7, 14),
        )
        sample = SampleRegistration.objects.create(
            registration_no='SAMPLE-TAIL',
            project=self.project,
            sample_no='SAMPLE-TAIL-01',
            sample_name='铁矿石样品',
        )
        InspectionResult.objects.create(
            sample=sample,
            result_no='RESULT-TAIL',
            indicator_name='铁含量',
            status='verified',
            deduction_amount=Decimal('10.00'),
            reward_amount=Decimal('5.00'),
            penalty_amount=Decimal('3.00'),
        )
        settlement = FinalSettlement.objects.create(
            settlement_no='FINAL-TAIL',
            project=self.project,
            contract_amount=Decimal('0.00'),
        )

        tail = settlement.recalculate()

        settlement.refresh_from_db()
        self.assertEqual(tail, Decimal('692.00'))
        self.assertEqual(settlement.contract_amount, Decimal('1000.00'))
        self.assertEqual(settlement.received_amount, Decimal('100.00'))
        self.assertEqual(settlement.paid_amount, Decimal('200.00'))
        self.assertEqual(settlement.final_amount, Decimal('692.00'))


class PaymentWorkbenchAndAuthorizationTests(APITestCase):
    def setUp(self):
        self.superuser = get_user_model().objects.create_superuser(
            'funds-admin', 'funds-admin@example.com', 'safe-test-password',
        )
        self.supplier = Partner.objects.create(
            code='FUNDS-SUP', name='资金测试供应商', partner_type='supplier',
        )
        self.customer = Partner.objects.create(
            code='FUNDS-CUS', name='资金测试客户', partner_type='first_buyer',
        )
        self.contract = Contract.objects.create(
            contract_no='FUNDS-CONTRACT-001',
            contract_type='purchase',
            title='资金闭环合同',
            supplier=self.supplier,
            customer=self.customer,
            total_amount=Decimal('1000.00'),
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='FUNDS-PROJECT-001',
            project_name='资金闭环批次',
            purchase_contract=self.contract,
        )
        self.stage = ContractPaymentStage.objects.create(
            contract=self.contract,
            stage_name='明确阶段',
            stage_order=1,
            ratio=Decimal('30.00'),
            amount=Decimal('300.00'),
        )
        self.client.force_authenticate(self.superuser)

    def create_request(self, request_no, amount, status=PaymentStatus.DRAFT, **kwargs):
        return PaymentRequest.objects.create(
            request_no=request_no,
            project=self.project,
            contract=self.contract,
            payment_stage=self.stage,
            partner=self.supplier,
            amount=Decimal(amount),
            status=status,
            **kwargs,
        )

    def make_role_user(self, username, permissions):
        user = get_user_model().objects.create_user(
            username, f'{username}@example.com', 'safe-test-password',
        )
        role = Role.objects.create(
            name=f'{username}-role', code=f'{username}-role',
            permissions=permissions,
        )
        profile = UserProfile.objects.create(user=user)
        profile.roles.add(role)
        return user

    def test_request_summary_uses_full_filter_scope_and_real_payment_records(self):
        draft = self.create_request('FUNDS-REQ-DRAFT', '100.00')
        approved = self.create_request(
            'FUNDS-REQ-APPROVED', '200.00', PaymentStatus.APPROVED,
        )
        PaymentRecord.objects.create(
            payment_no='FUNDS-PAY-001', request=approved, project=self.project,
            partner=self.supplier, amount=Decimal('50.00'),
            payment_date=date(2026, 7, 19),
        )

        response = self.client.get(
            '/api/payment/requests/summary/',
            {'project': self.project.pk, 'status': 'draft'},
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['total'], 2)
        self.assertEqual(response.data['by_status']['draft'], 1)
        self.assertEqual(response.data['by_status']['approved'], 1)
        self.assertEqual(Decimal(response.data['requested_amount']), Decimal('300.00'))
        self.assertEqual(Decimal(response.data['actual_paid_amount']), Decimal('50.00'))
        self.assertEqual(
            Decimal(response.data['approved_remaining_amount']), Decimal('150.00'),
        )

        listed = self.client.get('/api/payment/requests/', {'status': 'approved'})
        self.assertEqual(listed.status_code, 200, listed.data)
        self.assertEqual(len(listed.data['results']), 1)
        self.assertEqual(Decimal(listed.data['results'][0]['paid_amount']), Decimal('50.00'))
        self.assertEqual(Decimal(listed.data['results'][0]['remaining_amount']), Decimal('150.00'))
        self.assertEqual(listed.data['results'][0]['record_count'], 1)
        self.assertNotEqual(draft.pk, approved.pk)

    def test_request_list_and_workbench_query_counts_stay_bounded(self):
        payment = self.create_request(
            'FUNDS-REQ-QUERY-COUNT', '300.00', PaymentStatus.APPROVED,
        )
        PaymentRecord.objects.create(
            payment_no='FUNDS-PAY-QUERY-COUNT', request=payment,
            project=self.project, partner=self.supplier,
            amount=Decimal('20.00'), payment_date=date(2026, 7, 19),
        )

        with CaptureQueriesContext(connection) as list_queries:
            response = self.client.get('/api/payment/requests/', {'page_size': 20})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertLessEqual(len(list_queries), 3)

        with CaptureQueriesContext(connection) as workbench_queries:
            response = self.client.get(
                f'/api/payment/requests/{payment.pk}/workbench/',
            )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertLessEqual(len(workbench_queries), 4)

    def test_request_workbench_links_contract_project_documents_and_next_step(self):
        payment = self.create_request(
            'FUNDS-REQ-WORKBENCH', '300.00', PaymentStatus.APPROVED,
        )
        CertificateRecord.objects.create(
            project=self.project, cert_type='commercial', is_required=True,
            status=CertificateStatus.APPROVED,
        )
        CertificateRecord.objects.create(
            project=self.project, cert_type='quality', is_required=True,
            status=CertificateStatus.NOT_UPLOADED,
        )

        response = self.client.get(
            f'/api/payment/requests/{payment.pk}/workbench/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['relations']['contract']['id'], self.contract.pk)
        self.assertEqual(response.data['relations']['project']['id'], self.project.pk)
        self.assertEqual(response.data['relations']['payment_stage']['id'], self.stage.pk)
        self.assertEqual(response.data['documents']['scope'], 'project')
        self.assertEqual(response.data['documents']['required_count'], 2)
        self.assertEqual(response.data['documents']['approved_count'], 1)
        self.assertEqual(response.data['documents']['blocking_count'], 1)
        self.assertIn('register_payment', response.data['allowed_actions'])
        self.assertEqual(response.data['next_step']['key'], 'register_payment')

    def test_invalid_date_and_identifier_filters_return_field_errors(self):
        invalid_date = self.client.get(
            '/api/payment/records/', {'date_from': '19-07-2026'},
        )
        invalid_project = self.client.get(
            '/api/payment/requests/', {'project': 'not-an-id'},
        )

        self.assertEqual(invalid_date.status_code, 400, invalid_date.data)
        self.assertIn('date_from', invalid_date.data)
        self.assertEqual(invalid_project.status_code, 400, invalid_project.data)
        self.assertIn('project', invalid_project.data)

    def test_actual_cash_ledger_never_labels_flows_as_obligations(self):
        payment = self.create_request(
            'FUNDS-REQ-LEDGER', '80.00', PaymentStatus.APPROVED,
        )
        PaymentRecord.objects.create(
            payment_no='FUNDS-PAY-LEDGER', request=payment,
            project=self.project, partner=self.supplier,
            amount=Decimal('80.00'), payment_date=date(2026, 7, 18),
        )
        ReceivableRecord.objects.create(
            receive_no='FUNDS-REC-LEDGER', project=self.project,
            partner=self.supplier, amount=Decimal('25.00'),
            receive_date=date(2026, 7, 19),
        )

        response = self.client.get(
            '/api/payment/records/ledger/', {'partner': self.supplier.pk},
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['includes_receivables'])
        self.assertEqual(response.data['count'], 1)
        row = response.data['results'][0]
        self.assertEqual(Decimal(row['paid_amount']), Decimal('80.00'))
        self.assertEqual(Decimal(row['received_amount']), Decimal('25.00'))
        self.assertEqual(Decimal(row['net_cashflow']), Decimal('-55.00'))
        self.assertEqual(
            Decimal(response.data['summary']['net_cashflow']), Decimal('-55.00'),
        )
        self.assertNotIn('receivable_amount', row)
        self.assertNotIn('payable_amount', row)

    def test_tail_summaries_ignore_current_status_but_keep_business_filters(self):
        FinalSettlement.objects.create(
            settlement_no='FUNDS-FINAL-PENDING', project=self.project,
            contract_amount=Decimal('1000.00'), final_amount=Decimal('80.00'),
            status='pending',
        )
        other_project = Project.objects.create(
            project_no='FUNDS-PROJECT-002', project_name='其他批次',
            purchase_contract=self.contract,
        )
        FinalSettlement.objects.create(
            settlement_no='FUNDS-FINAL-OTHER', project=other_project,
            contract_amount=Decimal('200.00'), final_amount=Decimal('-20.00'),
            status='settled',
        )
        ContractFinalSettlement.objects.create(
            settlement_no='FUNDS-CFINAL-001', project=self.project,
            contract=self.contract, contract_amount=Decimal('1000.00'),
            final_amount=Decimal('30.00'), status='confirmed',
        )

        batch = self.client.get(
            '/api/payment/settlements/summary/',
            {'project': self.project.pk, 'status': 'settled'},
        )
        contract = self.client.get(
            '/api/payment/contract-settlements/summary/',
            {'search': 'FUNDS-CONTRACT-001', 'status': 'pending'},
        )

        self.assertEqual(batch.status_code, 200, batch.data)
        self.assertEqual(batch.data['total'], 1)
        self.assertEqual(batch.data['by_status']['pending'], 1)
        self.assertEqual(contract.status_code, 200, contract.data)
        self.assertEqual(contract.data['total'], 1)
        self.assertEqual(contract.data['by_status']['confirmed'], 1)

    def test_precise_action_permissions_separate_submit_approve_and_payment(self):
        business = self.make_role_user('funds-sales', [
            'payment.view_paymentrequest', 'payment.add_paymentrequest',
        ])
        manager = self.make_role_user('funds-manager', [
            'payment.view_paymentrequest', 'payment.change_paymentrequest',
            'payment.view_paymentrecord',
        ])
        finance = self.make_role_user('funds-finance', [
            'payment.view_paymentrequest', 'payment.view_paymentrecord',
            'payment.add_paymentrecord',
        ])
        draft = self.create_request('FUNDS-REQ-PERM-DRAFT', '100.00')
        pending = self.create_request(
            'FUNDS-REQ-PERM-PENDING', '100.00', PaymentStatus.PENDING,
        )
        approved = self.create_request(
            'FUNDS-REQ-PERM-APPROVED', '100.00', PaymentStatus.APPROVED,
        )

        self.client.force_authenticate(business)
        self.assertEqual(
            self.client.post(f'/api/payment/requests/{draft.pk}/submit/').status_code,
            200,
        )
        self.assertEqual(
            self.client.post(f'/api/payment/requests/{pending.pk}/approve/').status_code,
            403,
        )

        self.client.force_authenticate(manager)
        self.assertEqual(
            self.client.post(f'/api/payment/requests/{pending.pk}/approve/').status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f'/api/payment/requests/{approved.pk}/register-payment/',
                {'bank_flow_no': 'FORBIDDEN-FLOW'}, format='json',
            ).status_code,
            403,
        )

        self.client.force_authenticate(finance)
        paid = self.client.post(
            f'/api/payment/requests/{approved.pk}/register-payment/',
            {'bank_flow_no': 'ALLOWED-FLOW'}, format='json',
        )
        self.assertEqual(paid.status_code, 201, paid.data)
