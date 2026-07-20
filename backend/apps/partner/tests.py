from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.system.models import Role, UserProfile

from .models import Driver, Escort, Site, Vehicle


class PartnerResourcePermissionTests(APITestCase):
    """验证派车基础资料的模型级权限与敏感字段边界。"""

    def setUp(self):
        self.driver = Driver.objects.create(
            name='权限测试司机',
            id_card_no='RBAC-DRIVER-ID-001',
            phone='13800000001',
            license_no='RBAC-LICENSE-001',
        )
        self.escort = Escort.objects.create(
            name='权限测试押运员',
            id_card_no='RBAC-ESCORT-ID-001',
            phone='13800000002',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测A90001',
            driver=self.driver,
        )
        self.site = Site.objects.create(
            name='权限测试站点',
            site_type='origin',
        )

    @staticmethod
    def make_user(username, permissions):
        role = Role.objects.create(
            name=f'{username}角色',
            code=f'{username}_role',
            permissions=permissions,
        )
        user = get_user_model().objects.create_user(
            username=username,
            password='SafePartnerPermissionPass-2026!',
        )
        profile = UserProfile.objects.create(user=user)
        profile.roles.add(role)
        return user

    @property
    def resources(self):
        return {
            'vehicle': ('/api/partner/vehicles/', self.vehicle.pk, {'plate_no': '测A90002'}),
            'driver': ('/api/partner/drivers/', self.driver.pk, {'name': '已修改司机'}),
            'escort': ('/api/partner/escorts/', self.escort.pk, {'name': '已修改押运员'}),
            'site': ('/api/partner/sites/', self.site.pk, {'name': '已修改站点'}),
        }

    def test_authenticated_user_without_partner_permissions_is_denied(self):
        user = self.make_user('partner-denied', ['project.view_project'])
        self.client.force_authenticate(user)

        for model_name, (url, _, _) in self.resources.items():
            with self.subTest(model=model_name):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403, response.data)

    def test_view_permissions_allow_read_but_deny_changes(self):
        user = self.make_user(
            'partner-viewer',
            [f'partner.view_{model_name}' for model_name in self.resources],
        )
        self.client.force_authenticate(user)

        for model_name, (url, object_id, payload) in self.resources.items():
            with self.subTest(model=model_name):
                list_response = self.client.get(url)
                patch_response = self.client.patch(
                    f'{url}{object_id}/',
                    payload,
                    format='json',
                )
                self.assertEqual(list_response.status_code, 200, list_response.data)
                self.assertEqual(patch_response.status_code, 403, patch_response.data)

        driver_data = self.client.get('/api/partner/drivers/').data['results'][0]
        escort_data = self.client.get('/api/partner/escorts/').data['results'][0]
        self.assertEqual(set(driver_data), {'id', 'name', 'is_active'})
        self.assertEqual(set(escort_data), {'id', 'name', 'is_active'})

    def test_change_permissions_allow_updates_and_full_sensitive_details(self):
        permissions = []
        for model_name in self.resources:
            permissions.extend([
                f'partner.view_{model_name}',
                f'partner.change_{model_name}',
            ])
        user = self.make_user('partner-editor', permissions)
        self.client.force_authenticate(user)

        for model_name, (url, object_id, payload) in self.resources.items():
            with self.subTest(model=model_name):
                response = self.client.patch(
                    f'{url}{object_id}/',
                    payload,
                    format='json',
                )
                self.assertEqual(response.status_code, 200, response.data)

        driver_data = self.client.get('/api/partner/drivers/').data['results'][0]
        escort_data = self.client.get('/api/partner/escorts/').data['results'][0]
        self.assertEqual(driver_data['id_card_no'], 'RBAC-DRIVER-ID-001')
        self.assertEqual(driver_data['phone'], '13800000001')
        self.assertEqual(driver_data['license_no'], 'RBAC-LICENSE-001')
        self.assertEqual(escort_data['id_card_no'], 'RBAC-ESCORT-ID-001')
        self.assertEqual(escort_data['phone'], '13800000002')


class PartnerSeedRolePermissionTests(APITestCase):
    def test_dispatcher_has_assignment_lookup_permissions(self):
        call_command('seed_roles', stdout=StringIO())

        dispatcher = Role.objects.get(code='dispatcher')
        self.assertTrue(
            {
                'partner.view_vehicle',
                'partner.view_driver',
                'partner.view_escort',
                'partner.view_site',
            }.issubset(set(dispatcher.permissions))
        )
