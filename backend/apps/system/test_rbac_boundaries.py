from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project, ProjectStatus
from apps.system.models import Role, UserProfile


class RolePermissionBoundaryTests(APITestCase):
    """验证模型级权限不会被相邻权限、失效角色或失效账号绕过。"""

    def setUp(self):
        supplier = Partner.objects.create(code='RBAC-SUP', name='权限测试供应商')
        customer = Partner.objects.create(code='RBAC-CUS', name='权限测试客户')
        self.contract = Contract.objects.create(
            contract_no='RBAC-CONTRACT-001',
            contract_type='purchase',
            title='权限边界测试合同',
            supplier=supplier,
            customer=customer,
            total_amount=Decimal('1000.00'),
        )
        self.project = Project.objects.create(
            project_no='RBAC-PROJECT-001',
            project_name='权限边界测试批次',
            purchase_contract=self.contract,
        )

    @staticmethod
    def make_user(username, permissions, *, role_active=True, profile_active=True, user_active=True):
        role = Role.objects.create(
            name=f'{username}角色',
            code=f'{username}_role',
            permissions=permissions,
            is_active=role_active,
        )
        user = get_user_model().objects.create_user(
            username=username,
            password='SafePermissionPass-2026!',
            is_active=user_active,
        )
        profile = UserProfile.objects.create(user=user, is_active=profile_active)
        profile.roles.add(role)
        return user

    def test_anonymous_user_cannot_read_business_resource(self):
        response = self.client.get('/api/project/projects/')

        self.assertEqual(response.status_code, 401)

    def test_view_only_role_cannot_patch_or_execute_change_action(self):
        user = self.make_user('project-viewer', ['project.view_project'])
        self.client.force_authenticate(user)

        list_response = self.client.get('/api/project/projects/')
        patch_response = self.client.patch(
            f'/api/project/projects/{self.project.pk}/',
            {'project_name': '越权修改'},
            format='json',
        )
        action_response = self.client.post(
            f'/api/project/projects/{self.project.pk}/actions/submit-doc/',
            {},
            format='json',
        )

        self.assertEqual(list_response.status_code, 200, list_response.data)
        self.assertEqual(patch_response.status_code, 403, patch_response.data)
        self.assertEqual(action_response.status_code, 403, action_response.data)
        self.project.refresh_from_db()
        self.assertEqual(self.project.project_name, '权限边界测试批次')
        self.assertEqual(self.project.status, ProjectStatus.DRAFT)

    def test_permission_for_another_app_does_not_grant_project_access(self):
        user = self.make_user('contract-only', ['contract.view_contract'])
        self.client.force_authenticate(user)

        contract_response = self.client.get('/api/contract/contracts/')
        project_response = self.client.get('/api/project/projects/')

        self.assertEqual(contract_response.status_code, 200, contract_response.data)
        self.assertEqual(project_response.status_code, 403, project_response.data)

        legacy_wildcard_user = self.make_user('legacy-wildcard', ['*'])
        self.client.force_authenticate(legacy_wildcard_user)
        wildcard_response = self.client.get('/api/project/projects/')
        wildcard_workbench_response = self.client.get(
            '/api/project/projects/workbench-summary/',
        )
        wildcard_project_workbench_response = self.client.get(
            f'/api/project/projects/{self.project.pk}/workbench/',
        )
        me_response = self.client.get('/api/auth/me/')
        self.assertEqual(wildcard_response.status_code, 403, wildcard_response.data)
        self.assertEqual(
            wildcard_workbench_response.status_code,
            403,
            wildcard_workbench_response.data,
        )
        self.assertEqual(
            wildcard_project_workbench_response.status_code,
            403,
            wildcard_project_workbench_response.data,
        )
        self.assertEqual(me_response.status_code, 200, me_response.data)
        self.assertFalse(me_response.data['is_admin'])
        self.assertEqual(me_response.data['permissions'], [])

        mixed_wildcard_user = self.make_user(
            'mixed-wildcard',
            ['*', 'contract.view_contract'],
        )
        self.client.force_authenticate(mixed_wildcard_user)
        mixed_project_response = self.client.get('/api/project/projects/')
        mixed_workbench_response = self.client.get(
            '/api/project/projects/workbench-summary/',
        )
        mixed_me_response = self.client.get('/api/auth/me/')

        self.assertEqual(mixed_project_response.status_code, 403, mixed_project_response.data)
        self.assertEqual(mixed_workbench_response.status_code, 403, mixed_workbench_response.data)
        self.assertEqual(mixed_me_response.status_code, 200, mixed_me_response.data)
        self.assertFalse(mixed_me_response.data['is_admin'])
        self.assertEqual(
            mixed_me_response.data['permissions'],
            ['contract.view_contract'],
        )

    def test_inactive_role_profile_and_user_are_all_denied(self):
        cases = [
            self.make_user(
                'inactive-role',
                ['project.view_project'],
                role_active=False,
            ),
            self.make_user(
                'inactive-profile',
                ['project.view_project'],
                profile_active=False,
            ),
            self.make_user(
                'inactive-user',
                ['project.view_project'],
                user_active=False,
            ),
        ]

        for user in cases:
            with self.subTest(username=user.username):
                self.client.force_authenticate(user)
                response = self.client.get('/api/project/projects/')
                self.assertEqual(response.status_code, 403, response.data)
                me_response = self.client.get('/api/auth/me/')
                if user.username == 'inactive-role':
                    self.assertEqual(me_response.status_code, 200, me_response.data)
                    self.assertEqual(me_response.data['roles'], [])
                    self.assertEqual(me_response.data['permissions'], [])
                else:
                    self.assertEqual(me_response.status_code, 403, me_response.data)
