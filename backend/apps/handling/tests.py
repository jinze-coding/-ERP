from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.logistics.models import TransportTask, TransportTaskStatus
from apps.partner.models import Partner, Site
from apps.project.models import Project

from .models import (
    ArrivalNotice,
    GoodsReceipt,
    HandlingException,
    LoadingPlan,
    UnloadingCondition,
    UnloadingPlan,
)


class HandlingWorkflowTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='handling-test-user',
            email='handling@example.com',
            password='safe-test-password',
        )
        supplier = Partner.objects.create(code='HD-SUP', name='装卸测试供应商')
        customer = Partner.objects.create(code='HD-CUS', name='装卸测试客户')
        self.origin = Site.objects.create(name='装卸测试发站', site_type='origin')
        self.destination = Site.objects.create(name='装卸测试到站', site_type='destination')
        contract = Contract.objects.create(
            contract_no='HD-CONTRACT-001',
            contract_type='purchase',
            title='装卸流程合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='HD-PROJECT-001',
            project_name='装卸流程批次',
            purchase_contract=contract,
            arrival_station=self.destination,
        )
        self.task = TransportTask.objects.create(
            task_no='HD-TASK-001',
            project=self.project,
            contract=contract,
            origin_site=self.origin,
            destination_site=self.destination,
        )
        self.client.force_authenticate(self.user)

    def make_notice(self, notice_no='HD-NOTICE-001', status='pending'):
        return ArrivalNotice.objects.create(
            notice_no=notice_no,
            task=self.task,
            project=self.project,
            destination_site=self.destination,
            status=status,
        )

    def test_arrival_notice_actions_protect_state_time_and_identity(self):
        notice = self.make_notice()
        forged_time = timezone.now().isoformat()

        patch_response = self.client.patch(
            f'/api/handling/arrival-notices/{notice.pk}/',
            {
                'status': 'confirmed',
                'actual_arrival': forged_time,
                'notify_time': forged_time,
                'notifier': 'forged-user',
                'receiver_confirmed': True,
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        notice.refresh_from_db()
        self.assertEqual(notice.status, 'pending')
        self.assertIsNone(notice.actual_arrival)
        self.assertEqual(notice.notifier, '')

        notify_response = self.client.post(
            f'/api/handling/arrival-notices/{notice.pk}/notify/',
            {'notifier': 'forged-user'},
            format='json',
        )
        self.assertEqual(notify_response.status_code, 200, notify_response.data)
        notice.refresh_from_db()
        self.assertEqual(notice.status, 'notified')
        self.assertEqual(notice.notifier, self.user.username)
        self.assertIsNotNone(notice.notify_time)

        confirm_response = self.client.post(
            f'/api/handling/arrival-notices/{notice.pk}/confirm-arrival/',
            {'actual_arrival': '2020-01-01T00:00:00+08:00'},
            format='json',
        )
        self.assertEqual(confirm_response.status_code, 200, confirm_response.data)
        notice.refresh_from_db()
        self.assertEqual(notice.status, 'confirmed')
        self.assertTrue(notice.receiver_confirmed)
        self.assertIsNotNone(notice.actual_arrival)
        self.assertNotEqual(notice.actual_arrival.year, 2020)
        self.assertIsNotNone(notice.receiver_confirmed_at)

        repeat_response = self.client.post(
            f'/api/handling/arrival-notices/{notice.pk}/confirm-arrival/',
            {},
            format='json',
        )
        self.assertEqual(repeat_response.status_code, 400, repeat_response.data)

    def test_unloading_condition_check_uses_authenticated_user(self):
        notice = self.make_notice(status='notified')
        condition = UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地',
        )

        patch_response = self.client.patch(
            f'/api/handling/unloading-conditions/{condition.pk}/',
            {
                'check_result': 'pass',
                'checker': 'forged-user',
                'checked_at': timezone.now().isoformat(),
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        condition.refresh_from_db()
        self.assertEqual(condition.check_result, 'pending')
        self.assertEqual(condition.checker, '')

        response = self.client.post(
            f'/api/handling/unloading-conditions/{condition.pk}/check/',
            {
                'check_result': 'pass',
                'check_value': '场地已清空',
                'checker': 'forged-user',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.data)
        condition.refresh_from_db()
        self.assertEqual(condition.check_result, 'pass')
        self.assertEqual(condition.checker, self.user.username)
        self.assertEqual(condition.check_value, '场地已清空')
        self.assertIsNotNone(condition.checked_at)
        filtered = self.client.get(
            '/api/handling/unloading-conditions/',
            {'task': self.task.pk},
        )
        self.assertEqual(filtered.status_code, 200, filtered.data)
        self.assertEqual(filtered.data['count'], 1)
        self.assertEqual(filtered.data['results'][0]['id'], condition.pk)

    def test_loading_actions_are_ordered_and_server_signed(self):
        plan = LoadingPlan.objects.create(
            plan_no='HD-LOAD-001',
            project=self.project,
            origin_site=self.origin,
        )

        patch_response = self.client.patch(
            f'/api/handling/loading-plans/{plan.pk}/',
            {
                'status': 'completed',
                'actual_date': timezone.localdate().isoformat(),
                'actual_weight': '999.000',
                'loading_start': timezone.now().isoformat(),
                'loading_end': timezone.now().isoformat(),
                'signer': 'forged-user',
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'planned')
        self.assertIsNone(plan.actual_date)
        self.assertEqual(plan.signer, '')

        start_response = self.client.post(
            f'/api/handling/loading-plans/{plan.pk}/start-loading/',
        )
        self.assertEqual(start_response.status_code, 200, start_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'loading')
        self.assertIsNotNone(plan.loading_start)

        complete_response = self.client.post(
            f'/api/handling/loading-plans/{plan.pk}/complete-loading/',
            {'actual_weight': '98.125', 'signer': 'forged-user'},
            format='json',
        )
        self.assertEqual(complete_response.status_code, 200, complete_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'completed')
        self.assertEqual(plan.actual_weight, Decimal('98.125'))
        self.assertEqual(plan.signer, self.user.username)
        self.assertEqual(plan.actual_date, timezone.localdate())
        self.assertIsNotNone(plan.loading_end)

    def test_unloading_completion_requires_photos_and_external_signature(self):
        notice = self.make_notice(status='confirmed')
        UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地',
            check_result='pass',
        )
        plan = UnloadingPlan.objects.create(
            plan_no='HD-UNLOAD-001',
            project=self.project,
            arrival_notice=notice,
            destination_site=self.destination,
        )

        start_response = self.client.post(
            f'/api/handling/unloading-plans/{plan.pk}/start-unloading/',
        )
        self.assertEqual(start_response.status_code, 200, start_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'unloading')

        invalid_response = self.client.post(
            f'/api/handling/unloading-plans/{plan.pk}/complete-unloading/',
            {'receiver_signer': '工厂收货人', 'scene_photos': []},
            format='json',
        )
        self.assertEqual(invalid_response.status_code, 400, invalid_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'unloading')

        complete_response = self.client.post(
            f'/api/handling/unloading-plans/{plan.pk}/complete-unloading/',
            {
                'receiver_signer': '工厂收货人',
                'scene_photos': [{'path': 'uploads/test/unloading.jpg'}],
                'actual_weight': '97.500',
                'site_signer': 'forged-user',
            },
            format='json',
        )
        self.assertEqual(complete_response.status_code, 200, complete_response.data)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'completed')
        self.assertEqual(plan.receiver_signer, '工厂收货人')
        self.assertEqual(plan.site_signer, self.user.username)
        self.assertEqual(plan.actual_weight, Decimal('97.500'))
        self.assertEqual(plan.scene_photos[0]['path'], 'uploads/test/unloading.jpg')
        self.assertIsNotNone(plan.unloading_end)

    def test_goods_receipt_actions_calculate_difference_and_require_dispute_reason(self):
        receipt = GoodsReceipt.objects.create(
            receipt_no='HD-RECEIPT-001',
            project=self.project,
            declared_weight=Decimal('100.000'),
            actual_weight=Decimal('99.250'),
        )
        self.assertEqual(receipt.weight_difference, Decimal('-0.750'))

        patch_response = self.client.patch(
            f'/api/handling/goods-receipts/{receipt.pk}/',
            {
                'status': 'confirmed',
                'receiver': 'forged-user',
                'receiver_confirmed': True,
                'supplier_confirmed': True,
                'dispute_reason': 'forged-reason',
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        receipt.refresh_from_db()
        self.assertEqual(receipt.status, 'pending')
        self.assertEqual(receipt.receiver, '')

        confirm_response = self.client.post(
            f'/api/handling/goods-receipts/{receipt.pk}/confirm/',
        )
        self.assertEqual(confirm_response.status_code, 200, confirm_response.data)
        receipt.refresh_from_db()
        self.assertEqual(receipt.status, 'confirmed')
        self.assertEqual(receipt.receiver, self.user.username)
        self.assertTrue(receipt.receiver_confirmed)
        self.assertTrue(receipt.supplier_confirmed)
        self.assertIsNotNone(receipt.receiver_confirmed_at)

        disputed = GoodsReceipt.objects.create(
            receipt_no='HD-RECEIPT-002',
            project=self.project,
        )
        missing_reason = self.client.post(
            f'/api/handling/goods-receipts/{disputed.pk}/dispute/',
            {'reason': ''},
            format='json',
        )
        self.assertEqual(missing_reason.status_code, 400, missing_reason.data)
        disputed.refresh_from_db()
        self.assertEqual(disputed.status, 'pending')

        dispute_response = self.client.post(
            f'/api/handling/goods-receipts/{disputed.pk}/dispute/',
            {'reason': '实收重量与磅单不一致', 'receiver': 'forged-user'},
            format='json',
        )
        self.assertEqual(dispute_response.status_code, 200, dispute_response.data)
        disputed.refresh_from_db()
        self.assertEqual(disputed.status, 'disputed')
        self.assertEqual(disputed.receiver, self.user.username)
        self.assertEqual(disputed.dispute_reason, '实收重量与磅单不一致')

    def test_create_endpoints_generate_business_numbers(self):
        arrival_response = self.client.post(
            '/api/handling/arrival-notices/',
            {
                'task': self.task.pk,
                'destination_site': self.destination.pk,
            },
            format='json',
        )
        self.assertEqual(arrival_response.status_code, 201, arrival_response.data)
        self.assertTrue(arrival_response.data['notice_no'].startswith('ARR-'))
        self.assertEqual(arrival_response.data['project'], self.project.pk)

        loading_response = self.client.post(
            '/api/handling/loading-plans/',
            {'project': self.project.pk, 'origin_site': self.origin.pk},
            format='json',
        )
        self.assertEqual(loading_response.status_code, 201, loading_response.data)
        self.assertTrue(loading_response.data['plan_no'].startswith('LOAD-'))

        unloading_response = self.client.post(
            '/api/handling/unloading-plans/',
            {'project': self.project.pk, 'destination_site': self.destination.pk},
            format='json',
        )
        self.assertEqual(unloading_response.status_code, 201, unloading_response.data)
        self.assertTrue(unloading_response.data['plan_no'].startswith('UNLOAD-'))

        receipt_response = self.client.post(
            '/api/handling/goods-receipts/',
            {'project': self.project.pk},
            format='json',
        )
        self.assertEqual(receipt_response.status_code, 201, receipt_response.data)
        self.assertTrue(receipt_response.data['receipt_no'].startswith('REC-'))

    def test_task_linked_forms_infer_project_and_freeze_the_relationship(self):
        created = self.client.post(
            '/api/handling/loading-plans/',
            {
                'task': self.task.pk,
                'origin_site': self.origin.pk,
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        plan = LoadingPlan.objects.get(pk=created.data['id'])
        self.assertEqual(plan.task, self.task)
        self.assertEqual(plan.project, self.project)

        duplicate = self.client.post(
            '/api/handling/loading-plans/',
            {
                'task': self.task.pk,
                'origin_site': self.origin.pk,
            },
            format='json',
        )
        self.assertEqual(duplicate.status_code, 400, duplicate.data)

        other_project = Project.objects.create(
            project_no='HD-PROJECT-OTHER',
            project_name='其他装卸批次',
            purchase_contract=self.project.purchase_contract,
        )
        relationship_patch = self.client.patch(
            f'/api/handling/loading-plans/{plan.pk}/',
            {'project': other_project.pk, 'task': None},
            format='json',
        )
        self.assertEqual(relationship_patch.status_code, 400, relationship_patch.data)
        plan.refresh_from_db()
        self.assertEqual(plan.task, self.task)
        self.assertEqual(plan.project, self.project)

    def test_cross_project_task_links_are_rejected_for_all_field_documents(self):
        other_project = Project.objects.create(
            project_no='HD-PROJECT-CROSS',
            project_name='跨批次装卸测试',
            purchase_contract=self.project.purchase_contract,
        )

        loading = self.client.post(
            '/api/handling/loading-plans/',
            {
                'task': self.task.pk,
                'project': other_project.pk,
                'origin_site': self.origin.pk,
            },
            format='json',
        )
        self.assertEqual(loading.status_code, 400, loading.data)

        notice = self.make_notice('HD-NOTICE-LINK', status='confirmed')
        unloading = self.client.post(
            '/api/handling/unloading-plans/',
            {
                'task': self.task.pk,
                'project': other_project.pk,
                'arrival_notice': notice.pk,
                'destination_site': self.destination.pk,
            },
            format='json',
        )
        self.assertEqual(unloading.status_code, 400, unloading.data)

        plan = UnloadingPlan.objects.create(
            plan_no='HD-UNLOAD-LINK',
            task=self.task,
            project=self.project,
            arrival_notice=notice,
            destination_site=self.destination,
        )
        receipt = self.client.post(
            '/api/handling/goods-receipts/',
            {
                'task': self.task.pk,
                'project': other_project.pk,
                'unloading_plan': plan.pk,
            },
            format='json',
        )
        self.assertEqual(receipt.status_code, 400, receipt.data)

    def test_handling_exception_uses_server_identity_and_must_close_before_resume(self):
        self.task.status = TransportTaskStatus.ASSIGNED
        self.task.save(update_fields=['status', 'updated_at'])

        created = self.client.post(
            '/api/handling/exceptions/',
            {
                'task': self.task.pk,
                'project': self.project.pk,
                'exception_type': 'unloading',
                'handling_type': 'unloading',
                'description': '卸货现场设备故障',
                'severity': 'high',
                'reporter': 'forged-reporter',
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        exception = HandlingException.objects.get(pk=created.data['id'])
        self.assertTrue(exception.exception_no)
        self.assertEqual(exception.task, self.task)
        self.assertEqual(exception.project, self.project)
        self.assertEqual(exception.reporter, self.user.username)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.EXCEPTION)
        self.assertEqual(
            self.task.status_before_exception,
            TransportTaskStatus.ASSIGNED,
        )

        handled = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/handle/',
            {'handler': 'forged-handler'},
            format='json',
        )
        self.assertEqual(handled.status_code, 200, handled.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'handling')
        self.assertEqual(exception.handler, self.user.username)

        missing_resolution = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/resolve/',
            {'resolution': ''},
            format='json',
        )
        self.assertEqual(missing_resolution.status_code, 400, missing_resolution.data)
        resolved = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/resolve/',
            {'resolution': '设备已修复', 'handler': 'forged-handler'},
            format='json',
        )
        self.assertEqual(resolved.status_code, 200, resolved.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'resolved')
        self.assertEqual(exception.handler, self.user.username)

        still_blocked = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/resume/',
        )
        self.assertEqual(still_blocked.status_code, 400, still_blocked.data)
        closed = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/close/',
            {},
            format='json',
        )
        self.assertEqual(closed.status_code, 200, closed.data)
        resumed = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/resume/',
        )
        self.assertEqual(resumed.status_code, 200, resumed.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)
        self.assertEqual(self.task.status_before_exception, '')

    def test_anonymous_user_cannot_execute_handling_actions(self):
        plan = LoadingPlan.objects.create(
            plan_no='HD-LOAD-ANON',
            project=self.project,
            origin_site=self.origin,
        )
        self.client.force_authenticate(user=None)

        response = self.client.post(
            f'/api/handling/loading-plans/{plan.pk}/start-loading/',
        )

        self.assertEqual(response.status_code, 401)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'planned')
