export const transportCenterRouteDefinitions = [
  { key: 'dispatch', path: '/transport/dispatch', title: '运输调度中心' },
  { key: 'field', path: '/transport/field', title: '现场作业中心' },
]

export const dispatchTabOptions = [
  { value: 'overview', label: '调度总览' },
  { value: 'railway', label: '铁路计划' },
  { value: 'arrivals', label: '到站计划' },
  { value: 'requests', label: '汽车请车' },
  { value: 'tasks', label: '运输任务' },
  { value: 'exceptions', label: '异常队列' },
]

export const dispatchEndpointByTab = Object.freeze({
  railway: '/logistics/railway/',
  arrivals: '/logistics/arrival/',
  requests: '/logistics/requests/',
  tasks: '/logistics/tasks/',
  exceptions: '/logistics/tasks/exception-feed/',
})

export const railwayStatusConfig = {
  draft: { label: '草稿', type: 'info' },
  submitted: { label: '待审批', type: 'warning' },
  approved: { label: '已批准', type: 'success' },
  rejected: { label: '已驳回', type: 'danger' },
  allocated: { label: '已配车', type: 'primary' },
  shipped: { label: '已发运', type: 'success' },
  cancelled: { label: '已取消', type: 'info' },
}

export const arrivalPlanStatusConfig = {
  pending: { label: '待到站', type: 'warning' },
  arrived: { label: '已到站', type: 'primary' },
  unloading: { label: '卸货中', type: 'primary' },
  completed: { label: '卸货完成', type: 'success' },
}

export const vehicleRequestStatusConfig = {
  draft: { label: '草稿', type: 'info' },
  pending: { label: '待审批', type: 'warning' },
  approved: { label: '待生成任务', type: 'success' },
  rejected: { label: '已驳回', type: 'danger' },
  task_generated: { label: '已生成任务', type: 'primary' },
  closed: { label: '已关闭', type: 'info' },
}

export const transportTaskStatusConfig = {
  pending_assign: { label: '待分配', type: 'warning' },
  assigned: { label: '待装车', type: 'primary' },
  pending_depart: { label: '待出发', type: 'warning' },
  in_transit: { label: '在途', type: 'primary' },
  arrived: { label: '已到达', type: 'success' },
  completed: { label: '已完成', type: 'success' },
  exception: { label: '异常处理中', type: 'danger' },
  cancelled: { label: '已取消', type: 'info' },
}

export const exceptionStatusConfig = {
  reported: { label: '待处理', type: 'danger' },
  handling: { label: '处理中', type: 'warning' },
  resolved: { label: '已解决', type: 'success' },
  closed: { label: '已关闭', type: 'info' },
}

export const exceptionSourceConfig = {
  transport: { label: '运输异常', type: 'danger' },
  field: { label: '现场 / 称重异常', type: 'warning' },
}

export const exceptionSourceMeta = (value) => exceptionSourceConfig[value]
  || { label: value || '未知来源', type: 'info' }

export const fieldStageOptions = [
  { value: 'verification', label: '人车地货核验' },
  { value: 'loading', label: '装车' },
  { value: 'departure_weighing', label: '出发称重' },
  { value: 'transit', label: '发车与在途' },
  { value: 'arrival_weighing', label: '到达称重/复磅' },
  { value: 'unloading', label: '卸货' },
  { value: 'receipt', label: '收货确认' },
  { value: 'downstream', label: '下游交接' },
]

const allowedDispatchTabs = new Set(dispatchTabOptions.map((item) => item.value))
const allowedPageSizes = new Set([20, 50, 100])
const asText = (value) => Array.isArray(value) ? String(value[0] || '') : String(value || '')
const asPositiveInteger = (value, fallback) => {
  const parsed = Number.parseInt(asText(value), 10)
  return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback
}
const asNullableId = (value) => {
  const parsed = Number.parseInt(asText(value), 10)
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null
}
const compact = (value) => Object.fromEntries(Object.entries(value).filter(([, item]) => item !== '' && item !== null && item !== undefined && item !== false))

export const resolveTransportWorkbenchState = (focus, allowed = true) => {
  const taskId = allowed ? asNullableId(focus) : null
  return { taskId, visible: Boolean(taskId) }
}

export const buildTransportDownstreamLocation = ({ quality = false, qualityPending = false } = {}, query = {}) => {
  if (quality) return { path: '/quality/request', query }
  if (qualityPending) return { path: '/warehouse/quality-pending', query }
  return null
}

export const readDispatchQuery = (query = {}) => {
  const tab = asText(query.tab)
  const pageSize = asPositiveInteger(query.page_size, 20)
  return {
    tab: allowedDispatchTabs.has(tab) ? tab : 'overview',
    search: asText(query.search).trim(),
    status: asText(query.status),
    project: asNullableId(query.project),
    trainGroup: asNullableId(query.train_group),
    dateFrom: asText(query.date_from),
    dateTo: asText(query.date_to),
    hasException: asText(query.has_exception) === 'true',
    overdue: asText(query.overdue) === 'true',
    page: asPositiveInteger(query.page, 1),
    pageSize: allowedPageSizes.has(pageSize) ? pageSize : 20,
    focus: asNullableId(query.focus),
  }
}

export const buildDispatchQuery = (filters, options = {}) => {
  const {
    includeStatus = true,
    includePagination = true,
    includeFocus = true,
  } = options
  return compact({
    tab: filters.tab && filters.tab !== 'overview' ? filters.tab : undefined,
    search: filters.search?.trim(),
    status: includeStatus ? filters.status : undefined,
    project: filters.project,
    train_group: filters.trainGroup,
    date_from: filters.dateFrom,
    date_to: filters.dateTo,
    has_exception: filters.hasException ? 'true' : undefined,
    overdue: filters.overdue ? 'true' : undefined,
    page: includePagination && Number(filters.page) > 1 ? String(filters.page) : undefined,
    page_size: includePagination ? String(filters.pageSize || 20) : undefined,
    focus: includeFocus ? filters.focus : undefined,
  })
}

export const buildDispatchApiParams = (filters, options = {}) => {
  const query = buildDispatchQuery(filters, options)
  delete query.tab
  delete query.focus
  return query
}

export const readFieldQuery = (query = {}) => {
  const pageSize = asPositiveInteger(query.page_size, 20)
  return {
    search: asText(query.search).trim(),
    status: asText(query.status),
    stage: asText(query.stage),
    project: asNullableId(query.project),
    trainGroup: asNullableId(query.train_group),
    dateFrom: asText(query.date_from),
    dateTo: asText(query.date_to),
    hasException: asText(query.has_exception) === 'true',
    page: asPositiveInteger(query.page, 1),
    pageSize: allowedPageSizes.has(pageSize) ? pageSize : 20,
    focus: asNullableId(query.focus),
  }
}

export const buildFieldQuery = (filters, options = {}) => {
  const { includePagination = true, includeFocus = true, includeStage = true } = options
  return compact({
    search: filters.search?.trim(),
    status: filters.status,
    stage: includeStage ? filters.stage : undefined,
    project: filters.project,
    train_group: filters.trainGroup,
    date_from: filters.dateFrom,
    date_to: filters.dateTo,
    has_exception: filters.hasException ? 'true' : undefined,
    page: includePagination && Number(filters.page) > 1 ? String(filters.page) : undefined,
    page_size: includePagination ? String(filters.pageSize || 20) : undefined,
    focus: includeFocus ? filters.focus : undefined,
  })
}

export const buildFieldApiParams = (filters, options = {}) => {
  const query = buildFieldQuery(filters, options)
  delete query.focus
  return query
}

export const statusMeta = (value, config = transportTaskStatusConfig) => config[value] || { label: value || '未知', type: 'info' }

const fieldStageAliases = {
  pending_assign: 'verification',
  pending_loading: 'loading',
  assigned: 'loading',
  loading: 'loading',
  pending_depart_weighing: 'departure_weighing',
  pending_depart: 'transit',
  depart_weighed: 'transit',
  departed: 'transit',
  in_transit: 'transit',
  arrived: 'arrival_weighing',
  pending_arrival_weighing: 'arrival_weighing',
  weighing_exception: 'arrival_weighing',
  arrival_weighed: 'arrival_weighing',
  pending_reweigh: 'arrival_weighing',
  reweighed: 'arrival_weighing',
  diff_pending: 'arrival_weighing',
  unloading: 'unloading',
  pending_unloading: 'unloading',
  unloaded: 'receipt',
  pending_receipt: 'receipt',
  receipt_disputed: 'receipt',
  receipt: 'receipt',
  confirmed: 'downstream',
  completed: 'downstream',
  cancelled: 'downstream',
}

export const normalizeFieldStage = (stage, status = '', statusBeforeException = '') => {
  const sourceStage = (stage === 'exception' || (status === 'exception' && statusBeforeException)) ? statusBeforeException : stage
  if (fieldStageOptions.some((item) => item.value === sourceStage)) return sourceStage
  return fieldStageAliases[sourceStage] || fieldStageAliases[status] || 'verification'
}

export const buildFieldProcessStages = (stage, status = '', statusBeforeException = '') => {
  const current = normalizeFieldStage(stage, status, statusBeforeException)
  const currentIndex = fieldStageOptions.findIndex((item) => item.value === current)
  const terminal = status === 'completed'
  return fieldStageOptions.map((item, index) => ({
    key: item.value,
    label: item.label,
    state: terminal || index < currentIndex ? 'complete' : (index === currentIndex ? (status === 'exception' ? 'blocked' : 'in_progress') : 'not_started'),
  }))
}

const actionLabels = {
  assign: '分配车辆与司机',
  start_loading: '开始装车',
  complete_loading: '确认装车完成',
  'complete-loading': '确认装车完成',
  depart_weigh: '登记出发称重',
  weigh_depart: '登记出发称重',
  'depart-weigh': '登记出发称重',
  depart: '确认发车',
  arrive: '确认到达',
  arrive_weigh: '登记到达称重',
  'arrive-weigh': '登记到达称重',
  request_reweigh: '发起复磅',
  'request-reweigh': '发起复磅',
  resolve_diff: '处理重量差异',
  'resolve-diff': '处理重量差异',
  check_unloading: '检查卸货条件',
  complete_weighing: '确认称重完成',
  start_unloading: '开始卸货',
  complete_unloading: '完成卸货',
  confirm_receipt: '确认收货',
  report_exception: '上报异常',
  enter_exception: '转入异常处理',
  start: '开始处理',
  resolve: '标记已解决',
  close: '关闭异常',
  cancel: '取消任务',
  resume: '恢复任务流程',
  recover: '恢复任务流程',
  complete: '完成运输任务',
}

export const actionLabel = (action) => actionLabels[action] || String(action || '').replaceAll('_', ' ')

// 工作台返回的动作 URL 以公共 `/api/` 为前缀；当前 Axios 实例已经
// API 客户端已配置 baseURL，调用时只需要资源路径。
export const apiClientPath = (value) => typeof value === 'string' && value.startsWith('/api/')
  ? value.slice(4)
  : value

export const normalizeAllowedActions = (actions) => (Array.isArray(actions) ? actions : [])
  .map((item) => typeof item === 'string' ? { key: item, label: actionLabel(item) } : {
    ...item,
    key: item.key || item.action || item.name,
    label: item.label || actionLabel(item.key || item.action || item.name),
  })
  .filter((item) => item.key)

export const buildTransportExceptionPayload = (taskId, description) => ({
  task: Number.isInteger(Number(taskId)) ? Number(taskId) : taskId,
  exception_type: 'other',
  severity: 'medium',
  description: String(description || '').trim(),
})

export const buildExceptionActionRequest = (exception, action, resolution = '') => {
  const actionKey = typeof action === 'string' ? action : action?.key
  const id = exception?.id
  if (!id || !['start', 'resolve', 'close'].includes(actionKey)) return null

  const normalizedResolution = String(resolution || '').trim()
  if (exception.source === 'transport') {
    const statusByAction = { start: 'handling', resolve: 'resolved', close: 'closed' }
    return {
      url: `/logistics/exceptions/${id}/handle/`,
      data: {
        status: statusByAction[actionKey],
        ...(actionKey === 'start' ? {} : { resolution: normalizedResolution }),
      },
    }
  }
  if (exception.source === 'field') {
    return {
      url: `/handling/exceptions/${id}/${actionKey}/`,
      data: actionKey === 'start' ? {} : { resolution: normalizedResolution },
    }
  }
  return null
}

export const routeForTransportAction = (action, task = {}, mode = 'field') => {
  const actionKey = typeof action === 'string' ? action : action?.key
  const routeMap = {
    assign: '/logistics/dispatch',
    start_loading: '/handling/loading',
    complete_loading: '/handling/loading',
    'complete-loading': '/handling/loading',
    depart_weigh: '/weighing/departure',
    weigh_depart: '/weighing/departure',
    'depart-weigh': '/weighing/departure',
    depart: '/logistics/dispatch',
    arrive: '/logistics/dispatch',
    arrive_weigh: '/weighing/arrival',
    'arrive-weigh': '/weighing/arrival',
    request_reweigh: '/weighing/reweigh',
    'request-reweigh': '/weighing/reweigh',
    reweigh: '/weighing/reweigh',
    resolve_diff: '/weighing/difference',
    'resolve-diff': '/weighing/difference',
    check_unloading: '/handling/unloading-check',
    complete_weighing: '/weighing/arrival',
    notify_arrival: '/handling/arrival-notice',
    confirm_arrival: '/handling/arrival-notice',
    start_unloading: '/handling/unloading',
    complete_unloading: '/handling/unloading',
    confirm_receipt: '/handling/receipt',
    dispute_receipt: '/handling/receipt',
    cancel: '/logistics/dispatch',
    complete: '/logistics/dispatch',
  }
  const taskId = task.id || task.task_id
  return {
    path: routeMap[actionKey] || (mode === 'dispatch' ? '/transport/dispatch' : '/transport/field'),
    query: compact({
      task: taskId,
      focus: routeMap[actionKey] ? undefined : taskId,
      project: task.project_id || (typeof task.project === 'number' ? task.project : task.project?.id),
      train_group: task.train_group_id || (typeof task.train_group === 'number' ? task.train_group : task.train_group?.id),
    }),
  }
}
