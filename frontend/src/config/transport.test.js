import { describe, expect, it } from 'vitest'

import {
  apiClientPath,
  arrivalPlanStatusConfig,
  buildExceptionActionRequest,
  buildDispatchQuery,
  buildFieldProcessStages,
  buildFieldQuery,
  buildTransportDownstreamLocation,
  buildTransportExceptionPayload,
  dispatchEndpointByTab,
  dispatchTabOptions,
  exceptionSourceMeta,
  normalizeAllowedActions,
  normalizeFieldStage,
  readDispatchQuery,
  readFieldQuery,
  resolveTransportWorkbenchState,
  routeForTransportAction,
  transportCenterRouteDefinitions,
  transportTaskStatusConfig,
} from './transport'

describe('transport center route and query helpers', () => {
  it('defines exactly the two active transport-center routes', () => {
    expect(transportCenterRouteDefinitions.map((item) => item.path)).toEqual([
      '/transport/dispatch',
      '/transport/field',
    ])
  })

  it('restores and sanitizes dispatch URL state', () => {
    const state = readDispatchQuery({
      tab: 'tasks', search: '  T-01  ', project: '12', train_group: '8',
      has_exception: 'true', overdue: 'true', page: '3', page_size: '50', focus: '99',
    })
    expect(state).toMatchObject({
      tab: 'tasks', search: 'T-01', project: 12, trainGroup: 8,
      hasException: true, overdue: true, page: 3, pageSize: 50, focus: 99,
    })
    expect(buildDispatchQuery(state)).toMatchObject({
      tab: 'tasks', search: 'T-01', project: 12, train_group: 8,
      has_exception: 'true', overdue: 'true', page: '3', page_size: '50', focus: 99,
    })
    expect(readDispatchQuery({ tab: 'unknown', page: '-1', page_size: '999' })).toMatchObject({
      tab: 'overview', page: 1, pageSize: 20,
    })
  })

  it('exposes arrival plans as a recoverable dispatch workspace', () => {
    expect(dispatchTabOptions.map((item) => item.value)).toEqual([
      'overview', 'railway', 'arrivals', 'requests', 'tasks', 'exceptions',
    ])
    expect(dispatchEndpointByTab.arrivals).toBe('/logistics/arrival/')
    expect(arrivalPlanStatusConfig).toMatchObject({
      pending: { label: '待到站' },
      arrived: { label: '已到站' },
      unloading: { label: '卸货中' },
      completed: { label: '卸货完成' },
    })
    expect(readDispatchQuery({ tab: 'arrivals', project: '12', train_group: '8' })).toMatchObject({
      tab: 'arrivals', project: 12, trainGroup: 8,
    })
  })

  it('keeps task status filters aligned with persisted task states', () => {
    expect(Object.keys(transportTaskStatusConfig)).not.toContain('loading')
    expect(Object.keys(transportTaskStatusConfig)).not.toContain('unloading')
  })

  it('keeps field filters shareable without leaking empty values', () => {
    const state = readFieldQuery({ stage: 'loading', project: '4', page_size: '100' })
    expect(buildFieldQuery(state)).toEqual({ stage: 'loading', project: 4, page_size: '100' })
  })

  it('closes and clears the task workbench when URL focus is removed or inaccessible', () => {
    expect(resolveTransportWorkbenchState('18')).toEqual({ taskId: 18, visible: true })
    expect(resolveTransportWorkbenchState(null)).toEqual({ taskId: null, visible: false })
    expect(resolveTransportWorkbenchState(18, false)).toEqual({ taskId: null, visible: false })
  })

  it('selects downstream handoff by the exact quality and pending-inventory permissions', () => {
    expect(buildTransportDownstreamLocation({ quality: true, qualityPending: true }, { project: 2 })).toEqual({
      path: '/quality/request', query: { project: 2 },
    })
    expect(buildTransportDownstreamLocation({ qualityPending: true }, { project: 2 })).toEqual({
      path: '/warehouse/quality-pending', query: { project: 2 },
    })
    expect(buildTransportDownstreamLocation({}, { project: 2 })).toBeNull()
  })

  it('builds a blocked field process and normalizes action metadata', () => {
    const stages = buildFieldProcessStages('arrival_weighing', 'exception')
    expect(stages.find((item) => item.key === 'arrival_weighing').state).toBe('blocked')
    expect(stages.find((item) => item.key === 'loading').state).toBe('complete')
    expect(normalizeAllowedActions(['depart', { action: 'arrive-weigh', label: '到货过磅' }])).toEqual([
      { key: 'depart', label: '确认发车' },
      { action: 'arrive-weigh', key: 'arrive-weigh', label: '到货过磅' },
    ])
    expect(normalizeAllowedActions(['start', 'resolve', 'close']).map((item) => item.label)).toEqual([
      '开始处理', '标记已解决', '关闭异常',
    ])
  })

  it('restores an exception task to its recorded pre-exception field stage', () => {
    expect(normalizeFieldStage('exception', 'exception', 'assigned')).toBe('loading')
    expect(normalizeFieldStage('transit', 'exception', 'assigned')).toBe('loading')
    expect(normalizeFieldStage('exception', 'exception', 'in_transit')).toBe('transit')
    expect(normalizeFieldStage('exception', 'exception', 'arrived')).toBe('arrival_weighing')
    expect(normalizeFieldStage('exception', 'exception')).toBe('verification')
    const stages = buildFieldProcessStages('exception', 'exception', 'assigned')
    expect(stages.find((item) => item.key === 'loading').state).toBe('blocked')
    expect(stages.find((item) => item.key === 'transit').state).toBe('not_started')
  })

  it('adapts public action URLs to the Axios API client base path', () => {
    expect(apiClientPath('/api/logistics/tasks/7/depart/')).toBe('/logistics/tasks/7/depart/')
    expect(apiClientPath('/handling/loading-plans/3/start-loading/')).toBe('/handling/loading-plans/3/start-loading/')
  })

  it('routes field actions to the task-scoped data-entry page', () => {
    expect(routeForTransportAction('arrive-weigh', { id: 7, project_id: 2, train_group_id: 5 })).toEqual({
      path: '/weighing/arrival',
      query: { task: 7, project: 2, train_group: 5 },
    })
    expect(routeForTransportAction('enter_exception', { id: 7, project_id: 2 }, 'field')).toEqual({
      path: '/transport/field',
      query: { task: 7, focus: 7, project: 2 },
    })
  })

  it('uses the unified server-side exception feed and identifies each source', () => {
    expect(dispatchEndpointByTab.exceptions).toBe('/logistics/tasks/exception-feed/')
    expect(exceptionSourceMeta('transport')).toMatchObject({ label: '运输异常', type: 'danger' })
    expect(exceptionSourceMeta('field')).toMatchObject({ label: '现场 / 称重异常', type: 'warning' })
  })

  it('builds the transport-exception create payload from the current task', () => {
    expect(buildTransportExceptionPayload('17', '  车辆故障，等待替换车辆  ')).toEqual({
      task: 17,
      exception_type: 'other',
      severity: 'medium',
      description: '车辆故障，等待替换车辆',
    })
  })

  it('maps exception actions to their source-specific semantic endpoints', () => {
    expect(buildExceptionActionRequest({ source: 'transport', id: 8 }, 'start')).toEqual({
      url: '/logistics/exceptions/8/handle/',
      data: { status: 'handling' },
    })
    expect(buildExceptionActionRequest({ source: 'transport', id: 8 }, 'resolve', ' 已联系承运商 ')).toEqual({
      url: '/logistics/exceptions/8/handle/',
      data: { status: 'resolved', resolution: '已联系承运商' },
    })
    expect(buildExceptionActionRequest({ source: 'field', id: 9 }, 'close', ' 已复核 ')).toEqual({
      url: '/handling/exceptions/9/close/',
      data: { resolution: '已复核' },
    })
  })
})
