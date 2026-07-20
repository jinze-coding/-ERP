const firstValue = (value) => Array.isArray(value) ? value[0] : value

const positiveId = (value) => {
  const parsed = Number(firstValue(value))
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null
}

const relatedId = (record, directKey, relationKey) => {
  const direct = positiveId(record?.[directKey])
  if (direct) return direct
  const relation = record?.[relationKey]
  return positiveId(typeof relation === 'object' ? relation?.id : relation)
}

export const readLegacyTransportContext = (query = {}) => ({
  project: positiveId(query.project),
  trainGroup: positiveId(query.train_group),
  task: positiveId(query.task),
  focus: positiveId(query.focus),
})

export const mergeTaskTransportContext = (context, task = {}) => ({
  ...context,
  project: context.project || relatedId(task, 'project_id', 'project'),
  trainGroup: context.trainGroup || relatedId(task, 'train_group_id', 'train_group'),
})

export const transportCenterLocation = (
  context = {},
  { center = 'dispatch', tab = '', search = '' } = {},
) => {
  const query = {}
  if (center === 'dispatch' && tab) query.tab = tab
  if (context.project) query.project = String(context.project)
  if (context.trainGroup) query.train_group = String(context.trainGroup)
  if (context.task) query.focus = String(context.task)
  if (search) query.search = String(search)
  return {
    path: center === 'field' ? '/transport/field' : '/transport/dispatch',
    query,
  }
}

export const requestBatchGenerationLocation = (request = {}, fallbackContext = {}) => (
  transportCenterLocation({
    project: relatedId(request, 'project_id', 'project') || fallbackContext.project,
    trainGroup: relatedId(request, 'train_group_id', 'train_group') || fallbackContext.trainGroup,
    task: null,
  }, { tab: 'requests', search: request.request_no || '' })
)
