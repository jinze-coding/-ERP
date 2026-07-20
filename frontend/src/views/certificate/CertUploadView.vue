<template>
  <div class="standard-page document-ledger">
    <PageHeader
      eyebrow="DOCUMENT WORKBENCH"
      title="单证资料台账"
      description="以批次为真实关联，完成资料上传、提交、驳回补件、审核与归档，并返回批次及下游业务。"
    >
      <el-button v-if="canCreate" type="primary" @click="openCreate">上传新资料</el-button>
    </PageHeader>
    <DocumentSubnav />

    <section class="metric-grid document-metrics" aria-label="单证指标">
      <MetricCard label="全部记录" :value="summary.total" :hint="`${summary.projects || 0} 个批次`" />
      <MetricCard label="待审核" :value="summary.pending" tone="warning" hint="等待审核处理" />
      <MetricCard label="驳回待补" :value="summary.rejected" tone="danger" hint="需按原因重新上传" />
      <MetricCard label="当前有效" :value="summary.ready" tone="success" hint="已通过/归档且未过期" />
      <MetricCard label="30天内到期" :value="summary.expiring" tone="warning" hint="效期提醒，非持久状态" />
      <MetricCard label="已过期" :value="summary.expired" tone="danger" hint="需人工核对或更新" />
    </section>

    <section class="erp-panel filter-panel">
      <el-input v-model="filters.search" clearable placeholder="批次/交易链/编号/机构/文件名" @keyup.enter="applyFilters(true)" />
      <el-select v-model="filters.project" clearable filterable placeholder="全部批次">
        <el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" />
      </el-select>
      <el-select v-model="filters.certType" clearable placeholder="全部资料类型">
        <el-option v-for="item in certificateTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select v-model="filters.status" clearable placeholder="全部状态">
        <el-option label="需处理" value="attention" />
        <el-option label="已通过/归档" value="ready" />
        <el-option v-for="item in certificateStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select v-model="filters.isRequired" clearable placeholder="必传/选填">
        <el-option label="必传" value="true" /><el-option label="选填" value="false" />
      </el-select>
      <el-select v-model="filters.expiry" clearable placeholder="效期风险">
        <el-option label="30天内到期" value="expiring" /><el-option label="已过期" value="expired" />
      </el-select>
      <div class="filter-actions">
        <el-button type="primary" @click="applyFilters(true)">查询</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </section>

    <section v-if="errorMessage" class="error-panel">
      <span>{{ errorMessage }}</span><el-button link type="danger" @click="loadPage">重试</el-button>
    </section>

    <section class="erp-panel table-panel">
      <el-table :data="records" stripe row-key="id" v-loading="loading" height="min(610px, calc(100vh - 410px))">
        <el-table-column label="批次/交易链" min-width="210" fixed="left">
          <template #default="{ row }">
            <button class="cell-link" @click="openWorkbench(row)">{{ row.project_no }}</button>
            <div class="cell-secondary">{{ row.project_name || '-' }}</div>
            <div v-if="row.trade_chain_no" class="cell-tertiary">交易链 {{ row.trade_chain_no }}</div>
          </template>
        </el-table-column>
        <el-table-column label="资料类型" width="150">
          <template #default="{ row }">
            <strong>{{ row.cert_type_label || certificateTypeLabels[row.cert_type] }}</strong>
            <div class="cell-secondary">{{ row.level_label }} · {{ row.is_required ? '必传' : '选填' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="编号/文件" min-width="210">
          <template #default="{ row }">
            <span>{{ row.certificate_no || '未填写编号' }}</span>
            <div><el-button v-if="row.file_url" link type="primary" @click="openFile(row)">{{ row.file_name || '查看文件' }}</el-button><span v-else class="cell-secondary">尚未上传文件</span></div>
          </template>
        </el-table-column>
        <el-table-column label="出具机构" prop="issuer" min-width="150" show-overflow-tooltip />
        <el-table-column label="效期" width="145">
          <template #default="{ row }">
            <div>{{ row.issue_date || '-' }} →</div>
            <div :class="{ 'danger-text': row.is_expired, 'warning-text': row.is_expiring }">{{ row.expire_date || '长期/未填' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="125"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label || certificateStatusLabels[row.status]" /></template></el-table-column>
        <el-table-column label="下一动作" width="130"><template #default="{ row }">{{ firstActionLabel(row) }}</template></el-table-column>
        <el-table-column label="操作" width="235" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openWorkbench(row)">工作台</el-button>
            <el-button v-if="canRowAction(row, 'submit')" link type="success" :loading="actionId === row.id" @click="submitRecord(row)">提交</el-button>
            <el-button v-if="canRowAction(row, 'upload')" link @click="openEditor(row, 'upload')">上传</el-button>
            <el-button v-if="canRowAction(row, 're_upload')" link type="danger" @click="openEditor(row, 're_upload')">补件</el-button>
            <el-button v-if="canRowAction(row, 'revise')" link @click="openEditor(row, 'revise')">修订</el-button>
          </template>
        </el-table-column>
        <template #empty><div class="empty-state">当前条件下没有单证记录</div></template>
      </el-table>
      <div class="pagination-row">
        <el-pagination
          v-model:current-page="filters.page" v-model:page-size="filters.pageSize" :total="total"
          :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next, jumper"
          @current-change="applyFilters(false)" @size-change="handlePageSize"
        />
      </div>
    </section>

    <FormDrawer
      v-model="editorVisible" :title="editorTitle" :dirty="editorDirty" :loading="saving"
      :show-draft="false" submit-text="保存资料" @submit="saveRecord" @cancel="editorDirty = false"
    >
      <div v-if="editorError" class="error-panel editor-error">{{ editorError }}</div>
      <el-form ref="formRef" :model="editing" :rules="formRules" label-position="top">
        <FormSection title="业务关联" description="当前数据结构仅能将单证真实关联到批次；合同级、单车级暂不作真实归集。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable :disabled="businessFieldsLocked"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="资料类型" prop="cert_type"><el-select v-model="editing.cert_type" :disabled="businessFieldsLocked"><el-option v-for="item in certificateTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item>
          </div>
          <el-form-item label="属性"><el-switch v-model="editing.is_required" :disabled="businessFieldsLocked" active-text="必传" inactive-text="选填" /></el-form-item>
        </FormSection>
        <FormSection title="资料信息">
          <div class="form-grid">
            <el-form-item label="资料编号"><el-input v-model="editing.certificate_no" /></el-form-item>
            <el-form-item label="出具机构"><el-input v-model="editing.issuer" /></el-form-item>
            <el-form-item label="出具日期"><el-date-picker v-model="editing.issue_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            <el-form-item label="有效期至" prop="expire_date"><el-date-picker v-model="editing.expire_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection v-if="needsFile" title="文件凭证" description="单记录只保存一个当前文件；驳回补件会覆盖当前路径，操作历史不等于完整版本链。">
          <el-form-item prop="file_path"><FileUploader v-model="uploadedFiles" :multiple="false" @uploaded="useUploadedFile" @removed="removeUploadedFile" /></el-form-item>
        </FormSection>
        <FormSection title="补充说明"><el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item></FormSection>
      </el-form>
    </FormDrawer>

    <el-drawer v-model="workbenchVisible" title="单证履约工作台" size="min(760px, 92vw)">
      <div v-if="workbenchError" class="error-panel"><span>{{ workbenchError }}</span><el-button link type="danger" @click="loadWorkbench(workbenchId)">重试</el-button></div>
      <div v-else-if="workbench" v-loading="workbenchLoading" class="workbench-content">
        <el-alert type="info" :closable="false" title="关联口径">本记录直接关联批次；下游数量只是同批次上下文，不表示与该文件存在直接外键。</el-alert>
        <div class="workbench-heading">
          <div><h3>{{ workbench.record.cert_type_label }}</h3><p>{{ workbench.project.project_no }} · {{ workbench.record.certificate_no || '未填资料编号' }}</p></div>
          <StatusTag :value="workbench.record.status" :label="workbench.record.status_label" />
        </div>
        <div v-if="workbench.allowed_actions?.length" class="context-actions">
          <el-button v-if="workbench.allowed_actions.includes('submit')" type="primary" @click="submitFromWorkbench">提交审核</el-button>
          <el-button v-if="workbench.allowed_actions.includes('upload')" @click="editFromWorkbench('upload')">上传文件</el-button>
          <el-button v-if="workbench.allowed_actions.includes('re_upload')" type="warning" @click="editFromWorkbench('re_upload')">驳回补件</el-button>
          <el-button v-if="workbench.allowed_actions.includes('revise')" @click="editFromWorkbench('revise')">修订信息</el-button>
          <el-button v-if="workbench.allowed_actions.includes('approve') || workbench.allowed_actions.includes('reject')" type="success" @click="goWorkbenchReview">去审核</el-button>
          <el-button v-if="workbench.allowed_actions.includes('archive')" type="primary" @click="goWorkbenchArchive">去归档</el-button>
        </div>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="出具机构">{{ workbench.record.issuer || '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前文件"><el-button v-if="workbench.record.file_url" link type="primary" @click="openFile(workbench.record)">{{ workbench.record.file_name || '查看' }}</el-button><span v-else>-</span></el-descriptions-item>
          <el-descriptions-item label="效期">{{ workbench.record.issue_date || '-' }} → {{ workbench.record.expire_date || '长期/未填' }}</el-descriptions-item>
          <el-descriptions-item label="下一步">{{ workbench.next_step.label }}</el-descriptions-item>
          <el-descriptions-item label="审核人">{{ workbench.record.reviewer || '-' }}</el-descriptions-item>
          <el-descriptions-item label="审核备注">{{ workbench.record.review_remark || '-' }}</el-descriptions-item>
        </el-descriptions>
        <section class="workbench-section">
          <h4>批次与合同</h4>
          <div class="context-actions">
            <el-button v-if="workbench.project.route" @click="router.push(workbench.project.route)">返回批次工作台</el-button>
            <el-button v-for="contract in workbench.contracts.items" :key="contract.id" @click="router.push(`/contract/${contract.id}`)">{{ contract.role_label }}合同 {{ contract.contract_no }}</el-button>
          </div>
        </section>
        <section class="workbench-section">
          <h4>同批次下游入口</h4>
          <p class="scope-note">{{ workbench.downstream.description }}</p>
          <div class="context-actions">
            <el-button v-for="entry in downstreamEntries" :key="entry.key" @click="router.push(entry.route)">{{ entry.label }} · {{ entry.countLabel }}</el-button>
          </div>
        </section>
        <section class="workbench-section">
          <h4>操作历史</h4>
          <el-timeline v-if="workbench.record.history?.length">
            <el-timeline-item v-for="(item, index) in [...workbench.record.history].reverse()" :key="index" :timestamp="formatDateTime(item.time)">
              <strong>{{ item.action }}</strong><span> · {{ item.operator || '系统' }}</span><p>{{ item.remark || '无备注' }}</p>
            </el-timeline-item>
          </el-timeline>
          <div v-else class="empty-state">暂无操作历史</div>
        </section>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import { fetchAllPages, apiErrorMessage } from '@/utils/api'
import { useSessionStore } from '@/stores/session'
import {
  certificateActionErrorMessage, certificateActionLabels, certificateStatusLabels,
  certificateStatusOptions, certificateTypeLabels, certificateTypeOptions,
  buildCertificateQuery, readCertificateQuery,
} from '@/config/certificate'
import DocumentSubnav from '@/components/DocumentSubnav.vue'
import FileUploader from '@/components/FileUploader.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const records = ref([]), projects = ref([]), total = ref(0)
const loading = ref(false), errorMessage = ref(''), actionId = ref(null)
const summary = reactive({ total: 0, projects: 0, pending: 0, rejected: 0, ready: 0, expiring: 0, expired: 0 })
const filters = reactive(readCertificateQuery(route.query))
const editorVisible = ref(false), saving = ref(false), editorDirty = ref(false), editorError = ref('')
const editorMode = ref('create'), formRef = ref(), uploadedFiles = ref([]), editing = reactive({})
const workbenchVisible = ref(false), workbenchLoading = ref(false), workbenchError = ref(''), workbench = ref(null), workbenchId = ref(null)
let openedFocus = null
let openedCreate = false

const canCreate = computed(() => session.hasPerm('certificate.add_certificaterecord'))
const needsFile = computed(() => ['create', 'upload', 're_upload'].includes(editorMode.value))
const businessFieldsLocked = computed(() => editorMode.value !== 'create' && editing.status !== 'not_uploaded')
const editorTitle = computed(() => ({ create: '上传新资料', upload: '上传文件', re_upload: '驳回补件', revise: '修订资料信息' }[editorMode.value]))
const formRules = computed(() => ({
  project: [{ required: true, message: '请选择批次', trigger: 'change' }],
  cert_type: [{ required: true, message: '请选择资料类型', trigger: 'change' }],
  file_path: needsFile.value ? [{ required: true, message: '请先上传文件', trigger: 'change' }] : [],
  expire_date: [{ validator: (_rule, value, callback) => editing.issue_date && value && value < editing.issue_date ? callback(new Error('到期日期不能早于出具日期')) : callback(), trigger: 'change' }],
}))

const apiParams = (state, { includeStatus = true, includePagination = true } = {}) => {
  const params = buildCertificateQuery(state)
  delete params.focus
  if (!includeStatus) delete params.status
  if (!includePagination) { delete params.page; delete params.page_size }
  if (params.expiry === 'expired') params.expired = 'true'
  if (params.expiry === 'expiring') params.expiring_days = '30'
  delete params.expiry
  return params
}
const loadOptions = async () => {
  try { projects.value = await fetchAllPages(api, '/certificate/records/project-options/', { params: { page_size: 100 } }) }
  catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') }
}
const loadPage = async () => {
  loading.value = true; errorMessage.value = ''
  try {
    const [listResponse, summaryResponse] = await Promise.all([
      api.get('/certificate/records/', { params: apiParams(filters) }),
      api.get('/certificate/records/summary/', { params: apiParams(filters, { includeStatus: false, includePagination: false }) }),
    ])
    records.value = listResponse.data.results || listResponse.data
    total.value = listResponse.data.count ?? records.value.length
    Object.assign(summary, summaryResponse.data)
    if (filters.focus && openedFocus !== filters.focus) { openedFocus = filters.focus; await loadWorkbench(filters.focus); workbenchVisible.value = true }
    if (route.query.create === '1' && !openedCreate && canCreate.value) { openedCreate = true; openCreate() }
  } catch (error) {
    records.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '单证台账加载失败，请重试。')
  } finally { loading.value = false }
}
const routeSignature = computed(() => JSON.stringify(route.query))
watch(routeSignature, async () => { Object.assign(filters, readCertificateQuery(route.query)); await loadPage() }, { immediate: true })
loadOptions()

const applyFilters = async (resetPage = false) => {
  if (resetPage) filters.page = 1
  const query = buildCertificateQuery(filters)
  if (JSON.stringify(query) === JSON.stringify(route.query)) await loadPage()
  else await router.push({ path: '/document/upload', query })
}
const resetFilters = () => { Object.assign(filters, readCertificateQuery({ page_size: '20' })); applyFilters(true) }
const handlePageSize = () => { filters.page = 1; applyFilters(false) }
const canRowAction = (row, action) => row.allowed_actions?.includes(action) && ({
  upload: session.hasPerm('certificate.add_certificaterecord'), re_upload: session.hasPerm('certificate.add_certificaterecord'), submit: session.hasPerm('certificate.add_certificaterecord'),
  revise: session.hasPerm('certificate.change_certificaterecord'), approve: session.hasPerm('certificate.change_certificaterecord'), reject: session.hasPerm('certificate.change_certificaterecord'), archive: session.hasPerm('certificate.change_certificaterecord'), delete: session.hasPerm('certificate.delete_certificaterecord'),
}[action] ?? false)
const firstActionLabel = (row) => row.allowed_actions?.length ? certificateActionLabels[row.allowed_actions[0]] : '当前无操作'
const clearEditing = () => Object.keys(editing).forEach((key) => delete editing[key])
const openCreate = () => {
  clearEditing(); Object.assign(editing, { project: filters.project || null, level: 'batch', cert_type: filters.certType || '', is_required: true, file_path: '', file_name: '', remark: '' })
  uploadedFiles.value = []; editorMode.value = 'create'; editorError.value = ''; editorDirty.value = false; editorVisible.value = true
}
const openEditor = (row, mode) => {
  clearEditing(); Object.assign(editing, { ...row, project: row.project, level: row.level || 'batch' })
  editorMode.value = mode; editorError.value = ''; editorDirty.value = false
  uploadedFiles.value = mode === 'revise' && row.file_url ? [{ name: row.file_name || '当前文件', path: row.file_path, url: row.file_url, size: 0 }] : []
  if (mode !== 'revise') { editing.file_path = ''; editing.file_name = '' }
  editorVisible.value = true
}
const useUploadedFile = (file) => { editing.file_path = file.path; editing.file_name = file.name; editorDirty.value = true; formRef.value?.validateField('file_path') }
const removeUploadedFile = () => { editing.file_path = ''; editing.file_name = ''; editorDirty.value = true }
const metadataPayload = () => ({
  certificate_no: editing.certificate_no || '', issuer: editing.issuer || '', issue_date: editing.issue_date || null,
  expire_date: editing.expire_date || null, remark: editing.remark || '',
})
const saveRecord = async () => {
  const valid = await formRef.value?.validate().catch(() => false); if (!valid) return
  saving.value = true; editorError.value = ''
  try {
    if (editorMode.value === 'create') {
      await api.post('/certificate/records/', { project: editing.project, level: 'batch', cert_type: editing.cert_type, is_required: editing.is_required, file_path: editing.file_path, file_name: editing.file_name, ...metadataPayload() })
    } else if (editorMode.value === 'revise') {
      await api.patch(`/certificate/records/${editing.id}/`, metadataPayload())
    } else {
      const action = editorMode.value === 're_upload' ? 're-upload' : 'upload'
      await api.post(`/certificate/records/${editing.id}/${action}/`, { file_path: editing.file_path, file_name: editing.file_name, ...metadataPayload() })
    }
    editorDirty.value = false; editorVisible.value = false; ElMessage.success(editorMode.value === 're_upload' ? '补件已上传，请重新提交审核' : '资料已保存'); await loadPage()
  } catch (error) { editorError.value = certificateActionErrorMessage(error, '资料保存失败，请检查表单。') }
  finally { saving.value = false }
}
const submitRecord = async (row) => {
  try {
    await ElMessageBox.confirm(`确认提交「${row.cert_type_label}」审核？`, '提交审核', { type: 'warning' })
    actionId.value = row.id; await api.post(`/certificate/records/${row.id}/submit/`); ElMessage.success('已提交审核'); await loadPage()
  } catch (error) { if (error !== 'cancel' && error !== 'close') ElMessage.error(certificateActionErrorMessage(error, '提交失败。')) }
  finally { actionId.value = null }
}
const openFile = (row) => row.file_url && window.open(row.file_url, '_blank', 'noopener,noreferrer')
const openWorkbench = async (row) => { workbenchVisible.value = true; await loadWorkbench(row.id) }
const loadWorkbench = async (id) => {
  workbenchId.value = id; workbenchLoading.value = true; workbenchError.value = ''
  try { const { data } = await api.get(`/certificate/records/${id}/workbench/`); workbench.value = data }
  catch (error) { workbench.value = null; workbenchError.value = apiErrorMessage(error, '单证工作台加载失败。') }
  finally { workbenchLoading.value = false }
}
const editFromWorkbench = (mode) => { const row = workbench.value.record; workbenchVisible.value = false; openEditor(row, mode) }
const submitFromWorkbench = async () => { const row = workbench.value.record; workbenchVisible.value = false; await submitRecord(row) }
const goWorkbenchReview = () => router.push({ path: '/document/review', query: { project: String(workbench.value.record.project), status: 'pending', focus: String(workbench.value.record.id), page_size: '20' } })
const goWorkbenchArchive = () => router.push({ path: '/document/archive', query: { project: String(workbench.value.record.project), status: 'approved', focus: String(workbench.value.record.id), page_size: '20' } })
const downstreamEntries = computed(() => {
  if (!workbench.value) return []
  const sections = workbench.value.downstream
  const rows = []
  if (sections.funds?.available) rows.push({ key: 'funds', label: '资金申请', route: sections.funds.route, countLabel: `${sections.funds.count} 笔` })
  if (sections.transport?.available) rows.push({ key: 'transport', label: '运输与请车', route: sections.transport.route, countLabel: `${sections.transport.railway_plan_count ?? '-'} 计划 / ${sections.transport.vehicle_request_count ?? '-'} 请车` })
  if (sections.quality?.available) rows.push({ key: 'quality', label: '质检与报告', route: sections.quality.route, countLabel: `${sections.quality.request_count ?? '-'} 送检 / ${sections.quality.report_count ?? '-'} 报告` })
  if (sections.settlements?.available) rows.push({ key: 'settlements', label: '结算', route: sections.settlements.route, countLabel: `${sections.settlements.purchase_count ?? '-'} 采购 / ${sections.settlements.sales_count ?? '-'} 销售` })
  return rows
})
const formatDateTime = (value) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '-'
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.document-metrics{grid-template-columns:repeat(6,minmax(0,1fr));margin-bottom:14px}.filter-panel{display:grid;grid-template-columns:minmax(230px,1.5fr) minmax(190px,1fr) 150px 150px 120px 140px auto;gap:10px;padding:14px;box-shadow:none!important}.filter-actions{display:flex;gap:8px}.table-panel{margin-top:14px;padding:0;overflow:hidden}.pagination-row{display:flex;justify-content:flex-end;padding:14px 16px;border-top:1px solid var(--erp-border)}.cell-link{padding:0;border:0;background:none;color:var(--erp-primary);font:inherit;font-weight:700;cursor:pointer}.cell-secondary{margin-top:3px;color:var(--erp-text-muted);font-size:12px}.cell-tertiary{margin-top:2px;color:var(--erp-steel-500);font-size:11px}.danger-text{color:var(--erp-danger);font-weight:700}.warning-text{color:var(--erp-warning);font-weight:700}.error-panel{display:flex;align-items:center;justify-content:space-between;margin:12px 0}.editor-error{margin-top:0}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-date-editor){width:100%}.workbench-content{display:flex;flex-direction:column;gap:16px}.workbench-heading{display:flex;align-items:flex-start;justify-content:space-between;padding:4px 0}.workbench-heading h3{margin:0}.workbench-heading p{margin:6px 0 0;color:var(--erp-text-muted)}.workbench-section{padding-top:16px;border-top:1px solid var(--erp-border)}.workbench-section h4{margin:0 0 12px}.scope-note{color:var(--erp-text-muted);line-height:1.7}.context-actions{display:flex;flex-wrap:wrap;gap:8px}.workbench-section :deep(.el-timeline-item__content p){margin:5px 0;color:var(--erp-text-muted)}@media(max-width:1600px){.document-metrics{grid-template-columns:repeat(3,minmax(0,1fr))}.filter-panel{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:1180px){.filter-panel{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
