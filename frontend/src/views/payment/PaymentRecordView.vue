<template>
  <div class="funds-page">
    <PageHeader
      eyebrow="FUNDS · CASH FLOW"
      title="付款与收款"
      description="登记已经实际发生的银行或现金流水；付款必须从已审批申请执行。"
    >
      <el-button v-if="activeTab === 'payment' && canRegisterPayment" type="primary" @click="openPaymentEditor()">登记实际付款</el-button>
      <el-button v-if="activeTab === 'receivable' && canRegisterReceivable" type="primary" @click="openReceivableEditor">登记实际收款</el-button>
    </PageHeader>

    <FundsSubnav active="record" />

    <section class="metric-grid" aria-label="实际资金流概况">
      <MetricCard label="实际付款" :value="moneyMetric(paymentSummary.amount)" :hint="`${paymentSummary.count} 笔付款流水`" tone="warning" />
      <MetricCard label="实际收款" :value="filters.request ? '不适用' : moneyMetric(receivableSummary.amount)" :hint="filters.request ? '收款没有付款申请关系' : `${receivableSummary.count} 笔收款流水`" tone="success" />
      <MetricCard label="实际净流入" :value="filters.request ? '不比较' : signedMoney(netCashflow)" :hint="filters.request ? '申请范围不能与收款做净额比较' : '收款减付款，不是应收应付'" :tone="filters.request ? 'primary' : (netCashflow >= 0 ? 'success' : 'danger')" />
      <MetricCard label="当前口径" value="资金事实" hint="不推断合同级应收" />
    </section>

    <section class="erp-panel cash-panel">
      <el-tabs v-model="activeTab" @tab-change="changeTab">
        <el-tab-pane v-if="canViewPayment" label="实际付款" name="payment" />
        <el-tab-pane v-if="canViewReceivable" label="实际收款" name="receivable" />
      </el-tabs>
      <el-alert v-if="activeTab === 'payment'" type="info" :closable="false" show-icon>付款记录只能由已审批申请生成，可分次登记，付清后申请自动转为“已付款”。</el-alert>
      <el-alert v-else type="warning" :closable="false" show-icon>现有收款记录只关联批次，没有合同外键；本页不把批次收款推断成某份合同的已收款。</el-alert>

      <div class="filter-panel">
        <el-input v-model="filters.search" clearable :placeholder="activeTab === 'payment' ? '付款号、申请号、凭证或交易方' : '收款号、凭证、批次或交易方'" @keyup.enter="applyFilters(true)" />
        <el-select v-model="filters.project" clearable filterable placeholder="全部批次"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select>
        <el-date-picker v-model="filters.dates" type="daterange" value-format="YYYY-MM-DD" start-placeholder="发生日起" end-placeholder="发生日止" range-separator="至" />
        <div class="filter-actions"><el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button></div>
      </div>
    </section>

    <div v-if="errorMessage" class="error-panel page-error" role="alert"><span>{{ errorMessage }}</span><el-button size="small" type="danger" plain @click="loadData">重试</el-button></div>

    <section class="erp-panel table-panel" v-loading="loading">
      <el-table v-if="activeTab === 'payment'" :data="rows" row-key="id" stripe empty-text="当前筛选下暂无实际付款记录">
        <el-table-column prop="payment_no" label="付款单号" fixed="left" min-width="180" />
        <el-table-column label="申请 / 合同" min-width="210"><template #default="{ row }"><div class="stack-cell"><button type="button" class="inline-link" @click="goRequest(row)">{{ row.request_no || '未关联申请' }}</button><small>{{ row.contract_no || '未关联合同' }}<template v-if="row.payment_stage_name"> · {{ row.payment_stage_name }}</template></small></div></template></el-table-column>
        <el-table-column label="批次" min-width="165"><template #default="{ row }"><button v-if="row.project" type="button" class="inline-link" @click="goProject(row)">{{ row.project_no }}</button><span v-else>-</span></template></el-table-column>
        <el-table-column prop="partner_name" label="收款方" min-width="160" show-overflow-tooltip />
        <el-table-column label="付款金额" width="150" align="right"><template #default="{ row }"><strong class="money money--out">- ¥ {{ formatMoney(row.amount) }}</strong></template></el-table-column>
        <el-table-column prop="payment_date" label="付款日期" width="120" />
        <el-table-column label="方式 / 凭证" min-width="155"><template #default="{ row }"><div class="stack-cell"><span>{{ row.payment_method_label || methodMap[row.payment_method] }}</span><small>{{ row.voucher_no || '无凭证号' }}</small></div></template></el-table-column>
        <el-table-column prop="creator" label="登记人" width="110" />
      </el-table>

      <el-table v-else :data="rows" row-key="id" stripe empty-text="当前筛选下暂无实际收款记录">
        <el-table-column prop="receive_no" label="收款单号" fixed="left" min-width="180" />
        <el-table-column label="批次（现有口径）" min-width="220"><template #default="{ row }"><button v-if="row.project" type="button" class="inline-link" @click="goProject(row)">{{ row.project_no }} · {{ row.project_name }}</button><span v-else>未关联批次</span></template></el-table-column>
        <el-table-column prop="partner_name" label="付款方" min-width="180" show-overflow-tooltip />
        <el-table-column label="收款金额" width="150" align="right"><template #default="{ row }"><strong class="money money--in">+ ¥ {{ formatMoney(row.amount) }}</strong></template></el-table-column>
        <el-table-column prop="receive_date" label="收款日期" width="120" />
        <el-table-column label="方式 / 凭证" min-width="155"><template #default="{ row }"><div class="stack-cell"><span>{{ row.payment_method_label || methodMap[row.payment_method] }}</span><small>{{ row.voucher_no || '无凭证号' }}</small></div></template></el-table-column>
        <el-table-column prop="creator" label="登记人" width="110" />
      </el-table>
      <footer class="pagination-bar"><span>共 {{ total }} 笔{{ activeTab === 'payment' ? '付款' : '收款' }}记录</span><el-pagination :current-page="filters.page" :page-size="filters.pageSize" :page-sizes="[20, 50, 100]" :total="total" layout="sizes, prev, pager, next, jumper" @current-change="changePage" @size-change="changePageSize" /></footer>
    </section>

    <FormDrawer v-model="paymentEditorVisible" title="登记实际付款" :dirty="paymentDirty" :loading="saving" :show-draft="false" submit-text="确认登记" @submit="registerPayment" @cancel="paymentDirty = false">
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-alert type="info" :closable="false" show-icon>付款记录一经生成不可直接修改或删除，请核对银行流水号和金额。</el-alert>
      <el-form ref="paymentFormRef" :model="paymentForm" :rules="paymentRules" label-position="top" @input="paymentDirty = true" @change="paymentDirty = true">
        <FormSection title="已审批申请">
          <el-form-item label="付款申请" prop="request" :error="fieldErrors.request"><el-select v-model="paymentForm.request" filterable @change="selectPaymentRequest"><el-option v-for="item in approvedRequests" :key="item.id" :label="`${item.request_no} · ${item.partner_name} · 剩余¥${formatMoney(item.remaining_amount)}`" :value="item.id" /></el-select></el-form-item>
          <div v-if="selectedRequest" class="request-context"><span>{{ selectedRequest.contract_no || '无合同' }} · {{ selectedRequest.project_no || '无批次' }}</span><strong>剩余可付 ¥ {{ formatMoney(selectedRequest.remaining_amount) }}</strong></div>
        </FormSection>
        <FormSection title="实际付款信息">
          <div class="form-grid">
            <el-form-item label="本次付款金额" prop="amount" :error="fieldErrors.amount"><el-input-number v-model="paymentForm.amount" :min="0.01" :max="Number(selectedRequest?.remaining_amount || Infinity)" :precision="2" /></el-form-item>
            <el-form-item label="付款日期" prop="payment_date" :error="fieldErrors.payment_date"><el-date-picker v-model="paymentForm.payment_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            <el-form-item label="付款方式" prop="payment_method" :error="fieldErrors.payment_method"><el-select v-model="paymentForm.payment_method"><el-option v-for="(label, value) in methodMap" :key="value" :label="label" :value="value" /></el-select></el-form-item>
            <el-form-item label="银行流水号" prop="bank_flow_no" :error="fieldErrors.bank_flow_no"><el-input v-model="paymentForm.bank_flow_no" /></el-form-item>
            <el-form-item label="会计凭证号" prop="voucher_no" :error="fieldErrors.voucher_no"><el-input v-model="paymentForm.voucher_no" /></el-form-item>
            <el-form-item label="付款账户" prop="payer_account" :error="fieldErrors.payer_account"><el-input v-model="paymentForm.payer_account" /></el-form-item>
            <el-form-item label="付款银行" prop="payer_bank" :error="fieldErrors.payer_bank"><el-input v-model="paymentForm.payer_bank" /></el-form-item>
          </div>
          <el-form-item label="备注" prop="remark" :error="fieldErrors.remark"><el-input v-model="paymentForm.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>

    <FormDrawer v-model="receivableEditorVisible" title="登记实际收款" :dirty="receivableDirty" :loading="saving" :show-draft="false" submit-text="确认登记" @submit="registerReceivable" @cancel="receivableDirty = false">
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-alert type="warning" :closable="false" show-icon>请按当前模型关联到批次；不得在备注中用自由文本代替合同归集。</el-alert>
      <el-form ref="receivableFormRef" :model="receivableForm" :rules="receivableRules" label-position="top" @input="receivableDirty = true" @change="receivableDirty = true">
        <FormSection title="业务与对手方">
          <div class="form-grid"><el-form-item label="批次（可选）" prop="project" :error="fieldErrors.project"><el-select v-model="receivableForm.project" clearable filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item><el-form-item label="付款方" prop="partner" :error="fieldErrors.partner"><el-select v-model="receivableForm.partner" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code || ''} ${item.name}`" :value="item.id" /></el-select></el-form-item></div>
        </FormSection>
        <FormSection title="实际收款信息">
          <div class="form-grid">
            <el-form-item label="收款金额" prop="amount" :error="fieldErrors.amount"><el-input-number v-model="receivableForm.amount" :min="0.01" :precision="2" /></el-form-item>
            <el-form-item label="收款日期" prop="receive_date" :error="fieldErrors.receive_date"><el-date-picker v-model="receivableForm.receive_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            <el-form-item label="收款方式" prop="payment_method" :error="fieldErrors.payment_method"><el-select v-model="receivableForm.payment_method"><el-option v-for="(label, value) in methodMap" :key="value" :label="label" :value="value" /></el-select></el-form-item>
            <el-form-item label="凭证号" prop="voucher_no" :error="fieldErrors.voucher_no"><el-input v-model="receivableForm.voucher_no" /></el-form-item>
            <el-form-item label="收款账户" prop="receiver_account" :error="fieldErrors.receiver_account"><el-input v-model="receivableForm.receiver_account" /></el-form-item>
            <el-form-item label="收款银行" prop="receiver_bank" :error="fieldErrors.receiver_bank"><el-input v-model="receivableForm.receiver_bank" /></el-form-item>
          </div>
          <el-form-item label="备注" prop="remark" :error="fieldErrors.remark"><el-input v-model="receivableForm.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>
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
import { buildFundsQuery, normalizePaymentFieldErrors, paymentActionErrorMessage, readFundsQuery } from '@/config/payment'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const canViewPayment = computed(() => session.hasPerm('payment.view_paymentrecord'))
const canViewReceivable = computed(() => session.hasPerm('payment.view_receivablerecord'))
const canRegisterPayment = computed(() => session.hasPerm('payment.add_paymentrecord'))
const canRegisterReceivable = computed(() => session.hasPerm('payment.add_receivablerecord'))
const defaultTab = computed(() => canViewPayment.value ? 'payment' : 'receivable')
const filters = reactive(readFundsQuery(route.query, defaultTab.value))
const activeTab = computed({ get: () => filters.tab, set: (value) => { filters.tab = value } })
const rows = ref([]), total = ref(0), loading = ref(false), errorMessage = ref('')
const paymentSummary = reactive({ count: 0, amount: 0 }), receivableSummary = reactive({ count: 0, amount: 0 })
const netCashflow = computed(() => Number(receivableSummary.amount || 0) - Number(paymentSummary.amount || 0))
const projects = ref([]), partners = ref([])
const methodMap = { bank: '银行转账', cash: '现金', note: '票据', other: '其他' }

const routeSignature = computed(() => JSON.stringify(route.query))
const allowedTab = (tab) => (tab === 'payment' && canViewPayment.value) || (tab === 'receivable' && canViewReceivable.value)
const listParams = (includePagination = true) => {
  const query = buildFundsQuery(filters, { includePagination })
  const params = { search: query.search, project: query.project, date_from: query.date_from, date_to: query.date_to }
  if (filters.tab === 'payment') { params.request = query.request; params.contract = query.contract; params.partner = query.partner }
  else params.partner = query.partner
  if (includePagination) { params.page = query.page; params.page_size = query.page_size }
  return params
}
const loadData = async () => {
  if (!allowedTab(filters.tab)) { await router.replace({ path: '/payment/record', query: { tab: defaultTab.value, page_size: '20' } }); return }
  loading.value = true; errorMessage.value = ''
  const listUrl = filters.tab === 'payment' ? '/payment/records/' : '/payment/receivables/'
  try {
    const summaryCalls = []
    if (canViewPayment.value) summaryCalls.push(api.get('/payment/records/summary/', { params: listParams(false) }).then(({ data }) => Object.assign(paymentSummary, data)))
    if (canViewReceivable.value) summaryCalls.push(api.get('/payment/receivables/summary/', { params: listParams(false) }).then(({ data }) => Object.assign(receivableSummary, data)))
    const [listResponse] = await Promise.all([api.get(listUrl, { params: listParams(true) }), ...summaryCalls])
    rows.value = listResponse.data.results || []
    total.value = listResponse.data.count || 0
  } catch (error) { rows.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '实际收付记录加载失败。') }
  finally { loading.value = false }
}
const loadOptions = async () => {
  try { projects.value = await fetchAllPages(api, '/project/projects/', { params: { page_size: 100 } }) }
  catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') }
}
watch(routeSignature, async () => { Object.assign(filters, readFundsQuery(route.query, defaultTab.value)); await loadData() }, { immediate: true })
watch(() => session.loaded, (loaded) => { if (loaded) loadOptions() }, { immediate: true })
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; const query = buildFundsQuery(filters); if (JSON.stringify(query) === JSON.stringify(route.query)) await loadData(); else await router.push({ path: '/payment/record', query }) }
const resetFilters = () => { const tab = filters.tab; Object.assign(filters, readFundsQuery({ tab }, tab)); applyFilters(true) }
const changeTab = (tab) => { filters.tab = tab; filters.page = 1; filters.request = null; filters.contract = null; applyFilters(false) }
const changePage = (page) => { filters.page = page; applyFilters(false) }
const changePageSize = (pageSize) => { filters.pageSize = pageSize; filters.page = 1; applyFilters(false) }

const paymentEditorVisible = ref(false), paymentDirty = ref(false), receivableEditorVisible = ref(false), receivableDirty = ref(false), saving = ref(false), editorError = ref('')
const paymentForm = reactive({}), receivableForm = reactive({}), fieldErrors = reactive({})
const paymentFormRef = ref(), receivableFormRef = ref(), approvedRequests = ref([])
const selectedRequest = computed(() => approvedRequests.value.find((item) => item.id === paymentForm.request))
const paymentRules = { request: [{ required: true, message: '请选择已审批申请', trigger: 'change' }], amount: [{ required: true, type: 'number', min: 0.01, message: '付款金额必须大于 0', trigger: 'change' }], bank_flow_no: [{ required: true, message: '请填写银行流水号', trigger: 'blur' }] }
const receivableRules = { partner: [{ required: true, message: '请选择付款方', trigger: 'change' }], amount: [{ required: true, type: 'number', min: 0.01, message: '收款金额必须大于 0', trigger: 'change' }], receive_date: [{ required: true, message: '请选择收款日期', trigger: 'change' }] }
const clearObject = (target) => Object.keys(target).forEach((key) => delete target[key])
const loadApprovedRequests = async () => { approvedRequests.value = await fetchAllPages(api, '/payment/requests/', { params: { status: 'approved', page_size: 100 } }) }
const openPaymentEditor = async (requestId = filters.request) => {
  clearObject(paymentForm); clearObject(fieldErrors); editorError.value = ''; paymentDirty.value = false; paymentEditorVisible.value = true
  Object.assign(paymentForm, { request: requestId || null, amount: null, payment_date: new Date().toISOString().slice(0, 10), payment_method: 'bank', bank_flow_no: '', voucher_no: '', payer_account: '', payer_bank: '', remark: '' })
  try { await loadApprovedRequests(); selectPaymentRequest(requestId, false) }
  catch (error) { editorError.value = apiErrorMessage(error, '已审批申请加载失败。') }
}
const autoOpenedRequest = ref(null)
watch(() => filters.request, async (requestId) => {
  if (!requestId || !canRegisterPayment.value || autoOpenedRequest.value === requestId) return
  autoOpenedRequest.value = requestId
  await openPaymentEditor(requestId)
}, { immediate: true })
const selectPaymentRequest = (requestId, markDirty = true) => { const item = approvedRequests.value.find((row) => row.id === requestId); paymentForm.amount = item ? Number(item.remaining_amount) : null; paymentDirty.value = markDirty }
const registerPayment = async () => {
  if (!(await paymentFormRef.value?.validate().catch(() => false))) return
  saving.value = true; editorError.value = ''; clearObject(fieldErrors)
  try { const { request, ...payload } = paymentForm; await api.post(`/payment/requests/${request}/register-payment/`, payload); paymentDirty.value = false; paymentEditorVisible.value = false; ElMessage.success('实际付款已登记'); await loadData() }
  catch (error) { Object.assign(fieldErrors, normalizePaymentFieldErrors(error)); editorError.value = paymentActionErrorMessage(error, '付款登记失败。') }
  finally { saving.value = false }
}
const openReceivableEditor = async () => {
  clearObject(receivableForm); clearObject(fieldErrors); editorError.value = ''; receivableDirty.value = false; receivableEditorVisible.value = true
  Object.assign(receivableForm, { project: filters.project, partner: null, amount: null, receive_date: new Date().toISOString().slice(0, 10), payment_method: 'bank', voucher_no: '', receiver_account: '', receiver_bank: '', remark: '' })
  try { if (!partners.value.length) partners.value = await fetchAllPages(api, '/partner/partners/', { params: { page_size: 100 } }) }
  catch (error) { editorError.value = apiErrorMessage(error, '交易方选项加载失败。') }
}
const registerReceivable = async () => {
  if (!(await receivableFormRef.value?.validate().catch(() => false))) return
  saving.value = true; editorError.value = ''; clearObject(fieldErrors)
  try { await api.post('/payment/receivables/register/', receivableForm); receivableDirty.value = false; receivableEditorVisible.value = false; ElMessage.success('实际收款已登记'); await loadData() }
  catch (error) { Object.assign(fieldErrors, normalizePaymentFieldErrors(error)); editorError.value = paymentActionErrorMessage(error, '收款登记失败。') }
  finally { saving.value = false }
}

const goRequest = (row) => row.request && router.push({ path: '/payment/request', query: { focus: String(row.request), page_size: '20' } })
const goProject = (row) => router.push(`/project/${row.project}/workbench`)
const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const moneyMetric = (value) => `¥ ${Number(value || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 })}`
const signedMoney = (value) => `${value >= 0 ? '+' : '-'} ¥ ${Math.abs(value).toLocaleString('zh-CN', { maximumFractionDigits: 0 })}`
</script>

<style scoped>
.funds-page { width: 100%; }
.metric-grid { margin-bottom: 18px; }
.cash-panel { padding-top: 8px; box-shadow: none !important; }
.filter-panel { display: grid; grid-template-columns: minmax(280px, 1fr) minmax(220px, .7fr) minmax(260px, .8fr) auto; gap: 10px; align-items: center; margin-top: 16px; }
.filter-panel :deep(.el-date-editor) { width: 100%; }
.filter-actions { display: flex; gap: 8px; }
.page-error { display: flex; justify-content: space-between; align-items: center; margin: 14px 0; }
.table-panel { margin-top: 14px; padding: 0; overflow: hidden; }
.pagination-bar { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); }
.stack-cell { display: grid; gap: 4px; }
.stack-cell small { color: var(--erp-text-muted); }
.inline-link { padding: 0; border: 0; background: transparent; color: var(--erp-orange); text-align: left; cursor: pointer; }
.money { font-variant-numeric: tabular-nums; }
.money--out { color: var(--erp-danger); }
.money--in { color: var(--erp-success); }
.editor-error { margin-bottom: 14px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.form-grid :deep(.el-select), .form-grid :deep(.el-input-number), .form-grid :deep(.el-date-editor), :deep(.el-select) { width: 100%; }
.request-context { display: flex; justify-content: space-between; gap: 12px; padding: 12px; border-radius: 6px; background: var(--erp-surface-soft); }
.request-context strong { color: var(--erp-orange); }
@media (max-width: 1200px) { .filter-panel { grid-template-columns: 1fr 1fr; } .filter-actions { justify-content: flex-end; } }
@media (max-width: 760px) { .filter-panel, .form-grid { grid-template-columns: 1fr; } .pagination-bar, .request-context { align-items: flex-start; flex-direction: column; } }
</style>
