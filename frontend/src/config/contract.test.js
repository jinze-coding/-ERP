import { describe, expect, it } from 'vitest'

import {
  buildContractQuery,
  contractActionErrorMessage,
  nextContractActionLabel,
  normalizeContractFieldErrors,
  readContractQuery,
} from './contract'

describe('contract center configuration', () => {
  it('round-trips table filters and pagination through the route query', () => {
    const state = readContractQuery({
      search: ' C-001 ', contract_type: 'processing', status: 'in_progress',
      sign_date_from: '2026-07-01', sign_date_to: '2026-07-31',
      end_date_from: '2026-09-01', end_date_to: '2026-09-30',
      page: '3', page_size: '50',
    })

    expect(state.contractType).toBe('processing')
    expect(state.page).toBe(3)
    expect(buildContractQuery(state)).toEqual({
      search: 'C-001', contract_type: 'processing', status: 'in_progress',
      sign_date_from: '2026-07-01', sign_date_to: '2026-07-31',
      end_date_from: '2026-09-01', end_date_to: '2026-09-30',
      page: '3', page_size: '50',
    })
  })

  it('omits current status and pagination from summary requests', () => {
    expect(buildContractQuery({
      search: '矿石', contractType: 'purchase', status: 'pending', page: 2, pageSize: 20,
    }, { includeStatus: false, includePagination: false })).toEqual({
      search: '矿石', contract_type: 'purchase',
    })
  })

  it('maps legal actions and readonly sessions to table hints', () => {
    expect(nextContractActionLabel(['revise', 'submit', 'cancel'], true)).toBe('修订')
    expect(nextContractActionLabel(['approve', 'reject'], true)).toBe('审批通过')
    expect(nextContractActionLabel(['submit'], false)).toBe('只读')
  })

  it('normalizes field and conflict failures without pretending success', () => {
    const error = { response: { status: 400, data: { reason: ['必须填写驳回原因'] } } }
    expect(normalizeContractFieldErrors(error)).toEqual({ reason: '必须填写驳回原因' })
    expect(contractActionErrorMessage(error)).toBe('必须填写驳回原因')
    expect(contractActionErrorMessage({ response: { status: 409, data: {} } }))
      .toContain('下游业务引用')
  })
})
