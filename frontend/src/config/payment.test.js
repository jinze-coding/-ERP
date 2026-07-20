import { describe, expect, it } from 'vitest'

import {
  buildFundsQuery,
  buildPaymentRequestQuery,
  normalizePaymentFieldErrors,
  paymentActionErrorMessage,
  paymentActionLabel,
  readFundsQuery,
  readPaymentRequestQuery,
} from './payment'

describe('funds center configuration', () => {
  it('round-trips payment request filters and pagination', () => {
    const state = readPaymentRequestQuery({
      search: ' PAY-01 ', status: 'pending', payment_type: 'prepay',
      plan_pay_date_from: '2026-07-01', plan_pay_date_to: '2026-07-31',
      project: '9', contract: '3', page: '2', page_size: '50',
    })
    expect(buildPaymentRequestQuery(state)).toEqual({
      search: 'PAY-01', status: 'pending', payment_type: 'prepay',
      plan_pay_date_from: '2026-07-01', plan_pay_date_to: '2026-07-31',
      project: '9', contract: '3', page: '2', page_size: '50',
    })
  })

  it('omits status and pagination from request summary params', () => {
    expect(buildPaymentRequestQuery({
      search: '铁矿', status: 'approved', paymentType: 'final', page: 3, pageSize: 20,
    }, { includeStatus: false, includePagination: false, includeFocus: false }))
      .toEqual({ search: '铁矿', payment_type: 'final' })
  })

  it('serializes merged funds tabs without inventing business amounts', () => {
    const state = readFundsQuery({
      tab: 'receivable', search: '客户', date_from: '2026-07-01',
      date_to: '2026-07-19', project: '8', request: '4', page_size: '100',
    })
    expect(buildFundsQuery(state)).toEqual({
      tab: 'receivable', search: '客户', date_from: '2026-07-01',
      date_to: '2026-07-19', project: '8', request: '4', page_size: '100',
    })
  })

  it('maps actions and field-level failures', () => {
    expect(paymentActionLabel('register_payment')).toBe('登记付款')
    const error = { response: { status: 400, data: { reason: ['请填写原因'] } } }
    expect(normalizePaymentFieldErrors(error)).toEqual({ reason: '请填写原因' })
    expect(paymentActionErrorMessage(error)).toBe('请填写原因')
    expect(paymentActionErrorMessage({ response: { status: 403, data: {} } })).toContain('没有')
  })
})
