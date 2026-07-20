export const projectStatusConfig = {
  draft: { label: '草稿', type: 'info' },
  pending_doc: { label: '待补单证', type: 'warning' },
  pending_approval: { label: '待审核', type: 'warning' },
  approved: { label: '审核通过', type: 'success' },
  pending_payment: { label: '待付款', type: 'warning' },
  paid: { label: '已付款', type: 'success' },
  pending_vehicle: { label: '待请车', type: 'warning' },
  vehicle_assigned: { label: '已派车', type: 'primary' },
  loading: { label: '装车中', type: 'primary' },
  departed: { label: '已发运', type: 'primary' },
  in_transit: { label: '在途', type: 'primary' },
  arrived: { label: '已到站', type: 'primary' },
  pending_unload: { label: '待卸货', type: 'warning' },
  unloading: { label: '卸货中', type: 'primary' },
  unloaded: { label: '已卸货', type: 'success' },
  pending_weighing: { label: '待过磅确认', type: 'warning' },
  pending_quality: { label: '待质检', type: 'warning' },
  pending_settlement: { label: '待结算', type: 'warning' },
  settled: { label: '已结算', type: 'success' },
  archived: { label: '已归档', type: 'success' },
  exception: { label: '异常处理中', type: 'danger' },
}

export const projectStatusOptions = Object.entries(projectStatusConfig)
  .map(([value, config]) => ({ value, label: config.label }))

export const stageStateConfig = {
  not_started: { label: '未开始', type: 'info' },
  in_progress: { label: '进行中', type: 'primary' },
  manual_confirm: { label: '待人工确认', type: 'warning' },
  blocked: { label: '阻断', type: 'danger' },
  complete: { label: '已完成', type: 'success' },
  not_applicable: { label: '不适用', type: 'info' },
}

export const contractRoleOptions = [
  { value: 'purchase', label: '采购' },
  { value: 'sales', label: '销售' },
  { value: 'railway_logistics', label: '铁路物流' },
  { value: 'road_logistics', label: '汽车物流' },
  { value: 'processing', label: '加工' },
  { value: 'customs_service', label: '报关/代办' },
  { value: 'other', label: '其他' },
]

const nullable = (value) => value === '' || value === undefined ? null : value

export const createDefaultTrainPlans = (count = 3) => Array.from(
  { length: count },
  (_, index) => ({ train_no: `T${String(index + 1).padStart(2, '0')}`, planned_qty: null, remark: '' }),
)

export const buildProjectPayload = (form) => ({
  project_no: form.project_no?.trim(),
  project_name: form.project_name?.trim(),
  trade_chain: nullable(form.trade_chain),
  receiver_partner: nullable(form.receiver_partner),
  arrival_station: nullable(form.arrival_station),
  unload_place: form.unload_place?.trim() || '',
  plan_departure_date: nullable(form.plan_departure_date),
  plan_arrival_date: nullable(form.plan_arrival_date),
  plan_unload_date: nullable(form.plan_unload_date),
  start_date: nullable(form.start_date),
  end_date: nullable(form.end_date),
  remark: form.remark?.trim() || '',
  contract_bindings: (form.contract_bindings || []).map((item) => ({
    contract: item.contract,
    role: item.role,
    planned_qty: nullable(item.planned_qty),
    planned_amount: nullable(item.planned_amount),
    is_primary: Boolean(item.is_primary),
    remark: item.remark?.trim() || '',
  })),
  train_plans: (form.train_plans || []).map((item) => ({
    train_no: item.train_no?.trim(),
    planned_qty: nullable(item.planned_qty),
    remark: item.remark?.trim() || '',
  })),
})

export const normalizeApiErrors = (error) => {
  const source = error?.response?.data || error || {}
  if (typeof source === 'string') return { detail: source }
  return Object.fromEntries(Object.entries(source).map(([field, value]) => {
    if (Array.isArray(value)) {
      return [field, value.map((item) => typeof item === 'string' ? item : JSON.stringify(item)).join('；')]
    }
    if (value && typeof value === 'object') return [field, JSON.stringify(value)]
    return [field, String(value)]
  }))
}

export const projectStatusLabel = (value) => projectStatusConfig[value]?.label || value || '未知'
export const projectStatusType = (value) => projectStatusConfig[value]?.type || 'info'
export const stageStateLabel = (value) => stageStateConfig[value]?.label || value || '未知'
export const stageStateType = (value) => stageStateConfig[value]?.type || 'info'
