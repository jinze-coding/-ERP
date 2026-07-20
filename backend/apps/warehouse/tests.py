from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.contract.models import Contract
from apps.partner.models import Partner
from apps.project.models import Project
from apps.system.models import Role, UserProfile

from .models import (
    InTransitInventory,
    InventoryAdjustment,
    PhysicalInventory,
    QualityPendingInventory,
    VirtualWarehouse,
    Warehouse,
)


class InventoryActionApiTests(APITestCase):
    permissions = [
        'warehouse.view_physicalinventory', 'warehouse.add_physicalinventory',
        'warehouse.change_physicalinventory', 'warehouse.view_virtualwarehouse',
        'warehouse.change_virtualwarehouse', 'warehouse.view_virtualtophysicaltransfer',
        'warehouse.add_virtualtophysicaltransfer', 'warehouse.change_virtualtophysicaltransfer',
        'warehouse.view_inventoryadjustment',
        'warehouse.add_inventoryadjustment', 'warehouse.change_inventoryadjustment',
        'warehouse.view_qualitypendinginventory', 'warehouse.change_qualitypendinginventory',
        'warehouse.view_intransitinventory', 'warehouse.change_intransitinventory',
        'warehouse.delete_virtualwarehouse', 'warehouse.delete_intransitinventory',
        'warehouse.delete_qualitypendinginventory', 'warehouse.delete_physicalinventory',
        'warehouse.delete_inventoryadjustment',
        'warehouse.view_warehouse', 'warehouse.delete_warehouse',
    ]

    def setUp(self):
        role = Role.objects.create(name='库存动作测试', code='inventory_action_test', permissions=self.permissions)
        self.operator = get_user_model().objects.create_user('inventory-operator', password='InventoryPass-2026!')
        operator_profile = UserProfile.objects.create(user=self.operator)
        operator_profile.roles.add(role)
        self.approver = get_user_model().objects.create_user('inventory-approver', password='ApprovePass-2026!')
        approver_profile = UserProfile.objects.create(user=self.approver)
        approver_profile.roles.add(role)

        supplier = Partner.objects.create(code='INV-SUP', name='库存测试供应商')
        customer = Partner.objects.create(code='INV-BUY', name='库存测试客户')
        contract = Contract.objects.create(
            contract_no='INV-PO-001',
            contract_type='purchase',
            title='库存动作测试合同',
            supplier=supplier,
            customer=customer,
            unit_price=Decimal('500.00'),
        )
        self.project = Project.objects.create(
            project_no='INV-BATCH-001',
            project_name='库存动作测试批次',
            purchase_contract=contract,
        )
        self.warehouse = Warehouse.objects.create(name='库存测试仓')
        self.other_project = Project.objects.create(
            project_no='INV-BATCH-002',
            project_name='库存改绑测试批次',
            purchase_contract=contract,
        )
        self.other_warehouse = Warehouse.objects.create(name='库存改绑测试仓')
        self.physical = PhysicalInventory.objects.create(
            project=self.project,
            warehouse=self.warehouse,
            product_name='铁矿石',
            quantity=Decimal('100.000'),
            unit_price=Decimal('500.00'),
        )
        self.client.force_authenticate(self.operator)

    def test_inventory_ownership_and_adjustment_target_cannot_be_rebound(self):
        virtual = VirtualWarehouse.objects.create(
            project=self.project,
            product_name='虚拟库铁矿石',
            quantity=Decimal('10.000'),
            warehouse_name='原虚拟仓',
        )
        in_transit = InTransitInventory.objects.create(
            project=self.project,
            product_name='在途铁矿石',
            quantity=Decimal('20.000'),
        )
        quality_pending = QualityPendingInventory.objects.create(
            project=self.project,
            product_name='待检铁矿石',
            quantity=Decimal('30.000'),
            warehouse_name='原待检仓',
        )
        other_target = PhysicalInventory.objects.create(
            project=self.other_project,
            warehouse=self.other_warehouse,
            product_name='其他铁矿石',
            quantity=Decimal('40.000'),
        )
        adjustment = InventoryAdjustment.objects.create(
            adjustment_no='ADJ-REBIND-001',
            target_id=self.physical.pk,
            project=self.project,
            product_name=self.physical.product_name,
            inventory_type='physical',
            adjustment_type='increase',
            before_quantity=self.physical.quantity,
            adjustment_quantity=Decimal('1.000'),
            after_quantity=self.physical.quantity + Decimal('1.000'),
            reason='改绑边界测试',
            operator=self.operator.username,
        )

        cases = [
            (
                'virtual', virtual,
                {
                    'project': self.other_project.pk,
                    'product_name': '被改绑的虚拟库货品',
                    'warehouse_name': '被改绑的虚拟仓',
                },
                [('project', 'project_id'), ('product_name', 'product_name'), ('warehouse_name', 'warehouse_name')],
            ),
            (
                'in-transit', in_transit,
                {'project': self.other_project.pk, 'product_name': '被改绑的在途货品'},
                [('project', 'project_id'), ('product_name', 'product_name')],
            ),
            (
                'quality-pending', quality_pending,
                {
                    'project': self.other_project.pk,
                    'product_name': '被改绑的待检货品',
                    'warehouse_name': '被改绑的待检仓',
                },
                [('project', 'project_id'), ('product_name', 'product_name'), ('warehouse_name', 'warehouse_name')],
            ),
            (
                'physical', self.physical,
                {
                    'project': self.other_project.pk,
                    'warehouse': self.other_warehouse.pk,
                    'product_name': '被改绑的实物库货品',
                },
                [('project', 'project_id'), ('warehouse', 'warehouse_id'), ('product_name', 'product_name')],
            ),
            (
                'adjustments', adjustment,
                {'target_id': other_target.pk, 'inventory_type': 'virtual'},
                [('target_id', 'target_id'), ('inventory_type', 'inventory_type')],
            ),
        ]

        for resource, record, payload, field_mappings in cases:
            with self.subTest(resource=resource):
                before = {db_field: getattr(record, db_field) for _, db_field in field_mappings}
                response = self.client.patch(
                    f'/api/warehouse/{resource}/{record.pk}/',
                    payload,
                    format='json',
                )
                self.assertEqual(response.status_code, 400, response.data)
                for api_field, _ in field_mappings:
                    self.assertIn(api_field, response.data)
                record.refresh_from_db()
                for _, db_field in field_mappings:
                    self.assertEqual(getattr(record, db_field), before[db_field])

    def test_unchanged_ownership_fields_do_not_block_allowed_remark_update(self):
        response = self.client.patch(
            f'/api/warehouse/physical/{self.physical.pk}/',
            {
                'project': self.project.pk,
                'warehouse': self.warehouse.pk,
                'product_name': self.physical.product_name,
                'remark': '合法备注修改',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.physical.refresh_from_db()
        self.assertEqual(self.physical.remark, '合法备注修改')

    def test_generic_patch_cannot_change_quantity_status_or_amount(self):
        response = self.client.patch(
            f'/api/warehouse/physical/{self.physical.id}/',
            {'quantity': '1.000', 'status': 'delivered', 'unit_price': '1.00'},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.physical.refresh_from_db()
        self.assertEqual(self.physical.quantity, Decimal('100.000'))
        self.assertEqual(self.physical.status, 'available')
        self.assertEqual(self.physical.unit_price, Decimal('500.00'))

    def test_lock_and_unlock_use_semantic_actions(self):
        locked = self.client.post(
            f'/api/warehouse/physical/{self.physical.id}/lock/',
            {'quantity': '20.000', 'customer_name': '客户A'},
            format='json',
        )
        self.assertEqual(locked.status_code, 200)
        self.physical.refresh_from_db()
        self.assertEqual(self.physical.locked_qty, Decimal('20.000'))

        blocked_delivery = self.client.post(
            f'/api/warehouse/physical/{self.physical.id}/deliver/',
            {'quantity': '90.000'},
            format='json',
        )
        self.assertEqual(blocked_delivery.status_code, 400)

        unlocked = self.client.post(
            f'/api/warehouse/physical/{self.physical.id}/unlock/',
            {'quantity': '20.000'},
            format='json',
        )
        self.assertEqual(unlocked.status_code, 200)
        self.physical.refresh_from_db()
        self.assertEqual(self.physical.locked_qty, Decimal('0.000'))

    def test_adjustment_requires_separate_approval_and_updates_locked_target(self):
        created = self.client.post('/api/warehouse/adjustments/', {
            'adjustment_no': 'ADJ-TEST-001',
            'target_id': self.physical.id,
            'inventory_type': 'physical',
            'adjustment_type': 'decrease',
            'adjustment_quantity': '10.000',
            'reason': '盘点差异',
        }, format='json')
        self.assertEqual(created.status_code, 201)
        adjustment = InventoryAdjustment.objects.get(pk=created.data['id'])
        self.assertEqual(adjustment.before_quantity, Decimal('100.000'))
        self.assertEqual(adjustment.after_quantity, Decimal('90.000'))
        self.assertEqual(adjustment.operator, self.operator.username)

        submitted = self.client.post(f'/api/warehouse/adjustments/{adjustment.id}/submit/', {})
        self.assertEqual(submitted.status_code, 200)
        self.assertEqual(
            self.client.post(f'/api/warehouse/adjustments/{adjustment.id}/approve/', {}).status_code,
            400,
        )

        self.client.force_authenticate(self.approver)
        approved = self.client.post(f'/api/warehouse/adjustments/{adjustment.id}/approve/', {})
        self.assertEqual(approved.status_code, 200)
        executed = self.client.post(f'/api/warehouse/adjustments/{adjustment.id}/execute/', {})
        self.assertEqual(executed.status_code, 200)

        self.physical.refresh_from_db()
        adjustment.refresh_from_db()
        self.assertEqual(self.physical.quantity, Decimal('90.000'))
        self.assertEqual(adjustment.status, 'executed')

    def test_virtual_to_physical_transfer_is_atomic_and_immutable(self):
        virtual = VirtualWarehouse.objects.create(
            project=self.project,
            product_name='铁矿石',
            quantity=Decimal('50.000'),
            unit_price=Decimal('500.00'),
            status='transferable',
        )

        response = self.client.post('/api/warehouse/v2p/', {
            'virtual': virtual.id,
            'target_warehouse': self.warehouse.id,
            'transfer_quantity': '20.000',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        virtual.refresh_from_db()
        self.physical.refresh_from_db()
        self.assertEqual(virtual.quantity, Decimal('30.000'))
        self.assertEqual(self.physical.quantity, Decimal('120.000'))
        self.assertEqual(
            self.client.patch(f"/api/warehouse/v2p/{response.data['id']}/", {'transfer_quantity': '1'}).status_code,
            405,
        )

    def test_inventory_and_adjustment_records_cannot_be_deleted(self):
        virtual = VirtualWarehouse.objects.create(
            project=self.project,
            product_name='待保护虚拟库存',
            quantity=Decimal('1.000'),
        )
        in_transit = InTransitInventory.objects.create(
            project=self.project,
            product_name='待保护在途库存',
            quantity=Decimal('1.000'),
        )
        quality_pending = QualityPendingInventory.objects.create(
            project=self.project,
            product_name='待保护待检库存',
            quantity=Decimal('1.000'),
        )
        adjustment = InventoryAdjustment.objects.create(
            adjustment_no='ADJ-NO-DELETE',
            target_id=self.physical.pk,
            project=self.project,
            product_name=self.physical.product_name,
            inventory_type='physical',
            adjustment_type='increase',
            before_quantity=self.physical.quantity,
            adjustment_quantity=Decimal('1.000'),
            after_quantity=self.physical.quantity + Decimal('1.000'),
            reason='删除边界测试',
            operator=self.operator.username,
        )

        cases = [
            ('virtual', virtual),
            ('in-transit', in_transit),
            ('quality-pending', quality_pending),
            ('physical', self.physical),
            ('adjustments', adjustment),
        ]
        for resource, record in cases:
            with self.subTest(resource=resource):
                response = self.client.delete(f'/api/warehouse/{resource}/{record.pk}/')
                self.assertEqual(response.status_code, 405, response.data)
                self.assertTrue(type(record).objects.filter(pk=record.pk).exists())

    def test_referenced_warehouse_cannot_be_deleted_but_unused_warehouse_can(self):
        blocked = self.client.delete(
            f'/api/warehouse/warehouses/{self.warehouse.pk}/',
        )

        self.assertEqual(blocked.status_code, 409, blocked.data)
        self.assertIn('实物库存', blocked.data['detail'])
        self.assertTrue(Warehouse.objects.filter(pk=self.warehouse.pk).exists())
        self.physical.refresh_from_db()
        self.assertEqual(self.physical.warehouse_id, self.warehouse.pk)

        deleted = self.client.delete(
            f'/api/warehouse/warehouses/{self.other_warehouse.pk}/',
        )

        self.assertEqual(deleted.status_code, 204, deleted.data)
        self.assertFalse(
            Warehouse.objects.filter(pk=self.other_warehouse.pk).exists(),
        )
