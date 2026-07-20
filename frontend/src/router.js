import { createRouter, createWebHistory } from 'vue-router'
import { useSessionStore } from '@/stores/session'
import { visibleNavigation } from '@/config/navigation'

const routes = [
  { path: '/login', component: () => import('./views/LoginView.vue'), meta: { title: '登录' } },
  { path: '/', redirect: '/workbench' },
  { path: '/home', redirect: '/workbench' },
  { path: '/workbench', component: () => import('./views/workbench/MyWorkbenchView.vue'), meta: { title: '我的工作台' } },
  { path: '/project/:id/workbench', component: () => import('./views/project/ProjectWorkbenchView.vue'), meta: { title: '批次工作台' } },
  { path: '/field/tasks', component: () => import('./views/field/FieldTasksView.vue'), meta: { title: '现场任务' } },

  // 2. 基础资料
  { path: '/partner', component: () => import('./views/PartnerView.vue') },
  { path: '/common/product', component: () => import('./views/ProductView.vue') },
  { path: '/base/site', component: () => import('./views/SiteView.vue') },
  { path: '/base/warehouse', component: () => import('./views/base/WarehouseView.vue') },
  { path: '/vehicle', component: () => import('./views/VehicleView.vue') },
  { path: '/vehicle/driver', component: () => import('./views/DriverView.vue') },
  { path: '/base/tax', component: () => import('./views/base/TaxRateView.vue') },
  { path: '/base/quality-tpl', component: () => import('./views/base/QualityTemplateView.vue') },
  { path: '/base/reward-punish', component: () => import('./views/base/RewardPunishView.vue') },
  { path: '/base/settlement-tpl', component: () => import('./views/base/SettlementTemplateView.vue') },

  // 3. 合同管理
  { path: '/contract', component: () => import('./views/ContractView.vue'), meta: { title: '合同中心' } },
  { path: '/contract/new', component: () => import('./views/contract/ContractEditorView.vue'), meta: { title: '新建合同' } },
  { path: '/contract/:id', component: () => import('./views/contract/ContractWorkbenchView.vue'), meta: { title: '合同履约工作台' } },
  { path: '/contract/:id/edit', component: () => import('./views/contract/ContractEditorView.vue'), meta: { title: '编辑合同' } },
  { path: '/contract/purchase', redirect: (to) => ({ path: '/contract', query: { ...to.query, contract_type: 'purchase' } }) },
  { path: '/contract/sales', redirect: (to) => ({ path: '/contract', query: { ...to.query, contract_type: 'sales' } }) },
  { path: '/contract/supplementary', component: () => import('./views/contract/SupplementaryAgreementView.vue') },
  { path: '/contract/kanban', component: () => import('./views/contract/ContractKanbanView.vue') },
  { path: '/contract/payment-stages', component: () => import('./views/PaymentStageView.vue') },

  // 4. 批次管理
  { path: '/project', component: () => import('./views/project/ProjectListView.vue') },
  { path: '/project/new', component: () => import('./views/project/ProjectEditorView.vue'), meta: { title: '新建批次' } },
  { path: '/project/:id/edit', component: () => import('./views/project/ProjectEditorView.vue'), meta: { title: '批次资料' } },
  { path: '/project/:id/trains', component: () => import('./views/project/ProjectTrainGroupView.vue'), meta: { title: '列次管理' } },
  { path: '/project/:id/timeline', component: () => import('./views/project/ProjectTimelineView.vue'), meta: { title: '批次时间轴' } },
  { path: '/project/exception', component: () => import('./views/project/ProjectExceptionView.vue') },
  { path: '/project/timeline-list', component: () => import('./views/project/ProjectTimelineListView.vue') },
  { path: '/project/timeline/:id', component: () => import('./views/project/ProjectTimelineView.vue') },
  { path: '/project/vehicle-group', component: () => import('./views/project/VehicleGroupView.vue') },
  { path: '/weighing/vehicle-group', component: () => import('./views/project/VehicleGroupView.vue'), meta: { title: '车辆称重分组' } },
  { path: '/project/status-flow', component: () => import('./views/project/ProjectStatusFlowView.vue') },

  // 5. 单证管理
  { path: '/document', redirect: (to) => ({ path: '/document/upload', query: to.query }) },
  { path: '/document/config', component: () => import('./views/certificate/CertConfigView.vue'), meta: { title: '单证清单规则', requiredAnyPermissions: ['certificate.view_certificatetemplate'] } },
  { path: '/document/upload', component: () => import('./views/certificate/CertUploadView.vue'), meta: { title: '单证资料台账', requiredAnyPermissions: ['certificate.view_certificaterecord'] } },
  { path: '/document/review', component: () => import('./views/certificate/CertReviewView.vue'), meta: { title: '单证审核与补件', requiredAnyPermissions: ['certificate.view_certificaterecord'] } },
  { path: '/document/archive', component: () => import('./views/certificate/CertArchiveView.vue'), meta: { title: '单证归档收尾', requiredAnyPermissions: ['certificate.view_certificaterecord'] } },
  { path: '/document/missing', component: () => import('./views/certificate/CertMissingView.vue'), meta: { title: '单证缺档检查', requiredAnyPermissions: ['certificate.view_certificaterecord'] } },

  // 6. 付款申请
  { path: '/payment/request', component: () => import('./views/payment/PaymentRequestView.vue'), meta: { title: '申请与审批' } },
  { path: '/payment/record', component: () => import('./views/payment/PaymentRecordView.vue'), meta: { title: '付款与收款' } },
  { path: '/payment/receive', redirect: (to) => ({ path: '/payment/record', query: { ...to.query, tab: 'receivable' } }) },
  { path: '/payment/final', component: () => import('./views/payment/FinalSettlementView.vue'), meta: { title: '尾款与台账' } },
  { path: '/payment/ledger', redirect: (to) => ({ path: '/payment/final', query: { ...to.query, tab: 'ledger' } }) },

  // 7. 运输与现场双中心（活动入口）
  { path: '/transport/dispatch', component: () => import('./views/transport/TransportDispatchCenterView.vue'), meta: { title: '运输调度中心' } },
  { path: '/transport/field', component: () => import('./views/transport/FieldOperationsCenterView.vue'), meta: { title: '现场作业中心' } },

  // 7. 物流管理（兼容入口，继续保留）
  { path: '/logistics/railway', component: () => import('./views/logistics/RailwayPlanView.vue') },
  { path: '/logistics/arrival', component: () => import('./views/logistics/ArrivalPlanView.vue') },
  { path: '/logistics/request', component: () => import('./views/logistics/VehicleRequestView.vue') },
  { path: '/logistics/dispatch', component: () => import('./views/logistics/DispatchTaskView.vue') },
  { path: '/logistics/track', component: () => import('./views/logistics/TransportTrackView.vue') },
  { path: '/logistics/exception', component: () => import('./views/logistics/TransportExceptionView.vue') },

  // 8. 到站装卸管理
  { path: '/handling', component: () => import('./views/HandlingView.vue') },
  { path: '/handling/arrival-notice', component: () => import('./views/handling/ArrivalNoticeView.vue') },
  { path: '/handling/unloading-check', component: () => import('./views/handling/UnloadingCheckView.vue') },
  { path: '/handling/loading', component: () => import('./views/handling/LoadingPlanView.vue') },
  { path: '/handling/unloading', component: () => import('./views/handling/UnloadingPlanView.vue') },
  { path: '/handling/receipt', component: () => import('./views/handling/GoodsReceiptView.vue') },

  // 10. 称重管理
  { path: '/weighing/departure', component: () => import('./views/weighing/DepartureWeighingView.vue') },
  { path: '/weighing/arrival', component: () => import('./views/weighing/ArrivalWeighingView.vue') },
  { path: '/weighing/reweigh', component: () => import('./views/weighing/ReweighView.vue') },
  { path: '/weighing/difference', component: () => import('./views/weighing/WeightDiffView.vue') },
  { path: '/weighing/summary', component: () => import('./views/weighing/BatchSummaryView.vue') },

  // 11. 质检管理
  { path: '/quality', component: () => import('./views/QualityView.vue') },
  { path: '/quality/request', component: () => import('./views/quality/InspectionRequestView.vue') },
  { path: '/quality/sample', component: () => import('./views/quality/SampleRegistrationView.vue') },
  { path: '/quality/result', component: () => import('./views/quality/InspectionResultView.vue') },
  { path: '/quality/report', component: () => import('./views/quality/ReportUploadView.vue') },
  { path: '/quality/analysis', component: () => import('./views/quality/IndicatorAnalysisView.vue') },

  // 12. 结算管理
  { path: '/settlement', component: () => import('./views/SettlementView.vue') },
  { path: '/settlement/purchase', component: () => import('./views/settlement/PurchaseSettlementView.vue') },
  { path: '/settlement/sales', component: () => import('./views/settlement/SalesSettlementView.vue') },
  { path: '/settlement/reward-penalty', component: () => import('./views/settlement/RewardPenaltySettlementView.vue') },
  { path: '/settlement/tax', component: () => import('./views/settlement/TaxAdjustmentView.vue') },
  { path: '/settlement/approval', component: () => import('./views/settlement/SettlementApprovalView.vue') },
  { path: '/settlement/profit', component: () => import('./views/settlement/ProfitAnalysisView.vue') },

  // 13. 库存管理
  { path: '/warehouse/virtual', component: () => import('./views/warehouse/VirtualStockView.vue') },
  { path: '/warehouse/in-transit', component: () => import('./views/warehouse/InTransitStockView.vue') },
  { path: '/warehouse/quality-pending', component: () => import('./views/warehouse/QualityPendingStockView.vue') },
  { path: '/warehouse/physical', component: () => import('./views/warehouse/PhysicalStockView.vue') },
  { path: '/warehouse/v2p', component: () => import('./views/warehouse/V2PTransferView.vue') },
  { path: '/warehouse/adjust', component: () => import('./views/warehouse/InventoryAdjustView.vue') },
  { path: '/warehouse/ledger', component: () => import('./views/warehouse/InventoryLedgerView.vue') },

  // 14. 报表中心
  { path: '/report', component: () => import('./views/ReportView.vue') },
  { path: '/report/contract', component: () => import('./views/report/ContractExecutionReport.vue') },
  { path: '/report/batch-progress', component: () => import('./views/report/BatchProgressReport.vue') },
  { path: '/report/document-rate', component: () => import('./views/report/DocumentRateReport.vue') },
  { path: '/report/arrival', component: () => import('./views/report/ArrivalReport.vue') },
  { path: '/report/handling', component: () => import('./views/report/HandlingReport.vue') },
  { path: '/report/vehicle-transport', component: () => import('./views/report/VehicleTransportReport.vue') },
  { path: '/report/weighing-diff', component: () => import('./views/report/WeighingDiffReport.vue') },
  { path: '/report/quality', component: () => import('./views/report/QualityReport.vue') },
  { path: '/report/reward-penalty', component: () => import('./views/report/RewardPenaltyReport.vue') },
  { path: '/report/receivable', component: () => import('./views/report/ReceivableReport.vue') },
  { path: '/report/profit', component: () => import('./views/report/ProfitReport.vue') },
  { path: '/report/inventory-status', component: () => import('./views/report/InventoryStatusReport.vue') },

  // 15. 预警管理
  { path: '/alert', component: () => import('./views/AlertView.vue') },
  { path: '/alert/list', component: () => import('./views/alert/AlertListView.vue') },
  { path: '/alert/detail/:id', component: () => import('./views/alert/AlertDetailView.vue') },
  { path: '/alert/handle/:id', component: () => import('./views/alert/AlertHandleView.vue') },

  // 16. 系统管理
  { path: '/system/user', component: () => import('./views/system/UserManageView.vue') },
  { path: '/system/role', component: () => import('./views/SystemRoleView.vue') },
  { path: '/system/permission', component: () => import('./views/system/PermissionConfigView.vue') },
  { path: '/system/approval-flow', component: () => import('./views/system/ApprovalFlowView.vue') },
  { path: '/system/serial-rule', component: () => import('./views/system/SerialRuleView.vue') },
  { path: '/system/config', component: () => import('./views/system/SystemConfigView.vue') },
  { path: '/system/operation-log', component: () => import('./views/system/OperationLogView.vue') },
  { path: '/system/data-dict', component: () => import('./views/system/DataDictView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const token = localStorage.getItem('access_token')
  if (to.path !== '/login' && !token) {
    return '/login'
  }
  if (!token) return true

  const session = useSessionStore()
  if (!session.loaded && !(await session.load())) {
    return to.path === '/login' ? true : '/login'
  }
  if (to.path === '/login') return '/workbench'
  if (to.meta.requiredAnyPermissions && !session.hasAnyPerm(to.meta.requiredAnyPermissions)) {
    return '/workbench'
  }

  const sectionRules = [
    { key: 'admin', prefixes: ['/partner', '/common', '/base', '/vehicle', '/system'] },
    { key: 'business', prefixes: ['/contract', '/payment', '/document'] },
    { key: 'transport', prefixes: ['/transport', '/logistics', '/handling', '/weighing', '/field'] },
    { key: 'quality', prefixes: ['/quality', '/settlement'] },
    { key: 'inventory', prefixes: ['/warehouse', '/report', '/alert'] },
  ]
  const rule = sectionRules.find((item) => item.prefixes.some((prefix) => to.path.startsWith(prefix)))
  const visibleKeys = new Set(visibleNavigation(session).map((item) => item.key))
  if (to.path.startsWith('/project') && !to.path.endsWith('/workbench') && !visibleKeys.has('batch')) return '/workbench'
  if (rule && !visibleKeys.has(rule.key)) return '/workbench'
  return true
})

export default router
