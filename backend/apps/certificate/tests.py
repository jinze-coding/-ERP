from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project
from apps.system.models import Role, UserProfile

from .models import (
    CertificateLevel,
    CertificateRecord,
    CertificateStatus,
    CertificateTemplate,
    CertificateType,
)


class CertificateApiTestCase(APITestCase):
    """Shared, isolated fixtures for the certificate center API tests."""

    def setUp(self):
        self.today = timezone.localdate()
        self.admin = get_user_model().objects.create_superuser(
            username='certificate-admin',
            email='certificate@example.com',
            password='SafeCertificatePass-2026!',
        )
        self.supplier = Partner.objects.create(
            code='CERT-SUPPLIER',
            name='单证测试供应商',
        )
        self.customer = Partner.objects.create(
            code='CERT-CUSTOMER',
            name='单证测试客户',
        )
        self.contract = Contract.objects.create(
            contract_no='CERT-CONTRACT-001',
            contract_type='purchase',
            title='单证流程测试合同',
            supplier=self.supplier,
            customer=self.customer,
            status='approved',
        )
        self.project = self.make_project('001')
        self.client.force_authenticate(self.admin)

    def make_project(self, suffix):
        return Project.objects.create(
            project_no=f'CERT-PROJECT-{suffix}',
            project_name=f'单证流程测试批次 {suffix}',
            purchase_contract=self.contract,
        )

    def make_record(self, **overrides):
        values = {
            'project': self.project,
            'level': CertificateLevel.BATCH,
            'cert_type': CertificateType.COMMERCIAL,
            'is_required': True,
            'file_path': '',
            'file_name': '',
            'status': CertificateStatus.NOT_UPLOADED,
        }
        values.update(overrides)
        return CertificateRecord.objects.create(**values)

    def make_user(self, username, permissions, *, role_code=None):
        role = Role.objects.create(
            code=role_code or f'{username}-role',
            name=f'{username} 测试角色',
            permissions=list(permissions),
        )
        user = get_user_model().objects.create_user(
            username=username,
            password='SafeCertificatePass-2026!',
        )
        profile = UserProfile.objects.create(user=user)
        profile.roles.add(role)
        return user

    def action_url(self, record, action):
        return f'/api/certificate/records/{record.pk}/{action}/'


class CertificateRecordActionTests(CertificateApiTestCase):
    def test_upload_reject_reupload_approve_archive_closed_loop(self):
        record = self.make_record()

        uploaded = self.client.post(
            self.action_url(record, 'upload'),
            {
                'file_path': 'uploads/certificate/invoice-v1.pdf',
                'file_name': 'invoice-v1.pdf',
                'certificate_no': 'INV-001',
                'issuer': '首次开票机构',
                'issue_date': str(self.today),
            },
            format='json',
        )
        self.assertEqual(uploaded.status_code, status.HTTP_200_OK, uploaded.data)
        self.assertEqual(uploaded.data['record']['status'], CertificateStatus.UPLOADED)
        self.assertIn('submit', uploaded.data['record']['allowed_actions'])

        submitted = self.client.post(self.action_url(record, 'submit'))
        self.assertEqual(submitted.status_code, status.HTTP_200_OK, submitted.data)
        self.assertEqual(submitted.data['record']['status'], CertificateStatus.PENDING)

        blank_rejection = self.client.post(
            self.action_url(record, 'reject'), {'reason': '   '}, format='json',
        )
        self.assertEqual(blank_rejection.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('reason', blank_rejection.data)

        rejected = self.client.post(
            self.action_url(record, 'reject'),
            {'reason': '发票章不清晰'},
            format='json',
        )
        self.assertEqual(rejected.status_code, status.HTTP_200_OK, rejected.data)
        self.assertEqual(rejected.data['record']['status'], CertificateStatus.REJECTED)
        self.assertEqual(rejected.data['record']['reviewer'], self.admin.username)

        missing_file = self.client.post(
            self.action_url(record, 're-upload'), {}, format='json',
        )
        self.assertEqual(missing_file.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('file_path', missing_file.data)

        reuploaded = self.client.post(
            self.action_url(record, 're-upload'),
            {
                'file_path': '/media/uploads/certificate/invoice-v2.pdf',
                'file_name': 'invoice-v2.pdf',
                'issuer': '补件开票机构',
            },
            format='json',
        )
        self.assertEqual(reuploaded.status_code, status.HTTP_200_OK, reuploaded.data)
        self.assertEqual(reuploaded.data['record']['status'], CertificateStatus.UPLOADED)
        self.assertEqual(
            reuploaded.data['record']['file_path'],
            'uploads/certificate/invoice-v2.pdf',
        )
        self.assertEqual(reuploaded.data['record']['reviewer'], '')
        self.assertIsNone(reuploaded.data['record']['reviewed_at'])
        self.assertEqual(reuploaded.data['record']['review_remark'], '')

        resubmitted = self.client.post(self.action_url(record, 'submit'))
        self.assertEqual(resubmitted.status_code, status.HTTP_200_OK, resubmitted.data)
        approved = self.client.post(
            self.action_url(record, 'approve'),
            {'remark': '补件完整', 'reviewer': 'forged-reviewer'},
            format='json',
        )
        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        self.assertEqual(approved.data['record']['status'], CertificateStatus.APPROVED)
        self.assertEqual(approved.data['record']['reviewer'], self.admin.username)
        self.assertEqual(approved.data['record']['review_remark'], '补件完整')

        archived = self.client.post(
            self.action_url(record, 'archive'),
            {
                'archive_location': 'A区-03-05',
                'archived_at': '2000-01-01T00:00:00Z',
                'operator': 'forged-operator',
            },
            format='json',
        )
        self.assertEqual(archived.status_code, status.HTTP_200_OK, archived.data)
        self.assertEqual(archived.data['record']['status'], CertificateStatus.ARCHIVED)
        self.assertEqual(archived.data['record']['archive_location'], 'A区-03-05')
        self.assertNotEqual(
            archived.data['record']['archived_at'], '2000-01-01T00:00:00Z',
        )

        record.refresh_from_db()
        self.assertEqual(
            [item['action'] for item in record.history],
            [
                'upload',
                'status_change: uploaded -> pending',
                'reject',
                're_upload',
                'status_change: uploaded -> pending',
                'approve',
                'archive',
            ],
        )
        self.assertTrue(all(
            item['operator'] == self.admin.username for item in record.history
        ))

        repeated = self.client.post(
            self.action_url(record, 'archive'), {'archive_location': 'B区'}, format='json',
        )
        self.assertEqual(repeated.status_code, status.HTTP_400_BAD_REQUEST)
        record.refresh_from_db()
        self.assertEqual(record.archive_location, 'A区-03-05')

    def test_generic_patch_returns_field_errors_for_action_only_fields(self):
        record = self.make_record(
            file_path='uploads/certificate/original.pdf',
            file_name='original.pdf',
            status=CertificateStatus.UPLOADED,
        )

        protected = self.client.patch(
            f'/api/certificate/records/{record.pk}/',
            {
                'status': CertificateStatus.ARCHIVED,
                'file_path': 'uploads/certificate/forged.pdf',
                'reviewer': 'forged-reviewer',
                'archive_location': '伪造库位',
            },
            format='json',
        )
        self.assertEqual(protected.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            set(protected.data),
            {'status', 'file_path', 'reviewer', 'archive_location'},
        )

        immutable_relation = self.client.patch(
            f'/api/certificate/records/{record.pk}/',
            {'cert_type': CertificateType.ORIGIN},
            format='json',
        )
        self.assertEqual(immutable_relation.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cert_type', immutable_relation.data)

        record.refresh_from_db()
        self.assertEqual(record.status, CertificateStatus.UPLOADED)
        self.assertEqual(record.cert_type, CertificateType.COMMERCIAL)
        self.assertEqual(record.file_path, 'uploads/certificate/original.pdf')
        self.assertEqual(record.reviewer, '')
        self.assertEqual(record.archive_location, '')

        blank_record = self.make_record(cert_type=CertificateType.OTHER)
        invalid_dates = self.client.patch(
            f'/api/certificate/records/{blank_record.pk}/',
            {
                'issue_date': str(self.today),
                'expire_date': str(self.today - timedelta(days=1)),
            },
            format='json',
        )
        self.assertEqual(invalid_dates.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('expire_date', invalid_dates.data)


class CertificatePermissionTests(CertificateApiTestCase):
    def test_view_add_and_change_permissions_are_kept_separate(self):
        pending = self.make_record(
            file_path='uploads/certificate/pending.pdf',
            file_name='pending.pdf',
            status=CertificateStatus.PENDING,
        )
        uploaded = self.make_record(
            cert_type=CertificateType.ORIGIN,
            file_path='uploads/certificate/uploaded.pdf',
            file_name='uploaded.pdf',
            status=CertificateStatus.UPLOADED,
        )

        self.client.force_authenticate(user=None)
        anonymous = self.client.get('/api/certificate/records/')
        self.assertEqual(anonymous.status_code, status.HTTP_401_UNAUTHORIZED)

        no_role = get_user_model().objects.create_user(
            username='certificate-no-role',
            password='SafeCertificatePass-2026!',
        )
        UserProfile.objects.create(user=no_role)
        self.client.force_authenticate(no_role)
        self.assertEqual(
            self.client.get('/api/certificate/records/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

        viewer = self.make_user(
            'certificate-viewer', ['certificate.view_certificaterecord'],
        )
        self.client.force_authenticate(viewer)
        viewed = self.client.get('/api/certificate/records/')
        self.assertEqual(viewed.status_code, status.HTTP_200_OK, viewed.data)
        self.assertEqual(viewed.data['count'], 2)
        self.assertEqual(viewed.data['results'][0]['allowed_actions'], [])
        denied_create = self.client.post(
            '/api/certificate/records/',
            {'project': self.project.id, 'cert_type': CertificateType.QUALITY},
            format='json',
        )
        self.assertEqual(denied_create.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.post(self.action_url(uploaded, 'submit')).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(self.action_url(pending, 'approve')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        uploader = self.make_user(
            'certificate-uploader',
            [
                'certificate.view_certificaterecord',
                'certificate.add_certificaterecord',
            ],
        )
        self.client.force_authenticate(uploader)
        created = self.client.post(
            '/api/certificate/records/',
            {
                'project': self.project.id,
                'level': CertificateLevel.BATCH,
                'cert_type': CertificateType.QUALITY,
                'file_path': 'uploads/certificate/quality.pdf',
                'file_name': 'quality.pdf',
            },
            format='json',
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        self.assertEqual(created.data['status'], CertificateStatus.UPLOADED)
        created_id = created.data['id']
        submitted = self.client.post(
            f'/api/certificate/records/{created_id}/submit/', {}, format='json',
        )
        self.assertEqual(submitted.status_code, status.HTTP_200_OK, submitted.data)
        self.assertEqual(
            self.client.post(
                f'/api/certificate/records/{created_id}/approve/', {}, format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        reviewer = self.make_user(
            'certificate-reviewer',
            [
                'certificate.view_certificaterecord',
                'certificate.change_certificaterecord',
            ],
        )
        self.client.force_authenticate(reviewer)
        denied_reviewer_create = self.client.post(
            '/api/certificate/records/',
            {'project': self.project.id, 'cert_type': CertificateType.RADIATION},
            format='json',
        )
        self.assertEqual(denied_reviewer_create.status_code, status.HTTP_403_FORBIDDEN)
        denied_submit = self.client.post(self.action_url(uploaded, 'submit'))
        self.assertEqual(denied_submit.status_code, status.HTTP_403_FORBIDDEN)
        approved = self.client.post(
            self.action_url(pending, 'approve'), {'remark': '审核通过'}, format='json',
        )
        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        pending.refresh_from_db()
        self.assertEqual(pending.reviewer, reviewer.username)

    def test_workbench_discloses_each_related_section_by_exact_permission(self):
        record = self.make_record(
            file_path='uploads/certificate/workbench.pdf',
            file_name='workbench.pdf',
            status=CertificateStatus.UPLOADED,
        )
        self.make_record(
            cert_type=CertificateType.OTHER,
            file_path='uploads/certificate/workbench-other.pdf',
            file_name='workbench-other.pdf',
            status=CertificateStatus.UPLOADED,
        )
        view_only = self.make_user(
            'certificate-workbench-viewer',
            ['certificate.view_certificaterecord'],
        )
        self.client.force_authenticate(view_only)
        minimal = self.client.get(self.action_url(record, 'workbench'))
        self.assertEqual(minimal.status_code, status.HTTP_200_OK, minimal.data)
        self.assertIsNone(minimal.data['project']['route'])
        self.assertFalse(minimal.data['contracts']['available'])
        self.assertEqual(minimal.data['contracts']['items'], [])
        self.assertEqual(minimal.data['allowed_actions'], [])
        self.assertEqual(minimal.data['project_documents']['total'], 2)
        self.assertEqual(
            minimal.data['project_documents']['by_status'][CertificateStatus.UPLOADED],
            2,
        )
        for section in ('funds', 'transport', 'quality', 'settlements'):
            self.assertFalse(minimal.data['downstream'][section]['available'])

        precise_viewer = self.make_user(
            'certificate-cross-module-viewer',
            [
                'certificate.view_certificaterecord',
                'project.view_project',
                'contract.view_contract',
                'logistics.view_railwayplan',
                'quality.view_reportupload',
                'settlement.view_salessettlement',
            ],
        )
        self.client.force_authenticate(precise_viewer)
        precise = self.client.get(self.action_url(record, 'workbench'))
        self.assertEqual(precise.status_code, status.HTTP_200_OK, precise.data)
        self.assertEqual(
            precise.data['project']['route'],
            f'/project/{self.project.id}/workbench',
        )
        self.assertTrue(precise.data['contracts']['available'])
        self.assertEqual(
            [item['id'] for item in precise.data['contracts']['items']],
            [self.contract.id],
        )
        self.assertFalse(precise.data['downstream']['funds']['available'])
        self.assertTrue(precise.data['downstream']['transport']['available'])
        self.assertEqual(
            precise.data['downstream']['transport']['railway_plan_count'], 0,
        )
        self.assertIsNone(
            precise.data['downstream']['transport']['vehicle_request_count'],
        )
        self.assertTrue(precise.data['downstream']['quality']['available'])
        self.assertIsNone(precise.data['downstream']['quality']['request_count'])
        self.assertEqual(precise.data['downstream']['quality']['report_count'], 0)
        self.assertTrue(precise.data['downstream']['settlements']['available'])
        self.assertIsNone(
            precise.data['downstream']['settlements']['purchase_count'],
        )
        self.assertEqual(
            precise.data['downstream']['settlements']['sales_count'], 0,
        )


class CertificateListAndSummaryTests(CertificateApiTestCase):
    def setUp(self):
        super().setUp()
        self.second_project = self.make_project('002')
        self.uploaded = self.make_record(
            certificate_no='CERT-A',
            issuer='口岸商业票据中心',
            issue_date=self.today - timedelta(days=10),
            expire_date=self.today + timedelta(days=10),
            file_path='uploads/certificate/a.pdf',
            file_name='a.pdf',
            status=CertificateStatus.UPLOADED,
        )
        self.approved = self.make_record(
            level=CertificateLevel.CONTRACT,
            cert_type=CertificateType.QUALITY,
            is_required=False,
            certificate_no='CERT-QUALITY',
            file_path='uploads/certificate/quality.pdf',
            file_name='quality.pdf',
            status=CertificateStatus.APPROVED,
        )
        self.expired = self.make_record(
            project=self.second_project,
            cert_type=CertificateType.ORIGIN,
            certificate_no='CERT-B',
            expire_date=self.today - timedelta(days=1),
            file_path='uploads/certificate/b.pdf',
            file_name='b.pdf',
            status=CertificateStatus.REJECTED,
        )

    def test_list_filters_are_server_side_paginated_and_exclude_history(self):
        response = self.client.get('/api/certificate/records/', {
            'project': self.project.id,
            'cert_type': CertificateType.COMMERCIAL,
            'level': CertificateLevel.BATCH,
            'status': CertificateStatus.UPLOADED,
            'is_required': 'true',
            'expiring_days': 30,
            'search': 'CERT-A',
            'page': 1,
            'page_size': 1,
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(len(response.data['results']), 1)
        row = response.data['results'][0]
        self.assertEqual(row['id'], self.uploaded.id)
        self.assertEqual(row['project_no'], self.project.project_no)
        self.assertNotIn('history', row)

        attention = self.client.get(
            '/api/certificate/records/', {'status': 'attention', 'page_size': 1},
        )
        self.assertEqual(attention.status_code, status.HTTP_200_OK, attention.data)
        self.assertEqual(attention.data['count'], 2)
        self.assertEqual(len(attention.data['results']), 1)

        expired = self.client.get(
            '/api/certificate/records/', {'expired': 'true'},
        )
        self.assertEqual(expired.status_code, status.HTTP_200_OK, expired.data)
        self.assertEqual(expired.data['count'], 1)
        self.assertEqual(expired.data['results'][0]['id'], self.expired.id)

        invalid = self.client.get(
            '/api/certificate/records/', {'status': 'made-up-status'},
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('status', invalid.data)

    def test_summary_uses_other_filters_but_ignores_status_card_filter(self):
        self.make_record(
            cert_type=CertificateType.OTHER,
            is_required=False,
            status=CertificateStatus.APPROVED,
        )
        response = self.client.get('/api/certificate/records/summary/', {
            'project': self.project.id,
            'status': CertificateStatus.REJECTED,
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['total'], 3)
        self.assertEqual(response.data['required'], 1)
        self.assertEqual(response.data['approved_or_archived'], 2)
        self.assertEqual(response.data['ready'], 2)
        self.assertEqual(response.data['by_status'][CertificateStatus.UPLOADED], 1)
        self.assertEqual(response.data['by_status'][CertificateStatus.APPROVED], 2)
        self.assertEqual(response.data['by_status'][CertificateStatus.REJECTED], 0)
        self.assertEqual(response.data['scope']['record_level'], 'project')

        invalid_date = self.client.get(
            '/api/certificate/records/summary/', {'issue_date_from': '2026/07/19'},
        )
        self.assertEqual(invalid_date.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('issue_date_from', invalid_date.data)


class CertificateChecklistTests(CertificateApiTestCase):
    def setUp(self):
        super().setUp()
        self.second_project = self.make_project('002')
        self.quality_template = CertificateTemplate.objects.create(
            name=CertificateType.QUALITY,
            level=CertificateLevel.BATCH,
            is_required=True,
            is_active=True,
        )
        self.origin_template = CertificateTemplate.objects.create(
            name=CertificateType.ORIGIN,
            level=CertificateLevel.BATCH,
            is_required=True,
            is_active=True,
        )
        CertificateTemplate.objects.create(
            name=CertificateType.COMMERCIAL,
            level=CertificateLevel.CONTRACT,
            is_required=True,
            is_active=True,
        )
        CertificateTemplate.objects.create(
            name=CertificateType.INSURANCE,
            level=CertificateLevel.VEHICLE,
            is_required=True,
            is_active=True,
        )
        CertificateTemplate.objects.create(
            name=CertificateType.CUSTOMS,
            level=CertificateLevel.BATCH,
            is_required=False,
            is_active=True,
        )
        CertificateTemplate.objects.create(
            name=CertificateType.RADIATION,
            level=CertificateLevel.BATCH,
            is_required=True,
            is_active=False,
        )

    def test_checklist_uses_batch_templates_and_latest_record_per_type(self):
        self.make_record(
            cert_type=CertificateType.QUALITY,
            file_path='uploads/certificate/quality-approved.pdf',
            file_name='quality-approved.pdf',
            status=CertificateStatus.APPROVED,
        )
        latest_quality = self.make_record(
            cert_type=CertificateType.QUALITY,
            file_path='uploads/certificate/quality-rejected.pdf',
            file_name='quality-rejected.pdf',
            status=CertificateStatus.REJECTED,
        )
        expired_origin = self.make_record(
            cert_type=CertificateType.ORIGIN,
            expire_date=self.today - timedelta(days=1),
            file_path='uploads/certificate/origin.pdf',
            file_name='origin.pdf',
            status=CertificateStatus.APPROVED,
        )
        second_quality = self.make_record(
            project=self.second_project,
            cert_type=CertificateType.QUALITY,
            file_path='uploads/certificate/quality-archived.pdf',
            file_name='quality-archived.pdf',
            status=CertificateStatus.ARCHIVED,
        )

        response = self.client.get(
            '/api/certificate/records/checklist/', {'page_size': 20},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(response.data['summary']['projects'], 2)
        self.assertEqual(response.data['summary']['required_types'], 2)
        self.assertEqual(response.data['summary']['complete_projects'], 0)
        self.assertEqual(response.data['summary']['attention_projects'], 2)
        self.assertEqual(response.data['summary']['attention_items'], 3)
        self.assertEqual(response.data['scope']['source'], 'current_active_batch_templates')
        self.assertFalse(response.data['scope']['is_snapshot'])
        self.assertFalse(response.data['scope']['can_block'])

        rows = {row['id']: row for row in response.data['results']}
        first = rows[self.project.id]
        first_items = {item['cert_type']: item for item in first['items']}
        self.assertEqual(set(first_items), {CertificateType.QUALITY, CertificateType.ORIGIN})
        self.assertEqual(first_items[CertificateType.QUALITY]['state'], CertificateStatus.REJECTED)
        self.assertEqual(
            first_items[CertificateType.QUALITY]['record']['id'], latest_quality.id,
        )
        self.assertEqual(first_items[CertificateType.ORIGIN]['state'], 'expired')
        self.assertEqual(
            first_items[CertificateType.ORIGIN]['record']['id'], expired_origin.id,
        )
        self.assertEqual(first['reviewed_count'], 1)
        self.assertEqual(first['valid_count'], 0)
        self.assertEqual(first['attention_count'], 2)
        self.assertEqual(first['state'], 'attention')

        second = rows[self.second_project.id]
        second_items = {item['cert_type']: item for item in second['items']}
        self.assertEqual(
            second_items[CertificateType.QUALITY]['record']['id'], second_quality.id,
        )
        self.assertEqual(second_items[CertificateType.QUALITY]['state'], CertificateStatus.ARCHIVED)
        self.assertEqual(second_items[CertificateType.ORIGIN]['state'], 'missing')
        self.assertEqual(second['valid_count'], 1)
        self.assertEqual(second['attention_count'], 1)

    def test_checklist_no_template_is_explicit_and_not_a_false_complete(self):
        CertificateTemplate.objects.all().delete()

        response = self.client.get(
            '/api/certificate/records/checklist/', {'project': self.project.id},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['summary']['required_types'], 0)
        self.assertEqual(response.data['summary']['complete_projects'], 0)
        self.assertEqual(response.data['summary']['attention_projects'], 0)
        row = response.data['results'][0]
        self.assertEqual(row['state'], 'no_template')
        self.assertEqual(row['items'], [])
        self.assertIsNone(row['completion_rate'])
        self.assertFalse(response.data['scope']['can_block'])


class CertificateDeletionAndTimelineTests(CertificateApiTestCase):
    def test_only_empty_not_uploaded_draft_can_be_deleted(self):
        deletable = self.make_record()
        with_file = self.make_record(
            cert_type=CertificateType.ORIGIN,
            file_path='uploads/certificate/orphan-file.pdf',
            file_name='orphan-file.pdf',
        )
        with_history = self.make_record(
            cert_type=CertificateType.QUALITY,
            history=[{
                'action': 'created',
                'operator': self.admin.username,
                'remark': '',
                'time': timezone.now().isoformat(),
            }],
        )
        uploaded = self.make_record(
            cert_type=CertificateType.CUSTOMS,
            file_path='uploads/certificate/customs.pdf',
            file_name='customs.pdf',
            status=CertificateStatus.UPLOADED,
        )

        deleted = self.client.delete(f'/api/certificate/records/{deletable.pk}/')
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(CertificateRecord.objects.filter(pk=deletable.pk).exists())

        file_conflict = self.client.delete(f'/api/certificate/records/{with_file.pk}/')
        self.assertEqual(file_conflict.status_code, status.HTTP_409_CONFLICT)
        history_conflict = self.client.delete(f'/api/certificate/records/{with_history.pk}/')
        self.assertEqual(history_conflict.status_code, status.HTTP_409_CONFLICT)
        lifecycle_conflict = self.client.delete(f'/api/certificate/records/{uploaded.pk}/')
        self.assertEqual(
            lifecycle_conflict.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_project_timeline_projects_certificate_history_as_read_only_events(self):
        record = self.make_record()
        action_payloads = [
            ('upload', {
                'file_path': 'uploads/certificate/timeline-v1.pdf',
                'file_name': 'timeline-v1.pdf',
            }),
            ('submit', {}),
            ('reject', {'reason': '需要更清晰的扫描件'}),
            ('re-upload', {
                'file_path': 'uploads/certificate/timeline-v2.pdf',
                'file_name': 'timeline-v2.pdf',
            }),
            ('submit', {}),
            ('approve', {'remark': '已核验'}),
            ('archive', {'archive_location': 'B区-01'}),
        ]
        for action_name, payload in action_payloads:
            response = self.client.post(
                self.action_url(record, action_name), payload, format='json',
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        timeline = self.client.get(
            f'/api/project/projects/{self.project.id}/timeline/',
            {'page': 1, 'page_size': 100},
        )
        self.assertEqual(timeline.status_code, status.HTTP_200_OK, timeline.data)
        certificate_events = [
            item for item in timeline.data['results']
            if item['source_type'] == 'certificate_record'
        ]
        self.assertEqual(len(certificate_events), 7)
        titles = {item['title'] for item in certificate_events}
        self.assertIn('单证上传：商业发票', titles)
        self.assertIn('单证状态流转：商业发票', titles)
        self.assertIn('单证审核驳回：商业发票', titles)
        self.assertIn('单证驳回补件：商业发票', titles)
        self.assertIn('单证审核通过：商业发票', titles)
        self.assertIn('单证归档：商业发票', titles)
        self.assertTrue(all(
            item['operator'] == self.admin.username for item in certificate_events
        ))
        self.assertTrue(all(
            item['route']
            == f'/document/upload?project={self.project.id}&focus={record.id}'
            for item in certificate_events
        ))
