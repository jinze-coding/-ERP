<template>
  <div class="funds-page">
    <PageHeader
      eyebrow="FUNDS · SETTLEMENT"
      title="尾款与台账"
      description="分开查看旧批次尾款、分合同人工结算和实际资金流汇总，不把资金事实冒充应收应付。"
    >
      <el-button v-if="activeTab === 'batch' && canGenerateBatch" type="primary" @click="openBatchEditor">生成旧批次尾款</el-button>
      <el-button v-if="activeTab === 'contract' && canCreateContract" type="primary" @click="openContractEditor">新建分合同结算</el-button>
    </PageHeader>

    <FundsSubnav active="final" />

    <section class="metric-grid final-metrics" aria-label="尾款及资金汇总">
      <MetricCard :label="metricCards[0].label" :value="metricCards[0].value" :hint="metricCards[0].hint" />
      <MetricCard :label="metricCards[1].label" :value="metricCards[1].value" :hint="metricCards[1].hint" tone="warning" />
      <MetricCard :label="metricCards[2].label" :value="metricCards[2].value" :hint="metricCards[2].hint" tone="success" />
      <MetricCard :label="metricCards[3].label" :value="metricCards[3].value" :hint="metricCards[3].hint" :tone="metricCards[3].tone || 'primary'" />
    </section>

    <section class="erp-panel final-panel">
      <el-tabs v-model="activeTab" @tab-change="changeTab">
        <el-tab-pane v-if="canViewBatch" label="旧批次尾款" name="batch" />
        <el-tab-pane v-if="canViewContract" label="分合同结算" name="contract" />
        <el-tab-pane v-if="canViewLedger" label="实际资金台账" name="ledger" />
      </el-tabs>

      <el-alert v-if="activeTab === 'batch'" type="warning" :closable="false" show-icon>该页继续展示现有“一批次一张”旧尾款口径。其计算公式及正负值业务语义尚未完成 D04–D08 确认，不得直接用于真实业务验收。</el-alert>
      <el-alert v-else-if="activeTab === 'contract'" type="warning" :closable="false" show-icon>分合同结算当前只是人工录入的快照；并未实现自动重算、冲退、核销或规则快照。</el-alert>
      <el-alert v-else :type="ledgerIncludesReceivables ? 'info' : 'warning'" :closable="false" show-icon>{{ ledgerIncludesReceivables ? '本台账按往来单位汇总已经发生的付款和收款，净资金流=实际收款-实际付款。' : '当前账号无收款记录查看权限，台账只包含实际付款。' }}</el-alert>

      <div class="filter-panel">
        <el-input v-model="filters.search" clearable :placeholder="activeTab === 'ledger' ? '往来单位名称或编码' : '结算单、批次或合同'" @keyup.enter="applyFilters(true)" />
        <el-select v-model="filters.project" clearable filterable placeholder="全部批次"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select>
        <el-select v-if="activeTab !== 'ledger'" v-model="filters.status" clearable placeholder="全部状态"><el-option v-for="item in finalSettlementStatusOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select>
        <el-date-picker v-else v-model="filters.dates" type="daterange" value-format="YYYY-MM-DD" start-placeholder="发生日起" end-placeholder="发生日止" range-separator="至" />
        <div class="filter-actions"><el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button></div>
      </div>
    </section>

    <div v-if="errorMessage" class="error-panel page-error" role="alert"><span>{{ errorMessage }}</span><el-button size="small" type="danger" plain @click="loadData">重试</el-button></div>

    <section class="erp-panel table-panel" v-loading="loading">
      <el-table v-if="activeTab === 'batch'" :data="rows" row-key="id" stripe empty-text="当前筛选下暂无旧批次尾款">
        <el-table-column prop="settlement_no" label="结算单号" fixed="left" min-width="185" />
        <el-table-column label="批次" min-width="210"><template #default="{ row }"><button type="button" class="inline-link" @click="goProject(row)">{{ row.project_no }} · {{ row.project_name }}</button></template></el-table-column>
        <el-table-column label="合同金额" width="145" align="right"><template #default="{ row }">¥ {{ formatMoney(row.contract_amount) }}</template></el-table-column>
        <el-table-column label="旧口径已收 / 已付" width="190" align="right"><template #default="{ row }"><div class="stack-cell"><span class="money-in">+ ¥ {{ formatMoney(row.received_amount) }}</span><small class="money-out">- ¥ {{ formatMoney(row.paid_amount) }}</small></div></template></el-table-column>
        <el-table-column label="旧口径尾差" width="170" align="right"><template #default="{ row }"><strong :class="Number(row.final_amount) >= 0 ? 'money-out' : 'money-in'">¥ {{ formatMoney(row.final_amount) }}</strong></template></el-table-column>
        <el-table-column label="状态" width="110"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label || finalSettlementStatusLabels[row.status]" /></template></el-table-column>
        <el-table-column label="操作" fixed="right" width="240"><template #default="{ row }"><el-button v-if="canChangeBatch && ['pending', 'disputed'].includes(row.status)" link type="primary" @click="runBatchAction(row, 'recalculate')">重算</el-button><el-button v-if="canChangeBatch && row.status === 'pending'" link type="success" @click="runBatchAction(row, 'confirm')">确认</el-button><el-button v-if="canChangeBatch && ['pending', 'confirmed'].includes(row.status)" link type="danger" @click="markDisputed(row)">争议</el-button><el-button v-if="canChangeBatch && row.status === 'confirmed'" link type="success" @click="runBatchAction(row, 'settle')">结清</el-button></template></el-table-column>
      </el-table>

      <el-table v-else-if="activeTab === 'contract'" :data="rows" row-key="id" stripe empty-text="当前筛选下暂无分合同结算">
        <el-table-column prop="settlement_no" label="结算单号" fixed="left" min-width="190" />
        <el-table-column label="合同 / 批次" min-width="260"><template #default="{ row }"><div class="stack-cell"><button type="button" class="inline-link" @click="router.push(`/contract/${row.contract}`)">{{ row.contract_no }} · {{ row.contract_title }}</button><small><button type="button" class="inline-link muted" @click="goProject(row)">{{ row.project_no }} · {{ row.project_name }}</button></small></div></template></el-table-column>
        <el-table-column label="合同类型" width="110"><template #default="{ row }">{{ row.contract_type_label }}</template></el-table-column>
        <el-table-column label="合同快照" width="145" align="right"><template #default="{ row }">¥ {{ formatMoney(row.contract_amount) }}</template></el-table-column>
        <el-table-column label="人工已收 / 已付" width="185" align="right"><template #default="{ row }"><div class="stack-cell"><span class="money-in">+ ¥ {{ formatMoney(row.received_amount) }}</span><small class="money-out">- ¥ {{ formatMoney(row.paid_amount) }}</small></div></template></el-table-column>
        <el-table-column label="人工尾差" width="150" align="right"><template #default="{ row }"><strong>¥ {{ formatMoney(row.final_amount) }}</strong></template></el-table-column>
        <el-table-column label="状态" width="110"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label || finalSettlementStatusLabels[row.status]" /></template></el-table-column>
        <el-table-column prop="remark" label="口径说明" min-width="180" show-overflow-tooltip />
      </el-table>

      <el-table v-else :data="rows" row-key="partner" stripe empty-text="当前筛选下暂无实际资金流">
        <el-table-column label="往来单位" fixed="left" min-width="240"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.partner_name }}</strong><small>{{ row.partner_code || '无编码' }}</small></div></template></el-table-column>
        <el-table-column label="实际付款" width="165" align="right"><template #default="{ row }"><strong class="money-out">- ¥ {{ formatMoney(row.paid_amount) }}</strong></template></el-table-column>
        <el-table-column label="实际收款" width="165" align="right"><template #default="{ row }"><strong class="money-in">+ ¥ {{ formatMoney(row.received_amount) }}</strong></template></el-table-column>
        <el-table-column label="净资金流" width="175" align="right"><template #default="{ row }"><strong :class="Number(row.net_cashflow) >= 0 ? 'money-in' : 'money-out'">{{ Number(row.net_cashflow) >= 0 ? '+' : '-' }} ¥ {{ formatMoney(Math.abs(Number(row.net_cashflow))) }}</strong></template></el-table-column>
        <el-table-column label="记录笔数" width="120" align="center"><template #default="{ row }">{{ row.payment_count }} 付 / {{ row.receivable_count }} 收</template></el-table-column>
        <el-table-column prop="last_activity" label="最近发生" width="125" />
        <el-table-column label="操作" fixed="right" width="190"><template #default="{ row }"><el-button v-if="row.payment_count" link type="primary" @click="goCashRows(row, 'payment')">付款流水</el-button><el-button v-if="canViewReceivable && row.receivable_count" link type="success" @click="goCashRows(row, 'receivable')">收款流水</el-button><span v-if="!row.payment_count && !(canViewReceivable && row.receivable_count)" class="no-action">无可查流水</span></template></el-table-column>
      </el-table>

      <footer class="pagination-bar"><span>共 {{ total }} {{ activeTab === 'ledger' ? '个往来单位' : '张结算单' }}</span><el-pagination :current-page="filters.page" :page-size="filters.pageSize" :page-sizes="[20, 50, 100]" :total="total" layout="sizes, prev, pager, next, jumper" @current-change="changePage" @size-change="changePageSize" /></footer>
    </section>

    <FormDrawer v-model="batchEditorVisible" title="生成旧批次尾款" :dirty="editorDirty" :loading="saving" :show-draft="false" submit-text="生成并按旧口径计算" @submit="generateBatch" @cancel="editorDirty = false">
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-alert type="warning" :closable="false" show-icon>请先确认该批次确实需要使用旧口径；生成后仍需人工核对。</el-alert>
      <el-form ref="batchFormRef" :model="batchForm" :rules="batchRules" label-position="top" @change="editorDirty = true"><FormSection title="批次与说明"><el-form-item label="批次" prop="project" :error="fieldErrors.project"><el-select v-model="batchForm.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item><el-form-item label="备注" prop="remark" :error="fieldErrors.remark"><el-input v-model="batchForm.remark" type="textarea" :rows="4" /></el-form-item></FormSection></el-form>
    </FormDrawer>

    <FormDrawer v-model="contractEditorVisible" title="新建分合同结算" :dirty="editorDirty" :loading="saving" :show-draft="false" submit-text="保存人工快照" @submit="createContractSettlement" @cancel="editorDirty = false">
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-alert type="warning" :closable="false" show-icon>合同金额、已收、已付和尾差都是人工确认值；D04–D08 确认前系统不自动推导。</el-alert>
      <el-form ref="contractFormRef" :model="contractForm" :rules="contractRules" label-position="top" @input="editorDirty = true" @change="editorDirty = true">
        <FormSection title="分合同关联"><div class="form-grid"><el-form-item label="批次" prop="project" :error="fieldErrors.project"><el-select v-model="contractForm.project" filterable @change="loadRelatedContracts"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item><el-form-item label="合同" prop="contract" :error="fieldErrors.contract"><el-select v-model="contractForm.contract" filterable><el-option v-for="item in relatedContracts" :key="item.id" :label="`${item.contract_no} - ${item.title}`" :value="item.id" /></el-select></el-form-item></div></FormSection>
        <FormSection title="人工金额快照"><div class="form-grid"><el-form-item label="合同金额快照" prop="contract_amount" :error="fieldErrors.contract_amount"><el-input-number v-model="contractForm.contract_amount" :precision="2" /></el-form-item><el-form-item label="人工已收" prop="received_amount" :error="fieldErrors.received_amount"><el-input-number v-model="contractForm.received_amount" :precision="2" /></el-form-item><el-form-item label="人工已付" prop="paid_amount" :error="fieldErrors.paid_amount"><el-input-number v-model="contractForm.paid_amount" :precision="2" /></el-form-item><el-form-item label="人工尾差" prop="final_amount" :error="fieldErrors.final_amount"><el-input-number v-model="contractForm.final_amount" :precision="2" /></el-form-item></div><el-form-item label="口径说明" prop="remark" :error="fieldErrors.remark"><el-input v-model="contractForm.remark" type="textarea" :rows="4" placeholder="必须说明人工金额来源与确认人" /></el-form-item></FormSection>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import FundsSubnav from '@/components/FundsSubnav.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { buildFundsQuery, finalSettlementStatusLabels, finalSettlementStatusOptions, normalizePaymentFieldErrors, paymentActionErrorMessage, readFundsQuery } from '@/config/payment'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const canViewBatch = computed(() => session.hasPerm('payment.view_finalsettlement'))
const canGenerateBatch = computed(() => session.hasPerm('payment.add_finalsettlement'))
const canChangeBatch = computed(() => session.hasPerm('payment.change_finalsettlement'))
const canViewContract = computed(() => session.hasPerm('payment.view_contractfinalsettlement'))
const canCreateContract = computed(() => session.hasPerm('payment.add_contractfinalsettlement'))
const canViewLedger = computed(() => session.hasPerm('payment.view_paymentrecord'))
const canViewReceivable = computed(() => session.hasPerm('payment.view_receivablerecord'))
const defaultTab = computed(() => canViewBatch.value ? 'batch' : canViewContract.value ? 'contract' : 'ledger')
const filters = reactive(readFundsQuery(route.query, defaultTab.value))
const activeTab = computed({ get: () => filters.tab, set: (value) => { filters.tab = value } })
const rows = ref([]), total = ref(0), loading = ref(false), errorMessage = ref('')
const batchSummary = reactive({ total: 0, by_status: { pending: 0, confirmed: 0, settled: 0, disputed: 0 }, positive_amount: 0, negative_amount: 0 })
const contractSummary = reactive({ total: 0, by_status: { pending: 0, confirmed: 0, settled: 0, disputed: 0 }, final_amount: 0, paid_amount: 0, received_amount: 0 })
const ledgerSummary = reactive({ partner_count: 0, actual_paid_amount: 0, actual_received_amount: 0, net_cashflow: 0 })
const ledgerIncludesReceivables = ref(true)
const projects = ref([])

const metricCards = computed(() => {
  if (filters.tab === 'batch') return [
    { label: '旧批次结算单', value: batchSummary.total, hint: '一批次一张' },
    { label: '待确认 / 争议', value: `${batchSummary.by_status.pending} / ${batchSummary.by_status.disputed}`, hint: '需人工处理' },
    { label: '已确认 / 结清', value: `${batchSummary.by_status.confirmed} / ${batchSummary.by_status.settled}`, hint: '旧口径状态' },
    { label: '旧口径尾差净额', value: signedMoney(Number(batchSummary.positive_amount) + Number(batchSummary.negative_amount)), hint: '未完成规则验收', tone: 'warning' },
  ]
  if (filters.tab === 'contract') return [
    { label: '分合同结算', value: contractSummary.total, hint: '批次+合同维度' },
    { label: '待确认 / 争议', value: `${contractSummary.by_status.pending} / ${contractSummary.by_status.disputed}`, hint: '人工快照' },
    { label: '人工已收 / 已付', value: `${shortMoney(contractSummary.received_amount)} / ${shortMoney(contractSummary.paid_amount)}`, hint: '非自动归集' },
    { label: '人工尾差合计', value: signedMoney(Number(contractSummary.final_amount)), hint: '待 D04–D08 确认', tone: 'warning' },
  ]
  return [
    { label: '往来单位', value: ledgerSummary.partner_count, hint: '按实际流水汇总' },
    { label: '实际付款', value: shortMoney(ledgerSummary.actual_paid_amount), hint: '只计已登记付款' },
    { label: '实际收款', value: shortMoney(ledgerSummary.actual_received_amount), hint: '只计已登记收款' },
    { label: '实际净流入', value: signedMoney(Number(ledgerSummary.net_cashflow)), hint: '不是应收应付', tone: Number(ledgerSummary.net_cashflow) >= 0 ? 'success' : 'danger' },
  ]
})

const routeSignature = computed(() => JSON.stringify(route.query))
const allowedTab = (tab) => (tab === 'batch' && canViewBatch.value) || (tab === 'contract' && canViewContract.value) || (tab === 'ledger' && canViewLedger.value)
const params = (includePagination = true) => {
  const query = buildFundsQuery(filters, { includePagination })
  const result = { search: query.search, project: query.project }
  if (filters.tab === 'ledger') { result.partner = query.partner; result.date_from = query.date_from; result.date_to = query.date_to }
  else result.status = query.status
  if (includePagination) { result.page = query.page; result.page_size = query.page_size }
  return result
}
const loadData = async () => {
  if (!allowedTab(filters.tab)) { await router.replace({ path: '/payment/final', query: { tab: defaultTab.value, page_size: '20' } }); return }
  loading.value = true; errorMessage.value = ''
  try {
    let listResponse, summaryResponse
    if (filters.tab === 'batch') [listResponse, summaryResponse] = await Promise.all([api.get('/payment/settlements/', { params: params(true) }), api.get('/payment/settlements/summary/', { params: params(false) })])
    else if (filters.tab === 'contract') [listResponse, summaryResponse] = await Promise.all([api.get('/payment/contract-settlements/', { params: params(true) }), api.get('/payment/contract-settlements/summary/', { params: params(false) })])
    else listResponse = await api.get('/payment/records/ledger/', { params: params(true) })
    rows.value = listResponse.data.results || []
    total.value = listResponse.data.count ?? rows.value.length
    if (filters.tab === 'batch') Object.assign(batchSummary, summaryResponse.data)
    else if (filters.tab === 'contract') Object.assign(contractSummary, summaryResponse.data)
    else { Object.assign(ledgerSummary, listResponse.data.summary || {}); ledgerIncludesReceivables.value = Boolean(listResponse.data.includes_receivables) }
  } catch (error) { rows.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '尾款与台账加载失败。') }
  finally { loading.value = false }
}
const loadOptions = async () => { try { projects.value = await fetchAllPages(api, '/project/projects/', { params: { page_size: 100 } }) } catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') } }
watch(routeSignature, async () => { Object.assign(filters, readFundsQuery(route.query, defaultTab.value)); await loadData() }, { immediate: true })
watch(() => session.loaded, (loaded) => { if (loaded) loadOptions() }, { immediate: true })
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; const query = buildFundsQuery(filters); if (JSON.stringify(query) === JSON.stringify(route.query)) await loadData(); else await router.push({ path: '/payment/final', query }) }
const resetFilters = () => { const tab = filters.tab; Object.assign(filters, readFundsQuery({ tab }, tab)); applyFilters(true) }
const changeTab = (tab) => { filters.tab = tab; filters.status = ''; filters.dates = []; filters.page = 1; applyFilters(false) }
const changePage = (page) => { filters.page = page; applyFilters(false) }
const changePageSize = (pageSize) => { filters.pageSize = pageSize; filters.page = 1; applyFilters(false) }

const saving = ref(false), editorDirty = ref(false), editorError = ref(''), fieldErrors = reactive({})
const batchEditorVisible = ref(false), batchForm = reactive({}), batchFormRef = ref()
const contractEditorVisible = ref(false), contractForm = reactive({}), contractFormRef = ref(), relatedContracts = ref([])
const batchRules = { project: [{ required: true, message: '请选择批次', trigger: 'change' }] }
const contractRules = { project: [{ required: true, message: '请选择批次', trigger: 'change' }], contract: [{ required: true, message: '请选择合同', trigger: 'change' }], remark: [{ required: true, message: '请说明人工金额口径', trigger: 'blur' }] }
const clearObject = (target) => Object.keys(target).forEach((key) => delete target[key])
const resetEditor = () => { editorDirty.value = false; editorError.value = ''; clearObject(fieldErrors) }
const openBatchEditor = () => { resetEditor(); clearObject(batchForm); Object.assign(batchForm, { project: filters.project, remark: '' }); batchEditorVisible.value = true }
const generateBatch = async () => { if (!(await batchFormRef.value?.validate().catch(() => false))) return; saving.value = true; try { await api.post('/payment/settlements/generate/', batchForm); editorDirty.value = false; batchEditorVisible.value = false; ElMessage.success('旧批次尾款已生成，请人工核对'); await loadData() } catch (error) { Object.assign(fieldErrors, normalizePaymentFieldErrors(error)); editorError.value = paymentActionErrorMessage(error, '尾款生成失败。') } finally { saving.value = false } }
const openContractEditor = () => { resetEditor(); clearObject(contractForm); Object.assign(contractForm, { project: filters.project, contract: null, contract_amount: 0, received_amount: 0, paid_amount: 0, final_amount: 0, remark: '' }); relatedContracts.value = []; contractEditorVisible.value = true; if (contractForm.project) loadRelatedContracts(contractForm.project) }
const loadRelatedContracts = async (projectId) => { contractForm.contract = null; relatedContracts.value = []; if (!projectId) return; try { relatedContracts.value = await fetchAllPages(api, '/contract/contracts/', { params: { project: projectId, page_size: 100 } }) } catch (error) { editorError.value = apiErrorMessage(error, '关联合同加载失败。') } }
const createContractSettlement = async () => { if (!(await contractFormRef.value?.validate().catch(() => false))) return; saving.value = true; try { await api.post('/payment/contract-settlements/', contractForm); editorDirty.value = false; contractEditorVisible.value = false; ElMessage.success('分合同人工结算快照已保存'); await loadData() } catch (error) { Object.assign(fieldErrors, normalizePaymentFieldErrors(error)); editorError.value = paymentActionErrorMessage(error, '分合同结算保存失败。') } finally { saving.value = false } }

const runBatchAction = async (row, action, payload = {}) => {
  try {
    if (!['recalculate', 'dispute'].includes(action)) await ElMessageBox.confirm(`确认将 ${row.settlement_no} 执行“${{ confirm: '确认', settle: '结清' }[action] || action}”？`, '状态确认', { type: 'warning' })
    await api.post(`/payment/settlements/${row.id}/${action}/`, payload); ElMessage.success('尾款状态已更新'); await loadData()
  } catch (error) { if (error === 'cancel' || error === 'close') return; ElMessage.error(paymentActionErrorMessage(error, '尾款操作失败。')) }
}
const markDisputed = async (row) => { try { const { value } = await ElMessageBox.prompt('请填写争议原因', '标记争议', { inputValidator: (text) => Boolean(text?.trim()) || '争议原因必填', confirmButtonText: '确认', cancelButtonText: '取消' }); await runBatchAction(row, 'dispute', { reason: value.trim() }) } catch (error) { if (error !== 'cancel' && error !== 'close') ElMessage.error(paymentActionErrorMessage(error)) } }

const goProject = (row) => router.push(`/project/${row.project}/workbench`)
const goCashRows = (row, tab) => router.push({ path: '/payment/record', query: { tab, partner: String(row.partner), page_size: '20' } })
const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const shortMoney = (value) => `¥ ${Number(value || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 })}`
const signedMoney = (value) => `${value >= 0 ? '+' : '-'} ¥ ${Math.abs(value).toLocaleString('zh-CN', { maximumFractionDigits: 0 })}`
</script>

<style scoped>
.funds-page { width: 100%; }
.final-metrics { margin-bottom: 18px; }
.final-panel { padding-top: 8px; box-shadow: none !important; }
.filter-panel { display: grid; grid-template-columns: minmax(280px, 1fr) minmax(220px, .7fr) minmax(200px, .7fr) auto; gap: 10px; align-items: center; margin-top: 16px; }
.filter-panel :deep(.el-date-editor) { width: 100%; }
.filter-actions { display: flex; gap: 8px; }
.page-error { display: flex; justify-content: space-between; align-items: center; margin: 14px 0; }
.table-panel { margin-top: 14px; padding: 0; overflow: hidden; }
.pagination-bar { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); }
.stack-cell { display: grid; gap: 4px; }
.stack-cell small { color: var(--erp-text-muted); }
.inline-link { padding: 0; border: 0; background: transparent; color: var(--erp-orange); text-align: left; cursor: pointer; }
.inline-link.muted { color: var(--erp-text-muted); }
.money-in { color: var(--erp-success) !important; }
.money-out { color: var(--erp-danger) !important; }
.no-action { color: var(--erp-text-muted); font-size: 12px; }
.editor-error { margin-bottom: 14px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.form-grid :deep(.el-select), .form-grid :deep(.el-input-number), :deep(.el-select) { width: 100%; }
@media (max-width: 1100px) { .filter-panel { grid-template-columns: 1fr 1fr; } .filter-actions { justify-content: flex-end; } }
@media (max-width: 760px) { .filter-panel, .form-grid { grid-template-columns: 1fr; } .pagination-bar { align-items: flex-start; flex-direction: column; } }
</style>
