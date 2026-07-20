from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.certificate.models import CertificateRecord, CertificateStatus
from apps.common.pagination import StandardPageNumberPagination
from apps.common.permissions import RolePermission
from apps.contract.models import Contract
from apps.handling.models import LoadingPlan, UnloadingPlan
from apps.payment.models import PaymentRecord, ReceivableRecord
from apps.project.models import Project
from apps.warehouse.models import (
    InTransitInventory,
    PhysicalInventory,
    QualityPendingInventory,
    VirtualWarehouse,
)
from apps.weighing.models import WeighingTrip

from .models import (
    BatchProgressReport,
    ContractExecutionReport,
    ProfitAnalysisReport,
    SettlementReport,
)


def _search(queryset, term, fields):
    if not term:
        return queryset
    query = Q()
    for field in fields:
        query |= Q(**{f'{field}__icontains': term})
    return queryset.filter(query)


def _apply_report_date_range(queryset, params):
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    if start_date:
        queryset = queryset.filter(report_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(report_date__lte=end_date)
    return queryset


class ContractExecutionReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractExecutionReport
        fields = '__all__'


class BatchProgressReportSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True)

    class Meta:
        model = BatchProgressReport
        fields = '__all__'


class SettlementReportSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)

    class Meta:
        model = SettlementReport
        fields = '__all__'


class ProfitAnalysisReportSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True)

    class Meta:
        model = ProfitAnalysisReport
        fields = '__all__'


class ReadOnlyReportViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination


class ContractExecutionReportViewSet(ReadOnlyReportViewSet):
    queryset = ContractExecutionReport.objects.all()
    serializer_class = ContractExecutionReportSerializer
    permission_action_map = {'generate': 'add'}

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('contract_type'):
            queryset = queryset.filter(contract_type=params['contract_type'])
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        queryset = _search(queryset, params.get('search'), ['contract_no', 'product_name'])
        return _apply_report_date_range(queryset, params)

    @action(detail=False, methods=['post'])
    def generate(self, request):
        created = 0
        updated = 0
        contracts = Contract.objects.prefetch_related('purchase_projects', 'sale_projects')
        for contract in contracts:
            projects = (
                contract.purchase_projects.all()
                if contract.contract_type == 'purchase'
                else contract.sale_projects.all()
            )
            delivered = projects.aggregate(total=Sum('actual_qty'))['total'] or Decimal('0')
            total = contract.contract_qty
            rate = None
            if total:
                rate = min(Decimal('100'), delivered / total * Decimal('100')).quantize(Decimal('0.01'))
            defaults = {
                'contract_type': contract.contract_type,
                'product_name': contract.goods_name,
                'total_quantity': total,
                'delivered_quantity': delivered,
                'delivery_rate': rate,
                'status': contract.status,
            }
            report = ContractExecutionReport.objects.filter(
                contract_no=contract.contract_no,
            ).order_by('-report_date', '-id').first()
            if report:
                for field, value in defaults.items():
                    setattr(report, field, value)
                report.save(update_fields=list(defaults))
                updated += 1
            else:
                ContractExecutionReport.objects.create(contract_no=contract.contract_no, **defaults)
                created += 1
        return Response({'created': created, 'updated': updated})


class BatchProgressReportViewSet(ReadOnlyReportViewSet):
    queryset = BatchProgressReport.objects.select_related('project')
    serializer_class = BatchProgressReportSerializer
    permission_action_map = {'generate': 'add'}

    STATUS_ORDER = [
        'draft', 'pending_doc', 'pending_approval', 'approved', 'pending_payment', 'paid',
        'pending_vehicle', 'vehicle_assigned', 'loading', 'departed', 'in_transit', 'arrived',
        'pending_unload', 'unloading', 'unloaded', 'pending_weighing', 'pending_quality',
        'pending_settlement', 'settled', 'archived',
    ]

    @classmethod
    def progress_for_status(cls, status):
        if status == 'exception':
            return Decimal('0')
        try:
            index = cls.STATUS_ORDER.index(status)
        except ValueError:
            return Decimal('0')
        return (Decimal(index) / Decimal(len(cls.STATUS_ORDER) - 1) * Decimal('100')).quantize(Decimal('0.01'))

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('status'):
            queryset = queryset.filter(current_status=params['status'])
        queryset = _search(
            queryset,
            params.get('search'),
            ['project__project_no', 'project__project_name', 'current_status'],
        )
        return _apply_report_date_range(queryset, params)

    @action(detail=False, methods=['post'])
    def generate(self, request):
        created = 0
        updated = 0
        for project in Project.objects.all().iterator():
            defaults = {
                'progress_rate': self.progress_for_status(project.status),
                'current_status': project.status,
            }
            report = BatchProgressReport.objects.filter(project=project).order_by('-report_date', '-id').first()
            if report:
                for field, value in defaults.items():
                    setattr(report, field, value)
                report.save(update_fields=list(defaults))
                updated += 1
            else:
                BatchProgressReport.objects.create(project=project, **defaults)
                created += 1
        return Response({'created': created, 'updated': updated})


class SettlementReportViewSet(ReadOnlyReportViewSet):
    queryset = SettlementReport.objects.select_related('project')
    serializer_class = SettlementReportSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        queryset = _search(queryset, params.get('search'), ['project__project_no', 'status'])
        return _apply_report_date_range(queryset, params)


class ProfitAnalysisReportViewSet(ReadOnlyReportViewSet):
    queryset = ProfitAnalysisReport.objects.select_related('project')
    serializer_class = ProfitAnalysisReportSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        queryset = _search(queryset, params.get('search'), ['project__project_no', 'project__project_name'])
        return _apply_report_date_range(queryset, params)


class ComputedReportViewSet(viewsets.GenericViewSet):
    permission_classes = [RolePermission]
    pagination_class = StandardPageNumberPagination
    model = ContractExecutionReport

    def rows_response(self, rows):
        page = self.paginate_queryset(rows)
        serializer = self.get_serializer(page if page is not None else rows, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class DocumentRateSerializer(serializers.Serializer):
    id = serializers.CharField()
    project_no = serializers.CharField()
    cert_type = serializers.CharField()
    total_count = serializers.IntegerField()
    completed_count = serializers.IntegerField()
    pending_count = serializers.IntegerField()
    completion_rate = serializers.DecimalField(max_digits=5, decimal_places=2)


class DocumentRateReportViewSet(ComputedReportViewSet):
    serializer_class = DocumentRateSerializer
    permission_code_map = {'list': 'certificate.view_certificaterecord'}

    def list(self, request):
        queryset = CertificateRecord.objects.all()
        params = request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('cert_type'):
            queryset = queryset.filter(cert_type=params['cert_type'])
        queryset = _search(queryset, params.get('search'), ['project__project_no', 'cert_type'])
        grouped = queryset.values('project_id', 'project__project_no', 'cert_type').annotate(
            total_count=Count('id'),
            completed_count=Count(
                'id',
                filter=(
                    Q(status__in=[CertificateStatus.APPROVED, CertificateStatus.ARCHIVED])
                    & (Q(expire_date__isnull=True) | Q(expire_date__gte=timezone.localdate()))
                ),
            ),
        ).order_by('project__project_no', 'cert_type')
        rows = []
        for item in grouped:
            total = item['total_count']
            completed = item['completed_count']
            rows.append({
                'id': f"{item['project_id']}:{item['cert_type']}",
                'project_no': item['project__project_no'],
                'cert_type': item['cert_type'],
                'total_count': total,
                'completed_count': completed,
                'pending_count': total - completed,
                'completion_rate': (
                    Decimal(completed) / Decimal(total) * Decimal('100')
                ).quantize(Decimal('0.01')) if total else Decimal('0'),
            })
        return self.rows_response(rows)


class HandlingReportSerializer(serializers.Serializer):
    id = serializers.CharField()
    project_no = serializers.CharField(allow_blank=True)
    site_name = serializers.CharField()
    task_type = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3, allow_null=True)
    start_time = serializers.DateTimeField(allow_null=True)
    end_time = serializers.DateTimeField(allow_null=True)
    duration_hours = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    status = serializers.CharField()


class HandlingReportViewSet(ComputedReportViewSet):
    serializer_class = HandlingReportSerializer

    @staticmethod
    def _row(prefix, plan, site, start, end, quantity):
        duration = None
        if start and end:
            duration = (Decimal(str((end - start).total_seconds())) / Decimal('3600')).quantize(Decimal('0.01'))
        return {
            'id': f'{prefix}:{plan.id}',
            'project_no': plan.project.project_no if plan.project else '',
            'site_name': site.name,
            'task_type': prefix,
            'quantity': quantity,
            'start_time': start,
            'end_time': end,
            'duration_hours': duration,
            'status': plan.status,
        }

    def list(self, request):
        params = request.query_params
        project_id = params.get('project')
        status_value = params.get('status')
        task_type = params.get('task_type')
        search = params.get('search', '').strip().lower()
        rows = []
        if task_type in {None, '', 'loading'}:
            queryset = LoadingPlan.objects.select_related('project', 'origin_site')
            if project_id:
                queryset = queryset.filter(project_id=project_id)
            if status_value:
                queryset = queryset.filter(status=status_value)
            for plan in queryset:
                row = self._row(
                    'loading', plan, plan.origin_site, plan.loading_start,
                    plan.loading_end, plan.actual_weight or plan.planned_weight,
                )
                if not search or search in f"{row['project_no']} {row['site_name']} {plan.plan_no}".lower():
                    rows.append(row)
        if task_type in {None, '', 'unloading'}:
            queryset = UnloadingPlan.objects.select_related('project', 'destination_site')
            if project_id:
                queryset = queryset.filter(project_id=project_id)
            if status_value:
                queryset = queryset.filter(status=status_value)
            for plan in queryset:
                row = self._row(
                    'unloading', plan, plan.destination_site, plan.unloading_start,
                    plan.unloading_end, plan.actual_weight or plan.planned_weight,
                )
                if not search or search in f"{row['project_no']} {row['site_name']} {plan.plan_no}".lower():
                    rows.append(row)
        rows.sort(key=lambda item: item['id'])
        return self.rows_response(rows)


class WeighingDiffReportSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    weighing_no = serializers.CharField(source='trip_no', read_only=True)
    vehicle_plate = serializers.CharField(source='vehicle.plate_no', read_only=True)
    tare_weight = serializers.DecimalField(source='tare_record.weight', max_digits=10, decimal_places=3, read_only=True, allow_null=True)
    gross_weight = serializers.DecimalField(source='gross_record.weight', max_digits=10, decimal_places=3, read_only=True, allow_null=True)

    class Meta:
        model = WeighingTrip
        fields = [
            'id', 'project_no', 'weighing_no', 'vehicle_plate', 'tare_weight',
            'gross_weight', 'net_weight', 'diff_threshold', 'abnormal_flag', 'status',
        ]
        read_only_fields = fields


class WeighingDiffReportViewSet(ComputedReportViewSet):
    serializer_class = WeighingDiffReportSerializer

    def list(self, request):
        queryset = WeighingTrip.objects.select_related(
            'project', 'vehicle', 'tare_record', 'gross_record',
        )
        params = request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        if params.get('abnormal') in {'Y', 'N'}:
            queryset = queryset.filter(abnormal_flag=params['abnormal'])
        queryset = _search(queryset, params.get('search'), ['trip_no', 'project__project_no', 'vehicle__plate_no'])
        return self.rows_response(queryset)


class QualityReportSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    qualified = serializers.SerializerMethodField()

    class Meta:
        model = QualityPendingInventory
        fields = [
            'id', 'project_no', 'sample_no', 'product_name', 'submit_date',
            'report_date', 'result', 'status', 'qualified',
        ]
        read_only_fields = fields

    def get_qualified(self, instance):
        if instance.status == 'qualified':
            return True
        if instance.status == 'unqualified':
            return False
        return None


class QualityReportViewSet(ComputedReportViewSet):
    serializer_class = QualityReportSerializer

    def list(self, request):
        queryset = QualityPendingInventory.objects.select_related('project')
        params = request.query_params
        if params.get('project'):
            queryset = queryset.filter(project_id=params['project'])
        if params.get('status'):
            queryset = queryset.filter(status=params['status'])
        queryset = _search(queryset, params.get('search'), ['project__project_no', 'sample_no', 'product_name'])
        return self.rows_response(queryset)


class ReceivableReportSerializer(serializers.Serializer):
    id = serializers.CharField()
    project_no = serializers.CharField()
    counterparty_name = serializers.CharField()
    contract_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    paid_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    pending_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    due_date = serializers.DateField(allow_null=True)
    overdue_days = serializers.IntegerField()


class ReceivableReportViewSet(ComputedReportViewSet):
    serializer_class = ReceivableReportSerializer

    def _projects(self, request, contract_field):
        queryset = Project.objects.select_related(
            f'{contract_field}__supplier', f'{contract_field}__customer',
        ).filter(**{f'{contract_field}__isnull': False})
        params = request.query_params
        if params.get('project'):
            queryset = queryset.filter(pk=params['project'])
        return _search(
            queryset,
            params.get('search'),
            ['project_no', 'project_name', f'{contract_field}__supplier__name', f'{contract_field}__customer__name'],
        )

    @staticmethod
    def _totals(model):
        return {
            item['project_id']: item['total'] or Decimal('0')
            for item in model.objects.exclude(project_id=None).values('project_id').annotate(
                total=Sum('amount'),
            )
        }

    @staticmethod
    def _row(prefix, project, contract, counterparty, paid):
        contract_amount = contract.total_amount or Decimal('0')
        pending = max(Decimal('0'), contract_amount - paid)
        due_date = contract.end_date
        overdue_days = 0
        if due_date and pending > 0:
            overdue_days = max(0, (timezone.localdate() - due_date).days)
        return {
            'id': f'{prefix}:{project.id}',
            'project_no': project.project_no,
            'counterparty_name': counterparty,
            'contract_amount': contract_amount,
            'paid_amount': paid,
            'pending_amount': pending,
            'due_date': due_date,
            'overdue_days': overdue_days,
        }

    @action(detail=False, methods=['get'])
    def receivable(self, request):
        totals = self._totals(ReceivableRecord)
        rows = []
        for project in self._projects(request, 'sale_contract'):
            contract = project.sale_contract
            rows.append(self._row(
                'receivable', project, contract, contract.customer.name,
                totals.get(project.id, Decimal('0')),
            ))
        return self.rows_response(rows)

    @action(detail=False, methods=['get'])
    def payable(self, request):
        totals = self._totals(PaymentRecord)
        rows = []
        for project in self._projects(request, 'purchase_contract'):
            contract = project.purchase_contract
            rows.append(self._row(
                'payable', project, contract, contract.supplier.name,
                totals.get(project.id, Decimal('0')),
            ))
        return self.rows_response(rows)


class InventoryStatusSerializer(serializers.Serializer):
    key = serializers.CharField()
    project_no = serializers.CharField()
    product_name = serializers.CharField()
    warehouse_type = serializers.CharField()
    current_qty = serializers.DecimalField(max_digits=10, decimal_places=3)
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    current_value = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    status = serializers.CharField()


class InventoryStatusReportViewSet(ComputedReportViewSet):
    serializer_class = InventoryStatusSerializer

    def list(self, request):
        params = request.query_params
        project_id = params.get('project')
        warehouse_type = params.get('warehouse_type')
        search = params.get('search', '').strip().lower()
        rows = []
        sources = [
            ('virtual', VirtualWarehouse, 'total_amount'),
            ('in_transit', InTransitInventory, None),
            ('quality_pending', QualityPendingInventory, None),
            ('physical', PhysicalInventory, 'total_amount'),
        ]
        for type_name, model, value_field in sources:
            if warehouse_type and warehouse_type != type_name:
                continue
            queryset = model.objects.select_related('project')
            if project_id:
                queryset = queryset.filter(project_id=project_id)
            for record in queryset:
                text = f'{record.project.project_no} {record.product_name}'.lower()
                if search and search not in text:
                    continue
                unit_price = getattr(record, 'unit_price', None)
                current_value = getattr(record, value_field, None) if value_field else None
                if current_value is None and unit_price is not None:
                    current_value = record.quantity * unit_price
                rows.append({
                    'key': f'{type_name}:{record.id}',
                    'project_no': record.project.project_no,
                    'product_name': record.product_name,
                    'warehouse_type': type_name,
                    'current_qty': record.quantity,
                    'unit_price': unit_price,
                    'current_value': current_value,
                    'status': record.status,
                })
        rows.sort(key=lambda item: (item['product_name'], item['warehouse_type'], item['key']))
        return self.rows_response(rows)
