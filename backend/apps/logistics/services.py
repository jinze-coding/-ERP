from urllib.parse import urlencode

from django.db import transaction
from django.utils import timezone

from apps.common.api_utils import generate_business_no
from apps.common.permissions import user_has_permission
from apps.handling.models import (
    ArrivalNotice,
    GoodsReceipt,
    LoadingPlan,
    UnloadingPlan,
)
from apps.weighing.models import WeighingStatus, WeighingTrip

from .models import TransportTask, TransportTaskStatus


ACTIVE_TASK_STATUSES = {
    TransportTaskStatus.ASSIGNED,
    TransportTaskStatus.PENDING_DEPART,
    TransportTaskStatus.IN_TRANSIT,
    TransportTaskStatus.ARRIVED,
    TransportTaskStatus.EXCEPTION,
}


def _planned_date(value):
    if value is None:
        return None
    if timezone.is_aware(value):
        return timezone.localtime(value).date()
    return value.date()


def _locked_get_or_create(model, *, lookup, defaults):
    """任务行已加锁；对已有现场单据再加行锁后复核，不静默改绑。"""
    record = model.objects.select_for_update().filter(**lookup).first()
    if record is not None:
        return record, False
    return model.objects.create(**lookup, **defaults), True


def _assert_package_record(record, label, expectations):
    mismatches = [
        field_label
        for attribute, expected, field_label in expectations
        if getattr(record, attribute) != expected
    ]
    if mismatches:
        raise ValueError(
            f'已有{label}与运输任务不一致：{"、".join(mismatches)}。'
            '请先复核历史关联，本次派车已回滚。'
        )


@transaction.atomic
def assign_task_and_prepare_field_package(
    task,
    *,
    vehicle,
    driver,
    escort=None,
    planned_departure_time=None,
    planned_arrival_time=None,
):
    """分配人车并一次性建立现场执行骨架；整组操作失败时全部回滚。"""
    task = TransportTask.objects.select_for_update().get(pk=task.pk)
    # 锁定车辆主记录，使两个并发派车事务不能同时通过“车辆未占用”检查。
    vehicle = vehicle.__class__.objects.select_for_update().get(pk=vehicle.pk)
    if task.status != TransportTaskStatus.PENDING_ASSIGN:
        raise ValueError('只有待分配任务可以派车')
    if not vehicle.is_active:
        raise ValueError('所选车辆已停用')
    if not driver.is_active:
        raise ValueError('所选司机已停用')
    if escort is not None and not escort.is_active:
        raise ValueError('所选押运员已停用')
    if TransportTask.objects.select_for_update().filter(
        vehicle=vehicle,
        status__in=ACTIVE_TASK_STATUSES,
    ).exclude(pk=task.pk).exists():
        raise ValueError('该车辆已有未完成运输任务，不能重复派车')

    task.vehicle = vehicle
    task.driver = driver
    task.escort = escort
    if planned_departure_time is not None:
        task.planned_departure_time = planned_departure_time
    if planned_arrival_time is not None:
        task.planned_arrival_time = planned_arrival_time
    task.full_clean()
    task.save(update_fields=[
        'vehicle', 'driver', 'escort', 'planned_departure_time',
        'planned_arrival_time', 'updated_at',
    ])

    loading_plan, _ = _locked_get_or_create(
        LoadingPlan,
        lookup={'task': task},
        defaults={
            'plan_no': generate_business_no('LOAD'),
            'project': task.project,
            'origin_site': task.origin_site,
            'planned_date': _planned_date(task.planned_departure_time),
            'cargo_description': task.cargo_description,
            'planned_weight': task.cargo_weight,
            'vehicle_plate': vehicle.plate_no,
        },
    )
    _assert_package_record(loading_plan, '装车计划', [
        ('task_id', task.pk, '运输任务'),
        ('project_id', task.project_id, '批次'),
        ('origin_site_id', task.origin_site_id, '装货站点'),
        ('vehicle_plate', vehicle.plate_no, '车牌'),
    ])

    active_notices = list(
        ArrivalNotice.objects.select_for_update()
        .filter(task=task)
        .exclude(status='cancelled')[:2]
    )
    if len(active_notices) > 1:
        raise ValueError(
            '已有多张未取消到站通知，请先复核历史关联，本次派车已回滚。'
        )
    notice = active_notices[0] if active_notices else None
    if notice is None:
        notice = ArrivalNotice.objects.create(
            notice_no=generate_business_no('ARR'),
            task=task,
            project=task.project,
            destination_site=task.destination_site,
            estimated_arrival=task.planned_arrival_time,
            cargo_weight=task.cargo_weight,
        )
    _assert_package_record(notice, '到站通知', [
        ('task_id', task.pk, '运输任务'),
        ('project_id', task.project_id, '批次'),
        ('destination_site_id', task.destination_site_id, '到站'),
    ])

    unloading_plan, _ = _locked_get_or_create(
        UnloadingPlan,
        lookup={'task': task},
        defaults={
            'plan_no': generate_business_no('UNLOAD'),
            'project': task.project,
            'arrival_notice': notice,
            'destination_site': task.destination_site,
            'planned_date': _planned_date(task.planned_arrival_time),
            'cargo_description': task.cargo_description,
            'planned_weight': task.cargo_weight,
            'vehicle_plate': vehicle.plate_no,
        },
    )
    _assert_package_record(unloading_plan, '卸货计划', [
        ('task_id', task.pk, '运输任务'),
        ('project_id', task.project_id, '批次'),
        ('arrival_notice_id', notice.pk, '到站通知'),
        ('destination_site_id', task.destination_site_id, '卸货站点'),
        ('vehicle_plate', vehicle.plate_no, '车牌'),
    ])

    receipt, _ = _locked_get_or_create(
        GoodsReceipt,
        lookup={'task': task},
        defaults={
            'receipt_no': generate_business_no('REC'),
            'project': task.project,
            'unloading_plan': unloading_plan,
            'cargo_description': task.cargo_description,
            'declared_weight': task.cargo_weight,
        },
    )
    _assert_package_record(receipt, '收货单', [
        ('task_id', task.pk, '运输任务'),
        ('project_id', task.project_id, '批次'),
        ('unloading_plan_id', unloading_plan.pk, '卸货计划'),
    ])

    trip, _ = _locked_get_or_create(
        WeighingTrip,
        lookup={'transport_task': task},
        defaults={
            'trip_no': generate_business_no('TRIP'),
            'project': task.project,
            'vehicle': vehicle,
            'trip_count': task.request_sequence or 1,
        },
    )
    _assert_package_record(trip, '过磅行程', [
        ('transport_task_id', task.pk, '运输任务'),
        ('project_id', task.project_id, '批次'),
        ('vehicle_id', vehicle.pk, '车辆'),
        ('trip_count', task.request_sequence or 1, '趟次序号'),
    ])
    task.assign()
    return {
        'task': task,
        'loading_plan': loading_plan,
        'arrival_notice': notice,
        'unloading_plan': unloading_plan,
        'goods_receipt': receipt,
        'weighing_trip': trip,
    }


def task_stage(task):
    if task.status == TransportTaskStatus.COMPLETED:
        return 'completed'
    if task.status == TransportTaskStatus.CANCELLED:
        return 'cancelled'
    if task.status == TransportTaskStatus.EXCEPTION:
        return 'exception'
    if task.status == TransportTaskStatus.PENDING_ASSIGN:
        return 'pending_assign'

    loading = getattr(task, 'loading_plan', None)
    trip = getattr(task, 'weighing_trip', None)
    unloading = getattr(task, 'unloading_plan', None)
    receipt = getattr(task, 'goods_receipt', None)
    if task.status == TransportTaskStatus.ASSIGNED:
        if loading and loading.status == 'loading':
            return 'loading'
        return 'pending_loading'
    if task.status == TransportTaskStatus.PENDING_DEPART:
        if trip and trip.tare_record_id:
            return 'pending_depart'
        return 'pending_depart_weighing'
    if task.status == TransportTaskStatus.IN_TRANSIT:
        return 'in_transit'
    if task.status == TransportTaskStatus.ARRIVED:
        if trip and trip.status == WeighingStatus.DIFF_PENDING:
            return 'weighing_exception'
        if not trip or trip.status not in {WeighingStatus.COMPLETED}:
            return 'pending_arrival_weighing'
        if unloading and unloading.status == 'unloading':
            return 'unloading'
        if not unloading or unloading.status != 'completed':
            return 'pending_unloading'
        if receipt and receipt.status == 'disputed':
            return 'receipt_disputed'
        if not receipt or receipt.status != 'confirmed':
            return 'pending_receipt'
    return task.status


STAGE_LABELS = {
    'pending_assign': '待派车',
    'pending_loading': '待装车',
    'loading': '装车中',
    'pending_depart_weighing': '待出发称重',
    'pending_depart': '待发车',
    'in_transit': '运输中',
    'pending_arrival_weighing': '待到达称重',
    'weighing_exception': '重量差异待处理',
    'pending_unloading': '待卸货',
    'unloading': '卸货中',
    'pending_receipt': '待签收',
    'receipt_disputed': '收货争议',
    'exception': '异常中',
    'completed': '已完成',
    'cancelled': '已取消',
}


ACTION_LABELS = {
    'assign': '分配车辆与司机',
    'start_loading': '开始装车',
    'complete_loading': '确认装车完成',
    'weigh_depart': '登记出发称重',
    'depart': '确认发车',
    'arrive': '确认到达',
    'arrive_weigh': '登记到达称重',
    'complete_weighing': '确认称重完成',
    'request_reweigh': '发起复磅',
    'reweigh': '登记复磅',
    'resolve_diff': '处理重量差异',
    'notify_arrival': '发送到站通知',
    'confirm_arrival': '确认到站',
    'check_unloading': '检查卸货条件',
    'start_unloading': '开始卸货',
    'complete_unloading': '完成卸货',
    'confirm_receipt': '确认收货',
    'dispute_receipt': '上报收货争议',
    'enter_exception': '上报运输异常',
    'cancel': '取消任务',
    'resume': '恢复任务流程',
    'complete': '完成运输任务',
}


def _task_frontend_route(path, task, **extra):
    """给需要现场表单的动作生成稳定的任务上下文路由。"""
    params = {
        'task': task.pk,
        'project': task.project_id,
        'train_group': task.train_group_id,
        **extra,
    }
    return f"{path}?{urlencode({key: value for key, value in params.items() if value})}"


def _active_arrival_notice(task):
    prefetched = getattr(task, '_prefetched_objects_cache', {}).get('arrival_notices')
    if prefetched is not None:
        return next((item for item in prefetched if item.status != 'cancelled'), None)
    return task.arrival_notices.exclude(status='cancelled').first()


def _direct_action(key, label, url, *, confirm=False):
    action = {
        'key': key,
        'label': label,
        'kind': 'direct',
        'method': 'POST',
        'url': url,
    }
    if confirm:
        action['confirm'] = True
    return action


def _route_action(key, label, route, *, input_fields=None):
    action = {
        'key': key,
        'label': label,
        'kind': 'route',
        'method': 'GET',
        'route': route,
    }
    if input_fields:
        action['input_fields'] = input_fields
    return action


def task_action_metadata(task, key):
    """
    把状态机动作投影为 Web/小程序都可消费的可执行描述。

    无额外业务输入的动作返回 direct + POST URL；需要重量、照片、
    签名、原因或多条条件的动作返回精确任务 route；需要当前
    工作台弹层的动作返回 drawer。这里只描述已通过权限与状态
    计算的动作，最终执行仍由各资源 ViewSet 再次校验。
    """
    label = ACTION_LABELS.get(key, key)
    task_url = f'/api/logistics/tasks/{task.pk}'
    loading = getattr(task, 'loading_plan', None)
    unloading = getattr(task, 'unloading_plan', None)
    receipt = getattr(task, 'goods_receipt', None)
    trip = getattr(task, 'weighing_trip', None)
    notice = None
    if key in {'notify_arrival', 'confirm_arrival'}:
        notice = _active_arrival_notice(task)

    if key == 'assign':
        return {
            'key': key,
            'label': label,
            'kind': 'drawer',
            'method': 'POST',
            'url': f'{task_url}/assign/',
            'route': _task_frontend_route(
                '/transport/dispatch', task, tab='tasks', focus=task.pk,
            ),
            'input_fields': ['vehicle', 'driver', 'escort', 'planned_departure_time', 'planned_arrival_time'],
        }
    if key == 'enter_exception':
        return {
            'key': key,
            'label': label,
            'kind': 'drawer',
            'method': 'POST',
            'url': f'{task_url}/enter-exception/',
            'input_fields': ['exception_type', 'description'],
        }

    direct_task_actions = {
        'depart': ('depart', True),
        'arrive': ('arrive', True),
        'cancel': ('cancel', True),
        'resume': ('resume', True),
        'complete': ('complete', True),
    }
    if key in direct_task_actions:
        path, confirm = direct_task_actions[key]
        return _direct_action(key, label, f'{task_url}/{path}/', confirm=confirm)

    if key == 'start_loading' and loading:
        return _direct_action(
            key, label, f'/api/handling/loading-plans/{loading.pk}/start-loading/',
        )
    if key == 'notify_arrival' and notice:
        return _direct_action(
            key, label, f'/api/handling/arrival-notices/{notice.pk}/notify/',
        )
    if key == 'confirm_arrival' and notice:
        return _direct_action(
            key, label, f'/api/handling/arrival-notices/{notice.pk}/confirm-arrival/',
            confirm=True,
        )
    if key == 'start_unloading' and unloading:
        return _direct_action(
            key, label, f'/api/handling/unloading-plans/{unloading.pk}/start-unloading/',
        )
    if key == 'confirm_receipt' and receipt:
        return _direct_action(
            key, label, f'/api/handling/goods-receipts/{receipt.pk}/confirm/',
            confirm=True,
        )

    if trip:
        weighing_urls = {
            'complete_weighing': ('complete', True),
            'request_reweigh': ('request-reweigh', True),
            'resolve_diff': ('resolve-diff', True),
        }
        if key in weighing_urls:
            path, confirm = weighing_urls[key]
            return _direct_action(
                key, label, f'/api/weighing/trips/{trip.pk}/{path}/',
                confirm=confirm,
            )

    routes = {
        'start_loading': ('/handling/loading', []),
        'complete_loading': ('/handling/loading', ['actual_weight']),
        'weigh_depart': ('/weighing/departure', ['weight', 'site']),
        'arrive_weigh': ('/weighing/arrival', ['weight', 'site']),
        'complete_weighing': ('/weighing/arrival', []),
        'request_reweigh': ('/weighing/reweigh', []),
        'reweigh': ('/weighing/reweigh', ['weight', 'site']),
        'resolve_diff': ('/weighing/difference', []),
        'notify_arrival': ('/handling/arrival-notice', []),
        'confirm_arrival': ('/handling/arrival-notice', []),
        'check_unloading': ('/handling/unloading-check', ['check_result', 'check_value', 'remark']),
        'start_unloading': ('/handling/unloading', []),
        'complete_unloading': ('/handling/unloading', ['actual_weight', 'receiver_signer', 'scene_photos']),
        'confirm_receipt': ('/handling/receipt', []),
        'dispute_receipt': ('/handling/receipt', ['reason']),
    }
    path, input_fields = routes.get(
        key, ('/transport/field', []),
    )
    return _route_action(
        key,
        label,
        _task_frontend_route(path, task, focus=task.pk if path == '/transport/field' else None),
        input_fields=input_fields,
    )


def task_blockers(task):
    stage = task_stage(task)
    blockers = []
    if task.status in ACTIVE_TASK_STATUSES and task.status != TransportTaskStatus.PENDING_ASSIGN:
        missing_package = [
            label for relation, label in (
                ('loading_plan', '装车计划'),
                ('weighing_trip', '过磅行程'),
                ('unloading_plan', '卸货计划'),
                ('goods_receipt', '收货单'),
            )
            if getattr(task, relation, None) is None
        ]
        if missing_package:
            blockers.append(
                f"历史任务现场任务包不完整（缺少："
                f"{'/'.join(missing_package)}），需显式补录与复核。"
            )
    if stage == 'pending_assign':
        blockers.append('尚未分配车辆和司机')
    elif stage == 'pending_depart_weighing':
        blockers.append('尚未登记出发称重')
    elif stage == 'pending_arrival_weighing':
        blockers.append('尚未完成到达称重或过磅确认')
    elif stage == 'weighing_exception':
        blockers.append('重量差异尚未处理')
    elif stage == 'pending_unloading':
        notice = _active_arrival_notice(task)
        if notice is None:
            blockers.append('缺少有效到站通知')
        elif notice.status != 'confirmed':
            blockers.append('到站通知尚未确认')
        unloading = getattr(task, 'unloading_plan', None)
        if unloading and unloading.arrival_notice_id:
            pending = unloading.arrival_notice.conditions.exclude(check_result='pass').count()
            if pending:
                blockers.append(f'还有{pending}项卸货条件未通过')
    elif stage == 'pending_receipt':
        blockers.append('收货尚未确认')
    elif stage == 'receipt_disputed':
        blockers.append('收货争议尚未关闭')
    elif stage == 'exception':
        blockers.append('仍有运输或现场异常待处理')
    return blockers


def task_allowed_actions(task, user):
    action_keys = []
    can_change_task = user_has_permission(user, 'logistics.change_transporttask')
    can_handle = user_has_permission(user, 'handling.change_loadingplan')
    can_unload = user_has_permission(user, 'handling.change_unloadingplan')
    can_confirm_arrival = user_has_permission(user, 'handling.change_arrivalnotice')
    can_check_unloading = user_has_permission(user, 'handling.change_unloadingcondition')
    can_receipt = user_has_permission(user, 'handling.change_goodsreceipt')
    can_weigh = user_has_permission(user, 'weighing.change_weighingtrip')
    can_report_exception = user_has_permission(
        user, 'logistics.add_transportexception',
    )
    stage = task_stage(task)
    trip = getattr(task, 'weighing_trip', None)
    if (
        task.status == TransportTaskStatus.EXCEPTION
        and trip
        and trip.status == WeighingStatus.DIFF_PENDING
        and can_weigh
    ):
        action_keys.append('resolve_diff')
    if stage == 'pending_assign' and can_change_task:
        action_keys.append('assign')
    if stage == 'pending_loading' and can_handle:
        action_keys.append('start_loading')
    if stage == 'loading' and can_handle:
        action_keys.append('complete_loading')
    if stage == 'pending_depart_weighing' and can_weigh:
        action_keys.append('weigh_depart')
    if stage == 'pending_depart' and can_change_task:
        action_keys.append('depart')
    if stage == 'in_transit' and can_change_task:
        action_keys.append('arrive')
    if stage in {'pending_arrival_weighing', 'weighing_exception'} and can_weigh:
        if trip and trip.status == WeighingStatus.DEPART_WEIGHED:
            action_keys.append('arrive_weigh')
        elif trip and trip.status == WeighingStatus.ARRIVAL_WEIGHED:
            action_keys.extend(['complete_weighing', 'request_reweigh'])
        elif trip and trip.status == WeighingStatus.PENDING_REWEIGH:
            action_keys.append('reweigh')
        elif trip and trip.status == WeighingStatus.REWEIGHED:
            action_keys.append('complete_weighing')
        elif trip and trip.status == WeighingStatus.DIFF_PENDING:
            action_keys.append('resolve_diff')
    if stage == 'pending_unloading':
        notice = _active_arrival_notice(task)
        if notice and notice.status == 'pending' and can_confirm_arrival:
            action_keys.append('notify_arrival')
        elif notice and notice.status == 'notified' and can_confirm_arrival:
            action_keys.append('confirm_arrival')
        elif notice and notice.status == 'confirmed':
            has_pending_conditions = notice.conditions.exclude(
                check_result='pass',
            ).exists()
            if has_pending_conditions and can_check_unloading:
                action_keys.append('check_unloading')
            elif not has_pending_conditions and can_unload:
                action_keys.append('start_unloading')
    if stage == 'unloading' and can_unload:
        action_keys.append('complete_unloading')
    if stage == 'pending_receipt' and can_receipt:
        action_keys.extend(['confirm_receipt', 'dispute_receipt'])
    if task.status not in {
        TransportTaskStatus.COMPLETED,
        TransportTaskStatus.CANCELLED,
        TransportTaskStatus.EXCEPTION,
    } and can_change_task:
        if can_report_exception:
            action_keys.append('enter_exception')
        action_keys.append('cancel')
    if task.status == TransportTaskStatus.EXCEPTION and can_change_task and not task.has_active_exceptions():
        action_keys.append('resume')
    return [task_action_metadata(task, key) for key in action_keys]


def task_next_step(task, user):
    stage = task_stage(task)
    actions = task_allowed_actions(task, user)
    stage_label = STAGE_LABELS.get(stage, stage)
    blockers = task_blockers(task)
    if actions:
        return {
            **actions[0],
            'stage': stage,
            'stage_label': stage_label,
            'hint': blockers[0] if blockers else f"当前步骤：{stage_label}",
        }
    return {
        'key': '',
        'label': stage_label,
        'kind': 'none',
        'method': '',
        'stage': stage,
        'stage_label': stage_label,
        'hint': blockers[0] if blockers else '当前账号无可执行动作',
    }
