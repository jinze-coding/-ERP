<template>
  <div class="standard-page">
    <PageHeader eyebrow="DOCUMENT CHECKLIST" title="缺档与效期检查" description="按当前启用的批次级必传模板，对照每个批次同类型的最新单证记录。" />
    <DocumentSubnav />

    <el-alert type="warning" :closable="false" show-icon class="scope-alert">
      <template #title>当前清单是“实时模板对照提醒”，不是合同/批次启动时的规则快照，也不直接构成付款或请车强阻断。</template>
      {{ scope.description || 'D11 未确认前，结果仅用于人工核对和补件导航。' }}
    </el-alert>

    <section class="metric-grid missing-metrics">
      <MetricCard label="检查批次" :value="summary.projects" hint="当前筛选范围" />
      <MetricCard label="必传类型" :value="summary.required_types" hint="当前启用批次级模板" />
      <MetricCard label="待人工核对批次" :value="summary.attention_projects" tone="warning" hint="包含缺失、未通过或过期" />
      <MetricCard label="待处理项" :value="summary.attention_items" tone="danger" hint="按每类最新记录计算" />
      <MetricCard label="对照完整批次" :value="summary.complete_projects" tone="success" hint="只表示当前模板口径" />
      <MetricCard label="已过期记录" :value="recordSummary.expired" tone="danger" hint="批次范围内全部记录" />
    </section>

    <section class="erp-panel filter-panel">
      <el-input v-model="filters.search" clearable placeholder="搜索批次、批次名称或交易链" @keyup.enter="applyFilters(true)" />
      <el-select v-model="filters.project" clearable filterable placeholder="全部批次"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select>
      <el-select v-model="projectStatus" clearable placeholder="全部批次状态"><el-option v-for="item in projectStatusOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select>
      <el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button>
    </section>

    <section v-if="errorMessage" class="error-panel"><span>{{ errorMessage }}</span><el-button link type="danger" @click="loadData">重试</el-button></section>
    <section class="erp-panel table-panel">
      <el-table :data="rows" stripe row-key="id" v-loading="loading">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="checklist-items">
              <article v-for="item in row.items" :key="item.cert_type" class="checklist-item" :class="`is-${item.state}`">
                <div><strong>{{ item.cert_type_label }}</strong><StatusTag :value="item.state" :label="itemStateLabel(item.state)" /></div>
                <p v-if="item.record">{{ item.record.certificate_no || '未填编号' }} · {{ item.record.file_name || '无文件名' }}</p>
                <p v-else>当前批次未建立该类资料记录</p>
                <el-button v-if="item.state !== 'approved' && item.state !== 'archived'" link type="primary" @click="handleItem(row, item)">{{ item.record ? '去处理' : '建立并上传' }}</el-button>
              </article>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="批次/交易链" min-width="230" fixed="left"><template #default="{ row }"><strong>{{ row.project_no }}</strong><div class="cell-secondary">{{ row.project_name }}</div><div v-if="row.trade_chain_no" class="cell-secondary">交易链 {{ row.trade_chain_no }}</div></template></el-table-column>
        <el-table-column label="批次状态" width="130"><template #default="{ row }"><StatusTag :value="row.project_status" :label="row.project_status_label" /></template></el-table-column>
        <el-table-column label="当前对照" min-width="230"><template #default="{ row }"><el-progress v-if="row.completion_rate !== null" :percentage="Number(row.completion_rate)" :status="row.attention_count ? 'warning' : 'success'" /><span v-else class="cell-secondary">未配置启用的批次级必传模板</span></template></el-table-column>
        <el-table-column label="已通过/当前有效" width="160" align="center"><template #default="{ row }">{{ row.reviewed_count }} / {{ row.valid_count }}</template></el-table-column>
        <el-table-column label="待处理" width="110" align="center"><template #default="{ row }"><el-tag :type="row.attention_count ? 'danger' : 'success'">{{ row.attention_count }}</el-tag></template></el-table-column>
        <el-table-column label="口径" width="130"><template #default="{ row }"><StatusTag :value="row.state" :label="row.state === 'complete' ? '当前对照完整' : row.state === 'no_template' ? '待配置模板' : '待人工核对'" /></template></el-table-column>
        <el-table-column label="操作" width="180" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="router.push(`/project/${row.id}/workbench`)">批次工作台</el-button><el-button v-if="canCreate" link @click="createForProject(row)">上传</el-button></template></el-table-column>
        <template #empty><div class="empty-state">当前条件下没有可检查的批次</div></template>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="filters.page" v-model:page-size="filters.pageSize" :total="total" :page-sizes="[20,50,100]" layout="total, sizes, prev, pager, next, jumper" @current-change="applyFilters(false)" @size-change="handlePageSize" /></div>
    </section>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
import { useSessionStore } from '@/stores/session'
import { buildCertificateQuery, readCertificateQuery } from '@/config/certificate'
import DocumentSubnav from '@/components/DocumentSubnav.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const filters = reactive(readCertificateQuery(route.query)), projectStatus = ref(String(route.query.project_status || ''))
const rows = ref([]), total = ref(0), projects = ref([]), loading = ref(false), errorMessage = ref('')
const summary = reactive({ projects: 0, required_types: 0, complete_projects: 0, attention_projects: 0, attention_items: 0 })
const recordSummary = reactive({ expired: 0 }), scope = reactive({ description: '' })
const canCreate = computed(() => session.hasPerm('certificate.add_certificaterecord'))
const projectStatusOptions = [
  { value: 'draft', label: '草稿' }, { value: 'pending_doc', label: '单证准备' }, { value: 'pending_approval', label: '待批次审批' },
  { value: 'approved', label: '已批准' }, { value: 'in_transit', label: '运输中' }, { value: 'pending_settlement', label: '待结算' }, { value: 'archived', label: '已归档' },
]
const queryParams = () => ({ search: filters.search || undefined, project: filters.project || undefined, project_status: projectStatus.value || undefined, page: filters.page, page_size: filters.pageSize })
const loadOptions = async () => { try { projects.value = await fetchAllPages(api, '/certificate/records/project-options/', { params: { page_size: 100 } }) } catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') } }
const loadData = async () => {
  loading.value = true; errorMessage.value = ''
  try {
    const [checkResponse, recordResponse] = await Promise.all([
      api.get('/certificate/records/checklist/', { params: queryParams() }),
      api.get('/certificate/records/summary/', { params: { search: filters.search || undefined, project: filters.project || undefined } }),
    ])
    rows.value = checkResponse.data.results || []; total.value = checkResponse.data.count ?? rows.value.length
    Object.assign(summary, checkResponse.data.summary || {}); Object.assign(scope, checkResponse.data.scope || {}); Object.assign(recordSummary, recordResponse.data)
  } catch (error) { rows.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '缺档检查加载失败，不能将失败结果视为无缺失。') }
  finally { loading.value = false }
}
const routeSignature = computed(() => JSON.stringify(route.query))
watch(routeSignature, async () => { Object.assign(filters, readCertificateQuery(route.query)); projectStatus.value = String(route.query.project_status || ''); await loadData() }, { immediate: true })
loadOptions()
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; const query = buildCertificateQuery(filters); delete query.status; delete query.cert_type; delete query.is_required; delete query.expiry; delete query.focus; if (projectStatus.value) query.project_status = projectStatus.value; await router.push({ path: '/document/missing', query }) }
const resetFilters = () => { Object.assign(filters, readCertificateQuery({ page_size: '20' })); projectStatus.value = ''; applyFilters(true) }
const handlePageSize = () => { filters.page = 1; applyFilters(false) }
const itemStateLabel = (state) => ({ missing: '缺失', expired: '已过期', not_uploaded: '未上传', uploaded: '待提交', pending: '待审核', rejected: '已驳回', approved: '已通过', archived: '已归档' }[state] || state)
const handleItem = (project, item) => {
  if (item.record) router.push({ path: '/document/upload', query: { project: String(project.id), cert_type: item.cert_type, status: item.record.status, focus: String(item.record.id), page_size: '20' } })
  else router.push({ path: '/document/upload', query: { project: String(project.id), cert_type: item.cert_type, create: '1', page_size: '20' } })
}
const createForProject = (project) => router.push({ path: '/document/upload', query: { project: String(project.id), create: '1', page_size: '20' } })
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.scope-alert{margin-bottom:14px}.missing-metrics{grid-template-columns:repeat(6,minmax(0,1fr));margin-bottom:14px}.filter-panel{display:grid;grid-template-columns:minmax(260px,1fr) minmax(210px,1fr) 180px auto auto;gap:10px;padding:14px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.pagination-row{display:flex;justify-content:flex-end;padding:14px 16px;border-top:1px solid var(--erp-border)}.cell-secondary{margin-top:4px;color:var(--erp-text-muted);font-size:12px}.error-panel{display:flex;justify-content:space-between;align-items:center;margin:12px 0}.checklist-items{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;padding:14px 26px}.checklist-item{padding:13px;border:1px solid var(--erp-border);border-left:4px solid var(--erp-warning);border-radius:var(--erp-radius);background:var(--erp-surface-soft)}.checklist-item.is-approved,.checklist-item.is-archived{border-left-color:var(--erp-success)}.checklist-item.is-rejected,.checklist-item.is-expired,.checklist-item.is-missing{border-left-color:var(--erp-danger)}.checklist-item>div{display:flex;justify-content:space-between;align-items:center;gap:8px}.checklist-item p{margin:9px 0 2px;color:var(--erp-text-muted);font-size:12px}@media(max-width:1500px){.missing-metrics{grid-template-columns:repeat(3,minmax(0,1fr))}.checklist-items{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:1180px){.filter-panel{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
