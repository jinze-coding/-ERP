<template>
  <div class="contract-workbench">
    <PageHeader
      eyebrow="CONTRACT WORKBENCH"
      :title="contract ? `${contract.contract_no} · ${contract.title}` : '合同履约工作台'"
      :description="contract ? `${contract.contract_type_label || contractTypeLabels[contract.contract_type]} · ${contract.supplier_name || '-'} → ${contract.customer_name || '-'}` : '加载合同履约信息'"
    >
      <el-button @click="router.push('/contract')">返回合同中心</el-button>
      <el-button
        v-if="canRevise"
        type="primary"
        @click="router.push(`/contract/${contract.id}/edit`)"
      >修订草稿</el-button>
      <el-button
        v-for="actionName in visibleActions"
        :key="actionName"
        :type="contractActionConfig[actionName]?.tone || 'primary'"
        :loading="actionLoading === actionName"
        @click="triggerAction(actionName)"
      >{{ contractActionConfig[actionName]?.label || actionName }}</el-button>
    </PageHeader>

    <div v-if="errorMessage" class="error-panel page-error" role="alert">
      <span>{{ errorMessage }}</span>
      <el-button size="small" type="danger" plain @click="loadWorkbench">重试</el-button>
    </div>

    <template v-if="contract">
      <section class="contract-hero erp-panel">
        <div>
          <span class="hero-label">合同类型</span>
          <strong>{{ contract.contract_type_label || contractTypeLabels[contract.contract_type] }}</strong>
        </div>
        <div>
          <span class="hero-label">当前状态</span>
          <StatusTag :value="contract.status" :label="contract.status_label || contractStatusLabels[contract.status]" />
        </div>
        <div>
          <span class="hero-label">卖方 → 买方</span>
          <strong>{{ contract.supplier_name || '-' }} → {{ contract.customer_name || '-' }}</strong>
        </div>
        <div>
          <span class="hero-label">合同金额</span>
          <strong class="money">¥ {{ formatMoney(contract.total_amount) }}</strong>
        </div>
      </section>

      <section class="erp-panel workbench-panel" v-loading="loading">
        <el-tabs v-model="activeTab" @tab-change="handleTabChange">
          <el-tab-pane label="总览" name="overview">
            <el-descriptions :column="3" border>
              <el-descriptions-item label="合同编号">{{ contract.contract_no }}</el-descriptions-item>
              <el-descriptions-item label="签约日期">{{ contract.sign_date || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="生效日期">{{ contract.effective_date || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="货品名称">{{ contract.goods_name || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="合同数量">{{ formatQuantity(contract.contract_qty) }}</el-descriptions-item>
              <el-descriptions-item label="合同单价">{{ contract.unit_price == null ? '待确认' : `¥ ${formatMoney(contract.unit_price)}` }}</el-descriptions-item>
              <el-descriptions-item label="履约开始">{{ contract.start_date || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="履约截止">{{ contract.end_date || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="计价方式">{{ contract.pricing_mode || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="运输方式">{{ contract.transport_mode || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="发运地">{{ contract.departure_place || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="到站 / 卸货">{{ [contract.arrival_station, contract.unload_place].filter(Boolean).join(' / ') || '待确认' }}</el-descriptions-item>
              <el-descriptions-item label="预付款比例">{{ formatRatio(contract.prepay_ratio) }}</el-descriptions-item>
              <el-descriptions-item label="尾款比例">{{ formatRatio(contract.tailpay_ratio) }}</el-descriptions-item>
              <el-descriptions-item label="备注">{{ contract.remark || '无' }}</el-descriptions-item>
            </el-descriptions>
          </el-tab-pane>

          <el-tab-pane label="条款与付款阶段" name="terms">
            <PermissionNotice v-if="!sectionPermissions.clauses" text="当前账号没有合同条款查看权限。" />
            <template v-else>
              <h3 class="section-title">合同条款</h3>
              <el-table :data="workbench.clauses || []" row-key="id" empty-text="暂无合同条款">
                <el-table-column prop="clause_no" label="条款编号" width="110" />
                <el-table-column prop="title" label="条款标题" min-width="180" />
                <el-table-column prop="content" label="条款内容" min-width="360" show-overflow-tooltip />
              </el-table>
            </template>
            <PermissionNotice v-if="!sectionPermissions.payment_stages" text="当前账号没有合同付款阶段查看权限。" />
            <template v-else>
              <h3 class="section-title section-gap">付款阶段</h3>
              <el-table :data="workbench.payment_stages || []" row-key="id" empty-text="暂无付款阶段">
                <el-table-column prop="stage_order" label="顺序" width="75" />
                <el-table-column prop="stage_name" label="阶段" min-width="150" />
                <el-table-column prop="ratio" label="比例" width="100"><template #default="{ row }">{{ formatRatio(row.ratio) }}</template></el-table-column>
                <el-table-column prop="amount" label="阶段金额" width="150" align="right"><template #default="{ row }">{{ row.amount == null ? '-' : `¥ ${formatMoney(row.amount)}` }}</template></el-table-column>
                <el-table-column prop="due_date" label="应付日期" width="120" />
                <el-table-column prop="status" label="状态" width="100"><template #default="{ row }"><StatusTag :value="row.status" :label="paymentStageStatus[row.status] || row.status" /></template></el-table-column>
              </el-table>
            </template>
          </el-tab-pane>

          <el-tab-pane label="交易链与批次" name="relations">
            <h3 class="section-title">交易链</h3>
            <el-table :data="workbench.relations.trade_chains" row-key="id" empty-text="暂无关联交易链">
              <el-table-column prop="sequence" label="顺序" width="75" />
              <el-table-column prop="chain_no" label="交易链编号" width="170" />
              <el-table-column prop="name" label="交易链名称" min-width="220" />
              <el-table-column prop="role_label" label="合同角色" width="120" />
              <el-table-column prop="status" label="状态" width="100"><template #default="{ row }"><StatusTag :value="row.status" :label="relationStatusLabel(row.status)" /></template></el-table-column>
            </el-table>
            <h3 class="section-title section-gap">关联批次</h3>
            <el-table :data="workbench.relations.projects" row-key="id" empty-text="暂无关联批次">
              <el-table-column prop="project_no" label="批次编号" width="170" />
              <el-table-column prop="project_name" label="批次名称" min-width="220" />
              <el-table-column prop="role_label" label="关系角色" width="110" />
              <el-table-column label="主合同" width="90"><template #default="{ row }">{{ row.is_primary ? '是' : '否' }}</template></el-table-column>
              <el-table-column label="计划数量" width="130"><template #default="{ row }">{{ formatQuantity(row.planned_qty) }}</template></el-table-column>
              <el-table-column label="计划金额" width="145" align="right"><template #default="{ row }">{{ row.planned_amount == null ? '-' : `¥ ${formatMoney(row.planned_amount)}` }}</template></el-table-column>
              <el-table-column prop="status" label="批次状态" width="115"><template #default="{ row }"><StatusTag :value="row.status" :label="relationStatusLabel(row.status)" /></template></el-table-column>
              <el-table-column label="操作" width="150" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="router.push(`/project/${row.id}/workbench`)">批次工作台 / 单证</el-button></template></el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="资金与结算" name="finance">
            <div v-if="canAddPaymentRequest" class="section-actions">
              <el-button type="primary" @click="router.push({ path: '/payment/request', query: { contract: String(contract.id), page_size: '20' } })">
                发起付款申请
              </el-button>
              <span>将自动带入当前合同，付款阶段和批次在申请页确认。</span>
            </div>
            <div v-if="workbench.finance.available" class="metric-grid finance-metrics">
              <MetricCard label="付款申请" :value="displayNumber(workbench.finance.payment_request_count)" :hint="statusSummary(workbench.finance.payment_request_by_status)" />
              <MetricCard label="申请金额" :value="moneyMetric(workbench.finance.requested_amount)" hint="仅统计直接关联合同的付款申请" tone="warning" />
              <MetricCard label="经申请实付" :value="moneyMetric(workbench.finance.actual_paid_amount)" hint="由付款登记记录汇总" tone="success" />
              <MetricCard label="分合同尾款" :value="displayNumber(workbench.finance.contract_final_settlement_count)" :hint="statusSummary(workbench.finance.contract_final_settlement_by_status)" />
            </div>
            <PermissionNotice v-else text="当前账号没有付款或分合同尾款查看权限。" />
            <el-alert class="finance-note" type="warning" :closable="false" :title="workbench.finance.receivable_note" />

            <PagedError :state="paged.paymentRequests" @retry="loadPaged('paymentRequests')" />
            <template v-if="sectionPermissions.payment_requests">
              <h3 class="section-title section-gap">付款申请明细</h3>
              <el-table :data="paged.paymentRequests.rows" row-key="id" v-loading="paged.paymentRequests.loading" empty-text="暂无付款申请">
                <el-table-column prop="request_no" label="申请单号" min-width="180" />
                <el-table-column prop="payment_stage_name" label="付款阶段" min-width="140" />
                <el-table-column prop="partner_name" label="收款方" min-width="150" />
                <el-table-column prop="amount" label="申请金额" width="145" align="right"><template #default="{ row }">¥ {{ formatMoney(row.amount) }}</template></el-table-column>
                <el-table-column prop="status" label="状态" width="105"><template #default="{ row }"><StatusTag :value="row.status" :label="financeStatus[row.status] || row.status" /></template></el-table-column>
              </el-table>
              <SmallPager :state="paged.paymentRequests" @change="changePaged('paymentRequests', $event)" />
            </template>

            <PagedError :state="paged.finalSettlements" @retry="loadPaged('finalSettlements')" />
            <template v-if="sectionPermissions.contract_final_settlements">
              <h3 class="section-title section-gap">分合同尾款明细</h3>
              <el-table :data="paged.finalSettlements.rows" row-key="id" v-loading="paged.finalSettlements.loading" empty-text="暂无分合同尾款">
                <el-table-column prop="settlement_no" label="结算单号" min-width="180" />
                <el-table-column prop="project_no" label="批次" min-width="150" />
                <el-table-column prop="contract_amount" label="合同金额" width="145" align="right"><template #default="{ row }">¥ {{ formatMoney(row.contract_amount) }}</template></el-table-column>
                <el-table-column prop="final_amount" label="尾差金额" width="145" align="right"><template #default="{ row }">¥ {{ formatMoney(row.final_amount) }}</template></el-table-column>
                <el-table-column prop="status" label="状态" width="105"><template #default="{ row }"><StatusTag :value="row.status" :label="financeStatus[row.status] || row.status" /></template></el-table-column>
              </el-table>
              <SmallPager :state="paged.finalSettlements" @change="changePaged('finalSettlements', $event)" />
            </template>

            <div class="settlement-grid">
              <section v-if="sectionPermissions.purchase_settlements">
                <h3 class="section-title section-gap">采购结算</h3>
                <PagedError :state="paged.purchaseSettlements" @retry="loadPaged('purchaseSettlements')" />
                <el-table :data="paged.purchaseSettlements.rows" row-key="id" v-loading="paged.purchaseSettlements.loading" empty-text="暂无采购结算">
                  <el-table-column prop="settlement_no" label="结算单号" min-width="170" />
                  <el-table-column prop="final_amount" label="最终金额" width="140" align="right"><template #default="{ row }">¥ {{ formatMoney(row.final_amount) }}</template></el-table-column>
                  <el-table-column prop="status" label="状态" width="100"><template #default="{ row }"><StatusTag :value="row.status" :label="financeStatus[row.status] || row.status" /></template></el-table-column>
                </el-table>
                <SmallPager :state="paged.purchaseSettlements" @change="changePaged('purchaseSettlements', $event)" />
              </section>
              <section v-if="sectionPermissions.sales_settlements">
                <h3 class="section-title section-gap">销售结算</h3>
                <PagedError :state="paged.salesSettlements" @retry="loadPaged('salesSettlements')" />
                <el-table :data="paged.salesSettlements.rows" row-key="id" v-loading="paged.salesSettlements.loading" empty-text="暂无销售结算">
                  <el-table-column prop="settlement_no" label="结算单号" min-width="170" />
                  <el-table-column prop="final_amount" label="最终金额" width="140" align="right"><template #default="{ row }">¥ {{ formatMoney(row.final_amount) }}</template></el-table-column>
                  <el-table-column prop="status" label="状态" width="100"><template #default="{ row }"><StatusTag :value="row.status" :label="financeStatus[row.status] || row.status" /></template></el-table-column>
                </el-table>
                <SmallPager :state="paged.salesSettlements" @change="changePaged('salesSettlements', $event)" />
              </section>
            </div>
          </el-tab-pane>

          <el-tab-pane label="补充协议" name="supplements">
            <PermissionNotice v-if="!sectionPermissions.supplements" text="当前账号没有补充协议查看权限。" />
            <el-table v-else :data="workbench.supplements || []" row-key="id" empty-text="暂无补充协议">
              <el-table-column prop="supplement_no" label="协议编号" width="170" />
              <el-table-column prop="title" label="标题" min-width="220" />
              <el-table-column prop="supplement_type" label="类型" width="110" />
              <el-table-column prop="sign_date" label="签订日期" width="120" />
              <el-table-column prop="status" label="状态" width="105"><template #default="{ row }"><StatusTag :value="row.status" :label="supplementStatus[row.status] || row.status" /></template></el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="审批记录" name="approval">
            <el-timeline class="approval-timeline">
              <el-timeline-item :timestamp="formatDateTime(contract.created_at)" type="primary">
                <strong>合同创建</strong><p>系统保存合同草稿。</p>
              </el-timeline-item>
              <el-timeline-item v-if="contract.approval_date" :timestamp="formatDateTime(contract.approval_date)" :type="contract.approval_status === 'approved' ? 'success' : 'danger'">
                <strong>{{ contract.approval_status === 'approved' ? '审批通过' : '审批驳回' }}</strong>
                <p>{{ contract.approver || '审批人未记录' }}<template v-if="contract.approval_remark"> · {{ contract.approval_remark }}</template></p>
              </el-timeline-item>
              <el-timeline-item :timestamp="formatDateTime(contract.updated_at)" type="info">
                <strong>最近更新</strong><p>这里只展示现有创建、审批与更新时间，不推断完整审计时间轴。</p>
              </el-timeline-item>
            </el-timeline>
          </el-tab-pane>
        </el-tabs>
      </section>
    </template>

    <el-dialog v-model="decisionVisible" :title="decisionAction === 'reject' ? '驳回合同' : '审批合同'" width="480px">
      <el-form label-position="top">
        <el-form-item :label="decisionAction === 'reject' ? '驳回原因（必填）' : '审批意见（选填）'" :error="decisionError">
          <el-input v-model="decisionReason" type="textarea" :rows="4" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="decisionVisible = false">取消</el-button>
        <el-button :type="decisionAction === 'reject' ? 'danger' : 'success'" :loading="Boolean(actionLoading)" @click="submitDecision">
          {{ decisionAction === 'reject' ? '确认驳回' : '确认通过' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onMounted, reactive, ref } from 'vue'
import { ElAlert, ElButton, ElMessage, ElMessageBox, ElPagination } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import {
  contractActionConfig,
  contractActionErrorMessage,
  contractStatusLabels,
  contractTypeLabels,
} from '@/config/contract'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage } from '@/utils/api'

const PermissionNotice = defineComponent({
  props: { text: { type: String, required: true } },
  setup: (props) => () => h(ElAlert, { title: props.text, type: 'info', closable: false }),
})
const PagedError = defineComponent({
  props: { state: { type: Object, required: true } },
  emits: ['retry'],
  setup: (props, { emit }) => () => props.state.error
    ? h('div', { class: 'error-panel inline-error' }, [
      h('span', props.state.error),
      h(ElButton, { size: 'small', type: 'danger', plain: true, onClick: () => emit('retry') }, () => '重试'),
    ])
    : null,
})
const SmallPager = defineComponent({
  props: { state: { type: Object, required: true } },
  emits: ['change'],
  setup: (props, { emit }) => () => props.state.total > props.state.pageSize
    ? h(ElPagination, {
      class: 'small-pager',
      currentPage: props.state.page,
      pageSize: props.state.pageSize,
      total: props.state.total,
      layout: 'prev, pager, next',
      'onUpdate:currentPage': (value) => emit('change', value),
    })
    : null,
})

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const loading = ref(false)
const errorMessage = ref('')
const workbench = ref(null)
const activeTab = ref('overview')
const actionLoading = ref('')
const decisionVisible = ref(false)
const decisionAction = ref('approve')
const decisionReason = ref('')
const decisionError = ref('')

const contract = computed(() => workbench.value?.contract || null)
const sectionPermissions = computed(() => workbench.value?.section_permissions || {})
const canChangeContract = computed(() => session.hasPerm('contract.change_contract'))
const canRevise = computed(() => canChangeContract.value && workbench.value?.allowed_actions?.includes('revise'))
const visibleActions = computed(() => canChangeContract.value
  ? (workbench.value?.allowed_actions || []).filter((item) => item !== 'revise')
  : [])

const paymentStageStatus = { pending: '待付款', paid: '已付款', overdue: '已逾期' }
const supplementStatus = { draft: '草稿', approved: '已生效', cancelled: '已作废' }
const financeStatus = {
  draft: '草稿', pending: '待确认/待审批', approved: '审批通过', rejected: '已驳回',
  paid: '已付款', closed: '已关闭', confirmed: '已确认', settled: '已结清',
  disputed: '有争议', in_effect: '已生效', partial: '部分收付',
}
const canAddPaymentRequest = computed(() => session.hasPerm('payment.add_paymentrequest'))

const makePaged = (url) => ({ url, rows: [], total: 0, page: 1, pageSize: 10, loading: false, error: '', loaded: false })
const paged = reactive({
  paymentRequests: makePaged('/payment/requests/'),
  finalSettlements: makePaged('/payment/contract-settlements/'),
  purchaseSettlements: makePaged('/settlement/purchase/'),
  salesSettlements: makePaged('/settlement/sales/'),
})
const permissionByPagedKey = {
  paymentRequests: 'payment_requests',
  finalSettlements: 'contract_final_settlements',
  purchaseSettlements: 'purchase_settlements',
  salesSettlements: 'sales_settlements',
}

const loadWorkbench = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await api.get(`/contract/contracts/${route.params.id}/workbench/`)
    workbench.value = data
  } catch (error) {
    workbench.value = null
    errorMessage.value = apiErrorMessage(error, '合同工作台加载失败，请重试。')
  } finally {
    loading.value = false
  }
}

const loadPaged = async (key) => {
  const state = paged[key]
  if (!sectionPermissions.value[permissionByPagedKey[key]]) return
  state.loading = true
  state.error = ''
  try {
    const { data } = await api.get(state.url, {
      params: { contract: route.params.id, page: state.page, page_size: state.pageSize },
    })
    state.rows = data.results || []
    state.total = data.count || 0
    state.loaded = true
  } catch (error) {
    state.rows = []
    state.total = 0
    state.error = apiErrorMessage(error, '明细加载失败，请重试。')
  } finally {
    state.loading = false
  }
}
const loadFinanceDetails = () => Promise.all(
  Object.keys(paged).map((key) => loadPaged(key)),
)
const changePaged = (key, page) => {
  paged[key].page = page
  loadPaged(key)
}
const handleTabChange = (name) => {
  if (name === 'finance') loadFinanceDetails()
}

const triggerAction = async (actionName) => {
  if (actionName === 'approve' || actionName === 'reject') {
    decisionAction.value = actionName
    decisionReason.value = ''
    decisionError.value = ''
    decisionVisible.value = true
    return
  }
  const messages = {
    submit: '确认提交该合同进入审核？',
    activate: '确认该合同开始履约？',
    complete: '确认合同履约已完成？后端仍会执行现有结算校验。',
    cancel: '确认作废该合同？已有下游业务事实时后端会拒绝。',
  }
  try {
    await ElMessageBox.confirm(messages[actionName] || '确认执行该合同动作？', '合同动作确认', {
      type: actionName === 'cancel' ? 'warning' : 'info',
    })
  } catch {
    return
  }
  await executeAction(actionName, {})
}

const executeAction = async (actionName, payload) => {
  actionLoading.value = actionName
  try {
    await api.post(`/contract/contracts/${contract.value.id}/${actionName}/`, payload)
    ElMessage.success(`${contractActionConfig[actionName]?.label || '合同操作'}成功`)
    decisionVisible.value = false
    await loadWorkbench()
    if (activeTab.value === 'finance') await loadFinanceDetails()
  } catch (error) {
    const message = contractActionErrorMessage(error)
    if (decisionVisible.value) decisionError.value = message
    ElMessage.error(message)
  } finally {
    actionLoading.value = ''
  }
}
const submitDecision = async () => {
  if (decisionAction.value === 'reject' && !decisionReason.value.trim()) {
    decisionError.value = '驳回时必须填写原因。'
    return
  }
  decisionError.value = ''
  await executeAction(decisionAction.value, { reason: decisionReason.value.trim() })
}

const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const moneyMetric = (value) => value == null ? '-' : `¥ ${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 })}`
const displayNumber = (value) => value == null ? '-' : value
const formatQuantity = (value) => value == null ? '待确认' : `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`
const formatRatio = (value) => value == null || value === '' ? '待确认' : `${Number(value)}%`
const formatDateTime = (value) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '未记录'
const relationStatusLabel = (value) => contractStatusLabels[value] || ({ active: '执行中', archived: '已归档', pending_doc: '待资料' }[value]) || value
const statusSummary = (counts = {}) => Object.entries(counts).length
  ? Object.entries(counts).map(([key, value]) => `${financeStatus[key] || key} ${value}`).join(' · ')
  : '暂无状态记录'

onMounted(loadWorkbench)
</script>

<style scoped>
.contract-workbench { width: 100%; max-width: none; }
.page-error, .inline-error { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.contract-hero { display: grid; grid-template-columns: 150px 150px minmax(260px, 1fr) 190px; gap: 18px; align-items: center; margin-bottom: 16px; box-shadow: none !important; }
.contract-hero > div { display: grid; gap: 7px; min-width: 0; }
.hero-label { color: var(--erp-text-muted); font-size: 12px; font-weight: 700; }
.contract-hero strong { overflow: hidden; color: var(--erp-navy-900); text-overflow: ellipsis; white-space: nowrap; }
.money { color: var(--erp-orange) !important; }
.workbench-panel { padding: 0 20px 22px; overflow: hidden; }
.section-title { margin: 16px 0 12px; color: var(--erp-navy-900); font-size: 15px; }
.section-gap { margin-top: 28px; }
.finance-metrics { margin: 16px 0; }
.finance-note { margin: 16px 0; }
.section-actions { display: flex; align-items: center; gap: 12px; margin: 12px 0 16px; }
.section-actions span { color: var(--erp-text-muted); font-size: 12px; }
.settlement-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
.small-pager { justify-content: flex-end; margin-top: 12px; }
.inline-error { margin: 16px 0; }
.approval-timeline { max-width: 760px; margin-top: 24px; }
.approval-timeline p { margin: 4px 0 0; color: var(--erp-text-muted); }
@media (max-width: 1200px) { .contract-hero { grid-template-columns: repeat(2, minmax(0, 1fr)); } .settlement-grid { grid-template-columns: 1fr; } }
</style>
