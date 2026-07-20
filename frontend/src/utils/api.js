export const listItems = (data) => (Array.isArray(data) ? data : (data?.results || []))

const nextUrl = (url, baseURL) => {
  if (!url) return null
  const parsed = new URL(url, window.location.origin)
  const basePath = new URL(baseURL || '/', window.location.origin).pathname.replace(/\/$/, '')
  let path = parsed.pathname
  if (basePath && basePath !== '/' && (path === basePath || path.startsWith(`${basePath}/`))) {
    path = path.slice(basePath.length).replace(/^\/+/, '')
  }
  return `${path}${parsed.search}`
}

export const fetchAllPages = async (api, url, config = {}) => {
  const rows = []
  let currentUrl = url
  let currentConfig = config
  let pages = 0

  while (currentUrl) {
    const { data } = await api.get(currentUrl, currentConfig)
    rows.push(...listItems(data))
    currentUrl = Array.isArray(data) ? null : nextUrl(data?.next, api.defaults?.baseURL)
    currentConfig = undefined
    pages += 1
    if (pages >= 100 && currentUrl) {
      throw new Error('分页结果超过100页，请增加筛选条件后重试。')
    }
  }
  return rows
}

export const apiErrorMessage = (error, fallback = '数据加载失败，请稍后重试。') => {
  const status = error?.response?.status
  const data = error?.response?.data
  const detail = data?.detail || data?.error
  if (detail) return Array.isArray(detail) ? detail.join('；') : String(detail)
  if (status === 403) return '当前账号没有访问此数据的权限。'
  if (status === 404) return '请求的接口或数据不存在。'
  if (status >= 500) return '服务端处理失败，请联系管理员并保留当前操作信息。'
  return error?.message || fallback
}
