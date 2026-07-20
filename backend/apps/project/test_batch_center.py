from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.logistics.models import RailwayPlan
from apps.partner.models import Partner

from .models import (
    Project,
    ProjectContract,
    ProjectException,
    ProjectStatus,
    TradeChain,
    TradeChainContract,
    TrainGroup,
)


class BatchCenterClosedLoopTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='batch-center-admin',
            email='batch-center@example.com',
            password='SafeBatchPass-2026!',
        )
        self.client.force_authenticate(self.user)
        self.supplier = Partner.objects.create(code='BC-SUP', name='批次中心供应商')
        self.customer = Partner.objects.create(code='BC-CUS', name='批次中心客户')
        self.purchase = Contract.objects.create(
            contract_no='BC-PO-001', contract_type='purchase', title='批次中心采购合同',
            supplier=self.supplier, customer=self.customer, status='approved',
        )
        self.sale = Contract.objects.create(
            contract_no='BC-SO-001', contract_type='sales', title='批次中心销售合同',
            supplier=self.supplier, customer=self.customer, status='draft',
        )
        self.chain = TradeChain.objects.create(
            chain_no='BC-CHAIN-001', name='批次中心交易链', planned_qty=Decimal('6500.000'),
        )
        for sequence, contract in enumerate((self.purchase, self.sale), start=1):
            TradeChainContract.objects.create(
                trade_chain=self.chain,
                contract=contract,
                role='purchase' if contract == self.purchase else 'sales',
                sequence=sequence,
            )

    def create_payload(self, project_no='BC-BATCH-001', train_count=2):
        return {
            'project_no': project_no,
            'project_name': f'{project_no} 多合同批次',
            'trade_chain': self.chain.id,
            'contract_bindings': [
                {
                    'contract': self.purchase.id,
                    'role': 'purchase',
                    'planned_qty': '6500.000',
                    'is_primary': True,
                },
                {
                    'contract': self.sale.id,
                    'role': 'sales',
                    'planned_qty': '6500.000',
                    'is_primary': True,
                },
            ],
            'train_plans': [
                {'train_no': f'L{index:02d}', 'planned_qty': '3250.000'}
                for index in range(1, train_count + 1)
            ],
        }

    def test_atomic_create_supports_multiple_contracts_and_configurable_trains(self):
        response = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        project = Project.objects.get(project_no='BC-BATCH-001')
        self.assertEqual(project.contract_links.count(), 2)
        self.assertEqual(project.train_groups.count(), 2)
        self.assertEqual(project.train_group_count, 2)
        self.assertEqual(
            list(project.train_groups.values_list('train_group_code', flat=True)),
            ['BC-BATCH-001-T01', 'BC-BATCH-001-T02'],
        )
        self.assertEqual(project.purchase_contract, self.purchase)
        self.assertIsNone(project.sale_contract)

    def test_invalid_nested_structure_rolls_back_the_project(self):
        payload = self.create_payload(project_no='BC-BATCH-ROLLBACK')
        payload['contract_bindings'].append(dict(payload['contract_bindings'][0]))

        response = self.client.post('/api/project/projects/', payload, format='json')

        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Project.objects.filter(project_no='BC-BATCH-ROLLBACK').exists())
        self.assertFalse(TrainGroup.objects.filter(project__project_no='BC-BATCH-ROLLBACK').exists())

    def test_draft_revise_replaces_structure_and_started_project_freezes_it(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )
        project_id = created.data['id']
        revised = self.create_payload(train_count=4)
        revised['project_name'] = '修订后的批次'

        response = self.client.post(
            f'/api/project/projects/{project_id}/revise/', revised, format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        project = Project.objects.get(pk=project_id)
        self.assertEqual(project.project_name, '修订后的批次')
        self.assertEqual(project.train_groups.count(), 4)

        self.sale.status = 'approved'
        self.sale.save(update_fields=['status', 'updated_at'])
        submitted = self.client.post(
            f'/api/project/projects/{project_id}/actions/submit-doc/', {}, format='json',
        )
        self.assertEqual(submitted.status_code, 200, submitted.data)
        frozen = self.client.post(
            f'/api/project/projects/{project_id}/revise/',
            {'project_name': '不应成功'},
            format='json',
        )
        self.assertEqual(frozen.status_code, 400, frozen.data)

    def test_submit_failure_keeps_draft_and_returns_field_errors(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )

        submitted = self.client.post(
            f"/api/project/projects/{created.data['id']}/actions/submit-doc/",
            {}, format='json',
        )

        self.assertEqual(submitted.status_code, 400, submitted.data)
        self.assertIn('contract_bindings', submitted.data)
        self.assertEqual(Project.objects.get(pk=created.data['id']).status, ProjectStatus.DRAFT)

    def test_generic_patch_cannot_change_core_facts_or_nested_structure(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )
        project_id = created.data['id']

        response = self.client.patch(
            f'/api/project/projects/{project_id}/',
            {
                'status': 'archived',
                'actual_qty': '9999.000',
                'trade_chain': None,
                'contract_bindings': [],
                'remark': '只允许这个字段更新',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        project = Project.objects.get(pk=project_id)
        self.assertEqual(project.status, ProjectStatus.DRAFT)
        self.assertIsNone(project.actual_qty)
        self.assertEqual(project.trade_chain, self.chain)
        self.assertEqual(project.contract_links.count(), 2)
        self.assertEqual(project.remark, '只允许这个字段更新')

    def test_train_structure_is_locked_when_downstream_relation_exists(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )
        train = TrainGroup.objects.filter(project_id=created.data['id']).first()
        RailwayPlan.objects.create(
            plan_no='BC-RAIL-LOCK', project=train.project, train_group=train,
            origin_station='始发站', destination_station='到站',
        )

        update = self.client.patch(
            f'/api/project/train-groups/{train.id}/',
            {'planned_qty': '3000.000'}, format='json',
        )
        deleted = self.client.delete(f'/api/project/train-groups/{train.id}/')

        self.assertEqual(update.status_code, 400, update.data)
        self.assertEqual(deleted.status_code, 400, deleted.data)
        train.refresh_from_db()
        self.assertEqual(train.planned_qty, Decimal('3250.000'))

    def test_list_filters_use_server_projection_without_full_history_payload(self):
        first = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )
        self.client.post(
            '/api/project/projects/',
            self.create_payload(project_no='OTHER-BATCH-002', train_count=1),
            format='json',
        )
        ProjectException.objects.create(
            project_id=first.data['id'], exception_no='BC-EX-LIST',
            exception_type='transport', description='列表筛选异常',
        )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get('/api/project/projects/', {
                'search': 'BC-BATCH-001', 'contract': self.purchase.id,
                'trade_chain': self.chain.id, 'has_exception': 'true',
            })

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], 1)
        row = response.data['results'][0]
        self.assertEqual(row['project_no'], 'BC-BATCH-001')
        self.assertEqual(len(row['stages']), 9)
        self.assertNotIn('exceptions', row)
        self.assertLessEqual(len(queries), 40)

    def test_projection_has_manual_states_without_fixed_train_or_money_rules(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(train_count=1), format='json',
        )
        response = self.client.get(
            f"/api/project/projects/{created.data['id']}/workbench/",
        )

        self.assertEqual(response.status_code, 200, response.data)
        stages = {item['key']: item for item in response.data['stages']}
        self.assertEqual(stages['funds']['state'], 'manual_confirm')
        self.assertEqual(stages['railway']['metrics']['train_groups'], 1)
        self.assertNotIn('train_groups_incomplete', {
            item['code'] for item in response.data['blockers']
        })

    def test_exception_is_audit_fact_and_timeline_is_paginated(self):
        created = self.client.post(
            '/api/project/projects/', self.create_payload(), format='json',
        )
        project_id = created.data['id']
        exception = self.client.post('/api/project/exceptions/', {
            'project': project_id,
            'exception_no': 'BC-EX-AUDIT',
            'exception_type': 'quality',
            'severity': 'high',
            'description': '不能删除的异常',
        }, format='json')

        deleted = self.client.delete(
            f"/api/project/exceptions/{exception.data['id']}/",
        )
        missing_resolution = self.client.post(
            f"/api/project/exceptions/{exception.data['id']}/handle/",
            {'status': 'closed'}, format='json',
        )
        handled = self.client.post(
            f"/api/project/exceptions/{exception.data['id']}/handle/",
            {'status': 'closed', 'resolution': '已核对并关闭'}, format='json',
        )
        timeline = self.client.get(
            f'/api/project/projects/{project_id}/timeline/', {'page': 1, 'page_size': 1},
        )

        self.assertEqual(deleted.status_code, 405, deleted.data)
        self.assertEqual(missing_resolution.status_code, 400, missing_resolution.data)
        self.assertEqual(handled.data['record']['handler'], self.user.username)
        self.assertEqual(timeline.status_code, 200, timeline.data)
        self.assertEqual(len(timeline.data['results']), 1)
        self.assertGreaterEqual(timeline.data['count'], 2)
        self.assertIn('source_type', timeline.data['results'][0])
