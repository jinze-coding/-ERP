<template>
  <div class="project-timeline-page">
    <PageHeader
      eyebrow="AUDIT TIMELINE"
      :title="`${project.project_no || ''} 统一时间轴`"
      description="按源业务事实倒序展示状态、异常、资金、铁路、运输、称重、质检和结算事件。"
    >
      <el-button @click="router.push(`/project/${projectId}/workbench`)">返回工作台</el-button>
      <el-button type="primary" @click="load">刷新</el-button>
    </PageHeader>
    <section class="erp-panel timeline-panel" v-loading="loading">
      <el-timeline v-if="events.length">
        <el-timeline-item
          v-for="item in events"
          :key="`${item.source_type}-${item.source_id}-${item.happened_at}`"
          :timestamp="formatDateTime(item.happened_at)"
          placement="top"
          :type="sourceType(item.source_type)"
        >
          <article class="event-card">
            <div><el-tag size="small" effect="plain">{{ sourceLabel(item.source_type) }}</el-tag><strong>{{ item.title }}</strong></div>
            <p>{{ item.summary || '—' }}</p>
            <footer><span>{{ item.operator ? `操作人：${item.operator}` : '系统事实' }}</span><el-button v-if="item.route" link type="primary" @click="router.push(item.route)">查看来源</el-button></footer>
          </article>
        </el-timeline-item>
      </el-timeline>
      <div v-else-if="!loading" class="empty-state">暂无可展示事件。</div>
      <el-pagination
        v-model:current-page="pagination.page"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        layout="total, prev, pager, next"
        background
        @current-change="load"
      />
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.id)
const project = reactive({})
const events = ref([])
const loading = ref(false)
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })
const load = async () => {
  loading.value = true
  try {
    const [projectResponse, timelineResponse] = await Promise.all([
      api.get(`/project/projects/${projectId.value}/`),
      api.get(`/project/projects/${projectId.value}/timeline/`, { params: { page: pagination.page, page_size: pagination.pageSize } }),
    ])
    Object.assign(project, projectResponse.data)
    events.value = timelineResponse.data.results || timelineResponse.data
    pagination.total = timelineResponse.data.count ?? events.value.length
  } catch (error) { ElMessage.error(error.response?.data?.detail || '统一时间轴加载失败') }
  finally { loading.value = false }
}
const labels = {
  project_status: '批次状态', project_exception: '批次异常', payment_record: '付款', receivable_record: '收款',
  railway_plan: '铁路', transport_task: '汽车运输', weighing_record: '称重', inspection_request: '送检',
  quality_report: '质检报告', purchase_settlement: '采购结算', sales_settlement: '销售结算',
}
const sourceLabel = (value) => labels[value] || value
const sourceType = (value) => value === 'project_exception' ? 'danger' : value.includes('settlement') ? 'success' : value.includes('payment') || value.includes('receivable') ? 'warning' : 'primary'
const formatDateTime = (value) => value ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'medium' }).format(new Date(value)) : '—'
onMounted(load)
</script>

<style scoped>
.project-timeline-page { width: 100%; max-width: 1500px; margin: 0 auto; }
.timeline-panel { min-height: 420px; }
.event-card { padding: 12px 14px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.event-card > div { display: flex; align-items: center; gap: 10px; }
.event-card strong { color: var(--erp-navy-900); }
.event-card p { margin: 9px 0; color: var(--erp-text-secondary); font-size: 13px; }
.event-card footer { display: flex; align-items: center; justify-content: space-between; color: var(--erp-text-muted); font-size: 12px; }
.timeline-panel :deep(.el-pagination) { justify-content: flex-end; margin-top: 18px; }
.empty-state { padding: 42px; text-align: center; color: var(--erp-text-muted); }
</style>
