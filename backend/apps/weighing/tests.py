from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.handling.models import HandlingException
from apps.logistics.models import TransportTask, TransportTaskStatus
from apps.partner.models import Driver, Partner, Site, Vehicle
from apps.project.models import Project
from apps.weighing.models import WeighingRecord, WeighingStatus, WeighingTrip


class WeighingWorkflowTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'weighing-test-user',
            'weighing@example.com',
            'safe-test-password',
        )
        supplier = Partner.objects.create(code='WG-SUP', name='称重供应商')
        customer = Partner.objects.create(code='WG-CUS', name='称重客户')
        self.contract = Contract.objects.create(
            contract_no='WG-CONTRACT-001',
            contract_type='purchase',
            title='称重流程合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='WG-PROJECT-001',
            project_name='称重流程批次',
            purchase_contract=self.contract,
        )
        self.site = Site.objects.create(name='测试磅房', site_type='warehouse')
        driver = Driver.objects.create(
            name='测试司机',
            id_card_no='110101199001010010',
            phone='13800000000',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测A10001',
            driver=driver,
        )
        self.client.force_authenticate(self.user)

    def make_trip(self, trip_no, diff_threshold='1.000'):
        return WeighingTrip.objects.create(
            trip_no=trip_no,
            project=self.project,
            vehicle=self.vehicle,
            diff_threshold=Decimal(diff_threshold),
        )

    def make_task(self, task_no, status=TransportTaskStatus.PENDING_DEPART):
        return TransportTask.objects.create(
            task_no=task_no,
            project=self.project,
            contract=self.contract,
            origin_site=self.site,
            destination_site=self.site,
            vehicle=self.vehicle,
            driver=self.vehicle.driver,
            status=status,
        )

    def test_weighing_actions_generate_numbers_and_sync_net_weight(self):
        trip = self.make_trip('WG-TRIP-001')

        departure = self.client.post(
            f'/api/weighing/trips/{trip.pk}/weigh-depart/',
            {'weight': '10.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(departure.status_code, 200, departure.data)
        self.assertTrue(departure.data['record']['weighing_no'].startswith('WG-'))
        self.assertEqual(departure.data['record']['operator'], self.user.username)

        arrival = self.client.post(
            f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(arrival.status_code, 200, arrival.data)
        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.ARRIVAL_WEIGHED)
        self.assertEqual(trip.net_weight, Decimal('20.000'))
        self.assertEqual(trip.tare_site, self.site)
        self.assertEqual(trip.gross_site, self.site)
        self.assertEqual(trip.abnormal_flag, 'N')
        self.assertEqual(trip.records.count(), 2)

        complete = self.client.post(f'/api/weighing/trips/{trip.pk}/complete/')
        self.assertEqual(complete.status_code, 200, complete.data)
        self.project.refresh_from_db()
        self.assertEqual(self.project.actual_qty, Decimal('20.000'))

    def test_invalid_gross_weight_rolls_back_record_creation(self):
        trip = self.make_trip('WG-TRIP-INVALID')
        depart = self.client.post(
            f'/api/weighing/trips/{trip.pk}/weigh-depart/',
            {'weight': '10.000'},
            format='json',
        )
        self.assertEqual(depart.status_code, 200, depart.data)

        response = self.client.post(
            f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
            {'weight': '9.000'},
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.DEPART_WEIGHED)
        self.assertEqual(trip.records.count(), 1)

    def test_reweigh_threshold_compares_with_original_gross_not_tare(self):
        trip = self.make_trip('WG-TRIP-REWEIGH', diff_threshold='1.000')
        trip.weigh_depart(Decimal('10.000'), operator=self.user.username)
        original = trip.arrive_weigh(Decimal('30.000'), operator=self.user.username)

        request_response = self.client.post(
            f'/api/weighing/trips/{trip.pk}/request-reweigh/',
        )
        self.assertEqual(request_response.status_code, 200, request_response.data)
        response = self.client.post(
            f'/api/weighing/trips/{trip.pk}/reweigh/',
            {'weight': '30.500'},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.REWEIGHED)
        self.assertEqual(trip.net_weight, Decimal('20.500'))
        self.assertEqual(trip.gross_record.original_record, original)
        self.assertTrue(trip.gross_record.is_reweigh)
        self.assertNotEqual(trip.gross_record.weighing_no, original.weighing_no)

    def test_project_total_only_includes_completed_trips(self):
        completed_trip = self.make_trip('WG-TRIP-COMPLETED')
        completed_trip.weigh_depart(Decimal('10.000'), operator=self.user.username)
        completed_trip.arrive_weigh(Decimal('30.000'), operator=self.user.username)

        pending_trip = self.make_trip('WG-TRIP-NOT-COMPLETED')
        pending_trip.weigh_depart(Decimal('8.000'), operator=self.user.username)
        pending_trip.arrive_weigh(Decimal('28.000'), operator=self.user.username)

        completed_trip.complete()

        self.project.refresh_from_db()
        self.assertEqual(completed_trip.status, WeighingStatus.COMPLETED)
        self.assertEqual(pending_trip.status, WeighingStatus.ARRIVAL_WEIGHED)
        self.assertEqual(self.project.actual_qty, Decimal('20.000'))

    def test_generic_mutation_cannot_forge_status_weight_or_records(self):
        created = self.client.post('/api/weighing/trips/', {
            'trip_no': 'FORGED-TRIP-NO',
            'project': self.project.pk,
            'vehicle': self.vehicle.pk,
            'status': WeighingStatus.COMPLETED,
            'net_weight': '999.000',
        }, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        trip = WeighingTrip.objects.get(pk=created.data['id'])
        self.assertTrue(trip.trip_no.startswith('TRIP-'))
        self.assertEqual(trip.status, WeighingStatus.PENDING_DEPART)
        self.assertIsNone(trip.net_weight)

        patched = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {'status': WeighingStatus.COMPLETED, 'net_weight': '999.000'},
            format='json',
        )
        self.assertEqual(patched.status_code, 400, patched.data)
        self.assertEqual(
            self.client.post('/api/weighing/records/', {
                'project': self.project.pk,
                'vehicle': self.vehicle.pk,
                'weighing_type': 'tare',
                'weight': '1.000',
            }, format='json').status_code,
            405,
        )

    def test_trip_identity_is_frozen_and_completed_trip_only_accepts_remark(self):
        other_project = Project.objects.create(
            project_no='WG-PROJECT-OTHER',
            project_name='其他称重批次',
            purchase_contract=self.project.purchase_contract,
        )
        other_vehicle = Vehicle.objects.create(
            plate_no='测A10002',
            driver=self.vehicle.driver,
        )
        trip = self.make_trip('WG-TRIP-IMMUTABLE')

        identity_update = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {
                'project': other_project.pk,
                'vehicle': other_vehicle.pk,
                'trip_count': 9,
                'diff_threshold': '9.000',
            },
            format='json',
        )
        self.assertEqual(identity_update.status_code, 400, identity_update.data)
        self.assertEqual(
            {'project', 'vehicle', 'trip_count', 'diff_threshold'},
            set(identity_update.data),
        )
        trip.refresh_from_db()
        self.assertEqual(trip.project, self.project)
        self.assertEqual(trip.vehicle, self.vehicle)
        self.assertEqual(trip.trip_count, 1)
        self.assertEqual(trip.diff_threshold, Decimal('1.000'))

        evidence_update = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {'slip_file_url': '/uploads/weighing/pending.pdf', 'remark': '称重前备注'},
            format='json',
        )
        self.assertEqual(evidence_update.status_code, 200, evidence_update.data)

        self.assertEqual(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/weigh-depart/',
                {'weight': '10.000'},
                format='json',
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
                {'weight': '30.000'},
                format='json',
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(f'/api/weighing/trips/{trip.pk}/complete/').status_code,
            200,
        )

        completed_evidence_update = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {'slip_file_url': '/uploads/weighing/replaced.pdf'},
            format='json',
        )
        self.assertEqual(
            completed_evidence_update.status_code,
            400,
            completed_evidence_update.data,
        )
        remark_update = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {'remark': '完成后补充无害备注'},
            format='json',
        )
        self.assertEqual(remark_update.status_code, 200, remark_update.data)

        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.COMPLETED)
        self.assertEqual(trip.project, self.project)
        self.assertEqual(trip.vehicle, self.vehicle)
        self.assertEqual(trip.trip_count, 1)
        self.assertEqual(trip.diff_threshold, Decimal('1.000'))
        self.assertEqual(trip.slip_file_url, '/uploads/weighing/pending.pdf')
        self.assertEqual(trip.remark, '完成后补充无害备注')

    def test_trip_delete_only_allows_pristine_pending_depart(self):
        disposable = self.make_trip('WG-TRIP-DELETE-PRISTINE')
        deleted = self.client.delete(f'/api/weighing/trips/{disposable.pk}/')
        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(WeighingTrip.objects.filter(pk=disposable.pk).exists())

        with_record = self.make_trip('WG-TRIP-DELETE-WITH-RECORD')
        record = WeighingRecord.objects.create(
            weighing_no='WG-DELETE-ORPHAN-GUARD',
            trip=with_record,
            project=self.project,
            vehicle=self.vehicle,
            weighing_type='tare',
            weight=Decimal('10.000'),
            operator=self.user.username,
        )
        blocked = self.client.delete(f'/api/weighing/trips/{with_record.pk}/')
        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertTrue(WeighingTrip.objects.filter(pk=with_record.pk).exists())
        self.assertTrue(WeighingRecord.objects.filter(pk=record.pk).exists())

    def test_completed_trip_delete_preserves_records_and_project_total(self):
        trip = self.make_trip('WG-TRIP-DELETE-COMPLETED')
        departure = self.client.post(
            f'/api/weighing/trips/{trip.pk}/weigh-depart/',
            {'weight': '10.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(departure.status_code, 200, departure.data)
        arrival = self.client.post(
            f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(arrival.status_code, 200, arrival.data)
        completed = self.client.post(f'/api/weighing/trips/{trip.pk}/complete/')
        self.assertEqual(completed.status_code, 200, completed.data)

        record_ids = set(trip.records.values_list('pk', flat=True))
        self.project.refresh_from_db()
        total_before = self.project.actual_qty
        blocked = self.client.delete(f'/api/weighing/trips/{trip.pk}/')

        self.assertEqual(blocked.status_code, 405, blocked.data)
        self.assertTrue(WeighingTrip.objects.filter(pk=trip.pk).exists())
        self.assertEqual(
            set(WeighingRecord.objects.filter(pk__in=record_ids).values_list('pk', flat=True)),
            record_ids,
        )
        self.project.refresh_from_db()
        self.assertEqual(self.project.actual_qty, total_before)

    def test_transport_task_link_is_validated_unique_and_frozen(self):
        task = self.make_task('WG-TASK-LINK-001')
        other_project = Project.objects.create(
            project_no='WG-PROJECT-LINK-OTHER',
            project_name='其他称重批次',
            purchase_contract=self.contract,
        )
        other_vehicle = Vehicle.objects.create(
            plate_no='测A10003',
            driver=self.vehicle.driver,
        )

        mismatched = self.client.post(
            '/api/weighing/trips/',
            {
                'transport_task': task.pk,
                'project': other_project.pk,
                'vehicle': other_vehicle.pk,
            },
            format='json',
        )
        self.assertEqual(mismatched.status_code, 400, mismatched.data)

        created = self.client.post(
            '/api/weighing/trips/',
            {
                'transport_task': task.pk,
                'project': self.project.pk,
                'vehicle': self.vehicle.pk,
                'trip_count': 1,
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        trip = WeighingTrip.objects.get(pk=created.data['id'])
        self.assertEqual(trip.transport_task, task)

        duplicate = self.client.post(
            '/api/weighing/trips/',
            {
                'transport_task': task.pk,
                'project': self.project.pk,
                'vehicle': self.vehicle.pk,
                'trip_count': 2,
            },
            format='json',
        )
        self.assertEqual(duplicate.status_code, 400, duplicate.data)

        relationship_patch = self.client.patch(
            f'/api/weighing/trips/{trip.pk}/',
            {
                'transport_task': None,
                'project': other_project.pk,
                'vehicle': other_vehicle.pk,
            },
            format='json',
        )
        self.assertEqual(relationship_patch.status_code, 400, relationship_patch.data)
        trip.refresh_from_db()
        self.assertEqual(trip.transport_task, task)
        self.assertEqual(trip.project, self.project)
        self.assertEqual(trip.vehicle, self.vehicle)

    def test_linked_weighing_actions_follow_parent_transport_state(self):
        task = self.make_task(
            'WG-TASK-STATE-001',
            status=TransportTaskStatus.ASSIGNED,
        )
        trip = WeighingTrip.objects.create(
            trip_no='WG-TRIP-TASK-STATE',
            transport_task=task,
            project=self.project,
            vehicle=self.vehicle,
        )

        before_loading = self.client.post(
            f'/api/weighing/trips/{trip.pk}/weigh-depart/',
            {'weight': '10.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(before_loading.status_code, 400, before_loading.data)
        self.assertEqual(trip.records.count(), 0)

        task.status = TransportTaskStatus.PENDING_DEPART
        task.save(update_fields=['status', 'updated_at'])
        departure = self.client.post(
            f'/api/weighing/trips/{trip.pk}/weigh-depart/',
            {'weight': '10.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(departure.status_code, 200, departure.data)

        task.status = TransportTaskStatus.IN_TRANSIT
        task.save(update_fields=['status', 'updated_at'])
        before_arrival = self.client.post(
            f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(before_arrival.status_code, 400, before_arrival.data)
        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.DEPART_WEIGHED)
        self.assertEqual(trip.records.count(), 1)

        task.status = TransportTaskStatus.ARRIVED
        task.save(update_fields=['status', 'updated_at'])
        arrival = self.client.post(
            f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.site.pk},
            format='json',
        )
        self.assertEqual(arrival.status_code, 200, arrival.data)
        trip.refresh_from_db()
        self.assertEqual(trip.status, WeighingStatus.ARRIVAL_WEIGHED)
        self.assertEqual(trip.net_weight, Decimal('20.000'))

    def test_linked_weight_difference_enters_exception_queue_and_resumes_after_close(self):
        task = self.make_task(
            'WG-TASK-DIFF-001',
            status=TransportTaskStatus.PENDING_DEPART,
        )
        trip = WeighingTrip.objects.create(
            trip_no='WG-TRIP-DIFF-001',
            transport_task=task,
            project=self.project,
            vehicle=self.vehicle,
            diff_threshold=Decimal('1.000'),
        )
        self.assertEqual(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/weigh-depart/',
                {'weight': '10.000'},
                format='json',
            ).status_code,
            200,
        )
        task.status = TransportTaskStatus.ARRIVED
        task.save(update_fields=['status', 'updated_at'])
        self.assertEqual(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/arrive-weigh/',
                {'weight': '30.000'},
                format='json',
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f'/api/weighing/trips/{trip.pk}/request-reweigh/',
            ).status_code,
            200,
        )
        reweighed = self.client.post(
            f'/api/weighing/trips/{trip.pk}/reweigh/',
            {'weight': '33.000'},
            format='json',
        )
        self.assertEqual(reweighed.status_code, 200, reweighed.data)

        trip.refresh_from_db()
        task.refresh_from_db()
        exception = HandlingException.objects.get(
            task=task, exception_type='weighing', handling_type='weighing',
        )
        self.assertEqual(trip.status, WeighingStatus.DIFF_PENDING)
        self.assertEqual(task.status, TransportTaskStatus.EXCEPTION)
        self.assertEqual(task.status_before_exception, TransportTaskStatus.ARRIVED)
        self.assertEqual(exception.reporter, self.user.username)

        queue = self.client.get(
            '/api/logistics/tasks/exception-feed/',
            {'task': task.pk},
        )
        self.assertEqual(queue.status_code, 200, queue.data)
        self.assertEqual(queue.data['count'], 1)
        projected = queue.data['results'][0]
        self.assertEqual(projected['source'], 'field')
        self.assertEqual(projected['id'], exception.pk)
        self.assertEqual(projected['exception_type'], 'weighing')
        self.assertEqual(projected['handling_type'], 'weighing')

        resolved = self.client.post(
            f'/api/weighing/trips/{trip.pk}/resolve-diff/',
        )
        self.assertEqual(resolved.status_code, 200, resolved.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'resolved')
        blocked_resume = self.client.post(
            f'/api/logistics/tasks/{task.pk}/resume/',
        )
        self.assertEqual(blocked_resume.status_code, 400, blocked_resume.data)

        closed = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/close/',
            {},
            format='json',
        )
        self.assertEqual(closed.status_code, 200, closed.data)
        resumed = self.client.post(
            f'/api/logistics/tasks/{task.pk}/resume/',
        )
        self.assertEqual(resumed.status_code, 200, resumed.data)
        task.refresh_from_db()
        self.assertEqual(task.status, TransportTaskStatus.ARRIVED)
