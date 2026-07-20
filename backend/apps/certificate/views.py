from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.permissions import RolePermission, user_has_permission
from apps.project.models import Project

from .models import (
    CertificateLevel,
    CertificateRecord,
    CertificateStatus,
    CertificateTemplate,
)


READY_STATUSES = [CertificateStatus.APPROVED, CertificateStatus.ARCHIVED]
RECORD_ACTION_PERMISSIONS = {
    CertificateStatus.NOT_UPLOADED: (
        ('upload', 'certificate.add_certificaterecord'),
        ('revise', 'certificate.change_certificaterecord'),
        ('delete', 'certificate.delete_certificaterecord'),
    ),
    CertificateStatus.UPLOADED: (
        ('revise', 'certificate.change_certificaterecord'),
        ('submit', 'certificate.add_certificaterecord'),
    ),
    CertificateStatus.PENDING: (
        ('approve', 'certificate.change_certificaterecord'),
        ('reject', 'certificate.change_certificaterecord'),
    ),
    CertificateStatus.REJECTED: (
        ('re_upload', 'certificate.add_certificaterecord'),
    ),
    CertificateStatus.APPROVED: (
        ('archive', 'certificate.change_certificaterecord'),
    ),
}


def _boolean_param(value, field):
    if value in (None, ''):
        return None
    normalized = str(value).lower()
    if normalized in {'true', '1'}:
        return True
    if normalized in {'false', '0'}:
        return False
    raise serializers.ValidationError({field: ['请输入 true 或 false。']})


def _date_param(value, field):
    if not value:
        return None
    parsed = parse_date(value)
    if parsed is None:
        raise serializers.ValidationError({field: ['日期格式必须为 YYYY-MM-DD。']})
    return parsed


def _positive_int_param(value, field, *, maximum=None):
    if value in (None, ''):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise serializers.ValidationError({field: ['请输入正整数。']})
    if parsed <= 0 or (maximum is not None and parsed > maximum):
        suffix = f'，且不能超过 {maximum}' if maximum is not None else ''
        raise serializers.ValidationError({field: [f'请输入正整数{suffix}。']})
    return parsed


def _record_allowed_actions(record, user):
    actions = []
    for action_name, permission_code in RECORD_ACTION_PERMISSIONS.get(record.status, ()):
        if action_name == 'delete' and (record.file_path or record.history):
            continue
        if user_has_permission(user, permission_code):
            actions.append(action_name)
    return actions


def _normalize_storage_path(value):
    path = (value or '').strip()
    if path.startswith('/media/'):
        path = path[len('/media/'):]
    path = path.lstrip('/')
    if not path.startswith('uploads/') or '..' in path.split('/'):
        raise serializers.ValidationError(
            '请通过系统文件上传接口选择文件。',
        )
    return path


class CertificateTemplateSerializer(serializers.ModelSerializer):
    name_label = serializers.CharField(source='get_name_display', read_only=True)
    level_label = serializers.CharField(source='get_level_display', read_only=True)

    class Meta:
        model = CertificateTemplate
        fields = [
            'id', 'name', 'name_label', 'level', 'level_label', 'is_required',
            'valid_days', 'remark', 'is_active', 'created_at',
        ]
        read_only_fields = ['created_at']

    def validate_valid_days(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError('有效期天数必须大于 0，留空表示长期有效。')
        return value

    def validate(self, attrs):
        name = attrs.get('name', getattr(self.instance, 'name', None))
        level = attrs.get('level', getattr(self.instance, 'level', None))
        is_active = attrs.get('is_active', getattr(self.instance, 'is_active', True))
        if is_active and name and level:
            duplicates = CertificateTemplate.objects.filter(
                name=name, level=level, is_active=True,
            )
            if self.instance:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise serializers.ValidationError({
                    'name': ['同一层级已经存在启用中的同类型模板。'],
                })
        return attrs


class CertificateRecordBaseSerializer(serializers.ModelSerializer):
    project_no = serializers.CharField(source='project.project_no', read_only=True)
    project_name = serializers.CharField(source='project.project_name', read_only=True)
    project_status = serializers.CharField(source='project.status', read_only=True)
    project_status_label = serializers.CharField(
        source='project.get_status_display', read_only=True,
    )
    trade_chain = serializers.IntegerField(
        source='project.trade_chain_id', read_only=True, allow_null=True,
    )
    trade_chain_no = serializers.CharField(
        source='project.trade_chain.chain_no', read_only=True, allow_null=True,
    )
    level_label = serializers.CharField(source='get_level_display', read_only=True)
    cert_type_label = serializers.CharField(
        source='get_cert_type_display', read_only=True,
    )
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    file_url = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    is_expiring = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    def get_file_url(self, obj):
        return obj.file_url()

    def get_is_expired(self, obj):
        return bool(obj.expire_date and obj.expire_date < timezone.localdate())

    def get_is_expiring(self, obj):
        if not obj.expire_date:
            return False
        today = timezone.localdate()
        return today <= obj.expire_date <= today + timedelta(days=30)

    def get_allowed_actions(self, obj):
        request = self.context.get('request')
        return _record_allowed_actions(obj, request.user) if request else []


class CertificateRecordListSerializer(CertificateRecordBaseSerializer):
    class Meta:
        model = CertificateRecord
        fields = [
            'id', 'project', 'project_no', 'project_name', 'project_status',
            'project_status_label', 'trade_chain', 'trade_chain_no', 'level',
            'level_label', 'cert_type', 'cert_type_label', 'is_required',
            'certificate_no', 'issuer', 'issue_date', 'expire_date',
            'file_path', 'file_name', 'file_url', 'status', 'status_label',
            'reviewer', 'reviewed_at', 'review_remark', 'archived_at',
            'archive_location', 'remark', 'created_at', 'updated_at',
            'is_expired', 'is_expiring', 'allowed_actions',
        ]


class CertificateRecordDetailSerializer(CertificateRecordBaseSerializer):
    class Meta:
        model = CertificateRecord
        fields = CertificateRecordListSerializer.Meta.fields + ['history']


class CertificateRecordWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateRecord
        fields = [
            'project', 'level', 'cert_type', 'is_required', 'certificate_no',
            'issuer', 'issue_date', 'expire_date', 'file_path', 'file_name',
            'remark',
        ]
        extra_kwargs = {
            'file_path': {'required': False, 'allow_blank': True},
            'file_name': {'required': False, 'allow_blank': True},
        }

    def validate(self, attrs):
        issue_date = attrs.get('issue_date', getattr(self.instance, 'issue_date', None))
        expire_date = attrs.get('expire_date', getattr(self.instance, 'expire_date', None))
        if issue_date and expire_date and expire_date < issue_date:
            raise serializers.ValidationError({
                'expire_date': ['到期日期不能早于签发日期。'],
            })
        return attrs

    def validate_file_path(self, value):
        if not value:
            return ''
        return _normalize_storage_path(value)

    def to_representation(self, instance):
        return CertificateRecordDetailSerializer(instance, context=self.context).data


class CertificateFileSerializer(serializers.Serializer):
    file_path = serializers.CharField(max_length=500)
    file_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    certificate_no = serializers.CharField(required=False, allow_blank=True, max_length=100)
    issuer = serializers.CharField(required=False, allow_blank=True, max_length=200)
    issue_date = serializers.DateField(required=False, allow_null=True)
    expire_date = serializers.DateField(required=False, allow_null=True)
    remark = serializers.CharField(required=False, allow_blank=True)

    def validate_file_path(self, value):
        if not value.strip():
            raise serializers.ValidationError('请先上传单证文件。')
        return _normalize_storage_path(value)

    def validate(self, attrs):
        issue_date = attrs.get('issue_date')
        expire_date = attrs.get('expire_date')
        if issue_date and expire_date and expire_date < issue_date:
            raise serializers.ValidationError({
                'expire_date': ['到期日期不能早于签发日期。'],
            })
        return attrs


class CertificateApproveSerializer(serializers.Serializer):
    remark = serializers.CharField(required=False, allow_blank=True)


class CertificateRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False, trim_whitespace=True)


class CertificateArchiveSerializer(serializers.Serializer):
    archive_location = serializers.CharField(
        required=False, allow_blank=True, max_length=200,
    )


class CertificateTemplateViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = CertificateTemplate.objects.all()
    serializer_class = CertificateTemplateSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('name'):
            queryset = queryset.filter(name=params['name'])
        if params.get('level'):
            valid_levels = {value for value, _ in CertificateLevel.choices}
            if params['level'] not in valid_levels:
                raise serializers.ValidationError({'level': ['无效的单证层级。']})
            queryset = queryset.filter(level=params['level'])
        for field in ('is_required', 'is_active'):
            value = _boolean_param(params.get(field), field)
            if value is not None:
                queryset = queryset.filter(**{field: value})
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(Q(remark__icontains=search) | Q(name__icontains=search))
        return queryset

    def destroy(self, request, *args, **kwargs):
        template = self.get_object()
        if CertificateRecord.objects.filter(
            cert_type=template.name, level=template.level,
        ).exists():
            return Response(
                {'detail': '该模板类型已经存在业务记录，请停用而不是删除。'},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)


class CertificateRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    queryset = CertificateRecord.objects.select_related(
        'project', 'project__trade_chain',
    )
    serializer_class = CertificateRecordDetailSerializer
    permission_code_map = {
        'summary': 'certificate.view_certificaterecord',
        'checklist': 'certificate.view_certificaterecord',
        'project_options': 'certificate.view_certificaterecord',
        'workbench': 'certificate.view_certificaterecord',
        'upload': 'certificate.add_certificaterecord',
        're_upload': 'certificate.add_certificaterecord',
        'submit': 'certificate.add_certificaterecord',
        'approve': 'certificate.change_certificaterecord',
        'reject': 'certificate.change_certificaterecord',
        'archive': 'certificate.change_certificaterecord',
    }

    def get_serializer_class(self):
        if self.action == 'list':
            return CertificateRecordListSerializer
        if self.action in {'create', 'update', 'partial_update'}:
            return CertificateRecordWriteSerializer
        return CertificateRecordDetailSerializer

    def _filtered_queryset(self, *, include_status=True):
        queryset = self.queryset.all()
        params = self.request.query_params

        project_id = _positive_int_param(params.get('project'), 'project')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        trade_chain_id = _positive_int_param(params.get('trade_chain'), 'trade_chain')
        if trade_chain_id:
            queryset = queryset.filter(project__trade_chain_id=trade_chain_id)

        cert_type = params.get('cert_type', '').strip()
        if cert_type:
            valid_types = {value for value, _ in CertificateRecord._meta.get_field('cert_type').choices}
            if cert_type not in valid_types:
                raise serializers.ValidationError({'cert_type': ['无效的资料类型。']})
            queryset = queryset.filter(cert_type=cert_type)
        level = params.get('level', '').strip()
        if level:
            valid_levels = {value for value, _ in CertificateLevel.choices}
            if level not in valid_levels:
                raise serializers.ValidationError({'level': ['无效的单证层级。']})
            queryset = queryset.filter(level=level)

        required = _boolean_param(params.get('is_required'), 'is_required')
        if required is not None:
            queryset = queryset.filter(is_required=required)

        if include_status and params.get('status'):
            raw_statuses = [item.strip() for item in params['status'].split(',') if item.strip()]
            if raw_statuses == ['ready']:
                statuses = READY_STATUSES
            elif raw_statuses == ['attention']:
                statuses = [
                    CertificateStatus.NOT_UPLOADED,
                    CertificateStatus.UPLOADED,
                    CertificateStatus.PENDING,
                    CertificateStatus.REJECTED,
                ]
            else:
                valid_statuses = {value for value, _ in CertificateStatus.choices}
                invalid = sorted(set(raw_statuses) - valid_statuses)
                if invalid:
                    raise serializers.ValidationError({
                        'status': [f"无效状态：{', '.join(invalid)}。"],
                    })
                statuses = raw_statuses
            queryset = queryset.filter(status__in=statuses)

        expired = _boolean_param(params.get('expired'), 'expired')
        today = timezone.localdate()
        if expired is True:
            queryset = queryset.filter(expire_date__lt=today)
        elif expired is False:
            queryset = queryset.filter(Q(expire_date__isnull=True) | Q(expire_date__gte=today))

        expiring_days = _positive_int_param(
            params.get('expiring_days'), 'expiring_days', maximum=365,
        )
        if expiring_days:
            queryset = queryset.filter(
                expire_date__gte=today,
                expire_date__lte=today + timedelta(days=expiring_days),
            )

        for field in ('issue_date', 'expire_date'):
            start = _date_param(params.get(f'{field}_from'), f'{field}_from')
            end = _date_param(params.get(f'{field}_to'), f'{field}_to')
            if start and end and end < start:
                raise serializers.ValidationError({
                    f'{field}_to': ['结束日期不能早于开始日期。'],
                })
            if start:
                queryset = queryset.filter(**{f'{field}__gte': start})
            if end:
                queryset = queryset.filter(**{f'{field}__lte': end})

        created_from = _date_param(params.get('created_at_from'), 'created_at_from')
        created_to = _date_param(params.get('created_at_to'), 'created_at_to')
        if created_from and created_to and created_to < created_from:
            raise serializers.ValidationError({
                'created_at_to': ['结束日期不能早于开始日期。'],
            })
        if created_from:
            queryset = queryset.filter(created_at__date__gte=created_from)
        if created_to:
            queryset = queryset.filter(created_at__date__lte=created_to)

        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(project__project_no__icontains=search)
                | Q(project__project_name__icontains=search)
                | Q(project__trade_chain__chain_no__icontains=search)
                | Q(certificate_no__icontains=search)
                | Q(issuer__icontains=search)
                | Q(file_name__icontains=search)
                | Q(archive_location__icontains=search)
            )
        return queryset.order_by('-created_at', '-id')

    def get_queryset(self):
        return self._filtered_queryset()

    @transaction.atomic
    def perform_create(self, serializer):
        record = serializer.save()
        if record.file_path:
            record.upload(
                record.file_path,
                record.file_name,
                self.request.user.get_username(),
            )

    def update(self, request, *args, **kwargs):
        record = self.get_object()
        if record.status not in {
            CertificateStatus.NOT_UPLOADED, CertificateStatus.UPLOADED,
        }:
            return Response(
                {'detail': '只有未上传或已上传未提交的单证可以普通修订。'},
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )
        protected = {'file_path', 'file_name', 'status', 'reviewer', 'reviewed_at',
                     'review_remark', 'archived_at', 'archive_location', 'history'}
        attempted = sorted(protected.intersection(request.data.keys()))
        if attempted:
            return Response(
                {field: ['该字段只能通过单证业务动作修改。'] for field in attempted},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if record.status == CertificateStatus.UPLOADED:
            immutable = {'project', 'level', 'cert_type', 'is_required'}
            attempted = sorted(immutable.intersection(request.data.keys()))
            if attempted:
                return Response(
                    {field: ['已上传的凭证不能再修改关系或必传属性。'] for field in attempted},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        record = self.get_object()
        if record.status != CertificateStatus.NOT_UPLOADED:
            return Response(
                {'detail': '只有尚未上传的空白单证草稿可以删除。'},
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )
        if record.file_path or record.history:
            return Response(
                {'detail': '该单证已留下文件或操作事实，不能删除。'},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)

    def _get_locked_object(self):
        instance = self.get_object()
        return self.queryset.select_for_update().get(pk=instance.pk)

    def _run_action(self, record, callback, success_message):
        try:
            callback()
        except ValueError as exc:
            transaction.set_rollback(True)
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        record.refresh_from_db()
        return Response({
            'message': success_message,
            'record': CertificateRecordDetailSerializer(
                record, context={'request': self.request},
            ).data,
        })

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self._filtered_queryset(include_status=False)
        today = timezone.localdate()
        in_thirty_days = today + timedelta(days=30)
        aggregate = queryset.aggregate(
            total=Count('id'),
            required=Count('id', filter=Q(is_required=True)),
            approved_or_archived=Count('id', filter=Q(status__in=READY_STATUSES)),
            ready=Count(
                'id',
                filter=(
                    Q(status__in=READY_STATUSES)
                    & (Q(expire_date__isnull=True) | Q(expire_date__gte=today))
                ),
            ),
            pending=Count('id', filter=Q(status=CertificateStatus.PENDING)),
            rejected=Count('id', filter=Q(status=CertificateStatus.REJECTED)),
            expired=Count('id', filter=Q(expire_date__lt=today)),
            expiring=Count(
                'id',
                filter=Q(expire_date__gte=today, expire_date__lte=in_thirty_days),
            ),
            projects=Count('project_id', distinct=True),
        )
        by_status = {value: 0 for value, _ in CertificateStatus.choices}
        # Clear the ledger ordering before grouping.  Otherwise Django adds the
        # ordered columns to GROUP BY, which turns repeated statuses into
        # multiple one-row groups and undercounts the status cards.
        for row in queryset.order_by().values('status').annotate(count=Count('id')):
            by_status[row['status']] = row['count']
        aggregate['by_status'] = by_status
        aggregate['scope'] = {
            'record_level': 'project',
            'description': '当前记录都通过 project 外键关联批次；level 仅为分类标签。',
        }
        return Response(aggregate)

    def _checklist_project_queryset(self):
        queryset = Project.objects.select_related('trade_chain').all()
        params = self.request.query_params
        project_id = _positive_int_param(params.get('project'), 'project')
        if project_id:
            queryset = queryset.filter(pk=project_id)
        trade_chain_id = _positive_int_param(params.get('trade_chain'), 'trade_chain')
        if trade_chain_id:
            queryset = queryset.filter(trade_chain_id=trade_chain_id)
        if params.get('project_status'):
            valid_statuses = {value for value, _ in Project._meta.get_field('status').choices}
            if params['project_status'] not in valid_statuses:
                raise serializers.ValidationError({'project_status': ['无效的批次状态。']})
            queryset = queryset.filter(status=params['project_status'])
        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(project_no__icontains=search)
                | Q(project_name__icontains=search)
                | Q(trade_chain__chain_no__icontains=search)
            )
        return queryset.order_by('-created_at', '-id')

    @action(detail=False, methods=['get'], url_path='project-options')
    def project_options(self, request):
        projects = self._checklist_project_queryset()
        page = self.paginate_queryset(projects)
        selected = page if page is not None else projects
        rows = [{
            'id': project.id,
            'project_no': project.project_no,
            'project_name': project.project_name,
            'status': project.status,
            'status_label': project.get_status_display(),
            'trade_chain': project.trade_chain_id,
            'trade_chain_no': (
                project.trade_chain.chain_no if project.trade_chain_id else ''
            ),
        } for project in selected]
        if page is not None:
            return self.get_paginated_response(rows)
        return Response(rows)

    @action(detail=False, methods=['get'])
    def checklist(self, request):
        projects = self._checklist_project_queryset()
        project_list = list(projects)
        templates = list(
            CertificateTemplate.objects.filter(
                is_active=True,
                is_required=True,
                level=CertificateLevel.BATCH,
            ).order_by('name', 'id')
        )
        templates_by_type = {}
        for template in templates:
            templates_by_type.setdefault(template.name, template)
        template_types = list(templates_by_type)
        today = timezone.localdate()

        summary = {
            'projects': len(project_list),
            'required_types': len(template_types),
            'complete_projects': 0,
            'attention_projects': 0,
            'attention_items': 0,
        }
        records = CertificateRecord.objects.select_related(
            'project', 'project__trade_chain',
        ).filter(
            project_id__in=[project.id for project in project_list],
            cert_type__in=template_types,
            level=CertificateLevel.BATCH,
        ).order_by('project_id', 'cert_type', '-created_at', '-id')
        latest = {}
        for record in records:
            latest.setdefault((record.project_id, record.cert_type), record)

        if template_types:
            valid_counts = {}
            for project in project_list:
                valid_counts[project.id] = sum(
                    1 for cert_type in template_types
                    if (
                        (record := latest.get((project.id, cert_type)))
                        and record.status in READY_STATUSES
                        and (not record.expire_date or record.expire_date >= today)
                    )
                )
            summary['complete_projects'] = sum(
                count >= len(template_types) for count in valid_counts.values()
            )
            summary['attention_projects'] = summary['projects'] - summary['complete_projects']
            summary['attention_items'] = sum(
                max(len(template_types) - count, 0) for count in valid_counts.values()
            )

        page = self.paginate_queryset(projects)
        page_projects = list(page if page is not None else project_list)

        rows = []
        for project in page_projects:
            items = []
            valid_count = 0
            reviewed_count = 0
            for cert_type, template in templates_by_type.items():
                record = latest.get((project.id, cert_type))
                if record is None:
                    state = 'missing'
                elif record.expire_date and record.expire_date < today:
                    state = 'expired'
                else:
                    state = record.status
                if record and record.status in READY_STATUSES:
                    reviewed_count += 1
                    if state != 'expired':
                        valid_count += 1
                items.append({
                    'template_id': template.id,
                    'cert_type': cert_type,
                    'cert_type_label': template.get_name_display(),
                    'valid_days': template.valid_days,
                    'state': state,
                    'record': (
                        CertificateRecordListSerializer(
                            record, context={'request': request},
                        ).data if record else None
                    ),
                })
            required_count = len(template_types)
            attention_count = max(required_count - valid_count, 0)
            rows.append({
                'id': project.id,
                'project_no': project.project_no,
                'project_name': project.project_name,
                'project_status': project.status,
                'project_status_label': project.get_status_display(),
                'trade_chain': project.trade_chain_id,
                'trade_chain_no': (
                    project.trade_chain.chain_no if project.trade_chain_id else ''
                ),
                'required_count': required_count,
                'reviewed_count': reviewed_count,
                'valid_count': valid_count,
                'attention_count': attention_count,
                'completion_rate': (
                    round(valid_count / required_count * 100, 2)
                    if required_count else None
                ),
                'state': (
                    'no_template' if not required_count
                    else 'complete' if not attention_count
                    else 'attention'
                ),
                'items': items,
            })

        scope = {
            'source': 'current_active_batch_templates',
            'is_snapshot': False,
            'can_block': False,
            'description': (
                '按当前启用的批次级必填模板与每类最新记录对比；不是合同或批次启动时的清单快照，'
                'D11 未确认前仅用于提醒和人工核对。'
            ),
        }
        if page is not None:
            response = self.get_paginated_response(rows)
            response.data['summary'] = summary
            response.data['scope'] = scope
            return response
        return Response({'count': len(rows), 'results': rows, 'summary': summary, 'scope': scope})

    @action(detail=True, methods=['get'])
    def workbench(self, request, pk=None):
        record = self.get_object()
        project = record.project
        can_view_contracts = user_has_permission(request.user, 'contract.view_contract')
        contracts = []
        if can_view_contracts:
            seen = set()
            for link in project.contract_links.select_related('contract').all():
                seen.add(link.contract_id)
                contracts.append({
                    'id': link.contract_id,
                    'contract_no': link.contract.contract_no,
                    'title': link.contract.title,
                    'role': link.role,
                    'role_label': link.get_role_display(),
                    'is_primary': link.is_primary,
                })
            for old_contract, role, label in (
                (project.purchase_contract, 'purchase', '采购'),
                (project.sale_contract, 'sales', '销售'),
            ):
                if old_contract and old_contract.id not in seen:
                    contracts.append({
                        'id': old_contract.id,
                        'contract_no': old_contract.contract_no,
                        'title': old_contract.title,
                        'role': role,
                        'role_label': label,
                        'is_primary': True,
                    })

        project_records = CertificateRecord.objects.filter(project=project)
        record_statuses = {
            row['status']: row['count']
            for row in project_records.order_by().values('status').annotate(count=Count('id'))
        }

        sections = {}
        if user_has_permission(request.user, 'payment.view_paymentrequest'):
            from apps.payment.models import PaymentRequest
            payment_qs = PaymentRequest.objects.filter(project=project)
            sections['funds'] = {
                'available': True,
                'route': f'/payment/request?project={project.id}',
                'count': payment_qs.count(),
                'by_status': {
                    row['status']: row['count']
                    for row in payment_qs.order_by().values('status').annotate(count=Count('id'))
                },
            }
        else:
            sections['funds'] = {'available': False}

        can_view_railway = user_has_permission(
            request.user, 'logistics.view_railwayplan',
        )
        can_view_vehicle = user_has_permission(
            request.user, 'logistics.view_vehiclerequest',
        )
        if can_view_railway or can_view_vehicle:
            from apps.logistics.models import RailwayPlan, VehicleRequest
            sections['transport'] = {
                'available': True,
                'route': (
                    f'/logistics/railway?project={project.id}'
                    if can_view_railway else f'/logistics/request?project={project.id}'
                ),
                'railway_plan_count': (
                    RailwayPlan.objects.filter(project=project).count()
                    if can_view_railway else None
                ),
                'vehicle_request_count': (
                    VehicleRequest.objects.filter(project=project).count()
                    if can_view_vehicle else None
                ),
            }
        else:
            sections['transport'] = {'available': False}

        can_view_inspection = user_has_permission(
            request.user, 'quality.view_inspectionrequest',
        )
        can_view_report = user_has_permission(
            request.user, 'quality.view_reportupload',
        )
        if can_view_inspection or can_view_report:
            from apps.quality.models import InspectionRequest, ReportUpload
            sections['quality'] = {
                'available': True,
                'route': (
                    f'/quality/request?project={project.id}'
                    if can_view_inspection else f'/quality/report?project={project.id}'
                ),
                'request_count': (
                    InspectionRequest.objects.filter(project=project).count()
                    if can_view_inspection else None
                ),
                'report_count': (
                    ReportUpload.objects.filter(project=project).count()
                    if can_view_report else None
                ),
            }
        else:
            sections['quality'] = {'available': False}

        can_view_purchase = user_has_permission(
            request.user, 'settlement.view_purchasesettlement',
        )
        can_view_sales = user_has_permission(
            request.user, 'settlement.view_salessettlement',
        )
        if can_view_purchase or can_view_sales:
            from apps.settlement.models import PurchaseSettlement, SalesSettlement
            sections['settlements'] = {
                'available': True,
                'route': f'/settlement?project={project.id}',
                'purchase_count': (
                    PurchaseSettlement.objects.filter(project=project).count()
                    if can_view_purchase else None
                ),
                'sales_count': (
                    SalesSettlement.objects.filter(project=project).count()
                    if can_view_sales else None
                ),
            }
        else:
            sections['settlements'] = {'available': False}

        allowed_actions = _record_allowed_actions(record, request.user)
        next_action = allowed_actions[0] if allowed_actions else ''
        next_step_map = {
            'upload': '上传文件并补齐资料信息',
            'revise': '核对资料元数据',
            'submit': '提交单证审核',
            'approve': '审核通过或驳回',
            'reject': '审核通过或驳回',
            're_upload': '根据驳回原因重新上传',
            'archive': '确认归档位置并归档',
        }
        return Response({
            'record': CertificateRecordDetailSerializer(
                record, context={'request': request},
            ).data,
            'allowed_actions': allowed_actions,
            'next_step': {
                'action': next_action,
                'label': next_step_map.get(next_action, '该单证当前流程已结束'),
            },
            'project': {
                'id': project.id,
                'project_no': project.project_no,
                'project_name': project.project_name,
                'status': project.status,
                'status_label': project.get_status_display(),
                'trade_chain': project.trade_chain_id,
                'trade_chain_no': (
                    project.trade_chain.chain_no if project.trade_chain_id else ''
                ),
                'route': (
                    f'/project/{project.id}/workbench'
                    if user_has_permission(request.user, 'project.view_project') else None
                ),
            },
            'contracts': {
                'available': can_view_contracts,
                'items': contracts if can_view_contracts else [],
            },
            'project_documents': {
                'total': project_records.count(),
                'by_status': record_statuses,
                'required_ready': project_records.filter(
                    is_required=True, status__in=READY_STATUSES,
                ).count(),
                'required_valid': project_records.filter(
                    is_required=True, status__in=READY_STATUSES,
                ).filter(
                    Q(expire_date__isnull=True) | Q(expire_date__gte=timezone.localdate())
                ).count(),
                'required_total': project_records.filter(is_required=True).count(),
                'route': f'/document/upload?project={project.id}',
            },
            'downstream': {
                'scope': 'project_context',
                'description': (
                    '以下数量来自同一批次，不表示该单证记录与某一付款、运输、质检或结算单存在直接外键。'
                ),
                **sections,
            },
        })

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def upload(self, request, pk=None):
        payload = CertificateFileSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self._get_locked_object()

        def upload_record():
            for field in ('certificate_no', 'issuer', 'issue_date', 'expire_date', 'remark'):
                if field in payload.validated_data:
                    setattr(record, field, payload.validated_data[field])
            record.upload(
                payload.validated_data['file_path'],
                payload.validated_data.get('file_name', ''),
                request.user.get_username(),
            )
            record.save(update_fields=[
                'certificate_no', 'issuer', 'issue_date', 'expire_date',
                'remark', 'updated_at',
            ])

        return self._run_action(record, upload_record, '文件已上传')

    @action(detail=True, methods=['post'], url_path='re-upload')
    @transaction.atomic
    def re_upload(self, request, pk=None):
        payload = CertificateFileSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self._get_locked_object()

        def re_upload_record():
            for field in ('certificate_no', 'issuer', 'issue_date', 'expire_date', 'remark'):
                if field in payload.validated_data:
                    setattr(record, field, payload.validated_data[field])
            record.re_upload(
                payload.validated_data['file_path'],
                payload.validated_data.get('file_name', ''),
                request.user.get_username(),
            )
            record.save(update_fields=[
                'certificate_no', 'issuer', 'issue_date', 'expire_date',
                'remark', 'updated_at',
            ])

        return self._run_action(record, re_upload_record, '新版本已上传，请重新提交审核')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def submit(self, request, pk=None):
        record = self._get_locked_object()
        return self._run_action(
            record,
            lambda: record.submit(request.user.get_username()),
            '已提交审核',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def approve(self, request, pk=None):
        payload = CertificateApproveSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self._get_locked_object()
        return self._run_action(
            record,
            lambda: record.approve(
                request.user.get_username(),
                payload.validated_data.get('remark', '').strip(),
            ),
            '审核通过',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def reject(self, request, pk=None):
        payload = CertificateRejectSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self._get_locked_object()
        return self._run_action(
            record,
            lambda: record.reject(
                request.user.get_username(),
                payload.validated_data['reason'],
            ),
            '已驳回',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def archive(self, request, pk=None):
        payload = CertificateArchiveSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        record = self._get_locked_object()
        archive_location = payload.validated_data.get('archive_location', '').strip()
        return self._run_action(
            record,
            lambda: record.archive(
                request.user.get_username(), archive_location,
            ),
            '已归档',
        )
