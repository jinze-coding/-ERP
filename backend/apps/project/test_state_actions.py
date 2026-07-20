from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.system.models import Role, UserProfile

from .models import (
    Project, ProjectContract, ProjectStatus, TradeChain, TradeChainContract,
)


class ProjectStateActionTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('project-operator', password='ProjectPass-2026!')
        profile = UserProfile.objects.create(user=self.user)
        profile.roles.add(Role.objects.create(
            name='批次操作测试',
            code='project_action_test',
            permissions=['project.view_project', 'project.change_project'],
        ))
        supplier = Partner.objects.create(code='STATE-SUP', name='状态测试供应商')
        customer = Partner.objects.create(code='STATE-BUY', name='状态测试客户')
        contract = Contract.objects.create(
            contract_no='STATE-PO-001',
            contract_type='purchase',
            title='批次状态测试合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        trade_chain = TradeChain.objects.create(
            chain_no='STATE-CHAIN-001', name='批次状态测试交易链',
        )
        TradeChainContract.objects.create(
            trade_chain=trade_chain, contract=contract, role='purchase',
        )
        self.project = Project.objects.create(
            project_no='STATE-BATCH-001',
            project_name='批次状态动作测试',
            trade_chain=trade_chain,
            purchase_contract=contract,
        )
        ProjectContract.objects.create(
            project=self.project, contract=contract, role='purchase', is_primary=True,
        )
        self.client.force_authenticate(self.user)

    def test_generic_patch_cannot_change_status_or_actual_fields(self):
        response = self.client.patch(
            f'/api/project/projects/{self.project.id}/',
            {'status': ProjectStatus.PAID, 'actual_qty': '9999.000'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, ProjectStatus.DRAFT)
        self.assertIsNone(self.project.actual_qty)

    def test_semantic_action_uses_state_machine_and_records_operator(self):
        response = self.client.post(
            f'/api/project/projects/{self.project.id}/actions/submit-doc/',
            {},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, ProjectStatus.PENDING_DOC)
        history = self.project.status_history.latest('event_time')
        self.assertEqual(history.operator, self.user.username)
        self.assertEqual(history.to_status, ProjectStatus.PENDING_DOC)

    def test_action_cannot_skip_required_states(self):
        response = self.client.post(
            f'/api/project/projects/{self.project.id}/actions/start-loading/',
            {},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, ProjectStatus.DRAFT)

    def test_document_rejection_returns_to_document_stage(self):
        self.client.post(f'/api/project/projects/{self.project.id}/actions/submit-doc/', {}, format='json')
        self.client.post(
            f'/api/project/projects/{self.project.id}/actions/request-doc-approval/',
            {},
            format='json',
        )

        response = self.client.post(
            f'/api/project/projects/{self.project.id}/actions/reject-doc/',
            {},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, ProjectStatus.PENDING_DOC)
