import json

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import OperationLog, Role, SystemConfig, UserProfile


class OperationLogMiddlewareTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user('audit-admin', password='AuditPass-2026!')
        profile = UserProfile.objects.create(user=self.admin)
        profile.roles.add(Role.objects.create(name='审计管理员', code='system_admin', permissions=['*']))
        self.client.force_authenticate(self.admin)

    def test_mutating_api_request_is_logged_with_server_identity(self):
        response = self.client.post(
            '/api/system/configs/',
            {'key': 'audit.enabled', 'value': 'true', 'label': '审计开关'},
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        log = OperationLog.objects.get(path='/api/system/configs/')
        self.assertEqual(log.user, self.admin)
        self.assertEqual(log.username, self.admin.username)
        self.assertEqual(log.method, 'POST')
        self.assertEqual(log.response_status, 201)
        self.assertEqual(json.loads(log.request_body)['key'], 'audit.enabled')

    def test_sensitive_values_are_redacted(self):
        config = SystemConfig.objects.create(key='audit.redaction', value='old')

        response = self.client.patch(
            f'/api/system/configs/{config.id}/',
            {'value': 'new', 'password': 'NeverStoreMe', 'refresh_token': 'NeverStoreToken'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        log = OperationLog.objects.get(path=f'/api/system/configs/{config.id}/')
        payload = json.loads(log.request_body)
        self.assertEqual(payload['password'], '***')
        self.assertEqual(payload['refresh_token'], '***')
        self.assertNotIn('NeverStore', log.request_body)

    def test_safe_api_request_is_not_logged(self):
        self.client.get('/api/system/configs/')
        self.assertFalse(OperationLog.objects.exists())
