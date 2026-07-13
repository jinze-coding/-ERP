from apps.common.permissions import IsSystemAdmin, RolePermission
from rest_framework import permissions, status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from .models import Project, ProjectException, ProjectStatusHistory


class WorkbenchAccessPermission(permissions.BasePermission):
    """允许已配置业务角色或显式项目查看权限的用户进入聚合工作台。"""

    allowed_role_codes = {
        'system_admin', 'sales_clerk', 'document_clerk', 'logistics_auditor',
        'dispatcher', 'field_operator', 'weighbridge_operator',
        'quality_inspector', 'finance_staff', 'warehouse_keeper', 'management',
    }

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, 'profile', None)
        if not profile or not profile.is_active:
            return False
        for role in profile.roles.filter(is_active=True):
            if role.code in self.allowed_role_codes or role.permissions == ['*']:
                return True
            if 'project.view_project' in (role.permissions or []):
                return True
        return False


class ProjectExceptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectException
        fields = '__all__'
        read_only_fields = ['status', 'handler', 'handled_at', 'created_at']


class ProjectStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectStatusHistory
        fields = '__all__'


class ProjectSerializer(serializers.ModelSerializer):
    exceptions = ProjectExceptionSerializer(many=True, read_only=True)
    status_history = ProjectStatusHistorySerializer(many=True, read_only=True)
    purchase_contract_no = serializers.CharField(source='purchase_contract.contract_no', read_only=True)
    sale_contract_no = serializers.CharField(source='sale_contract.contract_no', read_only=True)
    receiver_name = serializers.CharField(source='receiver_partner.name', read_only=True)
    arrival_station_name = serializers.CharField(source='arrival_station.name', read_only=True)

    class Meta:
        model = Project
        fields = '__all__'


class ProjectViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer

    STATUS_LABELS = dict(Project._meta.get_field('status').choices)
    NEXT_ACTIONS = {
        'draft': ('完善批次资料', '关联采购/销售合同并提交资料清单'),
        'pending_doc': ('补齐并上传单证', '必传资料全部上传后提交审核'),
        'pending_approval': ('审核单证', '中铁快运或指定审核人员完成资料核验'),
        'approved': ('发起80%资金流程', '资料审核通过后提交付款与收款申请'),
        'pending_payment': ('确认资金到账', '核对采购预付款和下游预收款'),
        'paid': ('提交请车申请', '确认到站、卸货地点和运输要求'),
        'pending_vehicle': ('审批并落实请车', '完成铁路计划和车辆资源安排'),
        'vehicle_assigned': ('执行装车计划', '确认装货地点、时间和计划数量'),
        'loading': ('完成装车并发运', '录入始发称重、列车和运单信息'),
        'departed': ('更新在途节点', '确认铁路运输已进入在途状态'),
        'in_transit': ('跟踪到站', '更新预计到站时间并准备短倒车辆'),
        'arrived': ('发布到站通知', '确认卸货条件和汽车短倒计划'),
        'pending_unload': ('核验卸货条件', '场地、设备、车辆和收货人员全部就绪'),
        'unloading': ('完成卸货与签收', '采集现场照片、实际重量和收货签字'),
        'unloaded': ('核对两端过磅', '处理重量差异并确认批次实收数量'),
        'pending_weighing': ('确认过磅结果', '完成异常复磅和重量汇总'),
        'pending_quality': ('完成列车与批次质检', '上传作为结算依据的最终报告'),
        'pending_settlement': ('生成采购和销售结算', '计算奖惩、税额和20%尾款'),
        'settled': ('归档批次', '核对库存、凭证、报告和资金闭环'),
        'archived': ('查看归档', '批次业务已完成'),
        'exception': ('处理阻断异常', '关闭异常后恢复正常业务流程'),
    }

    def get_permissions(self):
        if self.action in {'workbench_summary', 'workbench'}:
            return [WorkbenchAccessPermission()]
        return super().get_permissions()

    def _project_metrics(self, project):
        from apps.certificate.models import CertificateRecord
        from apps.payment.models import PaymentRequest, PaymentRecord, ReceivableRecord
        from apps.logistics.models import RailwayPlan, VehicleRequest, TransportTask
        from apps.handling.models import ArrivalNotice, GoodsReceipt
        from apps.weighing.models import WeighingRecord
        from apps.quality.models import InspectionRequest, InspectionResult, ReportUpload
        from apps.settlement.models import PurchaseSettlement, SalesSettlement
        from apps.warehouse.models import VirtualWarehouse, InTransitInventory, QualityPendingInventory, PhysicalInventory

        required_documents = CertificateRecord.objects.filter(project=project, is_required=True)
        approved_documents = required_documents.filter(status='approved')
        payment_requests = PaymentRequest.objects.filter(project=project)
        transport_tasks = TransportTask.objects.filter(project=project)
        weighing_records = WeighingRecord.objects.filter(project=project)

        return {
            'documents': {
                'required': required_documents.count(),
                'approved': approved_documents.count(),
                'missing_or_unapproved': required_documents.exclude(status='approved').count(),
            },
            'funds': {
                'requests': payment_requests.count(),
                'paid_requests': payment_requests.filter(status='paid').count(),
                'payment_records': PaymentRecord.objects.filter(project=project).count(),
                'receivable_records': ReceivableRecord.objects.filter(project=project).count(),
            },
            'railway': {
                'plans': RailwayPlan.objects.filter(project=project).count(),
                'train_groups': project.train_groups.count(),
                'arrived_train_groups': project.train_groups.filter(status__in=['arrived', 'unloading', 'completed']).count(),
            },
            'transport': {
                'vehicle_requests': VehicleRequest.objects.filter(project=project).count(),
                'tasks': transport_tasks.count(),
                'completed_tasks': transport_tasks.filter(status='completed').count(),
                'in_transit_tasks': transport_tasks.filter(status='in_transit').count(),
            },
            'handling': {
                'arrival_notices': ArrivalNotice.objects.filter(project=project).count(),
                'receipts': GoodsReceipt.objects.filter(project=project).count(),
                'confirmed_receipts': GoodsReceipt.objects.filter(project=project, status='confirmed').count(),
            },
            'weighing': {
                'records': weighing_records.count(),
                'abnormal_records': weighing_records.exclude(abnormal_flag='').count(),
            },
            'quality': {
                'requests': InspectionRequest.objects.filter(project=project).count(),
                'results': InspectionResult.objects.filter(sample__project=project).count(),
                'reports': ReportUpload.objects.filter(project=project).count(),
                'settlement_reports': ReportUpload.objects.filter(project=project, is_settlement_basis=True).count(),
            },
            'settlement': {
                'purchase': PurchaseSettlement.objects.filter(project=project).count(),
                'sales': SalesSettlement.objects.filter(project=project).count(),
                'completed': PurchaseSettlement.objects.filter(project=project, status__in=['settled', 'closed']).count()
                    + SalesSettlement.objects.filter(project=project, status__in=['settled', 'closed']).count(),
            },
            'inventory': {
                'virtual': VirtualWarehouse.objects.filter(project=project).count(),
                'in_transit': InTransitInventory.objects.filter(project=project).count(),
                'quality_pending': QualityPendingInventory.objects.filter(project=project).count(),
                'physical': PhysicalInventory.objects.filter(project=project).count(),
            },
        }

    def _blockers(self, project, metrics):
        blockers = []
        if not project.purchase_contract_id:
            blockers.append({'code': 'purchase_contract_missing', 'level': 'danger', 'message': '未关联采购合同'})
        if metrics['documents']['missing_or_unapproved']:
            blockers.append({
                'code': 'documents_unapproved',
                'level': 'warning',
                'message': f"还有 {metrics['documents']['missing_or_unapproved']} 项必传资料未审核通过",
            })
        if project.status in ['approved', 'pending_payment'] and metrics['funds']['paid_requests'] == 0:
            blockers.append({'code': 'prepayment_missing', 'level': 'warning', 'message': '80%预付款尚未确认到账'})
        if project.status in ['paid', 'pending_vehicle'] and not project.unload_place:
            blockers.append({'code': 'unload_place_missing', 'level': 'danger', 'message': '卸货具体位置尚未明确'})
        if project.is_three_train_batch and metrics['railway']['train_groups'] < project.train_group_count:
            blockers.append({
                'code': 'train_groups_incomplete',
                'level': 'warning',
                'message': f"计划 {project.train_group_count} 列，当前仅建立 {metrics['railway']['train_groups']} 个列车组",
            })
        active_exceptions = project.exceptions.exclude(status__in=['resolved', 'closed']).count()
        if active_exceptions:
            blockers.append({'code': 'active_exceptions', 'level': 'danger', 'message': f'存在 {active_exceptions} 个未关闭异常'})
        return blockers

    def _summary_item(self, project):
        metrics = self._project_metrics(project)
        action_title, action_hint = self.NEXT_ACTIONS.get(project.status, ('查看批次', '检查当前批次状态'))
        return {
            'id': project.id,
            'project_no': project.project_no,
            'project_name': project.project_name,
            'status': project.status,
            'status_label': self.STATUS_LABELS.get(project.status, project.status),
            'actual_qty': project.actual_qty,
            'plan_departure_date': project.plan_departure_date,
            'plan_arrival_date': project.plan_arrival_date,
            'next_action': {'title': action_title, 'hint': action_hint},
            'blockers': self._blockers(project, metrics),
            'progress': self._progress_percent(project.status),
            'updated_at': project.updated_at,
        }

    @staticmethod
    def _progress_percent(status):
        order = [
            'draft', 'pending_doc', 'pending_approval', 'approved', 'pending_payment', 'paid',
            'pending_vehicle', 'vehicle_assigned', 'loading', 'departed', 'in_transit', 'arrived',
            'pending_unload', 'unloading', 'unloaded', 'pending_weighing', 'pending_quality',
            'pending_settlement', 'settled', 'archived',
        ]
        if status == 'exception':
            return 0
        try:
            return round(order.index(status) / (len(order) - 1) * 100)
        except ValueError:
            return 0

    @action(detail=False, methods=['get'], url_path='workbench-summary')
    def workbench_summary(self, request):
        projects = self.filter_queryset(self.get_queryset()).select_related(
            'purchase_contract', 'sale_contract', 'receiver_partner', 'arrival_station'
        )[:100]
        items = [self._summary_item(project) for project in projects]
        return Response({
            'generated_at': timezone.now(),
            'counts': {
                'total': len(items),
                'active': sum(1 for item in items if item['status'] not in ['settled', 'archived']),
                'blocked': sum(1 for item in items if item['blockers']),
                'exception': sum(1 for item in items if item['status'] == 'exception'),
            },
            'items': items,
        })

    @action(detail=True, methods=['get'], url_path='workbench')
    def workbench(self, request, pk=None):
        project = self.get_object()
        metrics = self._project_metrics(project)
        action_title, action_hint = self.NEXT_ACTIONS.get(project.status, ('查看批次', '检查当前批次状态'))
        stages = [
            {'key': 'contract', 'label': '合同资料', 'complete': bool(project.purchase_contract_id)},
            {'key': 'documents', 'label': '单证审核', 'complete': metrics['documents']['required'] > 0 and metrics['documents']['missing_or_unapproved'] == 0},
            {'key': 'funds', 'label': '80%资金', 'complete': metrics['funds']['paid_requests'] > 0},
            {'key': 'vehicle', 'label': '请车', 'complete': metrics['transport']['vehicle_requests'] > 0},
            {'key': 'railway', 'label': '三列铁路', 'complete': metrics['railway']['train_groups'] >= project.train_group_count},
            {'key': 'arrival', 'label': '到站短倒', 'complete': metrics['handling']['arrival_notices'] > 0},
            {'key': 'weighing', 'label': '过磅签收', 'complete': metrics['weighing']['records'] > 0 and metrics['handling']['confirmed_receipts'] > 0},
            {'key': 'quality', 'label': '质检', 'complete': metrics['quality']['settlement_reports'] > 0},
            {'key': 'settlement', 'label': '结算库存', 'complete': metrics['settlement']['completed'] >= 2},
        ]
        return Response({
            'generated_at': timezone.now(),
            'project': ProjectSerializer(project).data,
            'status_label': self.STATUS_LABELS.get(project.status, project.status),
            'progress': self._progress_percent(project.status),
            'next_action': {'title': action_title, 'hint': action_hint},
            'blockers': self._blockers(project, metrics),
            'stages': stages,
            'metrics': metrics,
            'train_groups': list(project.train_groups.values(
                'id', 'train_group_code', 'train_no', 'planned_qty', 'actual_qty',
                'departure_time', 'arrival_time', 'status'
            )),
            'timeline': ProjectStatusHistorySerializer(project.status_history.all(), many=True).data,
            'exceptions': ProjectExceptionSerializer(project.exceptions.all(), many=True).data,
        })

    def perform_create(self, serializer):
        project = serializer.save()
        ProjectStatusHistory.objects.create(
            project=project,
            event_type='created',
            to_status=project.status,
            operator=self.request.user.username if self.request else 'system',
            remark=f'批次 {project.project_no} 创建',
        )

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        project = serializer.save()
        new_status = project.status
        if old_status != new_status:
            ProjectStatusHistory.objects.create(
                project=project,
                event_type='status_change',
                from_status=old_status,
                to_status=new_status,
                operator=self.request.user.username if self.request else 'system',
                remark=f'状态从 {old_status} 变更为 {new_status}',
            )


class ProjectExceptionViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = ProjectException.objects.all()
    serializer_class = ProjectExceptionSerializer

    def perform_create(self, serializer):
        exc = serializer.save()
        ProjectStatusHistory.objects.create(
            project=exc.project,
            event_type='exception_reported',
            to_status=exc.project.status,
            operator=self.request.user.username if self.request else 'system',
            remark=f'异常上报：{exc.get_exception_type_display()} - {exc.description[:50]}',
        )

    def perform_update(self, serializer):
        exc = serializer.save()
        if exc.status == 'resolved':
            ProjectStatusHistory.objects.create(
                project=exc.project,
                event_type='exception_resolved',
                remark=f'异常 {exc.exception_no} 已解决',
            )

    @action(detail=True, methods=['post'])
    def handle(self, request, pk=None):
        exc = self.get_object()
        target_status = request.data.get('status', 'handling')
        resolution = request.data.get('resolution', '').strip()
        if target_status not in {'handling', 'resolved', 'closed'}:
            return Response({'status': ['不支持的处理状态。']}, status=status.HTTP_400_BAD_REQUEST)
        if target_status in {'resolved', 'closed'} and not resolution:
            return Response({'resolution': ['解决或关闭异常时必须填写处理结果。']}, status=status.HTTP_400_BAD_REQUEST)
        exc.status = target_status
        exc.handler = request.user.username
        exc.handled_at = timezone.now()
        exc.resolution = resolution
        exc.save(update_fields=['status', 'handler', 'handled_at', 'resolution'])
        if target_status == 'resolved':
            ProjectStatusHistory.objects.create(
                project=exc.project,
                event_type='exception_resolved',
                operator=request.user.username,
                remark=f'异常 {exc.exception_no} 已解决：{resolution[:80]}',
            )
        return Response({'message': '异常处理已保存', 'status': exc.status, 'handler': exc.handler})


class ProjectStatusHistoryViewSet(viewsets.ModelViewSet):
    queryset = ProjectStatusHistory.objects.all()
    serializer_class = ProjectStatusHistorySerializer
