export const paymentRequestStatusLabels = {
  draft: '草稿',
  pending: '待审批',
  approved: '审批通过',
  rejected: '已驳回',
  paid: '已付款',
  closed: '已关闭',
}

export const paymentRequestTypeLabels = {
  prepay: '预付款',
  installment: '进度款',
  final: '尾款',
  advance: '垫资款',
  other: '其他',
}

export const finalSettlementStatusLabels = {
  pending: '待确认',
  confirmed: '已确认',
  settled: '已结清',
  disputed: '有争议',
}

export const paymentRequestStatusOptions = Object.entries(paymentRequestStatusLabels)
  .map(([value, label]) => ({ value, label }))

export const paymentRequestTypeOptions = Object.entries(paymentRequestTypeLabels)
  .map(([value, label]) => ({ value, label }))

export const finalSettlementStatusOptions = Object.entries(finalSettlementStatusLabels)
  .map(([value, label]) => ({ value, label }))

const positiveInt = (value, fallback) => {
  const parsed = Number.parseInt(value, 10)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback
}

const stringValue = (value) => (Array.isArray(value) ? value[0] : value) || ''

export const readPaymentRequestQuery = (query = {}) => ({
  search: stringValue(query.search).trim(),
  status: stringValue(query.status),
  paymentType: stringValue(query.payment_type),
  planDates: query.plan_pay_date_from || query.plan_pay_date_to
    ? [stringValue(query.plan_pay_date_from), stringValue(query.plan_pay_date_to)]
    : [],
  project: positiveInt(query.project, null),
  contract: positiveInt(query.contract, null),
  focus: positiveInt(query.focus, null),
  page: positiveInt(query.page, 1),
  pageSize: [20, 50, 100].includes(positiveInt(query.page_size, 20))
    ? positiveInt(query.page_size, 20)
    : 20,
})

export const buildPaymentRequestQuery = (
  state,
  { includeStatus = true, includePagination = true, includeFocus = true } = {},
) => {
  const query = {}
  if (state.search?.trim()) query.search = state.search.trim()
  if (includeStatus && state.status) query.status = state.status
  if (state.paymentType) query.payment_type = state.paymentType
  if (state.planDates?.[0]) query.plan_pay_date_from = state.planDates[0]
  if (state.planDates?.[1]) query.plan_pay_date_to = state.planDates[1]
  if (state.project) query.project = String(state.project)
  if (state.contract) query.contract = String(state.contract)
  if (includeFocus && state.focus) query.focus = String(state.focus)
  if (includePagination) {
    if (state.page > 1) query.page = String(state.page)
    query.page_size = String(state.pageSize || 20)
  }
  return query
}

export const readFundsQuery = (query = {}, fallbackTab = 'payment') => ({
  tab: stringValue(query.tab) || fallbackTab,
  search: stringValue(query.search).trim(),
  status: stringValue(query.status),
  dates: query.date_from || query.date_to
    ? [stringValue(query.date_from), stringValue(query.date_to)]
    : [],
  project: positiveInt(query.project, null),
  contract: positiveInt(query.contract, null),
  request: positiveInt(query.request, null),
  partner: positiveInt(query.partner, null),
  page: positiveInt(query.page, 1),
  pageSize: [20, 50, 100].includes(positiveInt(query.page_size, 20))
    ? positiveInt(query.page_size, 20)
    : 20,
})

export const buildFundsQuery = (state, { includePagination = true } = {}) => {
  const query = { tab: state.tab }
  if (state.search?.trim()) query.search = state.search.trim()
  if (state.status) query.status = state.status
  if (state.dates?.[0]) query.date_from = state.dates[0]
  if (state.dates?.[1]) query.date_to = state.dates[1]
  for (const key of ['project', 'contract', 'request', 'partner']) {
    if (state[key]) query[key] = String(state[key])
  }
  if (includePagination) {
    if (state.page > 1) query.page = String(state.page)
    query.page_size = String(state.pageSize || 20)
  }
  return query
}

export const paymentActionLabel = (action) => ({
  revise: '修订',
  submit: '提交审批',
  approve: '审批',
  reject: '驳回',
  register_payment: '登记付款',
}[action] || action)

export const normalizePaymentFieldErrors = (error) => {
  const data = error?.response?.data
  if (!data || typeof data !== 'object' || Array.isArray(data)) return {}
  return Object.fromEntries(Object.entries(data).map(([field, value]) => [
    field,
    Array.isArray(value) ? value.join('；') : String(value),
  ]))
}

export const paymentActionErrorMessage = (error, fallback = '操作失败，请重试。') => {
  const fields = normalizePaymentFieldErrors(error)
  const first = Object.values(fields)[0]
  if (first) return first
  if (error?.response?.status === 403) return '当前账号没有执行此动作的权限。'
  if (error?.response?.status === 409) return '当前数据已被其他业务引用或状态已变化，请刷新后重试。'
  if (error?.response?.status >= 500) return '服务端处理失败，请联系管理员。'
  return error?.message || fallback
}
