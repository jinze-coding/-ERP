from importlib import import_module

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.system.models import ApprovalFlow, OperationLog, Role, UserProfile


class SystemManagementPermissionTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.system_admin_role = Role.objects.create(
            name='系统管理员',
            code='system_admin',
            permissions=['*'],
        )
        self.business_role = Role.objects.create(
            name='业务测试角色',
            code='business_test',
            permissions=['project.view_project'],
        )

        self.regular_user = user_model.objects.create_user(
            username='regular-user',
            password='safe-test-password',
        )
        regular_profile = UserProfile.objects.create(user=self.regular_user)
        regular_profile.roles.add(self.business_role)

        self.system_admin = user_model.objects.create_user(
            username='system-admin',
            password='safe-test-password',
        )
        admin_profile = UserProfile.objects.create(user=self.system_admin)
        admin_profile.roles.add(self.system_admin_role)

        self.superuser = user_model.objects.create_superuser(
            username='django-superuser',
            email='root@example.com',
            password='safe-test-password',
        )

    def test_anonymous_user_cannot_access_system_management(self):
        response = self.client.get('/api/system/users/')
        self.assertEqual(response.status_code, 401)

    def test_regular_user_cannot_grant_self_system_admin_role(self):
        self.client.force_authenticate(self.regular_user)

        response = self.client.patch(
            f'/api/system/users/{self.regular_user.id}/',
            {'role_ids': [self.system_admin_role.id]},
            format='json',
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            self.regular_user.profile.roles.filter(code='system_admin').exists()
        )

        create_response = self.client.post('/api/system/users/', {
            'username': 'forged-admin',
            'password': 'Strong-test-password-2026',
            'role_ids': [self.system_admin_role.id],
        }, format='json')
        self.assertEqual(create_response.status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username='forged-admin').exists())

    def test_regular_user_cannot_access_any_system_management_resource(self):
        self.client.force_authenticate(self.regular_user)
        collection_urls = [
            '/api/system/roles/',
            '/api/system/users/',
            '/api/system/approval-flows/',
            '/api/system/configs/',
            '/api/system/serial-rules/',
            '/api/system/operation-logs/',
            '/api/system/data-dictionaries/',
        ]

        for url in collection_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_system_admin_can_create_user_with_profile_and_roles(self):
        self.client.force_authenticate(self.system_admin)

        response = self.client.post('/api/system/users/', {
            'username': 'new-user',
            'password': 'Strong-test-password-2026',
            'email': 'new-user@example.com',
            'profile_fields': {
                'phone': '13800000000',
                'department': '业务部',
                'employee_no': 'EMP-001',
            },
            'role_ids': [self.business_role.id],
        }, format='json')

        self.assertEqual(response.status_code, 201, response.data)
        created_user = get_user_model().objects.get(username='new-user')
        self.assertTrue(created_user.check_password('Strong-test-password-2026'))
        self.assertNotIn('password', response.data)
        self.assertEqual(created_user.profile.department, '业务部')
        self.assertEqual(
            list(created_user.profile.roles.values_list('code', flat=True)),
            ['business_test'],
        )

    def test_superuser_without_profile_can_manage_system_resources(self):
        self.client.force_authenticate(self.superuser)

        response = self.client.get('/api/system/users/')
        me_response = self.client.get('/api/auth/me/')

        self.assertEqual(response.status_code, 200)
        self.assertIn('results', response.data)
        self.assertEqual(me_response.status_code, 200, me_response.data)
        self.assertTrue(me_response.data['is_admin'])
        self.assertIn('system_admin', me_response.data['roles'])
        self.assertEqual(me_response.data['permissions'], ['*'])

    def test_operation_logs_are_admin_only_and_read_only(self):
        log = OperationLog.objects.create(
            user=self.regular_user,
            username=self.regular_user.username,
            method='PATCH',
            path=f'/api/system/users/{self.regular_user.id}/',
            response_status=403,
        )

        self.client.force_authenticate(self.regular_user)
        self.assertEqual(
            self.client.get('/api/system/operation-logs/').status_code,
            403,
        )

        self.client.force_authenticate(self.system_admin)
        response = self.client.get('/api/system/operation-logs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            self.client.post('/api/system/operation-logs/', {
                'username': 'forged-user',
                'method': 'DELETE',
                'path': '/forged/',
            }, format='json').status_code,
            405,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/system/operation-logs/{log.id}/',
                {'username': 'forged-user'},
                format='json',
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.delete(f'/api/system/operation-logs/{log.id}/').status_code,
            405,
        )
        log.refresh_from_db()
        self.assertEqual(log.username, self.regular_user.username)

    def test_approval_flow_status_is_action_only(self):
        self.client.force_authenticate(self.system_admin)
        create_response = self.client.post(
            '/api/system/approval-flows/',
            {
                'name': '付款审批流',
                'flow_type': 'payment',
                'steps': [{'order': 1, 'role': '财务', 'approvers': []}],
                'status': 'active',
            },
            format='json',
        )
        self.assertEqual(create_response.status_code, 201, create_response.data)
        flow = ApprovalFlow.objects.get(pk=create_response.data['id'])
        self.assertEqual(flow.status, 'draft')

        patch_response = self.client.patch(
            f'/api/system/approval-flows/{flow.pk}/',
            {'status': 'active'},
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        flow.refresh_from_db()
        self.assertEqual(flow.status, 'draft')

        invalid_disable = self.client.post(
            f'/api/system/approval-flows/{flow.pk}/disable/',
        )
        self.assertEqual(invalid_disable.status_code, 400, invalid_disable.data)

        activate_response = self.client.post(
            f'/api/system/approval-flows/{flow.pk}/activate/',
        )
        self.assertEqual(activate_response.status_code, 200, activate_response.data)
        flow.refresh_from_db()
        self.assertEqual(flow.status, 'active')

        disable_response = self.client.post(
            f'/api/system/approval-flows/{flow.pk}/disable/',
        )
        self.assertEqual(disable_response.status_code, 200, disable_response.data)
        flow.refresh_from_db()
        self.assertEqual(flow.status, 'disabled')

        reactivate_response = self.client.post(
            f'/api/system/approval-flows/{flow.pk}/activate/',
        )
        self.assertEqual(reactivate_response.status_code, 200, reactivate_response.data)
        flow.refresh_from_db()
        self.assertEqual(flow.status, 'active')

    def test_regular_user_cannot_change_approval_flow_status(self):
        flow = ApprovalFlow.objects.create(
            name='系统管理员审批流',
            flow_type='payment',
        )
        self.client.force_authenticate(self.regular_user)

        response = self.client.post(
            f'/api/system/approval-flows/{flow.pk}/activate/',
        )

        self.assertEqual(response.status_code, 403)
        flow.refresh_from_db()
        self.assertEqual(flow.status, 'draft')

    def test_permission_options_are_canonical_and_admin_only(self):
        self.client.force_authenticate(self.system_admin)
        paginated_roles = self.client.get('/api/system/roles/', {'page_size': 1})
        self.assertEqual(paginated_roles.status_code, 200, paginated_roles.data)
        self.assertEqual(paginated_roles.data['count'], 2)
        self.assertEqual(len(paginated_roles.data['results']), 1)

        response = self.client.get('/api/system/roles/permission-options/')
        self.assertEqual(response.status_code, 200, response.data)
        codes = {item['code'] for item in response.data}
        self.assertIn('*', codes)
        self.assertIn('project.view_project', codes)
        self.assertNotIn('project.view', codes)

        self.client.force_authenticate(self.regular_user)
        self.assertEqual(
            self.client.get('/api/system/roles/permission-options/').status_code,
            403,
        )

    def test_role_rejects_invalid_permission_codes(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.patch(
            f'/api/system/roles/{self.business_role.pk}/',
            {'permissions': ['project.view']},
            format='json',
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.business_role.refresh_from_db()
        self.assertEqual(self.business_role.permissions, ['project.view_project'])

    def test_system_admin_role_cannot_be_downgraded_or_deleted(self):
        self.client.force_authenticate(self.system_admin)
        downgrade = self.client.patch(
            f'/api/system/roles/{self.system_admin_role.pk}/',
            {'permissions': ['project.view_project']},
            format='json',
        )
        self.assertEqual(downgrade.status_code, 400, downgrade.data)
        self.assertEqual(
            self.client.delete(f'/api/system/roles/{self.system_admin_role.pk}/').status_code,
            400,
        )
        self.system_admin_role.refresh_from_db()
        self.assertEqual(self.system_admin_role.permissions, ['*'])

    def test_cleanup_migration_removes_wildcard_from_every_non_admin_role(self):
        exact_wildcard = Role.objects.create(
            name='遗留单独通配符',
            code='legacy_exact_wildcard',
            permissions=['*'],
        )
        mixed_wildcard = Role.objects.create(
            name='遗留混合通配符',
            code='legacy_mixed_wildcard',
            permissions=['contract.view_contract', '*', 'project.view_project'],
        )

        migration = import_module(
            'apps.system.migrations.0003_remove_all_non_admin_wildcards',
        )
        migration.remove_all_non_admin_wildcards(django_apps, None)

        exact_wildcard.refresh_from_db()
        mixed_wildcard.refresh_from_db()
        self.system_admin_role.refresh_from_db()
        self.assertEqual(exact_wildcard.permissions, [])
        self.assertEqual(
            mixed_wildcard.permissions,
            ['contract.view_contract', 'project.view_project'],
        )
        self.assertEqual(self.system_admin_role.permissions, ['*'])
