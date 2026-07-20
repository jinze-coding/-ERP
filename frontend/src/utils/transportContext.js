const firstQueryValue = (value) => Array.isArray(value) ? value[0] : value

const usableQueryValue = (value) => {
  const normalized = firstQueryValue(value)
  if (normalized === undefined || normalized === null || normalized === '') return undefined
  return normalized
}

/**
 * 从运输工作台的 URL 恢复服务端筛选上下文。
 * 任务是最精确的定位条件，存在时不再叠加可能过期的批次或列次参数。
 */
export const transportContextParams = (query = {}) => {
  const task = usableQueryValue(query.task)
  if (task !== undefined) return { task }

  const project = usableQueryValue(query.project)
  const trainGroup = usableQueryValue(query.train_group)
  return {
    ...(project !== undefined ? { project } : {}),
    ...(trainGroup !== undefined ? { train_group: trainGroup } : {}),
  }
}

export const hasTransportTaskContext = (query = {}) => (
  usableQueryValue(query.task) !== undefined
)
