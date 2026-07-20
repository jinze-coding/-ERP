import { describe, expect, it } from 'vitest'

import {
  mergeTaskTransportContext,
  readLegacyTransportContext,
  requestBatchGenerationLocation,
  transportCenterLocation,
} from './legacyTransportContext'

describe('legacy transport page context', () => {
  it('reads only positive identifiers and accepts router array values', () => {
    expect(readLegacyTransportContext({
      project: ['12', '13'], train_group: '7', task: '0', focus: 'abc',
    })).toEqual({ project: 12, trainGroup: 7, task: null, focus: null })
  })

  it('fills missing batch and train context from an exact task', () => {
    expect(mergeTaskTransportContext(
      { project: null, trainGroup: null, task: 9, focus: null },
      { project_id: 3, train_group: { id: 5 } },
    )).toEqual({ project: 3, trainGroup: 5, task: 9, focus: null })
  })

  it('returns to the requested center without leaking page-specific focus', () => {
    expect(transportCenterLocation(
      { project: 3, trainGroup: 5, task: 9, focus: 88 },
      { center: 'dispatch', tab: 'tasks' },
    )).toEqual({
      path: '/transport/dispatch',
      query: { tab: 'tasks', project: '3', train_group: '5', focus: '9' },
    })
    expect(transportCenterLocation(
      { project: 3, trainGroup: 5, task: null, focus: 88 },
      { center: 'field' },
    )).toEqual({
      path: '/transport/field',
      query: { project: '3', train_group: '5' },
    })
  })

  it('routes approved multi-trip requests to the dispatch batch queue', () => {
    expect(requestBatchGenerationLocation({
      request_no: 'CAR-001', project: 3, train_group: 5, requested_trip_count: 4,
    })).toEqual({
      path: '/transport/dispatch',
      query: { tab: 'requests', project: '3', train_group: '5', search: 'CAR-001' },
    })
  })

  it('keeps the plural arrivals tab used by the dispatch center', () => {
    expect(transportCenterLocation(
      { project: 3, trainGroup: 5 },
      { tab: 'arrivals' },
    )).toEqual({
      path: '/transport/dispatch',
      query: { tab: 'arrivals', project: '3', train_group: '5' },
    })
  })
})
