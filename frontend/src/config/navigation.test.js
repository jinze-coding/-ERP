import { describe, expect, it, vi } from 'vitest'

import { canAccessItem, visibleNavigation } from './navigation'


const makeSession = ({ admin = false, roles = [], permissions = [] } = {}) => ({
  isSystemAdmin: admin,
  hasAnyRole: vi.fn((required) => required.some((role) => roles.includes(role))),
  hasAnyPerm: vi.fn((required) => required.some((permission) => permissions.includes(permission))),
})


describe('navigation authorization hints', () => {
  it('never shows an admin-only item to a normal business session', () => {
    const session = makeSession({ roles: ['sales_clerk'], permissions: ['project.view_project'] })

    expect(canAccessItem({ adminOnly: true }, session)).toBe(false)
    expect(visibleNavigation(session).some((group) => group.key === 'admin')).toBe(false)
  })

  it('shows a protected item when either its role or permission rule matches', () => {
    const item = {
      anyRoles: ['management'],
      anyPermissions: ['report.view_contractexecutionreport'],
    }

    expect(canAccessItem(item, makeSession({ roles: ['management'] }))).toBe(true)
    expect(canAccessItem(item, makeSession({ permissions: ['report.view_contractexecutionreport'] }))).toBe(true)
    expect(canAccessItem(item, makeSession({ roles: ['sales_clerk'] }))).toBe(false)
  })

  it('lets the system administrator see every navigation group', () => {
    const groups = visibleNavigation(makeSession({ admin: true }))

    expect(groups.map((group) => group.key)).toEqual([
      'workbench',
      'batch',
      'business',
      'transport',
      'quality',
      'inventory',
      'admin',
    ])
  })

  it('keeps the unprotected workbench available to a signed-in user', () => {
    const groups = visibleNavigation(makeSession())

    expect(groups.map((group) => group.key)).toContain('workbench')
  })

  it('keeps only the batch list in the batch-center navigation', () => {
    const batch = visibleNavigation(makeSession({ permissions: ['project.view_project'] }))
      .find((group) => group.key === 'batch')

    expect(batch.children.map((item) => item.path)).toEqual(['/project'])
  })

  it('shows the contract center to a finance session with readonly contract permission', () => {
    const business = visibleNavigation(makeSession({
      roles: ['finance_staff'],
      permissions: ['contract.view_contract'],
    })).find((group) => group.key === 'business')

    expect(business.children.map((item) => item.path)).toContain('/contract')
    expect(business.children.map((item) => item.path)).not.toContain('/contract/kanban')
  })

  it('shows merged funds menus from any precise read permission', () => {
    const receiptOnly = visibleNavigation(makeSession({
      permissions: ['payment.view_receivablerecord'],
    })).find((group) => group.key === 'business')
    expect(receiptOnly.children.map((item) => item.path)).toContain('/payment/record')

    const contractFinalOnly = visibleNavigation(makeSession({
      permissions: ['payment.view_contractfinalsettlement'],
    })).find((group) => group.key === 'business')
    expect(contractFinalOnly.children.map((item) => item.path)).toContain('/payment/final')
  })

  it('collapses transport navigation to the two active centers', () => {
    const transport = visibleNavigation(makeSession({
      roles: ['dispatcher'],
      permissions: ['logistics.view_transporttask'],
    })).find((group) => group.key === 'transport')

    expect(transport.children.map((item) => item.path)).toEqual([
      '/transport/dispatch',
      '/transport/field',
    ])
    expect(transport.children.some((item) => item.path.startsWith('/logistics/'))).toBe(false)
    expect(transport.children.some((item) => item.path.startsWith('/weighing/'))).toBe(false)
  })

  it('lets a weighbridge-only session enter the field center without the dispatch center', () => {
    const transport = visibleNavigation(makeSession({
      roles: ['weighbridge_operator'],
      permissions: ['weighing.view_weighingrecord'],
    })).find((group) => group.key === 'transport')

    expect(transport.children.map((item) => item.path)).toEqual(['/transport/field'])
  })
})
