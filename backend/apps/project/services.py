"""批次中心聚合投影与统一时间轴。

这里仅把已有业务事实投影成工作台视图，不在投影层反写业务状态，也不实现
尚未确认的 D01-D15 自动规则。
"""

from collections import defaultdict
from datetime import datetime, time

from django.db.models import Count, Q
from django.utils import timezone

from .models import ContractLinkRole, ProjectException, ProjectStatusHistory


STAGE_DEFINITIONS = (
    ('contract', '主体/合同'),
    ('batch', '批次'),
    ('documents', '单证与通关'),
    ('funds', '合同阶段款'),
    ('railway', '铁路计划与运输'),
    ('arrival', '到站及汽车运输'),
    ('weighing', '称重卸货签收'),
    ('quality', '质检'),
    ('settlement', '分合同结算/库存/归档'),
)

COMPLETE_STATES = {'complete', 'not_applicable'}


def _count_map(queryset, project_ids, *filters):
    annotations = {'total': Count('id')}
    for name, condition in filters:
        annotations[name] = Count('id', filter=condition)
    return {
        row['project_id']: {key: row[key] for key in annotations}
        for row in queryset.filter(project_id__in=project_ids)
        .values('project_id')
        .annotate(**annotations)
    }


def _empty_counts(**values):
    return defaultdict(int, values)


class ProjectProjectionService:
    """一次批量查询后生成列表和工作台统一投影。"""

    def __init__(self, projects):
        self.projects = list(projects)
        self.project_ids = [project.id for project in self.projects]
        self.metrics = self._load_metrics()

    def _load_metrics(self):
        if not self.project_ids:
            return {}

        from apps.certificate.models import CertificateRecord
        from apps.handling.models import ArrivalNotice, GoodsReceipt
        from apps.logistics.models import RailwayPlan, TransportTask, VehicleRequest
        from apps.payment.models import PaymentRecord, PaymentRequest, ReceivableRecord
        from apps.quality.models import InspectionRequest, InspectionResult, ReportUpload
        from apps.settlement.models import PurchaseSettlement, SalesSettlement
        from apps.weighing.models import WeighingRecord
        from apps.warehouse.models import (
            InTransitInventory,
            PhysicalInventory,
            QualityPendingInventory,
            VirtualWarehouse,
        )

        ids = self.project_ids
        documents = _count_map(
            CertificateRecord.objects.all(), ids,
            ('required', Q(is_required=True)),
            ('approved', Q(is_required=True, status__in=['approved', 'archived'])),
            (
                'missing_or_unapproved',
                Q(is_required=True) & ~Q(status__in=['approved', 'archived']),
            ),
        )
        payment_requests = _count_map(
            PaymentRequest.objects.all(), ids,
            ('paid', Q(status='paid')),
        )
        payment_records = _count_map(PaymentRecord.objects.all(), ids)
        receivable_records = _count_map(ReceivableRecord.objects.all(), ids)
        railway_plans = _count_map(
            RailwayPlan.objects.all(), ids,
            ('active', ~Q(status__in=['draft', 'cancelled', 'rejected'])),
            ('shipped', Q(status='shipped')),
        )
        vehicle_requests = _count_map(
            VehicleRequest.objects.all(), ids,
            ('active', ~Q(status__in=['draft', 'closed', 'rejected'])),
        )
        transport_tasks = _count_map(
            TransportTask.objects.all(), ids,
            ('completed', Q(status='completed')),
            ('active', ~Q(status__in=['pending_assign', 'cancelled', 'completed'])),
        )
        arrival_notices = _count_map(
            ArrivalNotice.objects.all(), ids,
            ('confirmed', Q(status='confirmed')),
        )
        receipts = _count_map(
            GoodsReceipt.objects.all(), ids,
            ('confirmed', Q(status='confirmed')),
        )
        weighings = _count_map(
            WeighingRecord.objects.all(), ids,
            ('abnormal', ~Q(abnormal_flag__in=['', 'N'])),
        )
        inspection_requests = _count_map(
            InspectionRequest.objects.all(), ids,
            ('complete', Q(status__in=['report_ready', 'confirmed'])),
        )
        inspection_results = {
            row['sample__project_id']: {'total': row['total']}
            for row in InspectionResult.objects.filter(sample__project_id__in=ids)
            .values('sample__project_id').annotate(total=Count('id'))
        }
        quality_reports = _count_map(
            ReportUpload.objects.all(), ids,
            ('reviewed', Q(status__in=['reviewed', 'archived'])),
            ('settlement_basis', Q(is_settlement_basis=True)),
        )
        purchase_settlements = _count_map(
            PurchaseSettlement.objects.all(), ids,
            ('effective', Q(status__in=['in_effect', 'partial', 'settled', 'closed'])),
            ('closed', Q(status__in=['settled', 'closed'])),
        )
        sales_settlements = _count_map(
            SalesSettlement.objects.all(), ids,
            ('effective', Q(status__in=['in_effect', 'partial', 'settled', 'closed'])),
            ('closed', Q(status__in=['settled', 'closed'])),
        )
        inventory_maps = {
            'virtual': _count_map(VirtualWarehouse.objects.all(), ids),
            'in_transit': _count_map(InTransitInventory.objects.all(), ids),
            'quality_pending': _count_map(QualityPendingInventory.objects.all(), ids),
            'physical': _count_map(PhysicalInventory.objects.all(), ids),
        }
        exceptions = _count_map(
            ProjectException.objects.all(), ids,
            ('active', ~Q(status__in=['resolved', 'closed'])),
        )

        metrics = {}
        for project in self.projects:
            project_id = project.id
            train_groups = list(project.train_groups.all())
            train_total = len(train_groups)
            train_started = sum(group.status != 'pending' for group in train_groups)
            train_complete = sum(group.status == 'completed' for group in train_groups)
            inventory = {
                name: _empty_counts(**mapping.get(project_id, {}))['total']
                for name, mapping in inventory_maps.items()
            }
            metrics[project_id] = {
                'documents': dict(_empty_counts(**documents.get(project_id, {}))),
                'funds': {
                    'requests': _empty_counts(**payment_requests.get(project_id, {}))['total'],
                    'paid_requests': _empty_counts(**payment_requests.get(project_id, {}))['paid'],
                    'payment_records': _empty_counts(**payment_records.get(project_id, {}))['total'],
                    'receivable_records': _empty_counts(**receivable_records.get(project_id, {}))['total'],
                },
                'railway': {
                    'plans': _empty_counts(**railway_plans.get(project_id, {}))['total'],
                    'active_plans': _empty_counts(**railway_plans.get(project_id, {}))['active'],
                    'shipped_plans': _empty_counts(**railway_plans.get(project_id, {}))['shipped'],
                    'train_groups': train_total,
                    'started_train_groups': train_started,
                    'completed_train_groups': train_complete,
                },
                'transport': {
                    'vehicle_requests': _empty_counts(**vehicle_requests.get(project_id, {}))['total'],
                    'active_vehicle_requests': _empty_counts(**vehicle_requests.get(project_id, {}))['active'],
                    'tasks': _empty_counts(**transport_tasks.get(project_id, {}))['total'],
                    'active_tasks': _empty_counts(**transport_tasks.get(project_id, {}))['active'],
                    'completed_tasks': _empty_counts(**transport_tasks.get(project_id, {}))['completed'],
                },
                'handling': {
                    'arrival_notices': _empty_counts(**arrival_notices.get(project_id, {}))['total'],
                    'confirmed_arrivals': _empty_counts(**arrival_notices.get(project_id, {}))['confirmed'],
                    'receipts': _empty_counts(**receipts.get(project_id, {}))['total'],
                    'confirmed_receipts': _empty_counts(**receipts.get(project_id, {}))['confirmed'],
                },
                'weighing': {
                    'records': _empty_counts(**weighings.get(project_id, {}))['total'],
                    'abnormal_records': _empty_counts(**weighings.get(project_id, {}))['abnormal'],
                },
                'quality': {
                    'requests': _empty_counts(**inspection_requests.get(project_id, {}))['total'],
                    'completed_requests': _empty_counts(**inspection_requests.get(project_id, {}))['complete'],
                    'results': _empty_counts(**inspection_results.get(project_id, {}))['total'],
                    'reports': _empty_counts(**quality_reports.get(project_id, {}))['total'],
                    'reviewed_reports': _empty_counts(**quality_reports.get(project_id, {}))['reviewed'],
                    'settlement_reports': _empty_counts(**quality_reports.get(project_id, {}))['settlement_basis'],
                },
                'settlement': {
                    'purchase': _empty_counts(**purchase_settlements.get(project_id, {}))['total'],
                    'purchase_effective': _empty_counts(**purchase_settlements.get(project_id, {}))['effective'],
                    'purchase_closed': _empty_counts(**purchase_settlements.get(project_id, {}))['closed'],
                    'sales': _empty_counts(**sales_settlements.get(project_id, {}))['total'],
                    'sales_effective': _empty_counts(**sales_settlements.get(project_id, {}))['effective'],
                    'sales_closed': _empty_counts(**sales_settlements.get(project_id, {}))['closed'],
                },
                'inventory': inventory,
                'exceptions': dict(_empty_counts(**exceptions.get(project_id, {}))),
            }
        return metrics

    @staticmethod
    def contract_summary(project):
        return [
            {
                'id': link.id,
                'contract': link.contract_id,
                'contract_no': link.contract.contract_no,
                'contract_title': link.contract.title,
                'contract_status': link.contract.status,
                'role': link.role,
                'role_label': link.get_role_display(),
                'planned_qty': link.planned_qty,
                'planned_amount': link.planned_amount,
                'is_primary': link.is_primary,
                'remark': link.remark,
            }
            for link in project.contract_links.all()
        ]

    @staticmethod
    def planned_qty(project):
        links = list(project.contract_links.all())
        primary_purchase = next(
            (link for link in links if link.role == ContractLinkRole.PURCHASE and link.is_primary),
            None,
        )
        if primary_purchase and primary_purchase.planned_qty is not None:
            return primary_purchase.planned_qty
        train_qty = sum(
            (group.planned_qty for group in project.train_groups.all() if group.planned_qty is not None),
            start=0,
        )
        return train_qty or (project.trade_chain.planned_qty if project.trade_chain_id else None)

    def blockers_for(self, project):
        metrics = self.metrics[project.id]
        links = list(project.contract_links.all())
        blockers = []
        if not project.trade_chain_id:
            blockers.append({
                'code': 'trade_chain_missing', 'level': 'danger',
                'message': '未关联交易链，提交前必须补齐。',
            })
        if not any(
            link.role == ContractLinkRole.PURCHASE and link.is_primary
            for link in links
        ):
            blockers.append({
                'code': 'primary_purchase_missing', 'level': 'danger',
                'message': '未设置主采购合同。',
            })
        if metrics['exceptions'].get('active', 0):
            blockers.append({
                'code': 'active_exceptions', 'level': 'danger',
                'message': f"存在 {metrics['exceptions']['active']} 个未关闭异常。",
            })
        return blockers

    def stages_for(self, project):
        metrics = self.metrics[project.id]
        blockers = self.blockers_for(project)
        links = list(project.contract_links.all())
        has_primary_purchase = any(
            link.role == ContractLinkRole.PURCHASE and link.is_primary
            for link in links
        )
        contract_state = 'complete' if project.trade_chain_id and has_primary_purchase else 'blocked'
        batch_state = 'in_progress' if project.status == 'draft' else 'complete'

        documents = metrics['documents']
        if documents.get('required', 0) == 0:
            document_state = 'manual_confirm'
            document_summary = '尚无必传单证清单，需人工确认本批次单证范围。'
        elif documents.get('missing_or_unapproved', 0) == 0:
            document_state = 'complete'
            document_summary = f"{documents['approved']} 项必传单证已审核。"
        else:
            document_state = 'in_progress'
            document_summary = f"{documents['missing_or_unapproved']} 项必传单证待补齐或审核。"

        funds = metrics['funds']
        if funds['payment_records'] or funds['receivable_records']:
            funds_state = 'manual_confirm'
            funds_summary = '已有收付款事实，阶段完成口径待业务确认。'
        elif funds['requests']:
            funds_state = 'in_progress'
            funds_summary = f"已有 {funds['requests']} 笔阶段款申请。"
        else:
            funds_state = 'manual_confirm'
            funds_summary = '合同阶段款比例及完成口径待人工确认。'

        railway = metrics['railway']
        if railway['train_groups'] and railway['completed_train_groups'] == railway['train_groups']:
            railway_state = 'complete'
            railway_summary = f"计划 {railway['train_groups']} 列，均已完成。"
        elif railway['plans'] or railway['started_train_groups']:
            railway_state = 'in_progress'
            railway_summary = f"{railway['train_groups']} 个列次，{railway['plans']} 份铁路计划。"
        else:
            railway_state = 'not_started'
            railway_summary = f"已配置 {railway['train_groups']} 个列次，尚无执行事实。"

        transport = metrics['transport']
        handling = metrics['handling']
        if (transport['tasks'] and transport['completed_tasks'] == transport['tasks']
                and handling['confirmed_arrivals']):
            arrival_state = 'complete'
            arrival_summary = '到站确认和汽车运输任务已完成。'
        elif transport['tasks'] or handling['arrival_notices'] or transport['vehicle_requests']:
            arrival_state = 'in_progress'
            arrival_summary = f"{handling['arrival_notices']} 份到站通知，{transport['tasks']} 个运输任务。"
        else:
            arrival_state = 'not_started'
            arrival_summary = '尚无到站通知或汽车运输任务。'

        weighing = metrics['weighing']
        if weighing['records'] and handling['confirmed_receipts']:
            weighing_state = 'complete'
            weighing_summary = f"{weighing['records']} 条称重记录，收货已确认。"
        elif weighing['records'] or handling['receipts']:
            weighing_state = 'in_progress'
            weighing_summary = f"{weighing['records']} 条称重记录，{handling['receipts']} 份收货单。"
        else:
            weighing_state = 'not_started'
            weighing_summary = '尚无称重、卸货或签收事实。'

        quality = metrics['quality']
        if quality['reviewed_reports']:
            quality_state = 'complete'
            quality_summary = f"已有 {quality['reviewed_reports']} 份已审核/归档报告。"
        elif quality['requests'] or quality['results'] or quality['reports']:
            quality_state = 'in_progress'
            quality_summary = f"{quality['requests']} 份送检申请，{quality['reports']} 份报告。"
        else:
            quality_state = 'not_started'
            quality_summary = '尚无送检或质检报告。'

        settlement = metrics['settlement']
        inventory_count = sum(metrics['inventory'].values())
        if project.status == 'archived':
            settlement_state = 'complete'
            settlement_summary = '批次已归档。'
        elif (settlement['purchase'] or settlement['sales'] or inventory_count
              or project.status == 'settled'):
            settlement_state = 'manual_confirm'
            settlement_summary = '已有结算或库存事实，分合同闭环口径待人工确认。'
        else:
            settlement_state = 'not_started'
            settlement_summary = '尚无分合同结算或库存事实。'

        stage_values = {
            'contract': (contract_state, '交易链及主采购合同已关联。' if contract_state == 'complete' else '交易链或主采购合同关系不完整。', {'contracts': len(links)}),
            'batch': (batch_state, '批次草稿待提交。' if batch_state == 'in_progress' else '批次已进入执行流程。', {'status': project.status}),
            'documents': (document_state, document_summary, documents),
            'funds': (funds_state, funds_summary, funds),
            'railway': (railway_state, railway_summary, railway),
            'arrival': (arrival_state, arrival_summary, {**transport, **handling}),
            'weighing': (weighing_state, weighing_summary, {**weighing, **handling}),
            'quality': (quality_state, quality_summary, quality),
            'settlement': (settlement_state, settlement_summary, {**settlement, 'inventory_records': inventory_count}),
        }
        routes = {
            'contract': f'/project/{project.id}/edit',
            'batch': f'/project/{project.id}/workbench',
            'documents': f'/document/upload?project={project.id}',
            'funds': f'/payment/request?project={project.id}',
            'railway': f'/transport/dispatch?project={project.id}&tab=railway',
            'arrival': f'/transport/dispatch?project={project.id}&tab=tasks',
            'weighing': f'/transport/field?project={project.id}&stage=arrival_weighing',
            'quality': f'/quality/request?project={project.id}',
            'settlement': f'/settlement/purchase?project={project.id}',
        }
        stages = []
        for key, label in STAGE_DEFINITIONS:
            state, summary, stage_metrics = stage_values[key]
            stages.append({
                'key': key,
                'label': label,
                'state': state,
                'complete': state in COMPLETE_STATES,
                'summary': summary,
                'route': routes[key],
                'metrics': stage_metrics,
            })
        if any(item['code'] == 'active_exceptions' for item in blockers):
            first_open = next((stage for stage in stages if stage['state'] not in COMPLETE_STATES), None)
            if first_open and first_open['state'] != 'blocked':
                first_open['state'] = 'blocked'
                first_open['complete'] = False
                first_open['summary'] = f"{first_open['summary']} 当前存在未关闭异常。"
        return stages

    def projection_for(self, project):
        stages = self.stages_for(project)
        blockers = self.blockers_for(project)
        completed = sum(stage['state'] in COMPLETE_STATES for stage in stages)
        progress = round(completed / len(stages) * 100)
        next_stage = next((stage for stage in stages if stage['state'] not in COMPLETE_STATES), stages[-1])
        next_action = {
            'stage': next_stage['key'],
            'title': f"处理{next_stage['label']}",
            'hint': next_stage['summary'],
            'route': next_stage['route'],
        }
        return {
            'metrics': self.metrics[project.id],
            'contracts': self.contract_summary(project),
            'stages': stages,
            'progress': progress,
            'next_action': next_action,
            'blockers': blockers,
            'planned_qty': self.planned_qty(project),
        }


def _event_time(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        if timezone.is_naive(value):
            return timezone.make_aware(value, timezone.get_current_timezone())
        return value
    value = datetime.combine(value, time.min)
    return timezone.make_aware(value, timezone.get_current_timezone())


def build_project_timeline(project):
    """把跨模块事实投影为统一只读事件；不复制或改写源数据。"""
    from django.utils.dateparse import parse_datetime

    from apps.certificate.models import CertificateRecord
    from apps.logistics.models import RailwayPlan, TransportTask
    from apps.payment.models import PaymentRecord, ReceivableRecord
    from apps.quality.models import InspectionRequest, ReportUpload
    from apps.settlement.models import PurchaseSettlement, SalesSettlement
    from apps.weighing.models import WeighingRecord

    events = []

    def add(source_type, source_id, title, summary, operator, happened_at, route):
        normalized = _event_time(happened_at)
        if normalized:
            events.append({
                'source_type': source_type,
                'source_id': source_id,
                'title': title,
                'summary': summary or '',
                'operator': operator or '',
                'happened_at': normalized,
                'route': route,
            })

    for item in ProjectStatusHistory.objects.filter(project=project):
        add(
            'project_status', item.id, item.get_event_type_display(),
            item.remark or f'{item.from_status or "-"} → {item.to_status or "-"}',
            item.operator, item.event_time, f'/project/{project.id}/workbench',
        )
    for item in ProjectException.objects.filter(project=project):
        add('project_exception', item.id, f'异常：{item.exception_no}', item.description,
            item.handler, item.handled_at or item.created_at, f'/project/exception?project={project.id}')
    certificate_action_labels = {
        'upload': '上传',
        're_upload': '驳回补件',
        'approve': '审核通过',
        'reject': '审核驳回',
        'archive': '归档',
    }
    for item in CertificateRecord.objects.filter(project=project):
        for index, history in enumerate(item.history or []):
            action_name = history.get('action', '')
            action_label = certificate_action_labels.get(action_name, action_name)
            if action_name.startswith('status_change:'):
                action_label = '状态流转'
            add(
                'certificate_record', f'{item.id}:{index}',
                f'单证{action_label}：{item.get_cert_type_display()}',
                history.get('remark', ''), history.get('operator', ''),
                parse_datetime(history.get('time', '')),
                f'/document/upload?project={project.id}&focus={item.id}',
            )
    for item in PaymentRecord.objects.filter(project=project):
        add('payment_record', item.id, f'付款登记：{item.payment_no}', f'金额 {item.amount}',
            item.creator, item.created_at, f'/payment/record?project={project.id}')
    for item in ReceivableRecord.objects.filter(project=project):
        add('receivable_record', item.id, f'收款登记：{item.receive_no}', f'金额 {item.amount}',
            item.creator, item.created_at, f'/payment/receivable?project={project.id}')
    for item in RailwayPlan.objects.filter(project=project):
        add('railway_plan', item.id, f'铁路计划：{item.plan_no}', f'{item.origin_station} → {item.destination_station}；状态 {item.get_status_display()}',
            item.approver or item.applicant, item.actual_ship_date or item.updated_at,
            f'/transport/dispatch?project={project.id}&tab=railway&train_group={item.train_group_id or ""}')
    for item in TransportTask.objects.filter(project=project):
        add('transport_task', item.id, f'运输任务：{item.task_no}', f'状态 {item.get_status_display()}',
            '', item.completed_at or item.actual_arrival_time or item.actual_departure_time or item.updated_at,
            f'/transport/dispatch?project={project.id}&tab=tasks&focus={item.id}')
    for item in WeighingRecord.objects.filter(project=project).select_related('trip'):
        field_stage = (
            'departure_weighing'
            if item.weighing_type == 'tare'
            else 'arrival_weighing'
        )
        task_id = item.trip.transport_task_id if item.trip_id else None
        add('weighing_record', item.id, f'称重记录：{item.weighing_no}', f'{item.weight or "-"} 吨',
            item.operator, item.weighing_time or item.created_at,
            f'/transport/field?project={project.id}&stage={field_stage}&focus={task_id or ""}')
    for item in InspectionRequest.objects.filter(project=project):
        add('inspection_request', item.id, f'送检申请：{item.request_no}', f'状态 {item.get_status_display()}',
            item.approver or item.applicant, item.submitted_at or item.updated_at,
            f'/quality/request?project={project.id}&train_group={item.train_group_id or ""}')
    for item in ReportUpload.objects.filter(project=project):
        add('quality_report', item.id, f'质检报告：{item.report_no}', item.report_title,
            item.reviewer or item.uploader, item.reviewed_at or item.uploaded_at or item.updated_at,
            f'/quality/report?project={project.id}')
    for model, source_type, label, route in (
        (PurchaseSettlement, 'purchase_settlement', '采购结算', '/settlement/purchase'),
        (SalesSettlement, 'sales_settlement', '销售结算', '/settlement/sales'),
    ):
        for item in model.objects.filter(project=project):
            add(source_type, item.id, f'{label}：{item.settlement_no}', f'状态 {item.get_status_display()}',
                item.approver, item.updated_at, f'{route}?project={project.id}')
    events.sort(key=lambda event: event['happened_at'], reverse=True)
    return events
