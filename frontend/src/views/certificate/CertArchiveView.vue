<template>
  <div class="standard-page">
    <PageHeader eyebrow="DOCUMENT ARCHIVE" title="归档与效期收尾" description="将审核通过的资料完成归档，同时监控即将到期和已过期记录；归档后仍视为流程已通过。" />
    <DocumentSubnav />

    <section class="metric-grid archive-metrics">
      <MetricCard label="待归档" :value="summary.by_status?.approved || 0" tone="warning" hint="已审核通过" />
      <MetricCard label="已归档" :value="summary.by_status?.archived || 0" tone="success" hint="流程已收尾" />
      <MetricCard label="30天内到期" :value="summary.expiring" tone="warning" hint="建议提前核对" />
      <MetricCard label="已过期" :value="summary.expired" tone="danger" hint="需更新或人工确认" />
    </section>

    <section class="erp-panel archive-panel">
      <el-tabs v-model="queue" @tab-change="changeQueue">
        <el-tab-pane label="待归档" name="pending_archive" /><el-tab-pane label="已归档" name="archived" />
        <el-tab-pane label="即将到期" name="expiring" /><el-tab-pane label="已过期" name="expired" />
      </el-tabs>
      <div class="archive-filters">
        <el-input v-model="filters.search" clearable placeholder="批次/编号/机构/归档位置" @keyup.enter="applyFilters(true)" />
        <el-select v-model="filters.project" clearable filterable placeholder="全部批次"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select>
        <el-select v-model="filters.certType" clearable placeholder="全部类型"><el-option v-for="item in certificateTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select>
        <el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button>
      </div>
    </section>

    <section v-if="errorMessage" class="error-panel"><span>{{ errorMessage }}</span><el-button link type="danger" @click="loadData">重试</el-button></section>
    <section class="erp-panel table-panel">
      <el-table :data="records" stripe row-key="id" v-loading="loading">
        <el-table-column label="批次" min-width="210" fixed="left"><template #default="{ row }"><strong>{{ row.project_no }}</strong><div class="cell-secondary">{{ row.project_name }}</div></template></el-table-column>
        <el-table-column label="资料类型" width="150"><template #default="{ row }">{{ row.cert_type_label }}<div class="cell-secondary">{{ row.is_required ? '必传' : '选填' }}</div></template></el-table-column>
        <el-table-column label="资料编号" min-width="160" prop="certificate_no" />
        <el-table-column label="文件" min-width="170"><template #default="{ row }"><el-button v-if="row.file_url" link type="primary" @click="openFile(row)">{{ row.file_name || '查看文件' }}</el-button><span v-else>-</span></template></el-table-column>
        <el-table-column label="效期至" width="125"><template #default="{ row }"><span :class="{ 'danger-text': row.is_expired, 'warning-text': row.is_expiring }">{{ row.expire_date || '长期/未填' }}</span></template></el-table-column>
        <el-table-column label="审核" min-width="170"><template #default="{ row }"><span>{{ row.reviewer || '-' }}</span><div class="cell-secondary">{{ formatDateTime(row.reviewed_at) }}</div></template></el-table-column>
        <el-table-column label="归档信息" min-width="190"><template #default="{ row }"><span>{{ row.archive_location || '尚未填写归档位置' }}</span><div class="cell-secondary">{{ formatDateTime(row.archived_at) }}</div></template></el-table-column>
        <el-table-column label="状态" width="115"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label" /></template></el-table-column>
        <el-table-column label="操作" width="180" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="openDetail(row)">详情</el-button><el-button v-if="canArchive(row)" link type="success" @click="openArchive(row)">归档</el-button></template></el-table-column>
        <template #empty><div class="empty-state">当前队列没有资料</div></template>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="filters.page" v-model:page-size="filters.pageSize" :total="total" :page-sizes="[20,50,100]" layout="total, sizes, prev, pager, next, jumper" @current-change="applyFilters(false)" @size-change="handlePageSize" /></div>
    </section>

    <el-dialog v-model="archiveVisible" title="确认单证归档" width="500px">
      <el-alert type="info" :closable="false" title="归档后记录不可再普通修改，但仍作为已审核资料参与下游现有规则检查。" />
      <el-descriptions :column="1" border class="dialog-summary"><el-descriptions-item label="批次">{{ archiveTarget?.project_no }}</el-descriptions-item><el-descriptions-item label="资料">{{ archiveTarget?.cert_type_label }} · {{ archiveTarget?.certificate_no || '未填编号' }}</el-descriptions-item></el-descriptions>
      <el-form label-position="top"><el-form-item label="归档位置（可选）" :error="archiveError"><el-input v-model="archiveLocation" placeholder="例：电子档案/报关/2026 或 A区-03-05" /></el-form-item></el-form>
      <template #footer><el-button @click="archiveVisible = false">取消</el-button><el-button type="primary" :loading="saving" @click="submitArchive">确认归档</el-button></template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="归档详情" size="min(680px, 92vw)">
      <div v-if="detail" class="detail-content">
        <el-alert v-if="detail.record.is_expired" type="error" :closable="false" title="该资料已过期，请核对是否需新建更新记录。" />
        <el-descriptions :column="2" border>
          <el-descriptions-item label="批次">{{ detail.project.project_no }}</el-descriptions-item><el-descriptions-item label="类型">{{ detail.record.cert_type_label }}</el-descriptions-item>
          <el-descriptions-item label="资料编号">{{ detail.record.certificate_no || '-' }}</el-descriptions-item><el-descriptions-item label="状态">{{ detail.record.status_label }}</el-descriptions-item>
          <el-descriptions-item label="归档位置">{{ detail.record.archive_location || '-' }}</el-descriptions-item><el-descriptions-item label="归档时间">{{ formatDateTime(detail.record.archived_at) }}</el-descriptions-item>
          <el-descriptions-item label="文件" :span="2"><el-button v-if="detail.record.file_url" link type="primary" @click="openFile(detail.record)">{{ detail.record.file_name || '查看文件' }}</el-button><span v-else>-</span></el-descriptions-item>
        </el-descriptions>
        <el-timeline v-if="detail.record.history?.length"><el-timeline-item v-for="(item,index) in [...detail.record.history].reverse()" :key="index" :timestamp="formatDateTime(item.time)"><strong>{{ item.action }}</strong> · {{ item.operator || '系统' }}<p>{{ item.remark || '无备注' }}</p></el-timeline-item></el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
import { useSessionStore } from '@/stores/session'
import { buildCertificateQuery, certificateActionErrorMessage, certificateTypeOptions, readCertificateQuery } from '@/config/certificate'
import DocumentSubnav from '@/components/DocumentSubnav.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const filters = reactive(readCertificateQuery(route.query)), queue = ref('pending_archive')
const records = ref([]), projects = ref([]), total = ref(0), loading = ref(false), errorMessage = ref('')
const summary = reactive({ by_status: {}, expiring: 0, expired: 0 })
const archiveVisible = ref(false), archiveTarget = ref(null), archiveLocation = ref(''), archiveError = ref(''), saving = ref(false)
const detailVisible = ref(false), detail = ref(null)
let openedFocus = null

const applyQueue = () => {
  if (queue.value === 'pending_archive') { filters.status = 'approved'; filters.expiry = '' }
  else if (queue.value === 'archived') { filters.status = 'archived'; filters.expiry = '' }
  else { filters.status = 'ready'; filters.expiry = queue.value }
}
const params = (includeStatus = true) => {
  const result = buildCertificateQuery(filters); delete result.focus
  if (result.expiry === 'expired') result.expired = 'true'
  if (result.expiry === 'expiring') result.expiring_days = '30'
  delete result.expiry
  if (!includeStatus) { delete result.status; delete result.page; delete result.page_size }
  return result
}
const loadOptions = async () => { try { projects.value = await fetchAllPages(api, '/certificate/records/project-options/', { params: { page_size: 100 } }) } catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') } }
const loadData = async () => {
  loading.value = true; errorMessage.value = ''
  try {
    const [listResponse, summaryResponse] = await Promise.all([api.get('/certificate/records/', { params: params(true) }), api.get('/certificate/records/summary/', { params: params(false) })])
    records.value = listResponse.data.results || listResponse.data; total.value = listResponse.data.count ?? records.value.length; Object.assign(summary, summaryResponse.data)
    if (filters.focus && filters.focus !== openedFocus) { openedFocus = filters.focus; await openDetail({ id: filters.focus }) }
  } catch (error) { records.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '归档台账加载失败。') }
  finally { loading.value = false }
}
const routeSignature = computed(() => JSON.stringify(route.query))
watch(routeSignature, async () => {
  Object.assign(filters, readCertificateQuery(route.query))
  queue.value = filters.expiry === 'expired' ? 'expired' : filters.expiry === 'expiring' ? 'expiring' : filters.status === 'archived' ? 'archived' : 'pending_archive'
  applyQueue(); await loadData()
}, { immediate: true })
loadOptions()
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; applyQueue(); await router.push({ path: '/document/archive', query: buildCertificateQuery(filters) }) }
const changeQueue = () => applyFilters(true)
const resetFilters = () => { Object.assign(filters, readCertificateQuery({ page_size: '20' })); applyQueue(); applyFilters(true) }
const handlePageSize = () => { filters.page = 1; applyFilters(false) }
const canArchive = (row) => session.hasPerm('certificate.change_certificaterecord') && row.allowed_actions?.includes('archive')
const openFile = (row) => row.file_url && window.open(row.file_url, '_blank', 'noopener,noreferrer')
const openArchive = (row) => { archiveTarget.value = row; archiveLocation.value = row.archive_location || ''; archiveError.value = ''; archiveVisible.value = true }
const submitArchive = async () => {
  saving.value = true; archiveError.value = ''
  try { await api.post(`/certificate/records/${archiveTarget.value.id}/archive/`, { archive_location: archiveLocation.value.trim() }); archiveVisible.value = false; ElMessage.success('归档完成'); await loadData() }
  catch (error) { archiveError.value = certificateActionErrorMessage(error, '归档失败。') }
  finally { saving.value = false }
}
const openDetail = async (row) => { detailVisible.value = true; try { const { data } = await api.get(`/certificate/records/${row.id}/workbench/`); detail.value = data } catch (error) { ElMessage.error(apiErrorMessage(error, '详情加载失败。')) } }
const formatDateTime = (value) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '-'
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.archive-metrics{margin-bottom:14px}.archive-panel{padding:0 16px 14px}.archive-filters{display:grid;grid-template-columns:minmax(250px,1fr) minmax(210px,1fr) 170px auto auto;gap:10px}.table-panel{margin-top:14px;padding:0;overflow:hidden}.pagination-row{display:flex;justify-content:flex-end;padding:14px 16px;border-top:1px solid var(--erp-border)}.cell-secondary{margin-top:4px;color:var(--erp-text-muted);font-size:12px}.danger-text{color:var(--erp-danger);font-weight:700}.warning-text{color:var(--erp-warning);font-weight:700}.error-panel{display:flex;justify-content:space-between;align-items:center;margin:12px 0}.dialog-summary{margin:14px 0}.detail-content{display:flex;flex-direction:column;gap:18px}.detail-content :deep(.el-timeline-item__content p){margin:5px 0;color:var(--erp-text-muted)}@media(max-width:1180px){.archive-filters{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
