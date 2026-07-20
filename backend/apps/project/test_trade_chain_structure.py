from decimal import Decimal
from importlib import import_module

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from apps.contract.models import Contract, ContractPaymentStage
from apps.logistics.models import RailwayPlan
from apps.partner.models import Partner
from apps.payment.models import ContractFinalSettlement, FinalSettlement, PaymentRequest
from apps.payment.views import PaymentRequestSerializer
from apps.project.models import (
    Project,
    ProjectContract,
    TradeChain,
    TradeChainContract,
    TrainGroup,
)
from apps.quality.models import InspectionRequest


class ThreeTrainTradeChainStructureTests(APITestCase):
    """可重复的 9000 吨结构验收样例，不承诺 D01-D15 财务口径。"""

    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='trade-chain-structure-admin',
            email='trade-chain-structure@example.com',
            password='safe-test-password',
        )
        self.client.force_authenticate(self.user)

        parties = [
            Partner.objects.create(code=f'TC-P{i}', name=f'交易主体{i}')
            for i in range(4)
        ]
        self.contracts = []
        contract_types = ['purchase', 'sales', 'sales']
        for index, contract_type in enumerate(contract_types, start=1):
            self.contracts.append(Contract.objects.create(
                contract_no=f'TC-C0{index}',
                contract_type=contract_type,
                title=f'9000吨贸易链第{index}段合同',
                supplier=parties[index - 1],
                customer=parties[index],
                contract_qty=Decimal('9000.000'),
                total_amount=Decimal(str(index * 1000000)),
                status='approved',
            ))

        self.trade_chain = TradeChain.objects.create(
            chain_no='TC-9000-THREE-TRAIN',
            name='9000吨三合同三列车结构验收链',
            planned_qty=Decimal('9000.000'),
            status='active',
            remark='仅用于验证对象层级；财务、质检和税额公式仍待业务确认。',
        )
        for index, contract in enumerate(self.contracts, start=1):
            TradeChainContract.objects.create(
                trade_chain=self.trade_chain,
                contract=contract,
                role='purchase' if index == 1 else 'sales',
                sequence=index,
            )

        self.project = Project.objects.create(
            project_no='TC-BATCH-9000',
            project_name='9000吨三列车验收批次',
            trade_chain=self.trade_chain,
            purchase_contract=self.contracts[0],
            sale_contract=self.contracts[1],
            is_three_train_batch=True,
            train_group_count=3,
        )
        for index, contract in enumerate(self.contracts, start=1):
            ProjectContract.objects.create(
                project=self.project,
                contract=contract,
                role='purchase' if index == 1 else 'sales',
                planned_qty=Decimal('9000.000'),
                planned_amount=contract.total_amount,
                is_primary=index < 3,
            )

        self.train_groups = []
        self.payment_requests = []
        self.final_settlements = []
        for index in range(1, 4):
            train_group = TrainGroup.objects.create(
                project=self.project,
                train_group_code=f'TC-TRAIN-{index}',
                train_no=str(index),
                planned_qty=Decimal('3000.000'),
            )
            self.train_groups.append(train_group)
            RailwayPlan.objects.create(
                plan_no=f'TC-RAIL-{index}',
                project=self.project,
                train_group=train_group,
                contract=self.contracts[0],
                origin_station='老挝装车站',
                destination_station='国内到站',
            )
            InspectionRequest.objects.create(
                request_no=f'TC-QC-{index}',
                project=self.project,
                train_group=train_group,
                sample_count=1,
                sample_description=f'第{index}列代表样',
            )

            contract = self.contracts[index - 1]
            stage = ContractPaymentStage.objects.create(
                contract=contract,
                stage_name='结构验收阶段（非业务确认）',
                stage_order=1,
                ratio=Decimal('80.00'),
            )
            self.payment_requests.append(PaymentRequest.objects.create(
                request_no=f'TC-PAY-{index}',
                project=self.project,
                contract=contract,
                payment_stage=stage,
                partner=contract.supplier,
                payment_type='prepay',
                ratio=Decimal('80.00'),
                amount=Decimal(str(index * 800000)),
            ))
            self.final_settlements.append(ContractFinalSettlement.objects.create(
                settlement_no=f'TC-FINAL-{index}',
                project=self.project,
                contract=contract,
                contract_amount=contract.total_amount,
                final_amount=Decimal(str(index * 200000)),
                remark='人工模拟金额，仅验证分合同存储，不代表 D04-D08 已确认。',
            ))

    @staticmethod
    def results(response):
        return response.data.get('results', response.data)

    def test_three_contracts_three_trains_and_settlements_remain_distinct(self):
        self.assertEqual(self.trade_chain.contract_links.count(), 3)
        self.assertEqual(self.project.contract_links.count(), 3)
        self.assertEqual(
            sum(item.planned_qty for item in self.train_groups),
            Decimal('9000.000'),
        )
        self.assertEqual(
            set(RailwayPlan.objects.values_list('train_group_id', flat=True)),
            {item.pk for item in self.train_groups},
        )
        self.assertEqual(
            set(InspectionRequest.objects.values_list('train_group_id', flat=True)),
            {item.pk for item in self.train_groups},
        )
        self.assertEqual(
            {
                (item.contract_id, item.payment_stage.contract_id)
                for item in self.payment_requests
            },
            {(contract.pk, contract.pk) for contract in self.contracts},
        )
        self.assertEqual(
            set(ContractFinalSettlement.objects.filter(project=self.project).values_list(
                'contract_id', flat=True,
            )),
            {contract.pk for contract in self.contracts},
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ContractFinalSettlement.objects.create(
                    settlement_no='TC-FINAL-DUPLICATE',
                    project=self.project,
                    contract=self.contracts[0],
                    contract_amount=Decimal('1.00'),
                )

    def test_relation_filters_and_nested_serializers_expose_exact_scope(self):
        project_response = self.client.get(
            f'/api/project/projects/{self.project.pk}/',
        )
        self.assertEqual(project_response.status_code, 200, project_response.data)
        self.assertEqual(project_response.data['trade_chain_no'], self.trade_chain.chain_no)
        self.assertEqual(len(project_response.data['contract_links']), 3)

        for train_group in self.train_groups:
            railway_response = self.client.get(
                '/api/logistics/railway/', {'train_group': train_group.pk},
            )
            inspection_response = self.client.get(
                '/api/quality/requests/', {'train_group': train_group.pk},
            )
            self.assertEqual(railway_response.status_code, 200, railway_response.data)
            self.assertEqual(inspection_response.status_code, 200, inspection_response.data)
            self.assertEqual(len(self.results(railway_response)), 1)
            self.assertEqual(len(self.results(inspection_response)), 1)
            self.assertEqual(
                self.results(railway_response)[0]['train_group'], train_group.pk,
            )
            self.assertEqual(
                self.results(inspection_response)[0]['train_group'], train_group.pk,
            )

        settlements_response = self.client.get(
            '/api/payment/contract-settlements/', {'project': self.project.pk},
        )
        self.assertEqual(settlements_response.status_code, 200, settlements_response.data)
        self.assertEqual(
            {item['contract'] for item in self.results(settlements_response)},
            {contract.pk for contract in self.contracts},
        )

    def test_payment_stage_from_another_contract_is_rejected(self):
        serializer = PaymentRequestSerializer(data={
            'project': self.project.pk,
            'contract': self.contracts[1].pk,
            'payment_stage': self.payment_requests[0].payment_stage_id,
            'partner': self.contracts[1].supplier_id,
            'payment_type': 'prepay',
            'amount': '1.00',
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn('payment_stage', serializer.errors)


class LegacyRelationBackfillTests(APITestCase):
    def test_legacy_project_payment_and_settlement_are_copied_without_deletion(self):
        supplier = Partner.objects.create(code='LEGACY-SUP', name='历史供应商')
        customer = Partner.objects.create(code='LEGACY-CUS', name='历史客户')
        purchase_contract = Contract.objects.create(
            contract_no='LEGACY-PO',
            contract_type='purchase',
            title='历史采购合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        sale_contract = Contract.objects.create(
            contract_no='LEGACY-SO',
            contract_type='sales',
            title='历史销售合同',
            supplier=supplier,
            customer=customer,
            status='approved',
        )
        project = Project.objects.create(
            project_no='LEGACY-BATCH',
            project_name='历史批次',
            purchase_contract=purchase_contract,
            sale_contract=sale_contract,
        )
        payment_request = PaymentRequest.objects.create(
            request_no='LEGACY-PAY',
            project=project,
            partner=supplier,
            amount=Decimal('80.00'),
        )
        legacy_settlement = FinalSettlement.objects.create(
            settlement_no='LEGACY-FINAL',
            project=project,
            contract_amount=Decimal('100.00'),
            final_amount=Decimal('20.00'),
        )

        project_migration = import_module(
            'apps.project.migrations.0012_trade_chain_and_project_contracts',
        )
        payment_migration = import_module(
            'apps.payment.migrations.0004_contract_stage_and_per_contract_final_settlement',
        )
        project_migration.backfill_legacy_contract_links(django_apps, None)
        payment_migration.backfill_contract_relations(django_apps, None)

        project.refresh_from_db()
        payment_request.refresh_from_db()
        self.assertEqual(project.trade_chain.chain_no, f'LEGACY-PROJECT-{project.pk}')
        self.assertEqual(
            set(project.contract_links.values_list('contract_id', flat=True)),
            {purchase_contract.pk, sale_contract.pk},
        )
        self.assertEqual(payment_request.contract_id, purchase_contract.pk)
        copied = ContractFinalSettlement.objects.get(
            project=project,
            contract=purchase_contract,
        )
        self.assertEqual(copied.final_amount, legacy_settlement.final_amount)
        self.assertTrue(FinalSettlement.objects.filter(pk=legacy_settlement.pk).exists())
