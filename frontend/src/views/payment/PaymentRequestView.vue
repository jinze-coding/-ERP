<template>
  <div class="funds-page">
    <PageHeader
      eyebrow="FUNDS · REQUEST"
      title="申请与审批"
      description="从合同、付款阶段或批次发起申请，审批通过后交由财务登记实际付款。"
    >
      <el-button v-if="canCreate" type="primary" @click="openEditor()">新建付款申请</el-button>
    </PageHeader>

    <FundsSubnav active="request" />

    <section class="metric-grid request-metrics" aria-label="付款申请概况">
      <button class="metric-button" type="button" @click="selectStatus('pending')">
        <MetricCard label="待审批" :value="summary.by_status.pending" hint="需管理岗处理" tone="warning" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('approved')">
        <MetricCard label="待执行付款" :value="summary.by_status.approved" :hint="`剩余 ¥ ${formatMoney(summary.approved_remaining_amount)}`" tone="success" />
      </button>
      <MetricCard label="申请总额" :value="moneyMetric(summary.requested_amount)" :hint="`共 ${summary.total} 笔申请`" />
      <MetricCard label="已登记实付" :value="moneyMetric(summary.actual_paid_amount)" hint="仅统计实际付款记录" tone="success" />
      <MetricCard label="逾期未闭环" :value="summary.overdue_count" hint="计划付款日已过" tone="danger" />
      <MetricCard label="7日内到期" :value="summary.due_7d_count" hint="提前安排资金" tone="warning" />
    </section>

    <section class="erp-panel filter-panel">
      <el-input v-model="filters.search" clearable placeholder="申请号、用途、交易方、合同或批次" @keyup.enter="applyFilters(true)" />
      <el-select v-model="filters.status" clearable placeholder="全部状态">
        <el-option v-for="item in paymentRequestStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select v-model="filters.paymentType" clearable placeholder="全部付款类型">
        <el-option v-for="item in paymentRequestTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-date-picker v-model="filters.planDates" type="daterange" value-format="YYYY-MM-DD" start-placeholder="计划日起" end-placeholder="计划日止" range-separator="至" />
      <div class="filter-actions">
        <el-button type="primary" @click="applyFilters(true)">查询</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </section>

    <div v-if="errorMessage" class="error-panel page-error" role="alert">
      <span>{{ errorMessage }}</span>
      <el-button size="small" type="danger" plain @click="loadData">重试</el-button>
    </div>

    <section class="erp-panel table-panel" v-loading="loading">
      <el-table :data="rows" row-key="id" stripe empty-text="当前筛选下暂无付款申请">
        <el-table-column label="申请号 / 用途" fixed="left" min-width="230">
          <template #default="{ row }">
            <button class="primary-link stack-link" type="button" @click="openWorkbench(row)">
              <strong>{{ row.request_no }}</strong><span>{{ row.purpose || '未填写用途' }}</span>
            </button>
          </template>
        </el-table-column>
        <el-table-column label="业务关联" min-width="230">
          <template #default="{ row }">
            <div class="stack-cell"><span>{{ row.contract_no || '未关联合同' }}</span><small>{{ row.project_no || '未关联批次' }}<template v-if="row.payment_stage_name"> · {{ row.payment_stage_name }}</template></small></div>
          </template>
        </el-table-column>
        <el-table-column prop="partner_name" label="收款方" min-width="160" show-overflow-tooltip />
        <el-table-column label="类型" width="100"><template #default="{ row }">{{ row.payment_type_label || paymentRequestTypeLabels[row.payment_type] }}</template></el-table-column>
        <el-table-column label="申请 / 已付" width="180" align="right">
          <template #default="{ row }"><div class="money-stack"><strong>¥ {{ formatMoney(row.amount) }}</strong><small>已付 ¥ {{ formatMoney(row.paid_amount) }}</small></div></template>
        </el-table-column>
        <el-table-column label="计划付款" width="120"><template #default="{ row }"><span :class="{ overdue: isOverdue(row) }">{{ row.plan_pay_date || '待确认' }}</span></template></el-table-column>
        <el-table-column label="状态" width="110"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label || paymentRequestStatusLabels[row.status]" /></template></el-table-column>
        <el-table-column label="申请 / 审批" min-width="165"><template #default="{ row }"><div class="stack-cell"><span>{{ row.applicant || '-' }}</span><small>{{ row.approver || '尚未审批' }}</small></div></template></el-table-column>
        <el-table-column label="操作" fixed="right" width="210">
          <template #default="{ row }">
            <el-button link @click="openWorkbench(row)">详情</el-button>
            <el-button v-if="row.allowed_actions?.includes('revise')" link type="primary" @click="openEditor(row)">修订</el-button>
            <el-button v-if="row.allowed_actions?.includes('submit')" link type="primary" @click="runSimpleAction(row, 'submit')">提交</el-button>
            <el-button v-if="row.allowed_actions?.includes('approve')" link type="success" @click="openApproval(row)">审批</el-button>
            <el-button v-if="row.allowed_actions?.includes('register_payment')" link type="success" @click="goRegister(row)">登记付款</el-button>
          </template>
        </el-table-column>
      </el-table>
      <footer class="pagination-bar">
        <span>共 {{ total }} 笔申请</span>
        <el-pagination :current-page="filters.page" :page-size="filters.pageSize" :page-sizes="[20, 50, 100]" :total="total" layout="sizes, prev, pager, next, jumper" @current-change="changePage" @size-change="changePageSize" />
      </footer>
    </section>

    <FormDrawer
      v-model="editorVisible" :title="editing.id ? '修订付款申请' : '新建付款申请'"
      :dirty="editorDirty" :loading="saving" submit-text="保存并提交" show-continue
      @save-draft="saveRequest(false)" @save-continue="saveAndContinue" @submit="saveRequest(true)" @cancel="clearEditor"
    >
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top" @input="editorDirty = true" @change="editorDirty = true">
        <FormSection title="业务关联" description="优先从合同或批次工作台发起；所选付款阶段必须属于当前合同。">
          <div class="form-grid">
            <el-form-item label="批次（可选）" prop="project" :error="fieldErrors.project"><el-select v-model="editing.project" clearable filterable @change="handleProjectChange"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="合同（可选）" prop="contract" :error="fieldErrors.contract"><el-select v-model="editing.contract" clearable filterable @change="handleContractChange"><el-option v-for="item in contracts" :key="item.id" :label="`${item.contract_no} - ${item.title}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="合同付款阶段（可选）" prop="payment_stage" :error="fieldErrors.payment_stage"><el-select v-model="editing.payment_stage" clearable filterable @change="handleStageChange"><el-option v-for="item in stages" :key="item.id" :label="`${item.stage_name}${item.ratio ? ` · ${item.ratio}%` : ''}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="收款方" prop="partner" :error="fieldErrors.partner"><el-select v-model="editing.partner" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code || ''} ${item.name}`" :value="item.id" /></el-select></el-form-item>
          </div>
        </FormSection>
        <FormSection title="金额与计划" description="不使用固定 80% 默认值；选择已配置阶段时仅带入该阶段明确金额/比例，请仍人工核对。">
          <div class="form-grid">
            <el-form-item label="付款类型" prop="payment_type" :error="fieldErrors.payment_type"><el-select v-model="editing.payment_type"><el-option v-for="item in paymentRequestTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item>
            <el-form-item label="付款比例(%)" prop="ratio" :error="fieldErrors.ratio"><el-input-number v-model="editing.ratio" :min="0" :max="100" :precision="2" controls-position="right" /></el-form-item>
            <el-form-item label="暂估基数(元)" prop="estimated_amount" :error="fieldErrors.estimated_amount"><el-input-number v-model="editing.estimated_amount" :min="0" :precision="2" controls-position="right" /></el-form-item>
            <el-form-item label="申请金额(元)" prop="amount" :error="fieldErrors.amount"><el-input-number v-model="editing.amount" :min="0.01" :precision="2" controls-position="right" /></el-form-item>
            <el-form-item label="计划付款日" prop="plan_pay_date" :error="fieldErrors.plan_pay_date"><el-date-picker v-model="editing.plan_pay_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="付款信息">
          <el-form-item label="付款用途" prop="purpose" :error="fieldErrors.purpose"><el-input v-model="editing.purpose" placeholder="说明与合同/批次履约的关系" /></el-form-item>
          <div class="form-grid">
            <el-form-item label="收款账户" prop="bank_account" :error="fieldErrors.bank_account"><el-input v-model="editing.bank_account" /></el-form-item>
            <el-form-item label="开户银行" prop="bank_name" :error="fieldErrors.bank_name"><el-input v-model="editing.bank_name" /></el-form-item>
          </div>
          <el-form-item label="备注" prop="remark" :error="fieldErrors.remark"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>

    <el-drawer v-model="workbenchVisible" title="付款申请工作台" size="720px">
      <div v-loading="workbenchLoading">
        <div v-if="workbenchError" class="error-panel">{{ workbenchError }}</div>
        <template v-else-if="workbench">
          <header class="detail-hero"><div><small>{{ workbench.request.request_no }}</small><h2>{{ workbench.request.purpose || '付款申请' }}</h2></div><StatusTag :value="workbench.request.status" :label="workbench.request.status_label" /></header>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="收款方">{{ workbench.request.partner_name }}</el-descriptions-item>
            <el-descriptions-item label="申请金额">¥ {{ formatMoney(workbench.request.amount) }}</el-descriptions-item>
            <el-descriptions-item label="已登记付款">¥ {{ formatMoney(workbench.payments.paid_amount) }}</el-descriptions-item>
            <el-descriptions-item label="剩余未付">¥ {{ formatMoney(workbench.payments.remaining_amount) }}</el-descriptions-item>
          </el-descriptions>
          <section class="detail-section"><h3>上游业务</h3><div class="relation-grid">
            <button v-if="workbench.relations.contract" type="button" @click="router.push(workbench.relations.contract.route)"><small>合同</small><strong>{{ workbench.relations.contract.contract_no }}</strong><span>{{ workbench.relations.contract.title }}</span></button>
            <button v-if="workbench.relations.project" type="button" @click="router.push(workbench.relations.project.route)"><small>批次</small><strong>{{ workbench.relations.project.project_no }}</strong><span>{{ workbench.relations.project.project_name }}</span></button>
          </div></section>
          <section class="detail-section"><h3>单证前置（批次口径）</h3><template v-if="workbench.documents.available"><p>{{ workbench.documents.approved_count }} / {{ workbench.documents.required_count }} 份必传单证已审核或归档。<span v-if="workbench.documents.blocking_count">还有 {{ workbench.documents.blocking_count }} 份未完成。</span></p><el-button v-if="workbench.documents.route" text type="primary" @click="router.push(workbench.documents.route)">查看批次单证</el-button></template><el-alert v-else type="info" :closable="false" title="当前账号没有批次单证查看权限。" /></section>
          <section class="next-step"><div><small>建议下一步</small><strong>{{ workbench.next_step.label }}</strong></div><el-button v-if="workbench.next_step.route" type="primary" @click="router.push(workbench.next_step.route)">继续办理</el-button></section>
        </template>
      </div>
    </el-drawer>

    <el-dialog v-model="approvalVisible" title="审批付款申请" width="480px">
      <div class="approval-summary"><span>{{ approvalTarget?.request_no }}</span><strong>¥ {{ formatMoney(approvalTarget?.amount) }}</strong></div>
      <el-form label-position="top"><el-form-item label="审批意见（驳回必填）" :error="approvalError"><el-input v-model="approvalReason" type="textarea" :rows="4" /></el-form-item></el-form>
      <template #footer><el-button @click="approvalVisible = false">取消</el-button><el-button type="danger" :loading="actionLoading" @click="decide('reject')">驳回</el-button><el-button type="success" :loading="actionLoading" @click="decide('approve')">通过</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import FundsSubnav from '@/components/FundsSubnav.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import {
  buildPaymentRequestQuery,
  normalizePaymentFieldErrors,
  paymentActionErrorMessage,
  paymentRequestStatusLabels,
  paymentRequestStatusOptions,
  paymentRequestTypeLabels,
  paymentRequestTypeOptions,
  readPaymentRequestQuery,
} from '@/config/payment'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const filters = reactive(readPaymentRequestQuery(route.query))
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const errorMessage = ref('')
const summary = reactive({ total: 0, by_status: { draft: 0, pending: 0, approved: 0, rejected: 0, paid: 0, closed: 0 }, requested_amount: 0, actual_paid_amount: 0, approved_remaining_amount: 0, overdue_count: 0, due_7d_count: 0 })

const canCreate = computed(() => session.hasPerm('payment.add_paymentrequest'))
const routeSignature = computed(() => JSON.stringify(route.query))
const hydrateFromRoute = () => Object.assign(filters, readPaymentRequestQuery(route.query))

const loadData = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const listParams = buildPaymentRequestQuery(filters, { includeFocus: false })
    const summaryParams = buildPaymentRequestQuery(filters, { includeStatus: false, includePagination: false, includeFocus: false })
    const [listResponse, summaryResponse] = await Promise.all([
      api.get('/payment/requests/', { params: listParams }),
      api.get('/payment/requests/summary/', { params: summaryParams }),
    ])
    rows.value = listResponse.data.results || []
    total.value = listResponse.data.count || 0
    Object.assign(summary, summaryResponse.data)
    if (filters.focus) await openWorkbench({ id: filters.focus })
  } catch (error) {
    rows.value = []
    total.value = 0
    errorMessage.value = apiErrorMessage(error, '付款申请加载失败，请重试。')
  } finally { loading.value = false }
}

watch(routeSignature, async () => { hydrateFromRoute(); await loadData() }, { immediate: true })
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; await router.push({ path: '/payment/request', query: buildPaymentRequestQuery(filters, { includeFocus: false }) }) }
const resetFilters = () => { Object.assign(filters, readPaymentRequestQuery({})); applyFilters(true) }
const selectStatus = (status) => { filters.status = status; applyFilters(true) }
const changePage = (page) => { filters.page = page; applyFilters(false) }
const changePageSize = (pageSize) => { filters.pageSize = pageSize; filters.page = 1; applyFilters(false) }

const partners = ref([]), projects = ref([]), contracts = ref([]), stages = ref([])
const editorVisible = ref(false), editorDirty = ref(false), saving = ref(false), editorError = ref('')
const editing = reactive({}), fieldErrors = reactive({})
const formRef = ref()
const rules = {
  partner: [{ required: true, message: '请选择收款方', trigger: 'change' }],
  payment_type: [{ required: true, message: '请选择付款类型', trigger: 'change' }],
  amount: [{ required: true, type: 'number', min: 0.01, message: '申请金额必须大于 0', trigger: 'change' }],
}
const clearObject = (target) => Object.keys(target).forEach((key) => delete target[key])
const loadEditorOptions = async () => {
  const [partnerRows, projectRows] = await Promise.all([
    fetchAllPages(api, '/partner/partners/', { params: { page_size: 100 } }),
    fetchAllPages(api, '/project/projects/', { params: { page_size: 100 } }),
  ])
  partners.value = partnerRows
  projects.value = projectRows
}
const loadContracts = async (projectId) => {
  contracts.value = await fetchAllPages(api, '/contract/contracts/', { params: { project: projectId || undefined, page_size: 100 } })
}
const loadStages = async (contractId) => {
  stages.value = contractId
    ? await fetchAllPages(api, '/contract/payment-stages/', { params: { contract: contractId, page_size: 100 } })
    : []
}
const openEditor = async (row = null) => {
  clearObject(editing); clearObject(fieldErrors); editorError.value = ''
  Object.assign(editing, row ? {
    id: row.id, project: row.project, contract: row.contract, payment_stage: row.payment_stage,
    partner: row.partner, payment_type: row.payment_type, estimated_amount: numberOrNull(row.estimated_amount),
    ratio: numberOrNull(row.ratio), amount: Number(row.amount), purpose: row.purpose,
    bank_account: row.bank_account, bank_name: row.bank_name, plan_pay_date: row.plan_pay_date, remark: row.remark,
  } : { project: filters.project, contract: filters.contract, payment_stage: null, partner: null, payment_type: 'installment', estimated_amount: null, ratio: null, amount: null, purpose: '', bank_account: '', bank_name: '', plan_pay_date: '', remark: '' })
  editorDirty.value = false
  editorVisible.value = true
  try {
    await loadEditorOptions()
    await loadContracts(editing.project)
    if (editing.contract) await loadStages(editing.contract)
  } catch (error) { editorError.value = apiErrorMessage(error, '表单基础数据加载失败。') }
}
const handleProjectChange = async () => { editing.contract = null; editing.payment_stage = null; stages.value = []; editorDirty.value = true; try { await loadContracts(editing.project) } catch (error) { editorError.value = apiErrorMessage(error) } }
const handleContractChange = async () => { editing.payment_stage = null; editorDirty.value = true; try { await loadStages(editing.contract) } catch (error) { editorError.value = apiErrorMessage(error) } }
const handleStageChange = () => {
  const stage = stages.value.find((item) => item.id === editing.payment_stage)
  if (!stage) return
  if (editing.ratio == null && stage.ratio != null) editing.ratio = Number(stage.ratio)
  if (editing.amount == null && stage.amount != null) editing.amount = Number(stage.amount)
  editorDirty.value = true
}
const cleanPayload = () => Object.fromEntries(Object.entries(editing).filter(([key, value]) => key !== 'id' && value !== ''))
const persist = async () => editing.id
  ? (await api.post(`/payment/requests/${editing.id}/revise/`, cleanPayload())).data
  : (await api.post('/payment/requests/', cleanPayload())).data
const saveRequest = async (submitAfter) => {
  if (!(await formRef.value?.validate().catch(() => false))) return
  saving.value = true; editorError.value = ''; clearObject(fieldErrors)
  try {
    const saved = await persist()
    if (submitAfter && saved.status === 'draft') await api.post(`/payment/requests/${saved.id}/submit/`)
    editorDirty.value = false; editorVisible.value = false
    ElMessage.success(submitAfter ? '申请已提交审批' : '草稿已保存')
    await loadData()
  } catch (error) {
    Object.assign(fieldErrors, normalizePaymentFieldErrors(error))
    editorError.value = paymentActionErrorMessage(error, '保存失败，请检查业务关联和必填项。')
  } finally { saving.value = false }
}
const saveAndContinue = async () => { await saveRequest(false); if (!editorVisible.value) await openEditor() }
const clearEditor = () => { editorDirty.value = false; clearObject(fieldErrors) }

const actionLoading = ref(false)
const runSimpleAction = async (row, action) => {
  actionLoading.value = true
  try { await api.post(`/payment/requests/${row.id}/${action}/`); ElMessage.success('申请已提交审批'); await loadData() }
  catch (error) { ElMessage.error(paymentActionErrorMessage(error)) }
  finally { actionLoading.value = false }
}
const approvalVisible = ref(false), approvalTarget = ref(null), approvalReason = ref(''), approvalError = ref('')
const openApproval = (row) => { approvalTarget.value = row; approvalReason.value = ''; approvalError.value = ''; approvalVisible.value = true }
const decide = async (action) => {
  if (action === 'reject' && !approvalReason.value.trim()) { approvalError.value = '驳回时必须填写原因。'; return }
  actionLoading.value = true; approvalError.value = ''
  try { await api.post(`/payment/requests/${approvalTarget.value.id}/${action}/`, { reason: approvalReason.value }); approvalVisible.value = false; ElMessage.success(action === 'approve' ? '审批已通过' : '申请已驳回'); await loadData() }
  catch (error) { approvalError.value = paymentActionErrorMessage(error, '审批失败。') }
  finally { actionLoading.value = false }
}
const goRegister = (row) => router.push({ path: '/payment/record', query: { tab: 'payment', request: String(row.id) } })

const workbenchVisible = ref(false), workbenchLoading = ref(false), workbenchError = ref(''), workbench = ref(null)
const openWorkbench = async (row) => {
  workbenchVisible.value = true; workbenchLoading.value = true; workbenchError.value = ''; workbench.value = null
  try { workbench.value = (await api.get(`/payment/requests/${row.id}/workbench/`)).data }
  catch (error) { workbenchError.value = apiErrorMessage(error, '申请工作台加载失败。') }
  finally { workbenchLoading.value = false }
}

const numberOrNull = (value) => (value === null || value === undefined || value === '' ? null : Number(value))
const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const moneyMetric = (value) => `¥ ${Number(value || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 })}`
const isOverdue = (row) => row.plan_pay_date && !['paid', 'closed'].includes(row.status) && row.plan_pay_date < new Date().toISOString().slice(0, 10)
</script>

<style scoped>
.funds-page { width: 100%; }
.request-metrics { grid-template-columns: repeat(6, minmax(0, 1fr)); margin-bottom: 18px; }
.metric-button { padding: 0; border: 0; background: transparent; text-align: left; cursor: pointer; }
.metric-button :deep(.metric-card) { height: 100%; }
.filter-panel { display: grid; grid-template-columns: minmax(260px, 1fr) 150px 150px minmax(260px, .8fr) auto; gap: 10px; align-items: center; box-shadow: none !important; }
.filter-panel :deep(.el-date-editor) { width: 100%; }
.filter-actions { display: flex; gap: 8px; }
.page-error { display: flex; justify-content: space-between; align-items: center; margin: 14px 0; }
.table-panel { margin-top: 14px; padding: 0; overflow: hidden; }
.pagination-bar { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 14px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); }
.primary-link { padding: 0; border: 0; background: transparent; color: var(--erp-orange); text-align: left; cursor: pointer; }
.stack-link, .stack-cell, .money-stack { display: grid; gap: 4px; }
.stack-link span, .stack-cell small, .money-stack small { color: var(--erp-text-muted); font-size: 12px; }
.money-stack strong { color: var(--erp-orange); }
.overdue { color: var(--erp-danger); font-weight: 700; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.form-grid :deep(.el-select), .form-grid :deep(.el-input-number), .form-grid :deep(.el-date-editor) { width: 100%; }
.editor-error { margin-bottom: 14px; }
.approval-summary { display: flex; justify-content: space-between; margin-bottom: 18px; padding: 14px; background: var(--erp-surface-soft); border-radius: 6px; }
.approval-summary strong { color: var(--erp-orange); }
.detail-hero { display: flex; justify-content: space-between; align-items: start; margin-bottom: 18px; }
.detail-hero h2 { margin: 4px 0 0; }
.detail-hero small { color: var(--erp-text-muted); }
.detail-section { margin-top: 24px; }
.detail-section h3 { margin-bottom: 10px; font-size: 15px; }
.relation-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.relation-grid button { display: grid; gap: 4px; padding: 14px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface); text-align: left; cursor: pointer; }
.relation-grid small, .relation-grid span { color: var(--erp-text-muted); }
.next-step { display: flex; justify-content: space-between; align-items: center; margin-top: 26px; padding: 16px; border-left: 4px solid var(--erp-orange); background: var(--erp-surface-soft); }
.next-step div { display: grid; gap: 4px; }
.next-step small { color: var(--erp-text-muted); }
@media (max-width: 1500px) { .request-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); } .filter-panel { grid-template-columns: minmax(240px, 1fr) 150px 150px minmax(240px, 1fr); } .filter-actions { grid-column: 1 / -1; justify-content: flex-end; } }
@media (max-width: 900px) { .request-metrics, .filter-panel, .form-grid, .relation-grid { grid-template-columns: 1fr; } .pagination-bar { align-items: flex-start; flex-direction: column; } }
</style>
