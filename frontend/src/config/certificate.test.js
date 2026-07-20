import { describe, expect, it, vi } from 'vitest'

import {
  allowedCertificateActions,
  buildCertificateQuery,
  certificateActionErrorMessage,
  certificateActionLabels,
  certificateLevelLabels,
  certificateLevelOptions,
  certificateStatusLabels,
  certificateStatusOptions,
  certificateTypeLabels,
  certificateTypeOptions,
  normalizeCertificateFieldErrors,
  readCertificateQuery,
} from './certificate'

describe('certificate center configuration', () => {
  it('keeps model labels and selector options in one source of truth', () => {
    expect(certificateTypeLabels.customs).toBe('报关单')
    expect(certificateTypeOptions).toContainEqual({ value: 'quality', label: '质检证书' })
    expect(certificateLevelLabels.vehicle).toBe('单车级')
    expect(certificateLevelOptions).toHaveLength(3)
    expect(certificateStatusLabels.rejected).toBe('审核驳回')
    expect(certificateStatusOptions.map(({ value }) => value)).toEqual([
      'not_uploaded', 'uploaded', 'pending', 'approved', 'rejected', 'archived',
    ])
    expect(certificateActionLabels.re_upload).toBe('重新上传')
  })

  it('round-trips all ledger filters and pagination through the route URL', () => {
    const state = readCertificateQuery({
      project: '12',
      status: 'rejected',
      cert_type: 'customs',
      is_required: 'false',
      expiry: 'expired',
      search: '  CERT-09  ',
      focus: '88',
      page: '3',
      page_size: '50',
    })

    expect(state).toEqual({
      project: 12,
      status: 'rejected',
      certType: 'customs',
      isRequired: 'false',
      expiry: 'expired',
      search: 'CERT-09',
      focus: 88,
      page: 3,
      pageSize: 50,
    })
    expect(buildCertificateQuery(state)).toEqual({
      project: '12',
      status: 'rejected',
      cert_type: 'customs',
      is_required: 'false',
      expiry: 'expired',
      search: 'CERT-09',
      focus: '88',
      page: '3',
      page_size: '50',
    })
  })

  it('validates URL enums, positive ids, page and allowed page sizes', () => {
    expect(readCertificateQuery({
      project: '-3', focus: '4.5', status: 'invented', cert_type: 'unknown',
      is_required: 'sometimes', expiry: 'later', page: '0', page_size: '25',
    })).toEqual({
      project: null,
      status: '',
      certType: '',
      isRequired: '',
      expiry: '',
      search: '',
      focus: null,
      page: 1,
      pageSize: 20,
    })

    expect(buildCertificateQuery({ page: 2, pageSize: 25 })).toEqual({ page: '2', page_size: '20' })
    expect(buildCertificateQuery({ page: 1, pageSize: 100 })).toEqual({ page_size: '100' })
  })

  it('reads bookmarked API-shaped expiry filters and can omit summary-only fields', () => {
    expect(readCertificateQuery({ expired: 'true' }).expiry).toBe('expired')
    expect(readCertificateQuery({ expired: 'false' }).expiry).toBe('valid')
    expect(readCertificateQuery({ expiring_days: '30' }).expiry).toBe('expiring')

    expect(buildCertificateQuery({
      project: 6,
      status: 'pending',
      certType: 'origin',
      focus: 9,
      page: 4,
      pageSize: 50,
    }, { includeStatus: false, includePagination: false, includeFocus: false })).toEqual({
      project: '6',
      cert_type: 'origin',
    })
  })

  it('preserves a reviewed queue made from multiple real statuses', () => {
    const state = readCertificateQuery({ status: 'approved,archived' })
    expect(state.status).toBe('approved,archived')
    expect(buildCertificateQuery(state)).toEqual({
      status: 'approved,archived',
      page_size: '20',
    })
    expect(readCertificateQuery({ status: 'ready,rejected' }).status).toBe('')
  })

  it('intersects backend state actions with exact record permissions', () => {
    expect(allowedCertificateActions(
      ['upload', 'revise', 'delete', 'submit', 'approve', 'archive', 'unknown', 'submit'],
      ['certificate.add_certificaterecord', 'certificate.delete_certificaterecord'],
    )).toEqual(['upload', 'delete', 'submit'])

    const session = {
      hasPerm: vi.fn((permission) => permission === 'certificate.change_certificaterecord'),
    }
    expect(allowedCertificateActions(['re_upload', 'approve', 'reject', 'archive'], session))
      .toEqual(['approve', 'reject', 'archive'])
    expect(session.hasPerm).toHaveBeenCalled()

    expect(allowedCertificateActions(['approve'], { permissions: { value: ['*'] } }))
      .toEqual(['approve'])
    expect(allowedCertificateActions(['approve'], { isSystemAdmin: { value: true } }))
      .toEqual(['approve'])
    expect(allowedCertificateActions(['approve'])).toEqual([])
  })

  it('normalizes nested field errors without displaying object placeholders', () => {
    const error = {
      response: {
        status: 400,
        data: {
          reason: ['请填写驳回原因'],
          project: { id: ['该批次不存在'] },
          files: ['文件过大', '文件类型不支持'],
        },
      },
    }
    expect(normalizeCertificateFieldErrors(error)).toEqual({
      reason: '请填写驳回原因',
      project: '该批次不存在',
      files: '文件过大；文件类型不支持',
    })
    expect(normalizeCertificateFieldErrors({ response: { data: '请求错误' } }))
      .toEqual({ detail: '请求错误' })
  })

  it('turns business and transport failures into actionable Chinese messages', () => {
    const businessError = {
      response: { status: 400, data: { reason: ['必须填写驳回原因'] } },
    }
    expect(certificateActionErrorMessage(businessError)).toBe('必须填写驳回原因')
    expect(certificateActionErrorMessage({ response: { status: 403, data: {} } })).toContain('没有')
    expect(certificateActionErrorMessage({ response: { status: 405, data: {} } })).toContain('状态')
    expect(certificateActionErrorMessage({ response: { status: 409, data: {} } })).toContain('引用')
    expect(certificateActionErrorMessage({ response: { status: 500, data: { detail: '内部堆栈' } } }))
      .not.toContain('内部堆栈')
    expect(certificateActionErrorMessage(new Error('Network Error'))).toContain('网络')
  })
})
