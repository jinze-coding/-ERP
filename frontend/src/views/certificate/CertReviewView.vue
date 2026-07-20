<template>
  <div class="standard-page">
    <PageHeader eyebrow="DOCUMENT REVIEW" title="审核与补件" description="在同一队列中完成文件核对、通过或驳回，并将补件任务精确送回资料台账。" />
    <DocumentSubnav />

    <section class="metric-grid review-metrics">
      <MetricCard label="待审核" :value="summary.pending" tone="warning" hint="可执行通过或驳回" />
      <MetricCard label="驳回待补" :value="summary.rejected" tone="danger" hint="上传人需修正后重提" />
      <MetricCard label="已通过/归档" :value="summary.approved_or_archived" tone="success" hint="已完成流程审核" />
      <MetricCard label="已过期" :value="summary.expired" tone="danger" hint="效期提醒，需另行核对" />
    </section>

    <section class="erp-panel queue-panel">
      <el-tabs v-model="queue" @tab-change="changeQueue">
        <el-tab-pane label="待审核" name="pending" />
        <el-tab-pane label="驳回待补" name="rejected" />
        <el-tab-pane label="最近已审" name="reviewed" />
      </el-tabs>
      <div class="review-filters">
        <el-input v-model="filters.search" clearable placeholder="批次/编号/机构/文件名" @keyup.enter="applyFilters(true)" />
        <el-select v-model="filters.project" clearable filterable placeholder="全部批次"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select>
        <el-select v-model="filters.certType" clearable placeholder="全部类型"><el-option v-for="item in certificateTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select>
        <el-button type="primary" @click="applyFilters(true)">查询</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </section>

    <section v-if="errorMessage" class="error-panel"><span>{{ errorMessage }}</span><el-button link type="danger" @click="loadData">重试</el-button></section>
    <section class="erp-panel table-panel">
      <el-table :data="records" stripe row-key="id" v-loading="loading">
        <el-table-column label="批次" min-width="190" fixed="left"><template #default="{ row }"><strong>{{ row.project_no }}</strong><div class="cell-secondary">{{ row.project_name }}</div></template></el-table-column>
        <el-table-column label="类型" width="150"><template #default="{ row }">{{ row.cert_type_label }}<div class="cell-secondary">{{ row.is_required ? '必传' : '选填' }}</div></template></el-table-column>
        <el-table-column label="资料编号" min-width="150" prop="certificate_no" />
        <el-table-column label="出具机构" min-width="160" prop="issuer" show-overflow-tooltip />
        <el-table-column label="当前文件" min-width="180"><template #default="{ row }"><el-button v-if="row.file_url" link type="primary" @click="openFile(row)">{{ row.file_name || '预览/下载' }}</el-button><span v-else class="danger-text">无文件</span></template></el-table-column>
        <el-table-column label="效期至" width="125"><template #default="{ row }"><span :class="{ 'danger-text': row.is_expired, 'warning-text': row.is_expiring }">{{ row.expire_date || '长期/未填' }}</span></template></el-table-column>
        <el-table-column label="状态" width="120"><template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label" /></template></el-table-column>
        <el-table-column label="审核结果" min-width="180"><template #default="{ row }"><span>{{ row.reviewer || '-' }}</span><div class="cell-secondary">{{ row.review_remark || '无备注' }}</div></template></el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row)">详情</el-button>
            <el-button v-if="canAction(row, 'approve')" link type="success" @click="openReview(row, 'approve')">通过</el-button>
            <el-button v-if="canAction(row, 'reject')" link type="danger" @click="openReview(row, 'reject')">驳回</el-button>
            <el-button v-if="canAction(row, 're_upload')" link type="warning" @click="goReupload(row)">去补件</el-button>
          </template>
        </el-table-column>
        <template #empty><div class="empty-state">当前队列没有待处理资料</div></template>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="filters.page" v-model:page-size="filters.pageSize" :total="total" :page-sizes="[20,50,100]" layout="total, sizes, prev, pager, next, jumper" @current-change="applyFilters(false)" @size-change="handlePageSize" /></div>
    </section>

    <el-dialog v-model="reviewVisible" :title="reviewMode === 'approve' ? '确认审核通过' : '驳回并发起补件'" width="500px">
      <el-alert v-if="reviewMode === 'reject'" type="warning" :closable="false" title="驳回后，上传人需重新上传文件并再次提交。" />
      <el-descriptions :column="1" border class="dialog-summary">
        <el-descriptions-item label="批次">{{ reviewTarget?.project_no }}</el-descriptions-item>
        <el-descriptions-item label="资料">{{ reviewTarget?.cert_type_label }} · {{ reviewTarget?.certificate_no || '未填编号' }}</el-descriptions-item>
      </el-descriptions>
      <el-form label-position="top">
        <el-form-item :label="reviewMode === 'reject' ? '驳回原因（必填）' : '审核备注（可选）'" :error="reviewError">
          <el-input v-model="reviewRemark" type="textarea" :rows="4" :placeholder="reviewMode === 'reject' ? '说明需补正的内容' : '记录核对结论'" />
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="reviewVisible = false">取消</el-button><el-button :type="reviewMode === 'approve' ? 'success' : 'danger'" :loading="saving" @click="submitReview">{{ reviewMode === 'approve' ? '确认通过' : '确认驳回' }}</el-button></template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="单证审核详情" size="min(680px, 92vw)">
      <div v-if="detail" class="detail-content">
        <el-alert type="info" :closable="false" title="当前记录只直接关联批次，层级字段不是合同/车次外键。" />
        <el-descriptions :column="2" border>
          <el-descriptions-item label="批次">{{ detail.project_no }}</el-descriptions-item><el-descriptions-item label="类型">{{ detail.cert_type_label }}</el-descriptions-item>
          <el-descriptions-item label="资料编号">{{ detail.certificate_no || '-' }}</el-descriptions-item><el-descriptions-item label="出具机构">{{ detail.issuer || '-' }}</el-descriptions-item>
          <el-descriptions-item label="出具日期">{{ detail.issue_date || '-' }}</el-descriptions-item><el-descriptions-item label="到期日期">{{ detail.expire_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="文件" :span="2"><el-button v-if="detail.file_url" link type="primary" @click="openFile(detail)">{{ detail.file_name || '查看文件' }}</el-button><span v-else>-</span></el-descriptions-item>
        </el-descriptions>
        <el-timeline v-if="detail.history?.length"><el-timeline-item v-for="(item,index) in [...detail.history].reverse()" :key="index" :timestamp="formatDateTime(item.time)"><strong>{{ item.action }}</strong> · {{ item.operator || '系统' }}<p>{{ item.remark || '无备注' }}</p></el-timeline-item></el-timeline>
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
import {
  buildCertificateQuery, certificateActionErrorMessage, certificateTypeOptions,
  readCertificateQuery,
} from '@/config/certificate'
import DocumentSubnav from '@/components/DocumentSubnav.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const filters = reactive(readCertificateQuery(route.query))
const queue = ref('pending'), records = ref([]), projects = ref([]), total = ref(0), loading = ref(false), errorMessage = ref('')
const summary = reactive({ pending: 0, rejected: 0, approved_or_archived: 0, expired: 0 })
const reviewVisible = ref(false), reviewTarget = ref(null), reviewMode = ref('approve'), reviewRemark = ref(''), reviewError = ref(''), saving = ref(false)
const detailVisible = ref(false), detail = ref(null)

const queueStatus = () => queue.value === 'reviewed' ? 'approved,archived' : queue.value
const requestParams = (includeStatus = true) => {
  const params = buildCertificateQuery(filters); delete params.focus; delete params.expiry
  params.status = includeStatus ? queueStatus() : undefined
  if (!includeStatus) { delete params.status; delete params.page; delete params.page_size }
  return params
}
const loadOptions = async () => {
  try { projects.value = await fetchAllPages(api, '/certificate/records/project-options/', { params: { page_size: 100 } }) }
  catch (error) { errorMessage.value = apiErrorMessage(error, '批次选项加载失败。') }
}
const loadData = async () => {
  loading.value = true; errorMessage.value = ''
  try {
    const [listResponse, summaryResponse] = await Promise.all([
      api.get('/certificate/records/', { params: requestParams(true) }),
      api.get('/certificate/records/summary/', { params: requestParams(false) }),
    ])
    records.value = listResponse.data.results || listResponse.data; total.value = listResponse.data.count ?? records.value.length; Object.assign(summary, summaryResponse.data)
    const focus = Number(filters.focus); if (focus && records.value.some((item) => item.id === focus)) await openDetail(records.value.find((item) => item.id === focus))
  } catch (error) { records.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '审核队列加载失败。') }
  finally { loading.value = false }
}
const routeSignature = computed(() => JSON.stringify(route.query))
watch(routeSignature, async () => {
  Object.assign(filters, readCertificateQuery(route.query)); queue.value = ['pending','rejected'].includes(filters.status) ? filters.status : filters.status === 'approved,archived' ? 'reviewed' : 'pending'; await loadData()
}, { immediate: true })
loadOptions()

const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; filters.status = queueStatus(); await router.push({ path: '/document/review', query: buildCertificateQuery(filters) }) }
const changeQueue = () => applyFilters(true)
const resetFilters = () => { Object.assign(filters, readCertificateQuery({ status: queueStatus(), page_size: '20' })); applyFilters(true) }
const handlePageSize = () => { filters.page = 1; applyFilters(false) }
const canAction = (row, action) => row.allowed_actions?.includes(action) && (action === 're_upload' ? session.hasPerm('certificate.add_certificaterecord') : session.hasPerm('certificate.change_certificaterecord'))
const openFile = (row) => row.file_url && window.open(row.file_url, '_blank', 'noopener,noreferrer')
const openReview = (row, mode) => { reviewTarget.value = row; reviewMode.value = mode; reviewRemark.value = ''; reviewError.value = ''; reviewVisible.value = true }
const submitReview = async () => {
  if (reviewMode.value === 'reject' && !reviewRemark.value.trim()) { reviewError.value = '请填写驳回原因'; return }
  saving.value = true; reviewError.value = ''
  try {
    const payload = reviewMode.value === 'reject' ? { reason: reviewRemark.value.trim() } : { remark: reviewRemark.value.trim() }
    await api.post(`/certificate/records/${reviewTarget.value.id}/${reviewMode.value}/`, payload)
    reviewVisible.value = false; ElMessage.success(reviewMode.value === 'approve' ? '审核通过' : '已驳回并转入补件'); await loadData()
  } catch (error) { reviewError.value = certificateActionErrorMessage(error, '审核操作失败。') }
  finally { saving.value = false }
}
const openDetail = async (row) => { detailVisible.value = true; try { const { data } = await api.get(`/certificate/records/${row.id}/`); detail.value = data } catch (error) { ElMessage.error(apiErrorMessage(error, '详情加载失败。')) } }
const goReupload = (row) => router.push({ path: '/document/upload', query: { project: String(row.project), status: 'rejected', focus: String(row.id), page_size: '20' } })
const formatDateTime = (value) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '-'
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.review-metrics{margin-bottom:14px}.queue-panel{padding:0 16px 14px}.review-filters{display:grid;grid-template-columns:minmax(240px,1fr) minmax(200px,1fr) 160px auto auto;gap:10px}.table-panel{margin-top:14px;padding:0;overflow:hidden}.pagination-row{display:flex;justify-content:flex-end;padding:14px 16px;border-top:1px solid var(--erp-border)}.cell-secondary{margin-top:4px;color:var(--erp-text-muted);font-size:12px}.danger-text{color:var(--erp-danger);font-weight:700}.warning-text{color:var(--erp-warning);font-weight:700}.error-panel{display:flex;justify-content:space-between;align-items:center;margin:12px 0}.dialog-summary{margin:14px 0}.detail-content{display:flex;flex-direction:column;gap:18px}.detail-content :deep(.el-timeline-item__content p){margin:5px 0;color:var(--erp-text-muted)}@media(max-width:1180px){.review-filters{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
