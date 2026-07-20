import { describe, expect, it } from 'vitest'

import {
  buildProjectPayload,
  createDefaultTrainPlans,
  normalizeApiErrors,
  projectStatusConfig,
  projectStatusLabel,
  stageStateConfig,
} from './project'

describe('project center configuration', () => {
  it('uses the real Project state machine instead of legacy aliases', () => {
    expect(projectStatusLabel('pending_quality')).toBe('待质检')
    expect(projectStatusConfig).not.toHaveProperty('confirmed')
    expect(projectStatusConfig).not.toHaveProperty('completed')
  })

  it('covers all six stage projection states', () => {
    expect(Object.keys(stageStateConfig)).toEqual([
      'not_started', 'in_progress', 'manual_confirm', 'blocked', 'complete', 'not_applicable',
    ])
  })

  it('creates configurable train plans with a three-train default only', () => {
    expect(createDefaultTrainPlans()).toHaveLength(3)
    expect(createDefaultTrainPlans(2).map((item) => item.train_no)).toEqual(['T01', 'T02'])
  })

  it('builds the nested transactional payload and removes view-only keys', () => {
    const payload = buildProjectPayload({
      project_no: ' B-001 ', project_name: ' 测试批次 ', trade_chain: 9,
      contract_bindings: [{ localKey: 1, contract: 2, role: 'purchase', planned_qty: '', planned_amount: '10.00', is_primary: true, remark: ' 主合同 ' }],
      train_plans: [{ localKey: 2, train_no: ' T01 ', planned_qty: '3000.000', remark: '' }],
    })

    expect(payload.project_no).toBe('B-001')
    expect(payload.contract_bindings[0]).toEqual({ contract: 2, role: 'purchase', planned_qty: null, planned_amount: '10.00', is_primary: true, remark: '主合同' })
    expect(payload.train_plans[0]).toEqual({ train_no: 'T01', planned_qty: '3000.000', remark: '' })
  })

  it('normalizes backend field errors for the review step', () => {
    expect(normalizeApiErrors({ response: { data: { trade_chain: ['必须关联交易链'], detail: '提交失败' } } })).toEqual({
      trade_chain: '必须关联交易链', detail: '提交失败',
    })
  })
})
