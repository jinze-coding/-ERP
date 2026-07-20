from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.contract.models import Contract
from apps.handling.models import (
    ArrivalNotice,
    GoodsReceipt,
    HandlingException,
    LoadingPlan,
    UnloadingCondition,
    UnloadingPlan,
)
from apps.logistics.models import (
    ArrivalPlan,
    HandlingRecord,
    RailwayPlan,
    TransportException,
    TransportTask,
    TransportTaskStatus,
    VehicleRequest,
)
from apps.partner.models import Driver, Partner, Site, Vehicle
from apps.payment.models import PaymentRequest, PaymentStatus
from apps.project.models import Project, TrainGroup
from apps.system.models import Role, UserProfile
from apps.weighing.models import WeighingStatus, WeighingTrip
from core_rules import VehicleRequestRules


def task_action_keys(actions):
    return {
        item if isinstance(item, str) else item.get('key')
        for item in actions
    }


class VehicleRequestWorkflowTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'logistics-test-user',
            'logistics@example.com',
            'safe-test-password',
        )
        self.supplier = Partner.objects.create(code='LOG-SUP', name='物流供应商')
        self.customer = Partner.objects.create(code='LOG-CUS', name='物流客户')
        self.origin = Site.objects.create(
            name='测试发货站',
            site_type='origin',
            address='测试发货地址',
        )
        self.destination = Site.objects.create(
            name='测试到达站',
            site_type='destination',
            address='测试到达地址',
        )
        self.contract = Contract.objects.create(
            contract_no='LOG-CONTRACT-001',
            contract_type='purchase',
            title='物流流程合同',
            supplier=self.supplier,
            customer=self.customer,
            total_amount=Decimal('1000.00'),
            departure_place=self.origin.name,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='LOG-PROJECT-001',
            project_name='物流流程批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
            unload_place='工厂卸货区',
        )
        self.train_group = TrainGroup.objects.create(
            project=self.project,
            train_group_code='LOG-TRAIN-001',
            train_no='T1',
        )
        self.railway_plan = RailwayPlan.objects.create(
            plan_no='LOG-RAILWAY-001',
            project=self.project,
            train_group=self.train_group,
            contract=self.contract,
            origin_station=self.origin.name,
            destination_station=self.destination.name,
            status='shipped',
        )
        self.arrival_plan = ArrivalPlan.objects.create(
            plan_no='LOG-ARRIVAL-001',
            project=self.project,
            railway_plan=self.railway_plan,
            destination_station=self.destination.name,
            status='arrived',
        )
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='commercial',
            is_required=True,
            status=CertificateStatus.APPROVED,
        )
        PaymentRequest.objects.create(
            request_no='LOG-PREPAY-001',
            project=self.project,
            partner=self.supplier,
            payment_type='prepay',
            amount=Decimal('800.00'),
            status=PaymentStatus.PAID,
        )
        self.prerequisite_task = TransportTask.objects.create(
            task_no='LOG-PREREQUISITE-TASK',
            project=self.project,
            contract=self.contract,
            origin_site=self.origin,
            destination_site=self.destination,
        )
        notice = ArrivalNotice.objects.create(
            notice_no='LOG-NOTICE-001',
            task=self.prerequisite_task,
            project=self.project,
            destination_site=self.destination,
            status='confirmed',
        )
        self.condition = UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地',
            check_result='pass',
        )
        self.client.force_authenticate(self.user)

    def make_request(
        self,
        request_no,
        status='draft',
        pickup_address=None,
        requested_trip_count=1,
        train_group=True,
        arrival_plan=True,
    ):
        return VehicleRequest.objects.create(
            request_no=request_no,
            project=self.project,
            contract=self.contract,
            train_group=self.train_group if train_group else None,
            arrival_plan=self.arrival_plan if arrival_plan else None,
            requested_trip_count=requested_trip_count,
            cargo_description='铁矿石',
            cargo_weight=Decimal('100.000'),
            pickup_address=pickup_address or self.origin.name,
            delivery_address=self.destination.name,
            status=status,
        )

    def test_submit_only_enforces_deterministic_transport_prerequisites(self):
        vehicle_request = self.make_request('LOG-REQUEST-SUBMIT')

        CertificateRecord.objects.filter(project=self.project).delete()
        PaymentRequest.objects.filter(project=self.project).delete()
        UnloadingCondition.objects.filter(notice__project=self.project).delete()

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/submit/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'pending')

    def test_unconfirmed_document_is_warning_and_does_not_block_submission(self):
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='origin',
            is_required=True,
            status=CertificateStatus.NOT_UPLOADED,
        )
        vehicle_request = self.make_request('LOG-REQUEST-CERT-BLOCK')

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/submit/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'pending')

    def test_rejected_request_must_revise_then_resubmit_with_server_identity(self):
        vehicle_request = self.make_request('LOG-REQUEST-REVISE')
        submitted = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/submit/',
            {'applicant': 'forged-applicant'},
            format='json',
        )
        self.assertEqual(submitted.status_code, 200, submitted.data)
        vehicle_request.refresh_from_db()
        first_submitted_at = vehicle_request.submitted_at
        self.assertEqual(vehicle_request.applicant, self.user.username)

        rejected = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/reject/',
            {'reason': '请补充车辆要求'},
            format='json',
        )
        self.assertEqual(rejected.status_code, 200, rejected.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'rejected')

        generic_patch = self.client.patch(
            f'/api/logistics/requests/{vehicle_request.pk}/',
            {'vehicle_requirement': '伪造跳过修订动作'},
            format='json',
        )
        self.assertEqual(generic_patch.status_code, 400, generic_patch.data)
        premature_resubmit = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/resubmit/',
        )
        self.assertEqual(
            premature_resubmit.status_code,
            400,
            premature_resubmit.data,
        )

        revised = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/revise/',
            {'applicant': 'forged-reviser', 'status': 'draft'},
            format='json',
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'draft')
        self.assertEqual(vehicle_request.applicant, self.user.username)
        self.assertEqual(vehicle_request.approval_remark, '请补充车辆要求')

        edited = self.client.patch(
            f'/api/logistics/requests/{vehicle_request.pk}/',
            {'vehicle_requirement': '13米栏板车'},
            format='json',
        )
        self.assertEqual(edited.status_code, 200, edited.data)
        resubmitted = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/resubmit/',
            {
                'applicant': 'forged-resubmitter',
                'submitted_at': '2000-01-01T00:00:00Z',
            },
            format='json',
        )
        self.assertEqual(resubmitted.status_code, 200, resubmitted.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'pending')
        self.assertEqual(vehicle_request.applicant, self.user.username)
        self.assertEqual(vehicle_request.vehicle_requirement, '13米栏板车')
        self.assertGreaterEqual(vehicle_request.submitted_at, first_submitted_at)

    def test_submit_rejects_missing_train_group_or_non_positive_trip_count(self):
        vehicle_request = self.make_request(
            'LOG-REQUEST-MISSING-TRAIN',
            requested_trip_count=0,
            train_group=False,
            arrival_plan=False,
        )

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/submit/',
        )

        self.assertEqual(response.status_code, 400, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'draft')
        self.assertIn('列车组', str(response.data))
        self.assertIn('趟次', str(response.data))

    def test_generate_task_writes_valid_model_fields_in_one_transaction(self):
        vehicle_request = self.make_request('LOG-REQUEST-GENERATE', status='approved')

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/generate-task/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'task_generated')
        task = TransportTask.objects.get(pk=response.data['task_id'])
        self.assertTrue(task.task_no.startswith('TSK-'))
        self.assertEqual(task.project, self.project)
        self.assertEqual(task.contract, self.contract)
        self.assertEqual(task.origin_site, self.origin)
        self.assertEqual(task.destination_site, self.destination)
        self.assertEqual(task.source_request, vehicle_request)
        self.assertEqual(task.train_group, self.train_group)
        self.assertEqual(task.transport_mode, 'highway')
        self.assertEqual(task.request_sequence, 1)
        self.assertEqual(task.status, TransportTaskStatus.PENDING_ASSIGN)

    def test_generate_tasks_creates_one_traceable_task_per_requested_trip(self):
        vehicle_request = self.make_request(
            'LOG-REQUEST-BATCH',
            status='approved',
            requested_trip_count=3,
        )

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/generate-tasks/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['tasks']), 3)
        tasks = list(
            TransportTask.objects.filter(source_request=vehicle_request)
            .order_by('request_sequence')
        )
        self.assertEqual([task.request_sequence for task in tasks], [1, 2, 3])
        self.assertEqual(len({task.task_no for task in tasks}), 3)
        for task in tasks:
            self.assertEqual(task.project, self.project)
            self.assertEqual(task.contract, self.contract)
            self.assertEqual(task.train_group, self.train_group)
            self.assertEqual(task.transport_mode, 'highway')
            self.assertEqual(task.status, TransportTaskStatus.PENDING_ASSIGN)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'task_generated')

    def test_generate_tasks_rolls_back_all_tasks_when_one_trip_fails(self):
        vehicle_request = self.make_request(
            'LOG-REQUEST-BATCH-ROLLBACK',
            status='approved',
            requested_trip_count=3,
        )
        original_generate = VehicleRequestRules.auto_generate_task

        def fail_second_trip(request, sequence=1):
            if sequence == 2:
                raise ValueError('模拟第二趟生成失败')
            return original_generate(request, sequence=sequence)

        with patch.object(
            VehicleRequestRules,
            'auto_generate_task',
            side_effect=fail_second_trip,
        ):
            response = self.client.post(
                f'/api/logistics/requests/{vehicle_request.pk}/generate-tasks/',
            )

        self.assertEqual(response.status_code, 400, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'approved')
        self.assertFalse(
            TransportTask.objects.filter(source_request=vehicle_request).exists()
        )

    def test_generate_task_failure_keeps_request_approved(self):
        vehicle_request = self.make_request(
            'LOG-REQUEST-MISSING-SITE',
            status='approved',
            pickup_address='不存在的站点',
        )
        task_count = TransportTask.objects.count()

        response = self.client.post(
            f'/api/logistics/requests/{vehicle_request.pk}/generate-task/',
        )

        self.assertEqual(response.status_code, 400, response.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'approved')
        self.assertEqual(TransportTask.objects.count(), task_count)

    def test_request_rejects_train_group_and_arrival_plan_from_other_project(self):
        other_project = Project.objects.create(
            project_no='LOG-PROJECT-OTHER',
            project_name='其他批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
        )
        other_train = TrainGroup.objects.create(
            project=other_project,
            train_group_code='LOG-TRAIN-OTHER',
            train_no='OT1',
        )
        other_railway = RailwayPlan.objects.create(
            plan_no='LOG-RAILWAY-OTHER',
            project=other_project,
            train_group=other_train,
            origin_station=self.origin.name,
            destination_station=self.destination.name,
        )
        other_arrival = ArrivalPlan.objects.create(
            plan_no='LOG-ARRIVAL-OTHER',
            project=other_project,
            railway_plan=other_railway,
            destination_station=self.destination.name,
        )

        response = self.client.post(
            '/api/logistics/requests/',
            {
                'project': self.project.pk,
                'contract': self.contract.pk,
                'train_group': other_train.pk,
                'arrival_plan': other_arrival.pk,
                'request_type': 'highway',
                'requested_trip_count': 1,
                'cargo_description': '铁矿石',
                'pickup_address': self.origin.name,
                'delivery_address': self.destination.name,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertTrue(
            {'train_group', 'arrival_plan'} & set(response.data.keys()),
            response.data,
        )


class LogisticsStateActionApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'logistics-action-admin',
            'logistics-action@example.com',
            'safe-test-password',
        )
        supplier = Partner.objects.create(code='ACTION-SUP', name='动作供应商')
        customer = Partner.objects.create(code='ACTION-CUS', name='动作客户')
        self.contract = Contract.objects.create(
            contract_no='ACTION-CONTRACT-001',
            contract_type='purchase',
            title='物流动作合同',
            supplier=supplier,
            customer=customer,
            total_amount=Decimal('9000000.00'),
            status='approved',
        )
        self.origin = Site.objects.create(name='动作发站', site_type='origin')
        self.destination = Site.objects.create(name='动作到站', site_type='destination')
        self.project = Project.objects.create(
            project_no='ACTION-PROJECT-001',
            project_name='物流动作批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
        )
        self.driver = Driver.objects.create(
            name='测试司机',
            id_card_no='TEST-DRIVER-001',
            phone='13800000000',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测A10001',
            capacity=Decimal('35.00'),
            driver=self.driver,
        )
        self.task = TransportTask.objects.create(
            task_no='ACTION-TASK-001',
            project=self.project,
            contract=self.contract,
            origin_site=self.origin,
            destination_site=self.destination,
            vehicle=self.vehicle,
            driver=self.driver,
        )
        self.client.force_authenticate(self.user)

    def test_transport_status_is_action_only_and_rejects_skipped_steps(self):
        generic_response = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {'status': TransportTaskStatus.COMPLETED},
        )
        self.assertEqual(generic_response.status_code, 400, generic_response.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.PENDING_ASSIGN)

        assigned = self.client.post(f'/api/logistics/tasks/{self.task.pk}/assign/')
        self.assertEqual(assigned.status_code, 200, assigned.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)

        skipped_arrival = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/arrive/',
        )
        self.assertEqual(skipped_arrival.status_code, 400, skipped_arrival.data)
        skipped_departure = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/depart/',
        )
        self.assertEqual(skipped_departure.status_code, 400, skipped_departure.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)

    def test_dispatch_alias_uses_real_filtering_and_pagination(self):
        TransportTask.objects.create(
            task_no='OTHER-TASK-001',
            project=self.project,
            contract=self.contract,
            origin_site=self.origin,
            destination_site=self.destination,
            status=TransportTaskStatus.ASSIGNED,
        )

        response = self.client.get(
            '/api/logistics/dispatch-tasks/',
            {
                'status': TransportTaskStatus.PENDING_ASSIGN,
                'search': 'ACTION-TASK',
                'page_size': 1,
            },
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['task_no'], self.task.task_no)
        self.assertEqual(response.data['results'][0]['vehicle_plate'], self.vehicle.plate_no)

    def test_railway_and_arrival_plans_reject_generic_status_patch(self):
        railway = RailwayPlan.objects.create(
            plan_no='ACTION-RAIL-001',
            project=self.project,
            contract=self.contract,
            origin_station=self.origin.name,
            destination_station=self.destination.name,
        )
        generic_response = self.client.patch(
            f'/api/logistics/railway/{railway.pk}/',
            {'status': 'shipped'},
        )
        self.assertEqual(generic_response.status_code, 400, generic_response.data)

        for action_name, expected_status in [
            ('submit', 'submitted'),
            ('approve', 'approved'),
            ('allocate', 'allocated'),
            ('ship', 'shipped'),
        ]:
            response = self.client.post(
                f'/api/logistics/railway/{railway.pk}/{action_name}/',
            )
            self.assertEqual(response.status_code, 200, response.data)
            railway.refresh_from_db()
            self.assertEqual(railway.status, expected_status)
        self.assertEqual(railway.applicant, self.user.username)
        self.assertEqual(railway.approver, self.user.username)
        self.assertIsNotNone(railway.actual_ship_date)

        arrival = ArrivalPlan.objects.create(
            plan_no='ACTION-ARRIVAL-001',
            project=self.project,
            railway_plan=railway,
            destination_station=self.destination.name,
        )
        generic_response = self.client.patch(
            f'/api/logistics/arrival/{arrival.pk}/',
            {'status': 'completed'},
        )
        self.assertEqual(generic_response.status_code, 400, generic_response.data)

        for action_name, expected_status in [
            ('arrive', 'arrived'),
            ('start-unloading', 'unloading'),
            ('complete', 'completed'),
        ]:
            response = self.client.post(
                f'/api/logistics/arrival/{arrival.pk}/{action_name}/',
            )
            self.assertEqual(response.status_code, 200, response.data)
            arrival.refresh_from_db()
            self.assertEqual(arrival.status, expected_status)
        self.assertIsNotNone(arrival.actual_arrival_date)


class TransportClosedLoopApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            'transport-loop-admin',
            'transport-loop@example.com',
            'safe-test-password',
        )
        supplier = Partner.objects.create(code='LOOP-SUP', name='闭环供应商')
        customer = Partner.objects.create(code='LOOP-CUS', name='闭环客户')
        self.origin = Site.objects.create(name='闭环发站', site_type='origin')
        self.destination = Site.objects.create(name='闭环到站', site_type='destination')
        self.contract = Contract.objects.create(
            contract_no='LOOP-CONTRACT-001',
            contract_type='purchase',
            title='运输闭环合同',
            supplier=supplier,
            customer=customer,
            total_amount=Decimal('100000.00'),
            departure_place=self.origin.name,
            status='approved',
        )
        self.project = Project.objects.create(
            project_no='LOOP-PROJECT-001',
            project_name='运输闭环批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
            unload_place=self.destination.name,
        )
        self.train_group = TrainGroup.objects.create(
            project=self.project,
            train_group_code='LOOP-TRAIN-001',
            train_no='T1',
        )
        self.railway = RailwayPlan.objects.create(
            plan_no='LOOP-RAILWAY-001',
            project=self.project,
            train_group=self.train_group,
            contract=self.contract,
            origin_station=self.origin.name,
            destination_station=self.destination.name,
            status='shipped',
        )
        self.arrival = ArrivalPlan.objects.create(
            plan_no='LOOP-ARRIVAL-001',
            project=self.project,
            railway_plan=self.railway,
            destination_station=self.destination.name,
            status='arrived',
        )
        self.vehicle_request = VehicleRequest.objects.create(
            request_no='LOOP-REQUEST-001',
            project=self.project,
            contract=self.contract,
            train_group=self.train_group,
            arrival_plan=self.arrival,
            request_type='highway',
            requested_trip_count=1,
            cargo_description='铁矿石',
            cargo_weight=Decimal('30.000'),
            pickup_address=self.origin.name,
            delivery_address=self.destination.name,
            status='task_generated',
        )
        self.driver = Driver.objects.create(
            name='闭环司机',
            id_card_no='LOOP-DRIVER-001',
            phone='13800000011',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测A30001',
            capacity=Decimal('35.000'),
            driver=self.driver,
        )
        self.task = TransportTask.objects.create(
            task_no='LOOP-TASK-001',
            project=self.project,
            contract=self.contract,
            source_request=self.vehicle_request,
            train_group=self.train_group,
            transport_mode='highway',
            request_sequence=1,
            origin_site=self.origin,
            destination_site=self.destination,
            vehicle=self.vehicle,
            driver=self.driver,
            cargo_description='铁矿石',
            cargo_weight=Decimal('30.000'),
        )
        self.client.force_authenticate(self.user)

    def assign_task(self):
        response = self.client.post(f'/api/logistics/tasks/{self.task.pk}/assign/')
        self.assertEqual(response.status_code, 200, response.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)

    def test_assign_creates_one_linked_field_package_without_duplicates(self):
        self.assign_task()

        loading_plan = LoadingPlan.objects.get(task=self.task)
        notice = ArrivalNotice.objects.get(task=self.task)
        unloading_plan = UnloadingPlan.objects.get(task=self.task)
        receipt = GoodsReceipt.objects.get(task=self.task)
        weighing_trip = WeighingTrip.objects.get(transport_task=self.task)

        self.assertEqual(loading_plan.project, self.project)
        self.assertEqual(loading_plan.origin_site, self.origin)
        self.assertEqual(notice.project, self.project)
        self.assertEqual(notice.destination_site, self.destination)
        self.assertEqual(unloading_plan.arrival_notice, notice)
        self.assertEqual(unloading_plan.destination_site, self.destination)
        self.assertEqual(receipt.unloading_plan, unloading_plan)
        self.assertEqual(weighing_trip.project, self.project)
        self.assertEqual(weighing_trip.vehicle, self.vehicle)
        self.assertEqual(weighing_trip.trip_count, 1)

        repeated = self.client.post(f'/api/logistics/tasks/{self.task.pk}/assign/')
        self.assertEqual(repeated.status_code, 400, repeated.data)
        self.assertEqual(LoadingPlan.objects.filter(task=self.task).count(), 1)
        self.assertEqual(ArrivalNotice.objects.filter(task=self.task).count(), 1)
        self.assertEqual(UnloadingPlan.objects.filter(task=self.task).count(), 1)
        self.assertEqual(GoodsReceipt.objects.filter(task=self.task).count(), 1)
        self.assertEqual(
            WeighingTrip.objects.filter(transport_task=self.task).count(),
            1,
        )

    def test_assign_rejects_inconsistent_existing_field_records_and_rolls_back(self):
        other_project = Project.objects.create(
            project_no='LOOP-PROJECT-OTHER-PACKAGE',
            project_name='其他现场包批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
        )
        other_site = Site.objects.create(
            name='其他现场包站点',
            site_type='destination',
        )
        other_vehicle = Vehicle.objects.create(
            plate_no='测A39999',
            capacity=Decimal('40.000'),
            driver=self.driver,
        )

        def make_task(index):
            return TransportTask.objects.create(
                task_no=f'LOOP-PACKAGE-CHECK-{index}',
                project=self.project,
                contract=self.contract,
                origin_site=self.origin,
                destination_site=self.destination,
            )

        cases = []
        loading_task = make_task(1)
        LoadingPlan.objects.create(
            plan_no='LOOP-PACKAGE-LOAD-WRONG',
            task=loading_task,
            project=self.project,
            origin_site=other_site,
            vehicle_plate=self.vehicle.plate_no,
        )
        cases.append((loading_task, '装车计划'))

        notice_task = make_task(2)
        ArrivalNotice.objects.create(
            notice_no='LOOP-PACKAGE-ARRIVAL-WRONG',
            task=notice_task,
            project=self.project,
            destination_site=other_site,
        )
        cases.append((notice_task, '到站通知'))

        unloading_task = make_task(3)
        UnloadingPlan.objects.create(
            plan_no='LOOP-PACKAGE-UNLOAD-WRONG',
            task=unloading_task,
            project=other_project,
            destination_site=self.destination,
            vehicle_plate=self.vehicle.plate_no,
        )
        cases.append((unloading_task, '卸货计划'))

        receipt_task = make_task(4)
        GoodsReceipt.objects.create(
            receipt_no='LOOP-PACKAGE-RECEIPT-WRONG',
            task=receipt_task,
            project=other_project,
        )
        cases.append((receipt_task, '收货单'))

        weighing_task = make_task(5)
        WeighingTrip.objects.create(
            trip_no='LOOP-PACKAGE-WEIGH-WRONG',
            transport_task=weighing_task,
            project=self.project,
            vehicle=other_vehicle,
        )
        cases.append((weighing_task, '过磅行程'))

        for task, label in cases:
            with self.subTest(label=label):
                response = self.client.post(
                    f'/api/logistics/tasks/{task.pk}/assign/',
                    {
                        'vehicle': self.vehicle.pk,
                        'driver': self.driver.pk,
                    },
                    format='json',
                )
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn(label, str(response.data))
                task.refresh_from_db()
                self.assertEqual(task.status, TransportTaskStatus.PENDING_ASSIGN)
                self.assertIsNone(task.vehicle_id)
                self.assertIsNone(task.driver_id)
                self.assertEqual(
                    LoadingPlan.objects.filter(task=task).count(),
                    int(label == '装车计划'),
                )
                self.assertEqual(
                    ArrivalNotice.objects.filter(task=task).count(),
                    int(label == '到站通知'),
                )
                self.assertEqual(
                    UnloadingPlan.objects.filter(task=task).count(),
                    int(label == '卸货计划'),
                )
                self.assertEqual(
                    GoodsReceipt.objects.filter(task=task).count(),
                    int(label == '收货单'),
                )
                self.assertEqual(
                    WeighingTrip.objects.filter(transport_task=task).count(),
                    int(label == '过磅行程'),
                )

    def test_reweighed_trip_exposes_complete_weighing_action(self):
        self.assign_task()
        trip = self.task.weighing_trip
        trip.status = WeighingStatus.REWEIGHED
        trip.save(update_fields=['status', 'updated_at'])
        self.task.status = TransportTaskStatus.ARRIVED
        self.task.save(update_fields=['status', 'updated_at'])

        context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )

        self.assertEqual(context.status_code, 200, context.data)
        actions = {
            action['key']: action for action in context.data['allowed_actions']
        }
        self.assertIn('complete_weighing', actions)
        self.assertEqual(
            actions['complete_weighing']['url'],
            f'/api/weighing/trips/{trip.pk}/complete/',
        )

    def test_historical_task_without_field_package_cannot_complete(self):
        historical_task = TransportTask.objects.create(
            task_no='LOOP-HISTORICAL-NO-PACKAGE',
            project=self.project,
            contract=self.contract,
            origin_site=self.origin,
            destination_site=self.destination,
            vehicle=self.vehicle,
            driver=self.driver,
            status=TransportTaskStatus.ARRIVED,
        )

        response = self.client.post(
            f'/api/logistics/tasks/{historical_task.pk}/complete/',
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn('现场任务包不完整', str(response.data))
        historical_task.refresh_from_db()
        self.assertEqual(historical_task.status, TransportTaskStatus.ARRIVED)
        context = self.client.get(
            f'/api/logistics/tasks/{historical_task.pk}/field-context/',
        )
        self.assertEqual(context.status_code, 200, context.data)
        self.assertTrue(
            any('现场任务包不完整' in blocker for blocker in context.data['blockers']),
            context.data['blockers'],
        )

    def test_linked_unloading_waits_for_arrival_weighing_completion(self):
        self.assign_task()
        self.task.status = TransportTaskStatus.ARRIVED
        self.task.save(update_fields=['status', 'updated_at'])
        notice = ArrivalNotice.objects.get(task=self.task)
        unloading_plan = UnloadingPlan.objects.get(task=self.task)
        notice.send_notification(self.user.username)
        notice.confirm_arrival()
        UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地',
            check_result='pass',
        )

        response = self.client.post(
            f'/api/handling/unloading-plans/{unloading_plan.pk}/start-unloading/',
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn('到达称重', str(response.data))
        unloading_plan.refresh_from_db()
        self.assertEqual(unloading_plan.status, 'planned')

    def test_field_actions_enforce_order_and_complete_the_transport_task(self):
        self.assign_task()
        loading_plan = self.task.loading_plan
        notice = self.task.arrival_notices.get()
        unloading_plan = self.task.unloading_plan
        receipt = self.task.goods_receipt
        weighing_trip = self.task.weighing_trip

        premature_departure = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/depart/',
        )
        self.assertEqual(premature_departure.status_code, 400, premature_departure.data)

        started_loading = self.client.post(
            f'/api/handling/loading-plans/{loading_plan.pk}/start-loading/',
        )
        self.assertEqual(started_loading.status_code, 200, started_loading.data)
        completed_loading = self.client.post(
            f'/api/handling/loading-plans/{loading_plan.pk}/complete-loading/',
            {'actual_weight': '30.000'},
            format='json',
        )
        self.assertEqual(completed_loading.status_code, 200, completed_loading.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.PENDING_DEPART)

        no_departure_weight = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/depart/',
        )
        self.assertEqual(no_departure_weight.status_code, 400, no_departure_weight.data)
        departed_weight = self.client.post(
            f'/api/weighing/trips/{weighing_trip.pk}/weigh-depart/',
            {'weight': '10.000', 'site': self.origin.pk},
            format='json',
        )
        self.assertEqual(departed_weight.status_code, 200, departed_weight.data)
        departed = self.client.post(f'/api/logistics/tasks/{self.task.pk}/depart/')
        self.assertEqual(departed.status_code, 200, departed.data)

        premature_arrival_weight = self.client.post(
            f'/api/weighing/trips/{weighing_trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.destination.pk},
            format='json',
        )
        self.assertEqual(
            premature_arrival_weight.status_code,
            400,
            premature_arrival_weight.data,
        )
        arrived = self.client.post(f'/api/logistics/tasks/{self.task.pk}/arrive/')
        self.assertEqual(arrived.status_code, 200, arrived.data)
        arrival_weight = self.client.post(
            f'/api/weighing/trips/{weighing_trip.pk}/arrive-weigh/',
            {'weight': '30.000', 'site': self.destination.pk},
            format='json',
        )
        self.assertEqual(arrival_weight.status_code, 200, arrival_weight.data)
        weighing_complete = self.client.post(
            f'/api/weighing/trips/{weighing_trip.pk}/complete/',
        )
        self.assertEqual(weighing_complete.status_code, 200, weighing_complete.data)
        context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(context.status_code, 200, context.data)
        self.assertIn('notify_arrival', task_action_keys(context.data['allowed_actions']))
        self.assertNotIn('start_unloading', task_action_keys(context.data['allowed_actions']))

        condition = UnloadingCondition.objects.create(
            notice=notice,
            check_item='卸货场地',
        )
        blocked_unloading = self.client.post(
            f'/api/handling/unloading-plans/{unloading_plan.pk}/start-unloading/',
        )
        self.assertEqual(blocked_unloading.status_code, 400, blocked_unloading.data)
        notified = self.client.post(
            f'/api/handling/arrival-notices/{notice.pk}/notify/',
        )
        self.assertEqual(notified.status_code, 200, notified.data)
        context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertIn('confirm_arrival', task_action_keys(context.data['allowed_actions']))
        confirmed_arrival = self.client.post(
            f'/api/handling/arrival-notices/{notice.pk}/confirm-arrival/',
        )
        self.assertEqual(confirmed_arrival.status_code, 200, confirmed_arrival.data)
        context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertIn('check_unloading', task_action_keys(context.data['allowed_actions']))
        checked = self.client.post(
            f'/api/handling/unloading-conditions/{condition.pk}/check/',
            {'check_result': 'pass'},
            format='json',
        )
        self.assertEqual(checked.status_code, 200, checked.data)
        context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertIn('start_unloading', task_action_keys(context.data['allowed_actions']))
        started_unloading = self.client.post(
            f'/api/handling/unloading-plans/{unloading_plan.pk}/start-unloading/',
        )
        self.assertEqual(started_unloading.status_code, 200, started_unloading.data)

        premature_receipt = self.client.post(
            f'/api/handling/goods-receipts/{receipt.pk}/confirm/',
        )
        self.assertEqual(premature_receipt.status_code, 400, premature_receipt.data)
        completed_unloading = self.client.post(
            f'/api/handling/unloading-plans/{unloading_plan.pk}/complete-unloading/',
            {
                'actual_weight': '20.000',
                'receiver_signer': '收货人',
                'scene_photos': [{'path': 'uploads/test/loop-unloading.jpg'}],
            },
            format='json',
        )
        self.assertEqual(completed_unloading.status_code, 200, completed_unloading.data)
        confirmed_receipt = self.client.post(
            f'/api/handling/goods-receipts/{receipt.pk}/confirm/',
        )
        self.assertEqual(confirmed_receipt.status_code, 200, confirmed_receipt.data)

        self.task.refresh_from_db()
        receipt.refresh_from_db()
        weighing_trip.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.COMPLETED)
        self.assertEqual(receipt.status, 'confirmed')
        self.assertEqual(receipt.actual_weight, Decimal('20.000'))
        self.assertEqual(weighing_trip.status, WeighingStatus.COMPLETED)

        completed_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/workbench/',
        )
        self.assertEqual(completed_context.status_code, 200, completed_context.data)
        for route in completed_context.data['downstream'].values():
            self.assertIn(f'project={self.project.pk}', route)
            self.assertIn(f'train_group={self.train_group.pk}', route)
            self.assertIn(f'task={self.task.pk}', route)

        terminal_patch = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {'remark': '完成后不允许覆盖现场事实'},
            format='json',
        )
        self.assertEqual(terminal_patch.status_code, 400, terminal_patch.data)
        deleted = self.client.delete(f'/api/logistics/tasks/{self.task.pk}/')
        self.assertEqual(deleted.status_code, 405, deleted.data)

    def test_summaries_workbench_and_field_feed_share_filter_context(self):
        self.assign_task()
        self.task.planned_arrival_time = timezone.now() - timedelta(hours=1)
        self.task.save(update_fields=['planned_arrival_time', 'updated_at'])

        endpoints = [
            ('/api/logistics/railway/summary/', self.railway.status),
            ('/api/logistics/requests/summary/', self.vehicle_request.status),
            ('/api/logistics/tasks/summary/', self.task.status),
            ('/api/logistics/tasks/field-summary/', self.task.status),
        ]
        for endpoint, expected_status in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint, {'project': self.project.pk})
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(response.data['total'], 1)
                self.assertEqual(response.data['by_status'][expected_status], 1)
                if endpoint == '/api/logistics/tasks/summary/':
                    self.assertEqual(response.data['overdue_count'], 1)

        overdue = self.client.get(
            '/api/logistics/tasks/',
            {'project': self.project.pk, 'overdue': 'true'},
        )
        self.assertEqual(overdue.status_code, 200, overdue.data)
        self.assertEqual(overdue.data['count'], 1)

        workbench = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/workbench/',
        )
        self.assertEqual(workbench.status_code, 200, workbench.data)
        for field in (
            'task', 'allowed_actions', 'next_step', 'blockers',
            'section_permissions', 'upstream', 'field_evidence',
        ):
            self.assertIn(field, workbench.data)
        self.assertEqual(workbench.data['task']['id'], self.task.pk)
        self.assertNotIn('payment_records', workbench.data)
        self.assertNotIn('certificate_records', workbench.data)
        relations = workbench.data['relations']
        self.assertEqual(relations['source_request']['id'], self.vehicle_request.pk)
        self.assertEqual(relations['arrival_plan']['id'], self.arrival.pk)
        self.assertEqual(relations['railway_plan']['id'], self.railway.pk)
        for relation_name in ('source_request', 'arrival_plan', 'railway_plan'):
            self.assertTrue(
                relations[relation_name]['route'].startswith('/transport/dispatch?'),
                relations[relation_name],
            )
        self.assertIn('tab=requests', relations['source_request']['route'])
        self.assertIn('tab=railway', relations['railway_plan']['route'])
        self.assertIn('tab=arrivals', relations['arrival_plan']['route'])

        self.assertTrue(workbench.data['allowed_actions'])
        first_action = workbench.data['allowed_actions'][0]
        self.assertEqual(first_action['key'], 'start_loading')
        self.assertEqual(first_action['kind'], 'direct')
        self.assertEqual(first_action['method'], 'POST')
        self.assertEqual(
            first_action['url'],
            f'/api/handling/loading-plans/{self.task.loading_plan.pk}/start-loading/',
        )
        self.assertEqual(workbench.data['next_step']['key'], first_action['key'])
        self.assertEqual(workbench.data['next_step']['url'], first_action['url'])
        self.assertEqual(workbench.data['next_step']['stage'], 'pending_loading')

        field_feed = self.client.get(
            '/api/logistics/tasks/field-feed/',
            {'project': self.project.pk, 'page_size': 20},
        )
        self.assertEqual(field_feed.status_code, 200, field_feed.data)
        self.assertEqual(field_feed.data['count'], 1)
        self.assertEqual(len(field_feed.data['results']), 1)
        self.assertIn(self.task.task_no, str(field_feed.data['results'][0]))

        loading_feed = self.client.get(
            '/api/logistics/tasks/field-feed/',
            {'project': self.project.pk, 'stage': 'loading'},
        )
        self.assertEqual(loading_feed.status_code, 200, loading_feed.data)
        self.assertEqual(loading_feed.data['count'], 1)
        receipt_feed = self.client.get(
            '/api/logistics/tasks/field-feed/',
            {'project': self.project.pk, 'stage': 'receipt'},
        )
        self.assertEqual(receipt_feed.status_code, 200, receipt_feed.data)
        self.assertEqual(receipt_feed.data['count'], 0)

        field_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(field_context.status_code, 200, field_context.data)
        for field in (
            'task', 'allowed_actions', 'next_step', 'blockers',
            'section_permissions', 'field_evidence',
        ):
            self.assertIn(field, field_context.data)

        filtered_out = self.client.get(
            '/api/logistics/tasks/summary/',
            {'project': 999999},
        )
        self.assertEqual(filtered_out.status_code, 200, filtered_out.data)
        self.assertEqual(filtered_out.data['total'], 0)

    def test_arrival_plan_filter_and_serializer_expose_source_train_group(self):
        planned_date = timezone.localdate()
        self.arrival.planned_arrival_date = planned_date
        self.arrival.save(update_fields=['planned_arrival_date', 'updated_at'])
        response = self.client.get(
            '/api/logistics/arrival/',
            {
                'project': self.project.pk,
                'train_group': self.train_group.pk,
                'date_from': planned_date.isoformat(),
                'date_to': planned_date.isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 1)
        record = response.data['results'][0]
        self.assertEqual(record['id'], self.arrival.pk)
        self.assertEqual(record['railway_plan'], self.railway.pk)
        self.assertEqual(record['railway_plan_no'], self.railway.plan_no)
        self.assertEqual(record['train_group'], self.train_group.pk)
        self.assertEqual(record['train_group_code'], self.train_group.train_group_code)
        self.assertEqual(record['train_no'], self.train_group.train_no)

        filtered_out = self.client.get(
            '/api/logistics/arrival/',
            {'project': self.project.pk, 'train_group': 999999},
        )
        self.assertEqual(filtered_out.status_code, 200, filtered_out.data)
        self.assertEqual(filtered_out.data['count'], 0)

        outside_date = self.client.get(
            '/api/logistics/arrival/',
            {'date_from': (planned_date + timedelta(days=1)).isoformat()},
        )
        self.assertEqual(outside_date.status_code, 200, outside_date.data)
        self.assertEqual(outside_date.data['count'], 0)

    def test_railway_summary_hides_arrival_metrics_without_arrival_permission(self):
        unrestricted = self.client.get('/api/logistics/railway/summary/')
        self.assertEqual(unrestricted.status_code, 200, unrestricted.data)
        self.assertEqual(unrestricted.data['arrival_total'], 1)

        role = Role.objects.create(
            name='仅铁路计划查看员',
            code='railway_summary_without_arrival',
            permissions=['logistics.view_railwayplan'],
        )
        limited_user = get_user_model().objects.create_user(
            username='railway-summary-without-arrival',
            password='SafeRailwaySummary-2026!',
        )
        profile = UserProfile.objects.create(user=limited_user)
        profile.roles.add(role)
        self.client.force_authenticate(limited_user)

        response = self.client.get('/api/logistics/railway/summary/')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['total'], 1)
        self.assertNotIn('arrival_total', response.data)
        self.assertNotIn('arrival_by_status', response.data)

    def test_workbench_returns_readiness_messages_but_field_context_does_not(self):
        CertificateRecord.objects.create(
            project=self.project,
            cert_type='origin',
            is_required=True,
            status=CertificateStatus.NOT_UPLOADED,
        )
        self.vehicle_request.train_group = None
        self.vehicle_request.requested_trip_count = 0
        self.vehicle_request.pickup_address = '不存在的运输站点'
        self.vehicle_request.save(update_fields=[
            'train_group', 'requested_trip_count', 'pickup_address', 'updated_at',
        ])

        workbench = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/workbench/',
        )

        self.assertEqual(workbench.status_code, 200, workbench.data)
        readiness = workbench.data['readiness']
        blocker_messages = [item['message'] for item in readiness['blockers']]
        warning_messages = [item['message'] for item in readiness['warnings']]
        self.assertFalse(readiness['can_submit'])
        self.assertTrue(any('列车组' in message for message in blocker_messages))
        self.assertTrue(any('趟次' in message for message in blocker_messages))
        self.assertTrue(any('装货地' in message for message in blocker_messages))
        self.assertTrue(any('单证' in message for message in warning_messages))
        self.assertTrue(any('预付款' in message for message in warning_messages))

        field_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(field_context.status_code, 200, field_context.data)
        self.assertNotIn('readiness', field_context.data)
        serialized = str(field_context.data)
        for message in blocker_messages + warning_messages:
            self.assertNotIn(message, serialized)

    def test_exception_feed_combines_sources_filters_paginates_and_enforces_permission(self):
        self.assign_task()
        entered = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/enter-exception/',
            {
                'exception_type': 'delay',
                'description': '运输队列异常',
            },
            format='json',
        )
        self.assertEqual(entered.status_code, 200, entered.data)
        transport_exception = TransportException.objects.get(
            pk=entered.data['exception_id'],
        )
        field_created = self.client.post(
            '/api/handling/exceptions/',
            {
                'task': self.task.pk,
                'project': self.project.pk,
                'exception_type': 'unloading',
                'handling_type': 'unloading',
                'description': '现场队列异常',
                'severity': 'high',
            },
            format='json',
        )
        self.assertEqual(field_created.status_code, 201, field_created.data)
        field_exception = HandlingException.objects.get(pk=field_created.data['id'])

        with CaptureQueriesContext(connection) as exception_queries:
            first_page = self.client.get(
                '/api/logistics/tasks/exception-feed/',
                {
                    'project': self.project.pk,
                    'task': self.task.pk,
                    'status': 'reported',
                    'page_size': 1,
                },
            )
        self.assertEqual(first_page.status_code, 200, first_page.data)
        self.assertLessEqual(
            len(exception_queries),
            4,
            '\n'.join(query['sql'] for query in exception_queries.captured_queries),
        )
        self.assertEqual(first_page.data['count'], 2)
        self.assertEqual(len(first_page.data['results']), 1)
        self.assertIsNotNone(first_page.data['next'])
        second_page = self.client.get(
            '/api/logistics/tasks/exception-feed/',
            {
                'project': self.project.pk,
                'task': self.task.pk,
                'status': 'reported',
                'page_size': 1,
                'page': 2,
            },
        )
        self.assertEqual(second_page.status_code, 200, second_page.data)
        self.assertEqual(second_page.data['count'], 2)
        sources = {
            first_page.data['results'][0]['source'],
            second_page.data['results'][0]['source'],
        }
        self.assertEqual(sources, {'transport', 'field'})
        projected_ids = {
            (first_page.data['results'][0]['source'], first_page.data['results'][0]['id']),
            (second_page.data['results'][0]['source'], second_page.data['results'][0]['id']),
        }
        self.assertEqual(
            projected_ids,
            {
                ('transport', transport_exception.pk),
                ('field', field_exception.pk),
            },
        )

        searched = self.client.get(
            '/api/logistics/tasks/exception-feed/',
            {'search': '运输队列异常'},
        )
        self.assertEqual(searched.status_code, 200, searched.data)
        self.assertEqual(searched.data['count'], 1)
        self.assertEqual(searched.data['results'][0]['source'], 'transport')
        severe = self.client.get(
            '/api/logistics/tasks/exception-feed/',
            {'severity': 'high'},
        )
        self.assertEqual(severe.status_code, 200, severe.data)
        self.assertEqual(severe.data['count'], 1)
        self.assertEqual(severe.data['results'][0]['source'], 'field')
        vehicle_search = self.client.get(
            '/api/logistics/tasks/exception-feed/',
            {'search': self.vehicle.plate_no},
        )
        self.assertEqual(vehicle_search.status_code, 200, vehicle_search.data)
        self.assertEqual(vehicle_search.data['count'], 2)
        direct_vehicle_search = self.client.get(
            '/api/logistics/exceptions/',
            {'search': self.vehicle.plate_no},
        )
        self.assertEqual(
            direct_vehicle_search.status_code,
            200,
            direct_vehicle_search.data,
        )
        self.assertEqual(direct_vehicle_search.data['count'], 1)
        self.assertEqual(
            direct_vehicle_search.data['results'][0]['id'],
            transport_exception.pk,
        )

        role = Role.objects.create(
            name='无异常查看权限任务查询员',
            code='task_without_exception_view',
            permissions=['logistics.view_transporttask'],
        )
        limited_user = get_user_model().objects.create_user(
            username='task-without-exception-view',
            password='SafeTaskNoException-2026!',
        )
        profile = UserProfile.objects.create(user=limited_user)
        profile.roles.add(role)
        self.client.force_authenticate(limited_user)

        forbidden = self.client.get('/api/logistics/tasks/exception-feed/')

        self.assertEqual(forbidden.status_code, 403, forbidden.data)

    def test_field_feed_query_count_is_bounded_for_multiple_tasks(self):
        for index in range(5):
            TransportTask.objects.create(
                task_no=f'LOOP-TASK-QUERY-{index}',
                project=self.project,
                contract=self.contract,
                train_group=self.train_group,
                origin_site=self.origin,
                destination_site=self.destination,
            )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(
                '/api/logistics/tasks/field-feed/',
                {'project': self.project.pk, 'page_size': 20},
            )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 6)
        self.assertLessEqual(
            len(queries),
            10,
            '\n'.join(query['sql'] for query in queries.captured_queries),
        )

    def test_field_context_redacts_finance_documents_photos_and_signatures(self):
        self.assign_task()
        notice = self.task.arrival_notices.get(status='pending')
        condition = UnloadingCondition.objects.create(
            notice=notice,
            check_item='历史卸货条件私有详情',
            check_result='pending',
        )
        unloading = UnloadingPlan.objects.get(task=self.task)
        unloading.scene_photos = [{'path': '/private/field-proof.jpg'}]
        unloading.receiver_signer = '未授权收货签字人'
        unloading.site_signer = '未授权场地签字人'
        unloading.save(update_fields=['scene_photos', 'receiver_signer', 'site_signer'])
        self.task.loading_signer = '未授权装货签字人'
        self.task.unloading_signer = '未授权卸货签字人'
        self.task.save(update_fields=['loading_signer', 'unloading_signer', 'updated_at'])
        TransportException.objects.create(
            exception_no='LOOP-PRIVATE-TRANSPORT-EXCEPTION',
            task=self.task,
            project=self.project,
            exception_type='delay',
            description='未授权运输异常详情',
            reporter='内部运输人员',
        )
        HandlingException.objects.create(
            exception_no='LOOP-PRIVATE-FIELD-EXCEPTION',
            task=self.task,
            project=self.project,
            exception_type='unloading',
            handling_type='unloading',
            description='未授权现场异常详情',
            reporter='内部现场人员',
        )

        role = Role.objects.create(
            name='现场上下文只读员',
            code='field_context_readonly',
            permissions=['logistics.view_transporttask'],
        )
        limited_user = get_user_model().objects.create_user(
            username='field-context-readonly',
            password='SafeFieldContext-2026!',
        )
        profile = UserProfile.objects.create(user=limited_user)
        profile.roles.add(role)
        self.client.force_authenticate(limited_user)

        response = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.data['section_permissions']['documents'])
        self.assertFalse(response.data['section_permissions']['finance'])
        self.assertFalse(response.data['section_permissions']['exceptions'])
        self.assertFalse(response.data['section_permissions']['arrival_notice'])
        self.assertFalse(response.data['section_permissions']['unloading_conditions'])
        self.assertEqual(response.data['allowed_actions'], [])
        self.assertNotIn('readiness', response.data)
        self.assertEqual(response.data['exceptions'], [])
        self.assertNotIn('loading_plan', response.data['records'])
        self.assertNotIn('unloading_plan', response.data['records'])
        self.assertNotIn('weighing_trip', response.data['records'])
        self.assertNotIn('goods_receipt', response.data['records'])
        self.assertNotIn('arrival_notice', response.data['records'])
        self.assertNotIn('unloading_conditions', response.data['records'])
        self.assertNotIn('loading_signer', response.data['task'])
        self.assertNotIn('unloading_signer', response.data['task'])
        serialized = str(response.data)
        self.assertNotIn('/private/field-proof.jpg', serialized)
        self.assertNotIn('未授权收货签字人', serialized)
        self.assertNotIn('未授权运输异常详情', serialized)
        self.assertNotIn('未授权现场异常详情', serialized)

        full_workbench = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/workbench/',
        )
        self.assertEqual(full_workbench.status_code, 200, full_workbench.data)
        self.assertIsNone(full_workbench.data['relations']['project'])
        self.assertIsNone(full_workbench.data['relations']['contract'])
        self.assertIsNone(full_workbench.data['relations']['train_group'])
        self.assertIsNone(full_workbench.data['relations']['source_request'])
        self.assertIsNone(full_workbench.data['relations']['arrival_plan'])
        self.assertIsNone(full_workbench.data['relations']['railway_plan'])
        self.assertEqual(full_workbench.data['readiness']['warnings'], [])
        self.assertNotIn('未找到已完成预付款', str(full_workbench.data))

        arrival_role = Role.objects.create(
            name='仅到站通知现场查看员',
            code='field_arrival_notice_only',
            permissions=[
                'logistics.view_transporttask',
                'handling.view_arrivalnotice',
            ],
        )
        arrival_user = get_user_model().objects.create_user(
            username='field-arrival-notice-only',
            password='SafeFieldArrivalOnly-2026!',
        )
        arrival_profile = UserProfile.objects.create(user=arrival_user)
        arrival_profile.roles.add(arrival_role)
        self.client.force_authenticate(arrival_user)
        arrival_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(arrival_context.status_code, 200, arrival_context.data)
        self.assertTrue(arrival_context.data['section_permissions']['arrival_notice'])
        self.assertFalse(
            arrival_context.data['section_permissions']['unloading_conditions'],
        )
        self.assertEqual(
            arrival_context.data['records']['arrival_notice']['id'],
            notice.pk,
        )
        self.assertNotIn(
            'unloading_conditions',
            arrival_context.data['records'],
        )

        condition_role = Role.objects.create(
            name='仅卸货条件现场查看员',
            code='field_unloading_condition_only',
            permissions=[
                'logistics.view_transporttask',
                'handling.view_unloadingcondition',
            ],
        )
        condition_user = get_user_model().objects.create_user(
            username='field-unloading-condition-only',
            password='SafeFieldConditionOnly-2026!',
        )
        condition_profile = UserProfile.objects.create(user=condition_user)
        condition_profile.roles.add(condition_role)
        self.client.force_authenticate(condition_user)
        condition_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(
            condition_context.status_code,
            200,
            condition_context.data,
        )
        self.assertFalse(
            condition_context.data['section_permissions']['arrival_notice'],
        )
        self.assertTrue(
            condition_context.data['section_permissions']['unloading_conditions'],
        )
        self.assertNotIn('arrival_notice', condition_context.data['records'])
        self.assertEqual(
            condition_context.data['records']['unloading_conditions'][0]['id'],
            condition.pk,
        )

    def test_exception_must_close_before_task_can_resume_original_status(self):
        self.assign_task()
        missing_description = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/enter-exception/',
            {},
            format='json',
        )
        self.assertEqual(
            missing_description.status_code,
            400,
            missing_description.data,
        )
        self.assertIn('description', missing_description.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)
        self.assertFalse(self.task.exceptions.exists())

        entered = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/enter-exception/',
            {
                'exception_type': 'vehicle_breakdown',
                'description': '车辆故障',
                'reporter': 'forged-reporter',
            },
            format='json',
        )
        self.assertEqual(entered.status_code, 200, entered.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.EXCEPTION)
        self.assertEqual(self.task.status_before_exception, TransportTaskStatus.ASSIGNED)
        exception = TransportException.objects.get(pk=entered.data['exception_id'])
        self.assertEqual(exception.description, '车辆故障')
        self.assertEqual(exception.reporter, self.user.username)
        deleted = self.client.delete(
            f'/api/logistics/exceptions/{exception.pk}/',
        )
        self.assertEqual(deleted.status_code, 405, deleted.data)
        self.assertTrue(TransportException.objects.filter(pk=exception.pk).exists())

        field_context = self.client.get(
            f'/api/logistics/tasks/{self.task.pk}/field-context/',
        )
        self.assertEqual(field_context.status_code, 200, field_context.data)
        self.assertTrue(field_context.data['section_permissions']['exceptions'])
        self.assertEqual(len(field_context.data['exceptions']), 1)
        projected_exception = field_context.data['exceptions'][0]
        self.assertEqual(projected_exception['source'], 'transport')
        self.assertEqual(projected_exception['id'], exception.pk)
        self.assertEqual(projected_exception['description'], '车辆故障')
        self.assertEqual(
            set(projected_exception['allowed_actions']),
            {'start', 'resolve', 'close'},
        )

        blocked = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/resume/',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)
        closed = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {
                'status': 'closed',
                'resolution': '车辆已修复并完成安全检查',
                'handler': 'forged-handler',
            },
            format='json',
        )
        self.assertEqual(closed.status_code, 200, closed.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'closed')
        self.assertEqual(exception.handler, self.user.username)

        resumed = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/resume/',
        )
        self.assertEqual(resumed.status_code, 200, resumed.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ASSIGNED)
        self.assertEqual(self.task.status_before_exception, '')
        self.assertEqual(self.task.exception_flag, 'N')

    def test_transport_exception_handle_enforces_forward_only_state_machine(self):
        exception = TransportException.objects.create(
            exception_no='LOOP-EXCEPTION-FORWARD-ONLY',
            task=self.task,
            project=self.project,
            exception_type='delay',
            description='状态机测试',
            reporter='original-reporter',
        )

        handling = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'handling', 'handler': 'forged-handler'},
            format='json',
        )
        self.assertEqual(handling.status_code, 200, handling.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'handling')
        self.assertEqual(exception.handler, self.user.username)

        same_state = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'handling'},
            format='json',
        )
        self.assertEqual(same_state.status_code, 400, same_state.data)
        resolved = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'resolved', 'resolution': '已处理'},
            format='json',
        )
        self.assertEqual(resolved.status_code, 200, resolved.data)

        backwards = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'handling'},
            format='json',
        )
        self.assertEqual(backwards.status_code, 400, backwards.data)
        closed = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'closed', 'resolution': '已复核关闭'},
            format='json',
        )
        self.assertEqual(closed.status_code, 200, closed.data)

        reopened = self.client.post(
            f'/api/logistics/exceptions/{exception.pk}/handle/',
            {'status': 'resolved', 'resolution': '伪造回退'},
            format='json',
        )
        self.assertEqual(reopened.status_code, 400, reopened.data)
        exception.refresh_from_db()
        self.assertEqual(exception.status, 'closed')
        self.assertEqual(exception.resolution, '已复核关闭')

    def test_receipt_dispute_closes_resumes_to_pending_and_can_be_confirmed_again(self):
        self.assign_task()
        loading_plan = self.task.loading_plan
        unloading_plan = self.task.unloading_plan
        receipt = self.task.goods_receipt
        weighing_trip = self.task.weighing_trip

        loading_plan.status = 'completed'
        loading_plan.save(update_fields=['status', 'updated_at'])
        unloading_plan.status = 'completed'
        unloading_plan.save(update_fields=['status', 'updated_at'])
        weighing_trip.status = WeighingStatus.COMPLETED
        weighing_trip.net_weight = Decimal('20.000')
        weighing_trip.save(update_fields=['status', 'net_weight', 'updated_at'])
        self.task.status = TransportTaskStatus.ARRIVED
        self.task.save(update_fields=['status', 'updated_at'])

        disputed = self.client.post(
            f'/api/handling/goods-receipts/{receipt.pk}/dispute/',
            {'reason': '磅单与现场复核数据不一致'},
            format='json',
        )
        self.assertEqual(disputed.status_code, 200, disputed.data)
        receipt.refresh_from_db()
        self.task.refresh_from_db()
        exception = HandlingException.objects.get(
            task=self.task,
            description__contains='磅单与现场复核数据不一致',
        )
        self.assertEqual(receipt.status, 'disputed')
        self.assertEqual(self.task.status, TransportTaskStatus.EXCEPTION)
        self.assertEqual(
            self.task.status_before_exception,
            TransportTaskStatus.ARRIVED,
        )

        summary = self.client.get(
            '/api/logistics/tasks/field-summary/',
            {'project': self.project.pk},
        )
        self.assertEqual(summary.status_code, 200, summary.data)
        self.assertEqual(summary.data['total'], 1)
        self.assertEqual(summary.data['by_stage']['exception'], 1)
        self.assertEqual(summary.data['by_stage']['receipt_disputed'], 1)
        self.assertEqual(summary.data['disputed_count'], 1)
        self.assertEqual(summary.data['exception_count'], 1)
        receipt_feed = self.client.get(
            '/api/logistics/tasks/field-feed/',
            {'project': self.project.pk, 'stage': 'receipt_disputed'},
        )
        self.assertEqual(receipt_feed.status_code, 200, receipt_feed.data)
        self.assertEqual(receipt_feed.data['count'], 1)
        self.assertEqual(
            receipt_feed.data['results'][0]['status_before_exception'],
            TransportTaskStatus.ARRIVED,
        )

        resolved = self.client.post(
            f'/api/handling/exceptions/{exception.pk}/resolve/',
            {'resolution': '已完成磅单与现场记录复核'},
            format='json',
        )
        self.assertEqual(resolved.status_code, 200, resolved.data)
        blocked = self.client.post(
            f'/api/logistics/tasks/{self.task.pk}/resume/',
        )
        self.assertEqual(blocked.status_code, 400, blocked.data)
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
        receipt.refresh_from_db()
        self.assertEqual(self.task.status, TransportTaskStatus.ARRIVED)
        self.assertEqual(receipt.status, 'pending')

        confirmed = self.client.post(
            f'/api/handling/goods-receipts/{receipt.pk}/confirm/',
        )
        self.assertEqual(confirmed.status_code, 200, confirmed.data)
        self.task.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(receipt.status, 'confirmed')
        self.assertEqual(self.task.status, TransportTaskStatus.COMPLETED)

    def test_generated_task_source_fields_are_frozen(self):
        other_train = TrainGroup.objects.create(
            project=self.project,
            train_group_code='LOOP-TRAIN-002',
            train_no='T2',
        )

        response = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {
                'source_request': None,
                'train_group': other_train.pk,
                'transport_mode': 'water',
                'request_sequence': 9,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.source_request, self.vehicle_request)
        self.assertEqual(self.task.train_group, self.train_group)
        self.assertEqual(self.task.transport_mode, 'highway')
        self.assertEqual(self.task.request_sequence, 1)

    def test_anonymous_user_cannot_read_field_collection_endpoints(self):
        self.client.force_authenticate(user=None)

        response = self.client.get('/api/logistics/tasks/field-feed/')

        self.assertEqual(response.status_code, 401, response.data)


class LogisticsIntegrityBoundaryTests(APITestCase):
    def setUp(self):
        supplier = Partner.objects.create(code='INTEGRITY-SUP', name='完整性供应商')
        customer = Partner.objects.create(code='INTEGRITY-CUS', name='完整性客户')
        self.contract = Contract.objects.create(
            contract_no='INTEGRITY-CONTRACT-001',
            contract_type='purchase',
            title='物流完整性合同',
            supplier=supplier,
            customer=customer,
            total_amount=Decimal('100000.00'),
            status='approved',
        )
        self.other_contract = Contract.objects.create(
            contract_no='INTEGRITY-CONTRACT-002',
            contract_type='purchase',
            title='不应被篡改的合同',
            supplier=supplier,
            customer=customer,
            total_amount=Decimal('200000.00'),
            status='approved',
        )
        self.origin = Site.objects.create(name='完整性发站', site_type='origin')
        self.destination = Site.objects.create(name='完整性到站', site_type='destination')
        self.other_site = Site.objects.create(name='不应被篡改的站点', site_type='origin')
        self.project = Project.objects.create(
            project_no='INTEGRITY-PROJECT-001',
            project_name='物流完整性批次',
            purchase_contract=self.contract,
            arrival_station=self.destination,
        )
        self.other_project = Project.objects.create(
            project_no='INTEGRITY-PROJECT-002',
            project_name='不应被篡改的批次',
            purchase_contract=self.other_contract,
            arrival_station=self.other_site,
        )
        self.driver = Driver.objects.create(
            name='完整性司机',
            id_card_no='INTEGRITY-DRIVER-001',
            phone='13800000001',
        )
        self.other_driver = Driver.objects.create(
            name='不应被篡改的司机',
            id_card_no='INTEGRITY-DRIVER-002',
            phone='13800000002',
        )
        self.vehicle = Vehicle.objects.create(
            plate_no='测A20001',
            capacity=Decimal('35.000'),
            driver=self.driver,
        )
        self.other_vehicle = Vehicle.objects.create(
            plate_no='测A20002',
            capacity=Decimal('40.000'),
            driver=self.other_driver,
        )
        self.task = TransportTask.objects.create(
            task_no='INTEGRITY-TASK-001',
            project=self.project,
            contract=self.contract,
            origin_site=self.origin,
            destination_site=self.destination,
            cargo_description='原始铁矿石',
            cargo_weight=Decimal('30.000'),
        )
        permissions = [
            'logistics.view_handlingrecord',
            'logistics.add_handlingrecord',
            'logistics.change_handlingrecord',
            'logistics.delete_handlingrecord',
            'logistics.view_transporttask',
            'logistics.add_transporttask',
            'logistics.change_transporttask',
            'logistics.delete_transporttask',
            'logistics.view_vehiclerequest',
            'logistics.add_vehiclerequest',
            'logistics.change_vehiclerequest',
            'logistics.delete_vehiclerequest',
        ]
        role = Role.objects.create(
            name='物流完整性操作员',
            code='logistics_integrity_operator',
            permissions=permissions,
        )
        self.user = get_user_model().objects.create_user(
            username='logistics-integrity-user',
            password='SafeLogisticsIntegrity-2026!',
        )
        profile = UserProfile.objects.create(user=self.user)
        profile.roles.add(role)
        self.client.force_authenticate(self.user)

    def test_handling_records_require_model_permission(self):
        no_role_user = get_user_model().objects.create_user(
            username='handling-no-role',
            password='SafeHandlingNoRole-2026!',
        )
        self.client.force_authenticate(no_role_user)

        response = self.client.get('/api/logistics/handling/')

        self.assertEqual(response.status_code, 403, response.data)

    def test_handling_record_identity_weight_signature_and_times_are_action_only(self):
        forged = self.client.post(
            '/api/logistics/handling/',
            {
                'task': self.task.pk,
                'handling_type': 'loading',
                'site': self.origin.pk,
                'operator_name': '伪造操作人',
                'weight': '999.000',
                'signer_name': '伪造签字人',
                'signed_at': '2020-01-01T00:00:00+08:00',
            },
            format='json',
        )
        self.assertEqual(forged.status_code, 400, forged.data)
        self.assertFalse(HandlingRecord.objects.exists())

        created = self.client.post(
            '/api/logistics/handling/',
            {
                'task': self.task.pk,
                'handling_type': 'loading',
                'site': self.origin.pk,
                'cargo_details': '铁矿石装车',
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        record = HandlingRecord.objects.get(pk=created.data['id'])
        self.assertEqual(record.operator_name, self.user.username)
        self.assertIsNone(record.weight)
        self.assertIsNone(record.start_at)

        generic_patch = self.client.patch(
            f'/api/logistics/handling/{record.pk}/',
            {
                'weight': '800.000',
                'operator_name': '伪造操作人',
                'start_at': '2020-01-01T00:00:00+08:00',
            },
            format='json',
        )
        self.assertEqual(generic_patch.status_code, 400, generic_patch.data)

        started = self.client.post(f'/api/logistics/handling/{record.pk}/start/', {}, format='json')
        self.assertEqual(started.status_code, 200, started.data)
        record.refresh_from_db()
        self.assertIsNotNone(record.start_at)
        self.assertEqual(record.operator_name, self.user.username)

        forged_completion_time = self.client.post(
            f'/api/logistics/handling/{record.pk}/complete/',
            {'weight': '30.000', 'finished_at': '2020-01-01T00:00:00+08:00'},
            format='json',
        )
        self.assertEqual(forged_completion_time.status_code, 400, forged_completion_time.data)

        completed = self.client.post(
            f'/api/logistics/handling/{record.pk}/complete/',
            {'quantity': '30.000', 'weight': '29.800', 'has_exception': False},
            format='json',
        )
        self.assertEqual(completed.status_code, 200, completed.data)
        record.refresh_from_db()
        self.assertEqual(record.weight, Decimal('29.800'))
        self.assertEqual(record.supervisor_name, self.user.username)
        self.assertIsNotNone(record.finished_at)

        forged_signature = self.client.post(
            f'/api/logistics/handling/{record.pk}/sign/',
            {'signer_name': '伪造签字人'},
            format='json',
        )
        self.assertEqual(forged_signature.status_code, 400, forged_signature.data)

        signed = self.client.post(f'/api/logistics/handling/{record.pk}/sign/', {}, format='json')
        self.assertEqual(signed.status_code, 200, signed.data)
        record.refresh_from_db()
        self.assertEqual(record.signer_name, self.user.username)
        self.assertIsNotNone(record.signed_at)

        after_start_patch = self.client.patch(
            f'/api/logistics/handling/{record.pk}/',
            {'cargo_details': '覆盖履约证据'},
            format='json',
        )
        self.assertEqual(after_start_patch.status_code, 400, after_start_patch.data)
        deleted = self.client.delete(f'/api/logistics/handling/{record.pk}/')
        self.assertEqual(deleted.status_code, 405, deleted.data)
        self.assertTrue(HandlingRecord.objects.filter(pk=record.pk).exists())

    def test_transport_task_allows_pending_assignment_only_then_locks_core_fields(self):
        pending_update = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {
                'vehicle': self.vehicle.pk,
                'driver': self.driver.pk,
                'load_place': '待分配装货区',
                'unload_place': '待分配卸货区',
                'remark': '待分配阶段调整',
            },
            format='json',
        )
        self.assertEqual(pending_update.status_code, 200, pending_update.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.vehicle, self.vehicle)
        self.assertEqual(self.task.driver, self.driver)
        self.assertEqual(self.task.load_place, '待分配装货区')
        self.assertEqual(self.task.unload_place, '待分配卸货区')

        pending_core_update = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {
                'project': self.other_project.pk,
                'contract': self.other_contract.pk,
                'origin_site': self.other_site.pk,
                'destination_site': self.other_site.pk,
                'cargo_description': '待分配阶段也不得篡改货物',
                'cargo_weight': '998.000',
                'cargo_quantity': '998.000',
            },
            format='json',
        )
        self.assertEqual(pending_core_update.status_code, 400, pending_core_update.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.project, self.project)
        self.assertEqual(self.task.contract, self.contract)
        self.assertEqual(self.task.origin_site, self.origin)
        self.assertEqual(self.task.destination_site, self.destination)
        self.assertEqual(self.task.cargo_description, '原始铁矿石')
        self.assertEqual(self.task.cargo_weight, Decimal('30.000'))

        assigned = self.client.post(f'/api/logistics/tasks/{self.task.pk}/assign/')
        self.assertEqual(assigned.status_code, 200, assigned.data)
        blocked_update = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {
                'project': self.other_project.pk,
                'contract': self.other_contract.pk,
                'origin_site': self.other_site.pk,
                'destination_site': self.other_site.pk,
                'vehicle': self.other_vehicle.pk,
                'driver': self.other_driver.pk,
                'cargo_description': '篡改货物',
                'cargo_weight': '999.000',
            },
            format='json',
        )
        self.assertEqual(blocked_update.status_code, 400, blocked_update.data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.project, self.project)
        self.assertEqual(self.task.contract, self.contract)
        self.assertEqual(self.task.origin_site, self.origin)
        self.assertEqual(self.task.destination_site, self.destination)
        self.assertEqual(self.task.vehicle, self.vehicle)
        self.assertEqual(self.task.driver, self.driver)
        self.assertEqual(self.task.cargo_description, '原始铁矿石')
        self.assertEqual(self.task.cargo_weight, Decimal('30.000'))

        remark_update = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {'remark': '执行阶段只允许补充备注'},
            format='json',
        )
        self.assertEqual(remark_update.status_code, 200, remark_update.data)

        cancelled = self.client.post(f'/api/logistics/tasks/{self.task.pk}/cancel/')
        self.assertEqual(cancelled.status_code, 200, cancelled.data)
        terminal_patch = self.client.patch(
            f'/api/logistics/tasks/{self.task.pk}/',
            {'remark': '完成后覆盖备注'},
            format='json',
        )
        self.assertEqual(terminal_patch.status_code, 400, terminal_patch.data)
        deleted = self.client.delete(f'/api/logistics/tasks/{self.task.pk}/')
        self.assertEqual(deleted.status_code, 405, deleted.data)

    def test_transport_documents_reject_contract_from_another_project(self):
        request_response = self.client.post(
            '/api/logistics/requests/',
            {
                'project': self.project.pk,
                'contract': self.other_contract.pk,
                'request_type': 'highway',
                'requested_trip_count': 1,
                'cargo_description': '不应串批次的请车申请',
                'pickup_address': '发货地',
                'delivery_address': '收货地',
            },
            format='json',
        )
        self.assertEqual(request_response.status_code, 400, request_response.data)
        self.assertIn('contract', request_response.data)

        task_response = self.client.post(
            '/api/logistics/tasks/',
            {
                'task_no': 'INTEGRITY-TASK-CROSS-CONTRACT',
                'project': self.project.pk,
                'contract': self.other_contract.pk,
                'origin_site': self.origin.pk,
                'destination_site': self.destination.pk,
            },
            format='json',
        )
        self.assertEqual(task_response.status_code, 400, task_response.data)
        self.assertIn('contract', task_response.data)

    def test_vehicle_request_is_editable_only_as_draft_and_generated_link_is_preserved(self):
        vehicle_request = VehicleRequest.objects.create(
            request_no='INTEGRITY-REQUEST-001',
            project=self.project,
            contract=self.contract,
            cargo_description='原始请车货物',
            cargo_weight=Decimal('30.000'),
            pickup_address='原始装货地',
            delivery_address='原始卸货地',
        )
        draft_update = self.client.patch(
            f'/api/logistics/requests/{vehicle_request.pk}/',
            {'cargo_weight': '31.000', 'remark': '草稿阶段可修改'},
            format='json',
        )
        self.assertEqual(draft_update.status_code, 200, draft_update.data)

        generic_status_update = self.client.patch(
            f'/api/logistics/requests/{vehicle_request.pk}/',
            {'status': 'task_generated'},
            format='json',
        )
        self.assertEqual(generic_status_update.status_code, 400, generic_status_update.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.status, 'draft')

        vehicle_request.status = 'task_generated'
        vehicle_request.save(update_fields=['status', 'updated_at'])

        blocked_update = self.client.patch(
            f'/api/logistics/requests/{vehicle_request.pk}/',
            {
                'project': self.other_project.pk,
                'contract': self.other_contract.pk,
                'cargo_description': '篡改请车货物',
                'cargo_weight': '999.000',
                'pickup_address': '篡改装货地',
                'delivery_address': '篡改卸货地',
            },
            format='json',
        )
        self.assertEqual(blocked_update.status_code, 400, blocked_update.data)
        vehicle_request.refresh_from_db()
        self.assertEqual(vehicle_request.project, self.project)
        self.assertEqual(vehicle_request.contract, self.contract)
        self.assertEqual(vehicle_request.cargo_description, '原始请车货物')
        self.assertEqual(vehicle_request.cargo_weight, Decimal('31.000'))
        self.assertEqual(vehicle_request.pickup_address, '原始装货地')
        self.assertEqual(vehicle_request.delivery_address, '原始卸货地')

        deleted = self.client.delete(f'/api/logistics/requests/{vehicle_request.pk}/')
        self.assertEqual(deleted.status_code, 400, deleted.data)
        self.assertTrue(VehicleRequest.objects.filter(pk=vehicle_request.pk).exists())
