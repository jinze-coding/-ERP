export const certificateTypeLabels = {
  quality: '质检证书',
  physical: '物理性能证书',
  radiation: '放射等级证书',
  origin: '产地证书',
  commercial: '商业发票',
  packing: '装箱单',
  customs: '报关单',
  insurance: '保险单',
  other: '其他',
}

export const certificateStatusLabels = {
  not_uploaded: '未上传',
  uploaded: '已上传待提交',
  pending: '待审核',
  approved: '审核通过',
  rejected: '审核驳回',
  archived: '已归档',
  ready: '有效就绪',
  attention: '需处理',
  missing: '缺失',
  expired: '已过期',
  expiring: '即将到期',
  complete: '清单完整',
  no_template: '未配置模板',
}

export const certificateLevelLabels = {
  contract: '合同级',
  batch: '批次级',
  vehicle: '单车级',
}

const recordStatusValues = [
  'not_uploaded',
  'uploaded',
  'pending',
  'approved',
  'rejected',
  'archived',
]
const recordFilterStatusValues = new Set([...recordStatusValues, 'ready', 'attention'])

const toOptions = (labels, values = Object.keys(labels)) => values
  .map((value) => ({ value, label: labels[value] }))

export const certificateTypeOptions = toOptions(certificateTypeLabels)
export const certificateStatusOptions = toOptions(certificateStatusLabels, recordStatusValues)
export const certificateLevelOptions = toOptions(certificateLevelLabels)

export const certificateActionLabels = {
  upload: '上传文件',
  revise: '修订资料',
  delete: '删除草稿',
  submit: '提交审核',
  approve: '审核通过',
  reject: '驳回补件',
  re_upload: '重新上传',
  archive: '归档',
}

export const certificateExpiryLabels = {
  expired: '已过期',
  expiring: '30 天内到期',
  valid: '未过期',
}

export const certificateExpiryOptions = toOptions(certificateExpiryLabels)

const queryValue = (value) => (Array.isArray(value) ? value[0] : value)

const cleanString = (value) => {
  const normalized = queryValue(value)
  return normalized == null ? '' : String(normalized).trim()
}

const positiveInt = (value, fallback) => {
  const normalized = cleanString(value)
  if (!/^[1-9]\d*$/.test(normalized)) return fallback
  const parsed = Number(normalized)
  return Number.isSafeInteger(parsed) ? parsed : fallback
}

const requiredValue = (value) => {
  const normalized = cleanString(value).toLowerCase()
  if (['true', '1'].includes(normalized)) return 'true'
  if (['false', '0'].includes(normalized)) return 'false'
  return ''
}

const statusValue = (value) => {
  const normalized = cleanString(value)
  if (recordFilterStatusValues.has(normalized)) return normalized
  const statuses = normalized.split(',').map((item) => item.trim()).filter(Boolean)
  if (statuses.length > 1 && statuses.every((item) => recordStatusValues.includes(item))) {
    return statuses.join(',')
  }
  return ''
}

const expiryValue = (query) => {
  const direct = cleanString(query.expiry)
  if (Object.hasOwn(certificateExpiryLabels, direct)) return direct

  // Keep old/bookmarked API-shaped URLs readable while the visible route uses `expiry`.
  if (cleanString(query.expiring_days)) return 'expiring'
  const expired = cleanString(query.expired).toLowerCase()
  if (['true', '1'].includes(expired)) return 'expired'
  if (['false', '0'].includes(expired)) return 'valid'
  return ''
}

export const readCertificateQuery = (query = {}) => {
  const pageSize = positiveInt(query.page_size, 20)
  const status = statusValue(query.status)
  const certType = cleanString(query.cert_type)

  return {
    project: positiveInt(query.project, null),
    status,
    certType: Object.hasOwn(certificateTypeLabels, certType) ? certType : '',
    isRequired: requiredValue(query.is_required),
    expiry: expiryValue(query),
    search: cleanString(query.search),
    focus: positiveInt(query.focus, null),
    page: positiveInt(query.page, 1),
    pageSize: [20, 50, 100].includes(pageSize) ? pageSize : 20,
  }
}

export const buildCertificateQuery = (
  state = {},
  { includeStatus = true, includePagination = true, includeFocus = true } = {},
) => {
  const query = {}
  const project = positiveInt(state.project, null)
  const focus = positiveInt(state.focus, null)
  const search = cleanString(state.search)
  const status = statusValue(state.status)
  const certType = cleanString(state.certType ?? state.cert_type)
  const expiry = cleanString(state.expiry)
  const required = requiredValue(state.isRequired ?? state.is_required)

  if (project) query.project = String(project)
  if (includeStatus && status) query.status = status
  if (Object.hasOwn(certificateTypeLabels, certType)) query.cert_type = certType
  if (required) query.is_required = required
  if (Object.hasOwn(certificateExpiryLabels, expiry)) query.expiry = expiry
  if (search) query.search = search
  if (includeFocus && focus) query.focus = String(focus)

  if (includePagination) {
    const page = positiveInt(state.page, 1)
    const pageSize = positiveInt(state.pageSize ?? state.page_size, 20)
    if (page > 1) query.page = String(page)
    query.page_size = String([20, 50, 100].includes(pageSize) ? pageSize : 20)
  }
  return query
}

const actionPermissions = {
  upload: 'certificate.add_certificaterecord',
  revise: 'certificate.change_certificaterecord',
  delete: 'certificate.delete_certificaterecord',
  submit: 'certificate.add_certificaterecord',
  approve: 'certificate.change_certificaterecord',
  reject: 'certificate.change_certificaterecord',
  re_upload: 'certificate.add_certificaterecord',
  archive: 'certificate.change_certificaterecord',
}

const unref = (value) => (
  value && typeof value === 'object' && 'value' in value ? value.value : value
)

const permissionChecker = (source) => {
  if (!source) return () => false
  const isAdmin = Boolean(unref(source.isSystemAdmin))
  if (isAdmin) return () => true
  if (typeof source.hasPerm === 'function') return (permission) => source.hasPerm(permission)

  const rawPermissions = Array.isArray(source) || source instanceof Set
    ? source
    : unref(source.permissions)
  const permissions = new Set(rawPermissions || [])
  return (permission) => permissions.has('*') || permissions.has(permission)
}

/**
 * Intersects the server-provided state actions with the current session's exact
 * permissions. The backend remains the security boundary; this helper only
 * prevents stale or overly optimistic buttons from being rendered.
 */
export const allowedCertificateActions = (serverActions = [], permissionSource) => {
  if (!Array.isArray(serverActions)) return []
  const hasPermission = permissionChecker(permissionSource)
  return [...new Set(serverActions)].filter((action) => (
    Object.hasOwn(actionPermissions, action) && hasPermission(actionPermissions[action])
  ))
}

const firstMessage = (value) => {
  if (Array.isArray(value)) {
    const messages = value.map(firstMessage).filter(Boolean)
    return messages.join('；')
  }
  if (value && typeof value === 'object') {
    return firstMessage(Object.values(value))
  }
  return value == null ? '' : String(value)
}

export const normalizeCertificateFieldErrors = (error) => {
  const source = error?.response?.data
  if (typeof source === 'string') return { detail: source }
  if (!source || typeof source !== 'object' || Array.isArray(source)) return {}
  return Object.fromEntries(
    Object.entries(source).map(([field, value]) => [field, firstMessage(value)]),
  )
}

export const certificateActionErrorMessage = (error, fallback = '单证操作失败，请稍后重试。') => {
  const status = error?.response?.status
  const errors = normalizeCertificateFieldErrors(error)
  const detail = errors.detail || errors.reason || errors.non_field_errors
    || Object.values(errors).find(Boolean)

  if (status === 400) return detail || '提交内容或当前单证状态不允许执行此操作。'
  if (status === 401) return '登录状态已失效，请重新登录。'
  if (status === 403) return '当前账号没有执行此单证动作的权限。'
  if (status === 404) return '该单证不存在或已被删除，请刷新页面。'
  if (status === 405) return detail || '当前单证状态已不允许执行此操作，请刷新后重试。'
  if (status === 409) return detail || '该单证已有业务引用或状态已变化，请刷新后重试。'
  if (status >= 500) return '服务端处理失败，请联系管理员并保留当前操作信息。'
  if (!error?.response && error?.message) return '无法连接服务，请检查网络后重试。'
  return detail || fallback
}
