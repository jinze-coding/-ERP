from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project

from .models import Alert, AlertHandleRecord


class AlertApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='alert-admin',
            email='alert@example.com',
            password='safe-test-password',
        )
        supplier = Partner.objects.create(code='ALT-SUP', name='预警供应商')
        customer = Partner.objects.create(code='ALT-CUS', name='预警客户')
        contract = Contract.objects.create(
            contract_no='ALT-CONTRACT-001',
            contract_type='purchase',
            title='预警测试合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='ALT-PROJECT-001',
            project_name='预警测试批次',
            purchase_contract=contract,
        )
        self.critical = Alert.objects.create(
            alert_no='ALT-001',
            alert_type='transport',
            alert_level='critical',
            title='运输异常',
            content='车辆未按时到达',
            project=self.project,
            status='pending',
        )
        Alert.objects.create(
            alert_no='ALT-002',
            alert_type='quality',
            alert_level='warning',
            title='质检待处理',
            project=self.project,
            status='resolved',
        )
        Alert.objects.create(
            alert_no='ALT-003',
            alert_type='inventory',
            alert_level='error',
            title='库存异常',
            project=self.project,
            status='dismissed',
        )
        self.client.force_authenticate(self.user)

    def test_stats_and_list_filters_use_real_fields(self):
        stats_response = self.client.get('/api/alert/alerts/stats/')
        self.assertEqual(stats_response.status_code, 200, stats_response.data)
        self.assertEqual(stats_response.data, {
            'total': 3,
            'critical': 1,
            'warning': 1,
            'resolved': 1,
        })

        list_response = self.client.get(
            '/api/alert/alerts/',
            {'alert_level': 'critical', 'search': self.project.project_no, 'page_size': 1},
        )
        self.assertEqual(list_response.status_code, 200, list_response.data)
        self.assertEqual(list_response.data['count'], 1)
        row = list_response.data['results'][0]
        self.assertEqual(row['project_no'], self.project.project_no)
        self.assertEqual(row['project_name'], self.project.project_name)

    def test_handle_action_records_authenticated_user_and_is_searchable(self):
        response = self.client.post(
            f'/api/alert/alerts/{self.critical.pk}/handle/',
            {
                'handle_type': 'resolved',
                'handle_content': '已联系司机并确认到站',
                'handler': 'forged-user',
            },
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.critical.refresh_from_db()
        self.assertEqual(self.critical.status, 'resolved')
        self.assertEqual(self.critical.handler, self.user.username)
        record = AlertHandleRecord.objects.get(alert=self.critical)
        self.assertEqual(record.handler, self.user.username)

        records_response = self.client.get(
            '/api/alert/handle-records/',
            {'search': self.critical.alert_no},
        )
        self.assertEqual(records_response.status_code, 200, records_response.data)
        self.assertEqual(records_response.data['count'], 1)
        self.assertEqual(records_response.data['results'][0]['alert_title'], self.critical.title)

        record_id = records_response.data['results'][0]['id']
        self.assertEqual(
            self.client.post('/api/alert/handle-records/', {
                'alert': self.critical.pk,
                'handle_type': 'dismissed',
                'handle_content': '伪造处理历史',
            }).status_code,
            405,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/alert/handle-records/{record_id}/',
                {'handle_content': '篡改处理历史'},
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.delete(f'/api/alert/handle-records/{record_id}/').status_code,
            405,
        )
