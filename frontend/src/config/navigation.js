export const navigationGroups = [
  {
    key: 'workbench',
    label: '我的工作台',
    path: '/workbench',
  },
  {
    key: 'batch',
    label: '批次中心',
    anyRoles: ['sales_clerk', 'management', 'document_clerk', 'dispatcher', 'logistics_auditor'],
    anyPermissions: ['project.view_project'],
    children: [
      { label: '批次列表', path: '/project', anyPermissions: ['project.view_project'] },
    ],
  },
  {
    key: 'business',
    label: '合同与资金',
    anyRoles: ['sales_clerk', 'finance_staff', 'management'],
    anyPermissions: [
      'contract.view_contract', 'payment.view_paymentrequest', 'payment.view_paymentrecord',
      'payment.view_receivablerecord', 'payment.view_finalsettlement',
      'payment.view_contractfinalsettlement',
    ],
    children: [
      { label: '合同中心', path: '/contract', anyPermissions: ['contract.view_contract'] },
      { label: '付款申请', path: '/payment/request', anyPermissions: ['payment.view_paymentrequest'] },
      { label: '付款与收款', path: '/payment/record', anyPermissions: ['payment.view_paymentrecord', 'payment.view_receivablerecord'] },
      { label: '尾款与台账', path: '/payment/final', anyPermissions: ['payment.view_finalsettlement', 'payment.view_contractfinalsettlement', 'payment.view_paymentrecord'] },
      { label: '单证中心', path: '/document', anyPermissions: ['certificate.view_certificaterecord'] },
    ],
  },
  {
    key: 'transport',
    label: '运输与现场',
    anyRoles: ['dispatcher', 'logistics_auditor', 'field_operator', 'weighbridge_operator'],
    anyPermissions: [
      'logistics.view_railwayplan', 'logistics.view_arrivalplan', 'logistics.view_vehiclerequest',
      'logistics.view_transporttask', 'logistics.view_transportexception',
      'handling.view_arrivalnotice', 'handling.view_loadingplan', 'handling.view_unloadingplan',
      'handling.view_goodsreceipt', 'weighing.view_weighingtrip', 'weighing.view_weighingrecord',
    ],
    children: [
      {
        label: '运输调度中心', path: '/transport/dispatch',
        anyRoles: ['dispatcher', 'logistics_auditor'],
        anyPermissions: [
          'logistics.view_railwayplan', 'logistics.view_arrivalplan', 'logistics.view_vehiclerequest',
          'logistics.view_transporttask', 'logistics.view_transportexception',
        ],
      },
      {
        label: '现场作业中心', path: '/transport/field',
        anyRoles: ['dispatcher', 'logistics_auditor', 'field_operator', 'weighbridge_operator'],
        anyPermissions: [
          'logistics.view_transporttask', 'handling.view_arrivalnotice', 'handling.view_loadingplan',
          'handling.view_unloadingplan', 'handling.view_goodsreceipt',
          'weighing.view_weighingtrip', 'weighing.view_weighingrecord',
        ],
      },
    ],
  },
  {
    key: 'quality',
    label: '质检与结算',
    anyRoles: ['quality_inspector', 'finance_staff', 'management'],
    anyPermissions: ['quality.view_inspectionrequest', 'settlement.view_purchasesettlement'],
    children: [
      { label: '质检中心', path: '/quality', anyPermissions: ['quality.view_inspectionrequest'] },
      { label: '报告与指标', path: '/quality/report', anyPermissions: ['quality.view_reportupload', 'quality.view_inspectionresult'] },
      { label: '采购/销售结算', path: '/settlement', anyPermissions: ['settlement.view_purchasesettlement'] },
      { label: '奖惩与税额', path: '/settlement/reward-penalty', anyPermissions: ['settlement.view_rewardpunishmentsettlement'] },
      { label: '利润分析', path: '/settlement/profit', anyRoles: ['management'] },
    ],
  },
  {
    key: 'inventory',
    label: '库存与报表',
    anyRoles: ['warehouse_keeper', 'management'],
    anyPermissions: ['warehouse.view_virtualwarehouse', 'report.view_contractexecutionreport'],
    children: [
      { label: '库存中心', path: '/warehouse/virtual', anyPermissions: ['warehouse.view_virtualwarehouse'] },
      { label: '库存台账', path: '/warehouse/ledger', anyPermissions: ['warehouse.view_physicalinventory'] },
      { label: '报表中心', path: '/report', anyRoles: ['management'], anyPermissions: ['report.view_contractexecutionreport'] },
      { label: '预警中心', path: '/alert', anyRoles: ['management', 'system_admin'] },
    ],
  },
  {
    key: 'admin',
    label: '基础资料与系统',
    adminOnly: true,
    children: [
      { label: '客商与物流资源', path: '/partner' },
      { label: '货品与货场', path: '/common/product' },
      { label: '业务模板', path: '/base/quality-tpl' },
      { label: '用户与角色', path: '/system/user' },
      { label: '系统配置', path: '/system/config' },
      { label: '权限与日志', path: '/system/permission' },
    ],
  },
]

export const canAccessItem = (item, session) => {
  if (session.isSystemAdmin) return true
  if (item.adminOnly) return false
  const hasRoleRule = Array.isArray(item.anyRoles) && item.anyRoles.length > 0
  const hasPermRule = Array.isArray(item.anyPermissions) && item.anyPermissions.length > 0
  if (!hasRoleRule && !hasPermRule) return true
  return (hasRoleRule && session.hasAnyRole(item.anyRoles))
    || (hasPermRule && session.hasAnyPerm(item.anyPermissions))
}

export const visibleNavigation = (session) => navigationGroups
  .map((group) => {
    const groupAccessible = canAccessItem(group, session)
    const children = group.adminOnly && !groupAccessible
      ? []
      : (group.children || []).filter((item) => canAccessItem(item, session))
    return { ...group, children }
  })
  .filter((group) => canAccessItem(group, session) || group.children.length > 0)
