from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project, TrainGroup

from .models import InspectionRequest, InspectionResult, ReportUpload, SampleRegistration


class QualityWorkflowTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='quality-test-user',
            email='quality@example.com',
            password='safe-test-password',
        )
        supplier = Partner.objects.create(code='QL-SUP', name='质检测试供应商')
        customer = Partner.objects.create(code='QL-CUS', name='质检测试客户')
        contract = Contract.objects.create(
            contract_no='QL-CONTRACT-001',
            contract_type='purchase',
            title='质检流程合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='QL-PROJECT-001',
            project_name='质检流程批次',
            purchase_contract=contract,
        )
        self.inspection_request = InspectionRequest.objects.create(
            request_no='QL-REQUEST-001',
            project=self.project,
            status='submitted',
        )
        self.client.force_authenticate(self.user)

    def make_sample(self, registration_no='QL-SAMPLE-001', status='registered'):
        return SampleRegistration.objects.create(
            registration_no=registration_no,
            request=self.inspection_request,
            project=self.project,
            sample_no=f'{registration_no}-NO',
            sample_name='铁矿石检样',
            sample_status=status,
        )

    def make_result(self, sample, result_no='QL-RESULT-001', status='pending'):
        return InspectionResult.objects.create(
            result_no=result_no,
            sample=sample,
            indicator_name='铁含量',
            indicator_value=Decimal('62.5000'),
            status=status,
        )

    def test_sample_actions_protect_status_and_follow_ordered_workflow(self):
        sample = self.make_sample()

        patch_response = self.client.patch(
            f'/api/quality/samples/{sample.pk}/',
            {
                'sample_status': 'completed',
                'received_at': timezone.now().isoformat(),
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        sample.refresh_from_db()
        self.assertEqual(sample.sample_status, 'registered')
        self.assertIsNone(sample.received_at)

        invalid_start = self.client.post(
            f'/api/quality/samples/{sample.pk}/start-testing/',
        )
        self.assertEqual(invalid_start.status_code, 400, invalid_start.data)
        sample.refresh_from_db()
        self.assertEqual(sample.sample_status, 'registered')

        send_response = self.client.post(f'/api/quality/samples/{sample.pk}/send/')
        self.assertEqual(send_response.status_code, 200, send_response.data)
        start_response = self.client.post(
            f'/api/quality/samples/{sample.pk}/start-testing/',
        )
        self.assertEqual(start_response.status_code, 200, start_response.data)
        sample.refresh_from_db()
        self.assertEqual(sample.sample_status, 'testing')
        self.assertIsNotNone(sample.received_at)

        complete_response = self.client.post(
            f'/api/quality/samples/{sample.pk}/complete/',
        )
        self.assertEqual(complete_response.status_code, 200, complete_response.data)
        sample.refresh_from_db()
        self.assertEqual(sample.sample_status, 'completed')

        repeat_response = self.client.post(
            f'/api/quality/samples/{sample.pk}/complete/',
        )
        self.assertEqual(repeat_response.status_code, 400, repeat_response.data)

    def test_create_endpoints_generate_server_business_numbers_and_relationships(self):
        sample_response = self.client.post(
            '/api/quality/samples/',
            {
                'registration_no': 'FORGED-SAMPLE-NO',
                'request': self.inspection_request.pk,
                'sample_no': 'QL-API-SAMPLE',
                'sample_name': 'API检样',
                'sample_status': 'completed',
            },
            format='json',
        )
        self.assertEqual(sample_response.status_code, 201, sample_response.data)
        self.assertTrue(sample_response.data['registration_no'].startswith('SMP-'))
        self.assertEqual(sample_response.data['project'], self.project.pk)
        self.assertEqual(sample_response.data['sample_status'], 'registered')

        for action_path in ['send', 'start-testing', 'complete']:
            transition = self.client.post(
                f"/api/quality/samples/{sample_response.data['id']}/{action_path}/",
            )
            self.assertEqual(transition.status_code, 200, transition.data)

        result_response = self.client.post(
            '/api/quality/results/',
            {
                'result_no': 'FORGED-RESULT-NO',
                'sample': sample_response.data['id'],
                'indicator_name': '水分',
                'indicator_value': '7.2500',
                'status': 'verified',
                'tester': 'forged-user',
                'tested_at': timezone.now().isoformat(),
                'deduction_amount': '999.00',
            },
            format='json',
        )
        self.assertEqual(result_response.status_code, 201, result_response.data)
        self.assertTrue(result_response.data['result_no'].startswith('QRES-'))
        self.assertEqual(result_response.data['status'], 'pending')
        self.assertEqual(result_response.data['tester'], '')
        self.assertIsNone(result_response.data['tested_at'])
        self.assertIsNone(result_response.data['deduction_amount'])

    def test_submitted_request_freezes_business_fields_and_allows_remark(self):
        frozen = self.client.patch(
            f'/api/quality/requests/{self.inspection_request.pk}/',
            {
                'request_type': 'physical',
                'sample_count': 99,
                'sample_description': '被替换的样品描述',
                'testing_agency': '其他检测机构',
                'expected_date': '2026-12-31',
            },
            format='json',
        )

        self.assertEqual(frozen.status_code, 400, frozen.data)
        self.assertEqual(
            {
                'request_type', 'sample_count', 'sample_description',
                'testing_agency', 'expected_date',
            },
            set(frozen.data),
        )

        remark = self.client.patch(
            f'/api/quality/requests/{self.inspection_request.pk}/',
            {'remark': '提交后补充无害备注'},
            format='json',
        )
        self.assertEqual(remark.status_code, 200, remark.data)
        self.inspection_request.refresh_from_db()
        self.assertEqual(self.inspection_request.request_type, 'quality')
        self.assertEqual(self.inspection_request.remark, '提交后补充无害备注')

    def test_sent_sample_freezes_business_fields_and_allows_remark(self):
        sample = self.make_sample('QL-SAMPLE-FROZEN')
        self.assertEqual(
            self.client.post(f'/api/quality/samples/{sample.pk}/send/').status_code,
            200,
        )

        frozen = self.client.patch(
            f'/api/quality/samples/{sample.pk}/',
            {
                'sample_no': 'REPLACED-NO',
                'sample_name': '替换样品',
                'sample_source': '其他列车',
                'sampling_location': '其他地点',
                'sample_quantity': '0.001',
                'testing_lab': '其他实验室',
                'lab_contact': '伪造联系人',
            },
            format='json',
        )
        self.assertEqual(frozen.status_code, 400, frozen.data)
        self.assertEqual(
            {
                'sample_no', 'sample_name', 'sample_source', 'sampling_location',
                'sample_quantity', 'testing_lab', 'lab_contact',
            },
            set(frozen.data),
        )

        remark = self.client.patch(
            f'/api/quality/samples/{sample.pk}/',
            {'remark': '送出后补充无害备注'},
            format='json',
        )
        self.assertEqual(remark.status_code, 200, remark.data)
        sample.refresh_from_db()
        self.assertNotEqual(sample.sample_no, 'REPLACED-NO')
        self.assertEqual(sample.remark, '送出后补充无害备注')

    def test_result_requires_completed_sample_and_freezes_recorded_facts(self):
        sample = self.make_sample('QL-SAMPLE-RESULT-ORDER')
        premature = self.client.post(
            '/api/quality/results/',
            {
                'sample': sample.pk,
                'indicator_name': '铁含量',
                'indicator_value': '62.5000',
            },
            format='json',
        )
        self.assertEqual(premature.status_code, 400, premature.data)
        self.assertIn('sample', premature.data)

        legacy_result = self.make_result(sample, 'QL-RESULT-LEGACY-PREMATURE')
        blocked_complete = self.client.post(
            f'/api/quality/results/{legacy_result.pk}/complete/',
        )
        self.assertEqual(blocked_complete.status_code, 400, blocked_complete.data)
        legacy_result.refresh_from_db()
        self.assertEqual(legacy_result.status, 'pending')

        for action_path in ['send', 'start-testing', 'complete']:
            response = self.client.post(
                f'/api/quality/samples/{sample.pk}/{action_path}/',
            )
            self.assertEqual(response.status_code, 200, response.data)

        created = self.client.post(
            '/api/quality/results/',
            {
                'sample': sample.pk,
                'indicator_name': '铁含量',
                'indicator_value': '62.5000',
                'fe_content': '62.5000',
                'is_passed': True,
                'report_file_url': '/uploads/quality/original.pdf',
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        result = InspectionResult.objects.get(pk=created.data['id'])

        other_sample = self.make_sample('QL-SAMPLE-RESULT-OTHER', status='completed')
        rebind = self.client.patch(
            f'/api/quality/results/{result.pk}/',
            {'sample': other_sample.pk},
            format='json',
        )
        self.assertEqual(rebind.status_code, 400, rebind.data)

        completed = self.client.post(f'/api/quality/results/{result.pk}/complete/')
        self.assertEqual(completed.status_code, 200, completed.data)
        frozen = self.client.patch(
            f'/api/quality/results/{result.pk}/',
            {
                'indicator_name': '水分',
                'indicator_value': '1.0000',
                'fe_content': '1.0000',
                'is_passed': False,
                'test_method': '替换方法',
                'report_file_url': '/uploads/quality/replaced.pdf',
            },
            format='json',
        )
        self.assertEqual(frozen.status_code, 400, frozen.data)
        self.assertEqual(
            {
                'indicator_name', 'indicator_value', 'fe_content', 'is_passed',
                'test_method', 'report_file_url',
            },
            set(frozen.data),
        )

        remark = self.client.patch(
            f'/api/quality/results/{result.pk}/',
            {'remark': '录入后补充无害备注'},
            format='json',
        )
        self.assertEqual(remark.status_code, 200, remark.data)
        result.refresh_from_db()
        self.assertEqual(result.sample, sample)
        self.assertEqual(result.indicator_name, '铁含量')
        self.assertEqual(result.indicator_value, Decimal('62.5000'))
        self.assertEqual(result.report_file_url, '/uploads/quality/original.pdf')
        self.assertEqual(result.remark, '录入后补充无害备注')

    def test_report_sample_must_be_completed_and_batch_report_remains_supported(self):
        sample = self.make_sample('QL-SAMPLE-REPORT-ORDER')
        premature = self.client.post(
            '/api/quality/reports/',
            {
                'project': self.project.pk,
                'sample': sample.pk,
                'report_title': '过早上传的样品报告',
                'file_path': '/uploads/quality/premature.pdf',
            },
            format='json',
        )
        self.assertEqual(premature.status_code, 400, premature.data)
        self.assertIn('sample', premature.data)

        batch_report = self.client.post(
            '/api/quality/reports/',
            {
                'project': self.project.pk,
                'report_type': 'quality',
                'report_title': '批次级质检报告',
                'file_path': '/uploads/quality/batch.pdf',
                'file_name': 'batch.pdf',
            },
            format='json',
        )
        self.assertEqual(batch_report.status_code, 201, batch_report.data)
        self.assertIsNone(batch_report.data['sample'])
        reviewed = self.client.post(
            f"/api/quality/reports/{batch_report.data['id']}/review/",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)

        legacy = ReportUpload.objects.create(
            report_no='QL-LEGACY-INCOMPLETE-REPORT',
            project=self.project,
            sample=sample,
            report_title='历史未完成样品报告',
            file_path='/uploads/quality/legacy.pdf',
            status='uploaded',
        )
        blocked_review = self.client.post(
            f'/api/quality/reports/{legacy.pk}/review/',
        )
        self.assertEqual(blocked_review.status_code, 400, blocked_review.data)
        legacy.refresh_from_db()
        self.assertEqual(legacy.status, 'uploaded')

    def test_result_actions_use_server_identity_and_require_dispute_reason(self):
        sample = self.make_sample(status='completed')
        result = self.make_result(sample)

        patch_response = self.client.patch(
            f'/api/quality/results/{result.pk}/',
            {
                'status': 'verified',
                'tester': 'forged-user',
                'tested_at': timezone.now().isoformat(),
                'reward_amount': '888.00',
                'adjustment_remark': 'forged-reason',
            },
            format='json',
        )
        self.assertEqual(patch_response.status_code, 200, patch_response.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'pending')
        self.assertEqual(result.tester, '')
        self.assertIsNone(result.tested_at)
        self.assertIsNone(result.reward_amount)

        complete_response = self.client.post(
            f'/api/quality/results/{result.pk}/complete/',
            {'tester': 'forged-user'},
            format='json',
        )
        self.assertEqual(complete_response.status_code, 200, complete_response.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'recorded')
        self.assertEqual(result.tester, self.user.username)
        self.assertIsNotNone(result.tested_at)

        verify_response = self.client.post(
            f'/api/quality/results/{result.pk}/verify/',
        )
        self.assertEqual(verify_response.status_code, 200, verify_response.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'verified')

        missing_reason = self.client.post(
            f'/api/quality/results/{result.pk}/dispute/',
            {'reason': ''},
            format='json',
        )
        self.assertEqual(missing_reason.status_code, 400, missing_reason.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'verified')

        dispute_response = self.client.post(
            f'/api/quality/results/{result.pk}/dispute/',
            {'reason': '复核报告与录入值不一致', 'operator': 'forged-user'},
            format='json',
        )
        self.assertEqual(dispute_response.status_code, 200, dispute_response.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'disputed')
        self.assertIn(self.user.username, result.qc_remark)
        self.assertIn('复核报告与录入值不一致', result.qc_remark)

        reverify_response = self.client.post(
            f'/api/quality/results/{result.pk}/verify/',
        )
        self.assertEqual(reverify_response.status_code, 200, reverify_response.data)
        result.refresh_from_db()
        self.assertEqual(result.status, 'verified')

    def test_amount_adjustment_is_action_only_and_requires_reason(self):
        sample = self.make_sample(status='completed')
        result = self.make_result(sample)

        direct_patch = self.client.patch(
            f'/api/quality/results/{result.pk}/',
            {
                'deduction_amount': '100.00',
                'reward_amount': '200.00',
                'penalty_amount': '300.00',
                'adjustment_remark': '绕过动作',
            },
            format='json',
        )
        self.assertEqual(direct_patch.status_code, 200, direct_patch.data)
        result.refresh_from_db()
        self.assertIsNone(result.deduction_amount)
        self.assertIsNone(result.reward_amount)
        self.assertIsNone(result.penalty_amount)
        self.assertEqual(result.adjustment_remark, '')

        pending_adjustment = self.client.post(
            f'/api/quality/results/{result.pk}/adjust-amount/',
            {
                'field': 'deduction_amount',
                'value': '100.00',
                'reason': '合同指标扣款',
            },
            format='json',
        )
        self.assertEqual(pending_adjustment.status_code, 400, pending_adjustment.data)
        result.refresh_from_db()
        self.assertIsNone(result.deduction_amount)

        complete_response = self.client.post(
            f'/api/quality/results/{result.pk}/complete/',
        )
        self.assertEqual(complete_response.status_code, 200, complete_response.data)

        missing_reason = self.client.post(
            f'/api/quality/results/{result.pk}/adjust-amount/',
            {'field': 'deduction_amount', 'value': '100.00', 'reason': ''},
            format='json',
        )
        self.assertEqual(missing_reason.status_code, 400, missing_reason.data)

        adjustment_response = self.client.post(
            f'/api/quality/results/{result.pk}/adjust-amount/',
            {
                'field': 'deduction_amount',
                'value': '100.00',
                'reason': '合同铁含量低于约定值',
                'operator': 'forged-user',
            },
            format='json',
        )
        self.assertEqual(adjustment_response.status_code, 200, adjustment_response.data)
        result.refresh_from_db()
        self.assertEqual(result.deduction_amount, Decimal('100.00'))
        self.assertIn(self.user.username, result.adjustment_remark)
        self.assertIn('合同铁含量低于约定值', result.adjustment_remark)

        invalid_field = self.client.post(
            f'/api/quality/results/{result.pk}/adjust-amount/',
            {'field': 'indicator_value', 'value': '1.00', 'reason': '越权修改'},
            format='json',
        )
        self.assertEqual(invalid_field.status_code, 400, invalid_field.data)

    def test_anonymous_user_cannot_execute_quality_actions(self):
        sample = self.make_sample()
        self.client.force_authenticate(user=None)

        response = self.client.post(f'/api/quality/samples/{sample.pk}/send/')

        self.assertEqual(response.status_code, 401)
        sample.refresh_from_db()
        self.assertEqual(sample.sample_status, 'registered')

    def test_submitted_request_cannot_rebind_project_or_train_group(self):
        first_train_group = TrainGroup.objects.create(
            project=self.project,
            train_group_code='QL-TRAIN-001',
            train_no='T1',
        )
        pending_request = InspectionRequest.objects.create(
            request_no='QL-REQUEST-PENDING',
            project=self.project,
        )
        pending_update = self.client.patch(
            f'/api/quality/requests/{pending_request.pk}/',
            {'project': self.project.pk, 'train_group': first_train_group.pk},
            format='json',
        )
        self.assertEqual(pending_update.status_code, 200, pending_update.data)
        submit_response = self.client.post(
            f'/api/quality/requests/{pending_request.pk}/submit/',
        )
        self.assertEqual(submit_response.status_code, 200, submit_response.data)

        other_project = Project.objects.create(
            project_no='QL-PROJECT-OTHER-REQUEST',
            project_name='其他送检批次',
            purchase_contract=self.project.purchase_contract,
        )
        other_train_group = TrainGroup.objects.create(
            project=other_project,
            train_group_code='QL-TRAIN-OTHER',
            train_no='T2',
        )
        rebind_response = self.client.patch(
            f'/api/quality/requests/{pending_request.pk}/',
            {'project': other_project.pk, 'train_group': other_train_group.pk},
            format='json',
        )
        self.assertEqual(rebind_response.status_code, 400, rebind_response.data)
        self.assertEqual({'project', 'train_group'}, set(rebind_response.data))

        pending_request.refresh_from_db()
        self.assertEqual(pending_request.status, 'submitted')
        self.assertEqual(pending_request.project, self.project)
        self.assertEqual(pending_request.train_group, first_train_group)

    def test_sample_request_and_project_are_immutable_after_creation(self):
        sample = self.make_sample('QL-SAMPLE-IMMUTABLE')
        same_relation_update = self.client.put(
            f'/api/quality/samples/{sample.pk}/',
            {
                'request': self.inspection_request.pk,
                'project': self.project.pk,
                'sample_no': sample.sample_no,
                'sample_name': sample.sample_name,
                'sample_source': '列车 T1',
                'remark': '合法样品备注',
            },
            format='json',
        )
        self.assertEqual(
            same_relation_update.status_code,
            200,
            same_relation_update.data,
        )

        other_project = Project.objects.create(
            project_no='QL-PROJECT-OTHER-SAMPLE',
            project_name='其他样品批次',
            purchase_contract=self.project.purchase_contract,
        )
        other_request = InspectionRequest.objects.create(
            request_no='QL-REQUEST-OTHER-SAMPLE',
            project=other_project,
            status='submitted',
        )
        rebind_response = self.client.patch(
            f'/api/quality/samples/{sample.pk}/',
            {'request': other_request.pk, 'project': other_project.pk},
            format='json',
        )
        self.assertEqual(rebind_response.status_code, 400, rebind_response.data)
        self.assertEqual({'request', 'project'}, set(rebind_response.data))

        sample.refresh_from_db()
        self.assertEqual(sample.request, self.inspection_request)
        self.assertEqual(sample.project, self.project)
        self.assertEqual(sample.remark, '合法样品备注')

    def test_reviewed_report_freezes_ownership_and_source_fields(self):
        sample = self.make_sample('QL-SAMPLE-REPORT', status='completed')
        create_response = self.client.post(
            '/api/quality/reports/',
            {
                'project': self.project.pk,
                'sample': sample.pk,
                'report_type': 'quality',
                'report_title': 'T1 列车质检报告',
                'report_date': timezone.localdate().isoformat(),
                'file_path': '/uploads/quality/t1.pdf',
                'file_name': 't1.pdf',
                'issuer': '测试检测机构',
            },
            format='json',
        )
        self.assertEqual(create_response.status_code, 201, create_response.data)
        report = ReportUpload.objects.get(pk=create_response.data['id'])
        self.assertEqual(report.status, 'uploaded')

        review_response = self.client.post(
            f'/api/quality/reports/{report.pk}/review/',
            {'reason': '报告内容与原件一致'},
            format='json',
        )
        self.assertEqual(review_response.status_code, 200, review_response.data)

        other_project = Project.objects.create(
            project_no='QL-PROJECT-OTHER-REPORT',
            project_name='其他报告批次',
            purchase_contract=self.project.purchase_contract,
        )
        other_request = InspectionRequest.objects.create(
            request_no='QL-REQUEST-OTHER-REPORT',
            project=other_project,
            status='submitted',
        )
        other_sample = SampleRegistration.objects.create(
            registration_no='QL-SAMPLE-OTHER-REPORT',
            request=other_request,
            project=other_project,
            sample_no='QL-OTHER-REPORT-NO',
            sample_name='其他报告样品',
            sample_status='completed',
        )
        frozen_update = self.client.patch(
            f'/api/quality/reports/{report.pk}/',
            {
                'project': other_project.pk,
                'sample': other_sample.pk,
                'report_type': 'physical',
                'report_title': '被替换的报告',
                'report_date': '2026-01-01',
                'file_path': '/uploads/quality/replaced.pdf',
                'file_name': 'replaced.pdf',
                'issuer': '其他机构',
            },
            format='json',
        )
        self.assertEqual(frozen_update.status_code, 400, frozen_update.data)
        self.assertEqual(
            {
                'project', 'sample', 'report_type', 'report_title', 'report_date',
                'file_path', 'file_name', 'issuer',
            },
            set(frozen_update.data),
        )

        remark_update = self.client.patch(
            f'/api/quality/reports/{report.pk}/',
            {'remark': '审核后补充无害备注'},
            format='json',
        )
        self.assertEqual(remark_update.status_code, 200, remark_update.data)

        report.refresh_from_db()
        self.assertEqual(report.status, 'reviewed')
        self.assertEqual(report.project, self.project)
        self.assertEqual(report.sample, sample)
        self.assertEqual(report.file_path, '/uploads/quality/t1.pdf')
        self.assertEqual(report.issuer, '测试检测机构')
        self.assertEqual(report.remark, '审核后补充无害备注')

    def test_request_delete_only_allows_pending_request_without_samples(self):
        disposable = InspectionRequest.objects.create(
            request_no='QL-REQUEST-DELETE-DRAFT',
            project=self.project,
        )
        deleted = self.client.delete(f'/api/quality/requests/{disposable.pk}/')
        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(InspectionRequest.objects.filter(pk=disposable.pk).exists())

        started = self.client.delete(
            f'/api/quality/requests/{self.inspection_request.pk}/',
        )
        self.assertEqual(started.status_code, 405, started.data)
        self.assertTrue(
            InspectionRequest.objects.filter(pk=self.inspection_request.pk).exists(),
        )

        with_sample = InspectionRequest.objects.create(
            request_no='QL-REQUEST-DELETE-WITH-SAMPLE',
            project=self.project,
        )
        SampleRegistration.objects.create(
            registration_no='QL-SAMPLE-DELETE-REQUEST-CHILD',
            request=with_sample,
            project=self.project,
            sample_no='QL-DELETE-REQUEST-CHILD',
            sample_name='已有下游样品',
        )
        blocked = self.client.delete(f'/api/quality/requests/{with_sample.pk}/')
        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertTrue(InspectionRequest.objects.filter(pk=with_sample.pk).exists())

    def test_sample_delete_only_allows_registered_sample_without_downstream(self):
        disposable = self.make_sample('QL-SAMPLE-DELETE-DRAFT')
        deleted = self.client.delete(f'/api/quality/samples/{disposable.pk}/')
        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(SampleRegistration.objects.filter(pk=disposable.pk).exists())

        sent = self.make_sample('QL-SAMPLE-DELETE-SENT', status='sent')
        blocked_sent = self.client.delete(f'/api/quality/samples/{sent.pk}/')
        self.assertEqual(blocked_sent.status_code, 405, blocked_sent.data)

        with_result = self.make_sample('QL-SAMPLE-DELETE-WITH-RESULT')
        result = self.make_result(with_result, 'QL-RESULT-DELETE-CHILD')
        blocked_result = self.client.delete(
            f'/api/quality/samples/{with_result.pk}/',
        )
        self.assertEqual(blocked_result.status_code, 405, blocked_result.data)
        self.assertTrue(InspectionResult.objects.filter(pk=result.pk).exists())

        with_report = self.make_sample('QL-SAMPLE-DELETE-WITH-REPORT')
        report = ReportUpload.objects.create(
            report_no='QL-REPORT-DELETE-CHILD',
            project=self.project,
            sample=with_report,
            report_title='样品关联报告',
        )
        blocked_report = self.client.delete(
            f'/api/quality/samples/{with_report.pk}/',
        )
        self.assertEqual(blocked_report.status_code, 405, blocked_report.data)
        self.assertTrue(ReportUpload.objects.filter(pk=report.pk).exists())

    def test_result_delete_only_allows_pending_result(self):
        sample = self.make_sample('QL-SAMPLE-DELETE-RESULT', status='completed')
        disposable = self.make_result(sample, 'QL-RESULT-DELETE-PENDING')
        deleted = self.client.delete(f'/api/quality/results/{disposable.pk}/')
        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(InspectionResult.objects.filter(pk=disposable.pk).exists())

        verified = self.make_result(
            sample,
            'QL-RESULT-DELETE-VERIFIED',
            status='verified',
        )
        blocked = self.client.delete(f'/api/quality/results/{verified.pk}/')
        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertTrue(InspectionResult.objects.filter(pk=verified.pk).exists())

    def test_report_delete_only_allows_pending_report(self):
        disposable = ReportUpload.objects.create(
            report_no='QL-REPORT-DELETE-PENDING',
            project=self.project,
            report_title='待上传报告',
        )
        deleted = self.client.delete(f'/api/quality/reports/{disposable.pk}/')
        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(ReportUpload.objects.filter(pk=disposable.pk).exists())

        reviewed = ReportUpload.objects.create(
            report_no='QL-REPORT-DELETE-REVIEWED',
            project=self.project,
            report_title='已审核报告',
            file_path='/uploads/quality/reviewed.pdf',
            status='reviewed',
        )
        blocked = self.client.delete(f'/api/quality/reports/{reviewed.pk}/')
        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertTrue(ReportUpload.objects.filter(pk=reviewed.pk).exists())
