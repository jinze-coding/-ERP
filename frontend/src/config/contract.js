export const contractTypeOptions = [
  { label: '采购合同', value: 'purchase' },
  { label: '销售合同', value: 'sales' },
  { label: '加工合同', value: 'processing' },
]

export const contractStatusOptions = [
  { label: '草稿', value: 'draft' },
  { label: '待审核', value: 'pending' },
  { label: '审核通过', value: 'approved' },
  { label: '执行中', value: 'in_progress' },
  { label: '已完成', value: 'completed' },
  { label: '已作废', value: 'cancelled' },
]

export const contractStatusLabels = Object.fromEntries(
  contractStatusOptions.map((item) => [item.value, item.label]),
)
export const contractTypeLabels = Object.fromEntries(
  contractTypeOptions.map((item) => [item.value, item.label]),
)

export const contractActionConfig = {
  revise: { label: '修订', tone: 'primary' },
  submit: { label: '提交审核', tone: 'primary' },
  approve: { label: '审批通过', tone: 'success' },
  reject: { label: '驳回', tone: 'danger' },
  activate: { label: '开始履约', tone: 'warning' },
  complete: { label: '完成合同', tone: 'success' },
  cancel: { label: '作废', tone: 'danger' },
}

const queryValue = (value) => (Array.isArray(value) ? value[0] : value)
const positiveInt = (value, fallback) => {
  const parsed = Number.parseInt(queryValue(value), 10)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback
}

export const readContractQuery = (query = {}) => ({
  search: queryValue(query.search) || '',
  contractType: queryValue(query.contract_type) || '',
  status: queryValue(query.status) || '',
  signDates: [queryValue(query.sign_date_from), queryValue(query.sign_date_to)].filter(Boolean),
  endDates: [queryValue(query.end_date_from), queryValue(query.end_date_to)].filter(Boolean),
  project: queryValue(query.project) || '',
  tradeChain: queryValue(query.trade_chain) || '',
  page: positiveInt(query.page, 1),
  pageSize: [20, 50, 100].includes(positiveInt(query.page_size, 20))
    ? positiveInt(query.page_size, 20)
    : 20,
})

export const buildContractQuery = (state, { includeStatus = true, includePagination = true } = {}) => {
  const query = {}
  if (state.search?.trim()) query.search = state.search.trim()
  if (state.contractType) query.contract_type = state.contractType
  if (includeStatus && state.status) query.status = state.status
  if (state.signDates?.[0]) query.sign_date_from = state.signDates[0]
  if (state.signDates?.[1]) query.sign_date_to = state.signDates[1]
  if (state.endDates?.[0]) query.end_date_from = state.endDates[0]
  if (state.endDates?.[1]) query.end_date_to = state.endDates[1]
  if (state.project) query.project = state.project
  if (state.tradeChain) query.trade_chain = state.tradeChain
  if (includePagination) {
    query.page = String(state.page || 1)
    query.page_size = String(state.pageSize || 20)
  }
  return query
}

const firstMessage = (value) => {
  if (Array.isArray(value)) return firstMessage(value[0])
  if (value && typeof value === 'object') return firstMessage(Object.values(value)[0])
  return value == null ? '' : String(value)
}

export const normalizeContractFieldErrors = (error) => {
  const data = error?.response?.data
  if (!data || typeof data !== 'object' || Array.isArray(data)) return {}
  return Object.fromEntries(
    Object.entries(data).map(([field, value]) => [field, firstMessage(value)]),
  )
}

export const contractActionErrorMessage = (error, fallback = '操作失败，请稍后重试。') => {
  const status = error?.response?.status
  const errors = normalizeContractFieldErrors(error)
  const detail = errors.detail || errors.reason || Object.values(errors)[0]
  if (status === 400) return detail || '当前合同状态或提交内容不允许执行此操作。'
  if (status === 403) return '当前账号没有执行此合同动作的权限。'
  if (status === 409) return detail || '合同已有下游业务引用，不能执行此操作。'
  if (status >= 500) return '服务端处理失败，请联系管理员并保留当前操作信息。'
  return detail || error?.message || fallback
}

export const nextContractActionLabel = (allowedActions = [], canChange = false) => {
  if (!canChange) return '只读'
  const primary = allowedActions.find((action) => action !== 'cancel' && action !== 'reject')
    || allowedActions[0]
  return primary ? contractActionConfig[primary]?.label || primary : '无待办动作'
}
