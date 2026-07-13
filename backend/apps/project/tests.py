from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project, TrainGroup
from apps.system.models import Role, UserProfile


class ProjectWorkbenchApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('field-user', password='safe-test-password')
        role = Role.objects.create(
            name='field test role',
            code='field_test',
            permissions=[
                'project.view_project',
                'project.add_projectexception',
                'project.change_projectexception',
            ],
        )
        profile = UserProfile.objects.create(user=self.user)
        profile.roles.add(role)
        supplier = Partner.objects.create(code='SUP-TEST', name='老挝供应商')
        customer = Partner.objects.create(code='BUY-TEST', name='国内买方')
        contract = Contract.objects.create(
            contract_no='PO-TEST-001', contract_type='purchase', title='铁矿石采购合同',
            supplier=supplier, customer=customer,
        )
        self.project = Project.objects.create(
            project_no='BATCH-TEST-001', project_name='9000吨三列车测试批次',
            purchase_contract=contract, is_three_train_batch=True, train_group_count=3,
        )
        TrainGroup.objects.create(project=self.project, train_group_code='TG-001', train_no='1')
        self.client.force_authenticate(self.user)

    def test_summary_is_available_to_authenticated_field_user(self):
        response = self.client.get('/api/project/projects/workbench-summary/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['counts']['total'], 1)
        self.assertEqual(response.data['items'][0]['project_no'], self.project.project_no)

    def test_detail_returns_nine_stage_process_and_train_progress(self):
        response = self.client.get(f'/api/project/projects/{self.project.id}/workbench/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['stages']), 9)
        self.assertEqual(len(response.data['train_groups']), 1)
        self.assertTrue(any(item['code'] == 'train_groups_incomplete' for item in response.data['blockers']))

    def test_exception_identity_is_always_taken_from_authenticated_user(self):
        created = self.client.post('/api/project/exceptions/', {
            'project': self.project.id,
            'exception_no': 'EX-IDENTITY-001',
            'exception_type': 'transport',
            'description': 'identity test',
            'handler': 'forged-user',
            'status': 'resolved',
        }, format='json')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['handler'], '')
        self.assertEqual(created.data['status'], 'reported')

        handled = self.client.post(
            f"/api/project/exceptions/{created.data['id']}/handle/",
            {'status': 'resolved', 'resolution': 'verified', 'handler': 'forged-user'},
            format='json',
        )
        self.assertEqual(handled.status_code, 200)
        self.assertEqual(handled.data['handler'], self.user.username)
