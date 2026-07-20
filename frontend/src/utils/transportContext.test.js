import { describe, expect, it } from 'vitest'

import { hasTransportTaskContext, transportContextParams } from './transportContext'

describe('transport context params', () => {
  it('uses the exact task and discards broader fallback context', () => {
    expect(transportContextParams({ task: '19', project: '3', train_group: '7' })).toEqual({
      task: '19',
    })
  })

  it('falls back to project and train group when no task is available', () => {
    expect(transportContextParams({ project: '3', train_group: ['7', '8'] })).toEqual({
      project: '3',
      train_group: '7',
    })
  })

  it('keeps legacy pages unfiltered when no context query exists', () => {
    expect(transportContextParams({ focus: '19' })).toEqual({})
    expect(hasTransportTaskContext({})).toBe(false)
    expect(hasTransportTaskContext({ task: '19' })).toBe(true)
  })
})
