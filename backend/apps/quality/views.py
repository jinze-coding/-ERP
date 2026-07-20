from decimal import Decimal

from apps.common.permissions import RolePermission
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.api_utils import generate_business_no
from apps.common.pagination import StandardPageNumberPagination
from .models import InspectionRequest, SampleRegistration, InspectionResult, ReportUpload


class InspectionRequestSerializer(serializers.ModelSerializer):
    frozen_after_submit_fields = {
        'project', 'train_group', 'request_type', 'sample_count',
        'sample_description', 'testing_agency', 'expected_date',
    }

    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    train_group_code = serializers.CharField(
        source='train_group.train_group_code', read_only=True, default='',
    )

    class Meta:
        model = InspectionRequest
        fields = '__all__'
        read_only_fields = [
            'request_no', 'status', 'applicant', 'submitted_at', 'approver',
            'approved_at', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None and self.instance.status != 'pending':
            changed = {
                field for field in self.frozen_after_submit_fields
                if field in attrs
                and getattr(attrs[field], 'pk', attrs[field])
                != getattr(
                    getattr(self.instance, field),
                    'pk',
                    getattr(self.instance, field),
                )
            }
            if changed:
                raise serializers.ValidationError({
                    field: '送检申请提交后只允许补充备注。'
                    for field in sorted(changed)
                })

        project = attrs.get('project', getattr(self.instance, 'project', None))
        train_group = attrs.get(
            'train_group', getattr(self.instance, 'train_group', None),
        )
        if train_group and project is None:
            attrs['project'] = train_group.project
        elif train_group and project and train_group.project_id != project.pk:
            raise serializers.ValidationError({
                'train_group': '列车组必须属于所选批次。',
            })
        return attrs


class SampleRegistrationSerializer(serializers.ModelSerializer):
    immutable_relation_fields = {'request', 'project'}
    frozen_after_send_fields = {
        'sample_no', 'sample_name', 'sample_source', 'sampling_time',
        'sampling_location', 'sample_quantity', 'testing_lab', 'lab_contact',
    }

    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')
    request_no = serializers.CharField(source='request.request_no', read_only=True, default='')

    class Meta:
        model = SampleRegistration
        fields = '__all__'
        read_only_fields = [
            'registration_no', 'sample_status', 'received_at', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None:
            changed = {
                field for field in self.immutable_relation_fields
                if field in attrs
                and getattr(attrs[field], 'pk', None)
                != getattr(self.instance, f'{field}_id')
            }
            if changed:
                raise serializers.ValidationError({
                    field: '样品登记创建后不能修改送检申请或所属批次。'
                    for field in sorted(changed)
                })

            if self.instance.sample_status != 'registered':
                frozen_changes = set()
                for field in self.frozen_after_send_fields:
                    if field not in attrs:
                        continue
                    new_value = attrs[field]
                    old_value = getattr(self.instance, field)
                    if getattr(new_value, 'pk', new_value) != getattr(old_value, 'pk', old_value):
                        frozen_changes.add(field)
                if frozen_changes:
                    raise serializers.ValidationError({
                        field: '样品送出后只允许补充备注。'
                        for field in sorted(frozen_changes)
                    })

        inspection_request = attrs.get('request', getattr(self.instance, 'request', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        if inspection_request and inspection_request.project_id:
            if project and project.pk != inspection_request.project_id:
                raise serializers.ValidationError({
                    'project': '批次必须与送检申请所属批次一致。',
                })
            if self.instance is None:
                attrs['project'] = inspection_request.project
        return attrs


class InspectionResultSerializer(serializers.ModelSerializer):
    frozen_after_record_fields = {
        'indicator_name', 'indicator_value', 'indicator_unit', 'standard_value',
        'standard_range_min', 'standard_range_max', 'is_passed', 'test_method',
        'fe_content', 'moisture', 'sulfur', 'phosphorus', 'impurity',
        'particle_size', 'is_qualified', 'report_file_url',
    }

    sample_no = serializers.CharField(source='sample.sample_no', read_only=True)
    sample_name = serializers.CharField(source='sample.sample_name', read_only=True)
    project_no = serializers.CharField(source='sample.project.project_no', read_only=True, default='')

    class Meta:
        model = InspectionResult
        fields = '__all__'
        read_only_fields = [
            'result_no', 'status', 'tester', 'tested_at', 'deduction_amount',
            'reward_amount', 'penalty_amount', 'adjustment_remark',
            'qc_remark',
            'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        sample = attrs.get('sample', getattr(self.instance, 'sample', None))
        if self.instance is None:
            if sample is None or sample.sample_status != 'completed':
                raise serializers.ValidationError({
                    'sample': '检验结果必须关联已完成检测的样品。',
                })
        else:
            if 'sample' in attrs and attrs['sample'].pk != self.instance.sample_id:
                raise serializers.ValidationError({
                    'sample': '检验结果创建后不能改绑样品。',
                })

            if self.instance.status != 'pending':
                changed = set()
                for field in self.frozen_after_record_fields:
                    if field not in attrs:
                        continue
                    new_value = attrs[field]
                    old_value = getattr(self.instance, field)
                    if getattr(new_value, 'pk', new_value) != getattr(old_value, 'pk', old_value):
                        changed.add(field)
                if changed:
                    raise serializers.ValidationError({
                        field: '检验结果完成录入后只允许补充备注。'
                        for field in sorted(changed)
                    })
        return attrs


class QualityAmountAdjustmentSerializer(serializers.Serializer):
    field = serializers.ChoiceField(choices=[
        'deduction_amount', 'reward_amount', 'penalty_amount',
    ])
    value = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0'),
    )
    reason = serializers.CharField(allow_blank=False)


class QualityDisputeSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False)


class ReportUploadSerializer(serializers.ModelSerializer):
    frozen_after_review_fields = {
        'project', 'sample', 'report_type', 'report_title', 'report_date',
        'file_path', 'file_name', 'issuer',
    }

    project_no = serializers.CharField(source='project.project_no', read_only=True, default='')

    class Meta:
        model = ReportUpload
        fields = '__all__'
        read_only_fields = [
            'report_no', 'status', 'uploader', 'uploaded_at', 'reviewer',
            'reviewed_at', 'review_remark', 'is_settlement_basis', 'settlement',
            'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        if self.instance is not None and self.instance.status in {'reviewed', 'archived'}:
            changed = set()
            for field in self.frozen_after_review_fields:
                if field not in attrs:
                    continue
                new_value = attrs[field]
                old_value = getattr(self.instance, field)
                if getattr(new_value, 'pk', new_value) != getattr(old_value, 'pk', old_value):
                    changed.add(field)
            if changed:
                raise serializers.ValidationError({
                    field: '报告审核后不能修改归属、报告来源或文件信息。'
                    for field in sorted(changed)
                })

        sample = attrs.get('sample', getattr(self.instance, 'sample', None))
        project = attrs.get('project', getattr(self.instance, 'project', None))
        if (
            sample
            and (self.instance is None or 'sample' in attrs)
            and sample.sample_status != 'completed'
        ):
            raise serializers.ValidationError({
                'sample': '报告关联的样品必须已完成检测。',
            })
        if sample and sample.project_id:
            if project and project.pk != sample.project_id:
                raise serializers.ValidationError({
                    'project': '报告批次必须与所选样品所属批次一致。',
                })
            if self.instance is None or 'sample' in attrs:
                attrs['project'] = sample.project
        return attrs


class FilteredQualityViewSet(viewsets.ModelViewSet):
    pagination_class = StandardPageNumberPagination
    exact_filters = {}
    search_fields = []

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for param, lookup in self.exact_filters.items():
            if params.get(param):
                queryset = queryset.filter(**{lookup: params[param]})
        search = params.get('search', '').strip()
        if search:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f'{field}__icontains': search})
            queryset = queryset.filter(query)
        return queryset

    def get_locked_object(self):
        instance = self.get_object()
        return self.get_queryset().select_for_update().get(pk=instance.pk)

    def run_action(self, instance, callback, success_message):
        try:
            callback()
        except ValueError as exc:
            transaction.set_rollback(True)
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.refresh_from_db()
        return Response({
            'message': success_message,
            'record': self.get_serializer(instance).data,
        })


class ControlledDestroyMixin:
    def get_destroy_block_reason(self, instance):
        raise NotImplementedError

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        instance = self.get_locked_object()
        reason = self.get_destroy_block_reason(instance)
        if reason:
            return Response(
                {'detail': reason},
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class InspectionRequestViewSet(ControlledDestroyMixin, FilteredQualityViewSet):
    permission_classes = [RolePermission]
    queryset = InspectionRequest.objects.select_related('project', 'train_group')
    serializer_class = InspectionRequestSerializer
    exact_filters = {
        'status': 'status', 'project': 'project_id',
        'train_group': 'train_group_id', 'request_type': 'request_type',
    }
    search_fields = ['request_no', 'project__project_no', 'sample_description', 'testing_agency']

    def perform_create(self, serializer):
        serializer.save(request_no=generate_business_no('QC'), applicant=self.request.user.username)

    def get_destroy_block_reason(self, instance):
        if instance.status != 'pending':
            return '只有待送检申请可以删除。'
        if instance.samples.exists():
            return '送检申请已有样品登记，不能删除。'
        return ''

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def submit(self, request, pk=None):
        inspection = self.get_locked_object()
        return self.run_action(inspection, inspection.submit, '已提交送检')


class SampleRegistrationViewSet(ControlledDestroyMixin, FilteredQualityViewSet):
    permission_classes = [RolePermission]
    queryset = SampleRegistration.objects.select_related('project', 'request')
    serializer_class = SampleRegistrationSerializer
    exact_filters = {
        'status': 'sample_status', 'project': 'project_id', 'request': 'request_id',
    }
    search_fields = ['registration_no', 'sample_no', 'sample_name', 'project__project_no', 'request__request_no']

    def perform_create(self, serializer):
        serializer.save(registration_no=generate_business_no('SMP'))

    def get_destroy_block_reason(self, instance):
        if instance.sample_status != 'registered':
            return '只有尚未送出的已登记样品可以删除。'
        if instance.results.exists() or instance.reports.exists():
            return '样品已有检验结果或报告，不能删除。'
        return ''

    @staticmethod
    def transition_sample(sample, expected_status, target_status, record_received=False):
        if sample.sample_status != expected_status:
            raise ValueError(
                f"样品状态必须为{dict(SampleRegistration.STATUS)[expected_status]}才能执行此操作"
            )
        sample.sample_status = target_status
        update_fields = ['sample_status', 'updated_at']
        if record_received:
            sample.received_at = timezone.now()
            update_fields.append('received_at')
        sample.save(update_fields=update_fields)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def send(self, request, pk=None):
        sample = self.get_locked_object()
        return self.run_action(
            sample,
            lambda: self.transition_sample(sample, 'registered', 'sent'),
            '样品已送检',
        )

    @action(detail=True, methods=['post'], url_path='start-testing')
    @transaction.atomic
    def start_testing(self, request, pk=None):
        sample = self.get_locked_object()
        return self.run_action(
            sample,
            lambda: self.transition_sample(sample, 'sent', 'testing', record_received=True),
            '样品已开始检测',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):
        sample = self.get_locked_object()
        return self.run_action(
            sample,
            lambda: self.transition_sample(sample, 'testing', 'completed'),
            '样品检测已完成',
        )


class InspectionResultViewSet(ControlledDestroyMixin, FilteredQualityViewSet):
    permission_classes = [RolePermission]
    queryset = InspectionResult.objects.select_related('sample', 'sample__project')
    serializer_class = InspectionResultSerializer
    exact_filters = {
        'status': 'status', 'sample': 'sample_id', 'project': 'sample__project_id',
    }
    search_fields = ['result_no', 'indicator_name', 'sample__sample_no', 'sample__project__project_no', 'tester']

    def perform_create(self, serializer):
        serializer.save(result_no=generate_business_no('QRES'))

    def get_destroy_block_reason(self, instance):
        if instance.status != 'pending':
            return '只有待录入检验结果可以删除。'
        return ''

    @staticmethod
    def complete_result(result, tester):
        if result.status != 'pending':
            raise ValueError("只有待录入状态才能完成结果录入")
        if result.sample.sample_status != 'completed':
            raise ValueError("样品完成检测后才能完成结果录入")
        result.status = 'recorded'
        result.tester = tester
        result.tested_at = timezone.now()
        result.save(update_fields=['status', 'tester', 'tested_at', 'updated_at'])

    @staticmethod
    def verify_result(result):
        if result.status not in {'recorded', 'disputed'}:
            raise ValueError("只有已录入或有异议状态才能核实结果")
        result.status = 'verified'
        result.save(update_fields=['status', 'updated_at'])

    @staticmethod
    def dispute_result(result, operator, reason):
        if result.status not in {'recorded', 'verified'}:
            raise ValueError("只有已录入或已核实状态才能提出异议")
        reason = (reason or '').strip()
        if not reason:
            raise ValueError("提出异议时必须填写原因")
        timestamp = timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')
        entry = f"[{timestamp}] {operator} 提出异议：{reason}"
        result.qc_remark = f"{result.qc_remark}\n{entry}".strip()
        result.status = 'disputed'
        result.save(update_fields=['status', 'qc_remark', 'updated_at'])

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):
        result = self.get_locked_object()
        return self.run_action(
            result,
            lambda: self.complete_result(result, request.user.get_username()),
            '检验结果录入已完成',
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def verify(self, request, pk=None):
        result = self.get_locked_object()
        return self.run_action(result, lambda: self.verify_result(result), '检验结果已核实')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def dispute(self, request, pk=None):
        payload = QualityDisputeSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        result = self.get_locked_object()
        return self.run_action(
            result,
            lambda: self.dispute_result(
                result,
                request.user.get_username(),
                payload.validated_data['reason'],
            ),
            '检验结果异议已登记',
        )

    @action(detail=True, methods=['post'], url_path='adjust-amount')
    @transaction.atomic
    def adjust_amount(self, request, pk=None):
        payload = QualityAmountAdjustmentSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        result = self.get_locked_object()
        data = payload.validated_data

        def apply_adjustment():
            if result.status == 'pending':
                raise ValueError("结果完成录入后才能调整奖惩金额")
            reason = f"{request.user.get_username()}：{data['reason'].strip()}"
            result.adjust_amount(data['field'], data['value'], reason)

        return self.run_action(result, apply_adjustment, '质检奖惩金额已调整')


class ReportUploadViewSet(ControlledDestroyMixin, FilteredQualityViewSet):
    permission_classes = [RolePermission]
    queryset = ReportUpload.objects.select_related('project', 'sample')
    serializer_class = ReportUploadSerializer
    exact_filters = {
        'status': 'status', 'project': 'project_id', 'sample': 'sample_id',
        'report_type': 'report_type',
    }
    search_fields = ['report_no', 'report_title', 'project__project_no', 'sample__sample_no', 'issuer']

    def perform_create(self, serializer):
        has_file = bool(serializer.validated_data.get('file_path'))
        serializer.save(
            report_no=generate_business_no('QCR'),
            uploader=self.request.user.username,
            uploaded_at=timezone.now() if has_file else None,
            status='uploaded' if has_file else 'pending',
        )

    def get_destroy_block_reason(self, instance):
        if instance.status != 'pending':
            return '只有待上传报告可以删除。'
        return ''

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def review(self, request, pk=None):
        report = self.get_locked_object()
        if report.status != 'uploaded':
            return Response({'detail': '只有已上传报告才能审核。'}, status=status.HTTP_400_BAD_REQUEST)
        if report.sample_id and report.sample.sample_status != 'completed':
            return Response(
                {'detail': '报告关联的样品必须已完成检测。'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        report.status = 'reviewed'
        report.reviewer = request.user.username
        report.reviewed_at = timezone.now()
        report.review_remark = request.data.get('reason', '')
        report.save(update_fields=['status', 'reviewer', 'reviewed_at', 'review_remark', 'updated_at'])
        return Response({'message': '报告已审核'})
