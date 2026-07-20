import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { apiErrorMessage, fetchAllPages, listItems } from './api'


describe('API helpers', () => {
  beforeEach(() => {
    vi.stubGlobal('window', { location: { origin: 'http://127.0.0.1:3001' } })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('normalizes paginated and unpaginated list responses', () => {
    expect(listItems([{ id: 1 }])).toEqual([{ id: 1 }])
    expect(listItems({ results: [{ id: 2 }] })).toEqual([{ id: 2 }])
    expect(listItems(undefined)).toEqual([])
  })

  it('loads all pages and only sends the original config on the first request', async () => {
    const api = {
      defaults: { baseURL: '/api' },
      get: vi.fn()
        .mockResolvedValueOnce({
          data: {
            results: [{ id: 1 }],
            next: 'http://backend:8000/api/items/?page=2',
          },
        })
        .mockResolvedValueOnce({
          data: {
            results: [{ id: 2 }],
            next: null,
          },
        }),
    }

    const rows = await fetchAllPages(api, '/items/', { params: { status: 'active' } })

    expect(rows).toEqual([{ id: 1 }, { id: 2 }])
    expect(api.get).toHaveBeenNthCalledWith(
      1,
      '/items/',
      { params: { status: 'active' } },
    )
    expect(api.get).toHaveBeenNthCalledWith(2, 'items/?page=2', undefined)
  })

  it('stops a runaway pagination chain after one hundred pages', async () => {
    const api = {
      get: vi.fn().mockResolvedValue({
        data: { results: [], next: '/api/items/?page=2' },
      }),
    }

    await expect(fetchAllPages(api, '/items/')).rejects.toThrow(
      '分页结果超过100页，请增加筛选条件后重试。',
    )
    expect(api.get).toHaveBeenCalledTimes(100)
  })

  it('turns structured API failures into explicit user-facing messages', () => {
    expect(apiErrorMessage({ response: { data: { detail: ['字段错误', '状态错误'] } } }))
      .toBe('字段错误；状态错误')
    expect(apiErrorMessage({ response: { status: 403, data: {} } }))
      .toBe('当前账号没有访问此数据的权限。')
    expect(apiErrorMessage({ response: { status: 404, data: {} } }))
      .toBe('请求的接口或数据不存在。')
    expect(apiErrorMessage({ response: { status: 500, data: {} } }))
      .toBe('服务端处理失败，请联系管理员并保留当前操作信息。')
    expect(apiErrorMessage({}, '自定义失败提示')).toBe('自定义失败提示')
  })
})
