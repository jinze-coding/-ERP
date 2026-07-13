<template>
  <div class="workbench-page">
    <PageHeader
      eyebrow="ROLE-BASED WORKSPACE"
      title="我的工作台"
      description="把需要你处理的批次、阻断项和下一步动作放在同一处；所有关键阶段仍由后端业务规则和权限控制。"
    >
      <el-button @click="loadSummary">刷新数据</el-button>
      <el-button type="primary" @click="$router.push('/project')">进入批次中心</el-button>
    </PageHeader>

    <div v-if="errorMessage" class="error-panel">
      {{ errorMessage }}
      <el-button link type="danger" @click="loadSummary">重新加载</el-button>
    </div>

    <el-skeleton v-if="loading" :rows="8" animated />
    <template v-else>
      <section class="metric-grid" aria-label="批次统计">
        <MetricCard label="当前批次" :value="summary.counts.total" hint="当前权限范围内最多显示100个" />
        <MetricCard label="执行中" :value="summary.counts.active" hint="尚未结算或归档" tone="success" />
        <MetricCard label="存在阻断" :value="summary.counts.blocked" hint="资料、资金、地点或异常待处理" tone="warning" />
        <MetricCard label="异常状态" :value="summary.counts.exception" hint="需优先关闭异常后继续流程" tone="danger" />
      </section>

      <section class="erp-panel workbench-toolbar">
        <div>
          <strong>批次任务队列</strong>
          <span>按阻断优先、最近更新时间排序</span>
        </div>
        <div class="toolbar-controls">
          <el-input v-model="keyword" clearable placeholder="搜索批次号或名称" />
          <el-segmented v-model="scope" :options="scopeOptions" />
        </div>
      </section>

      <section v-if="filteredItems.length" class="task-list">
        <article v-for="item in filteredItems" :key="item.id" class="batch-task" :class="{ 'has-blocker': item.blockers.length }">
          <div class="batch-task__identity">
            <div class="batch-task__eyebrow">{{ item.project_no }}</div>
            <h2>{{ item.project_name }}</h2>
            <div class="batch-task__meta">
              <StatusTag :value="item.status" :label="item.status_label" />
              <span>更新 {{ formatDateTime(item.updated_at) }}</span>
              <span v-if="item.plan_arrival_date">计划到站 {{ formatDate(item.plan_arrival_date) }}</span>
            </div>
          </div>

          <div class="batch-task__progress">
            <div><span>流程进度</span><strong>{{ item.progress }}%</strong></div>
            <el-progress :percentage="item.progress" :show-text="false" :stroke-width="7" />
          </div>

          <div class="batch-task__action">
            <span>下一步</span>
            <strong>{{ item.next_action.title }}</strong>
            <small>{{ item.next_action.hint }}</small>
          </div>

          <div class="batch-task__blockers">
            <template v-if="item.blockers.length">
              <div v-for="blocker in item.blockers.slice(0, 2)" :key="blocker.code" class="blocker-line">
                <span :class="`blocker-dot blocker-dot--${blocker.level}`" />{{ blocker.message }}
              </div>
              <small v-if="item.blockers.length > 2">另有 {{ item.blockers.length - 2 }} 项阻断</small>
            </template>
            <div v-else class="ready-line">当前无已识别阻断</div>
          </div>

          <el-button type="primary" class="batch-task__button" @click="$router.push(`/project/${item.id}/workbench`)">
            打开批次工作台
          </el-button>
        </article>
      </section>
      <div v-else class="erp-panel empty-state">当前筛选下没有批次任务。</div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import MetricCard from '@/components/MetricCard.vue'
import StatusTag from '@/components/StatusTag.vue'

const loading = ref(true)
const errorMessage = ref('')
const keyword = ref('')
const scope = ref('all')
const scopeOptions = [
  { label: '全部', value: 'all' },
  { label: '有阻断', value: 'blocked' },
  { label: '异常', value: 'exception' },
]
const summary = reactive({ counts: { total: 0, active: 0, blocked: 0, exception: 0 }, items: [] })

const filteredItems = computed(() => summary.items
  .filter((item) => scope.value === 'all' || (scope.value === 'blocked' && item.blockers.length) || item.status === scope.value)
  .filter((item) => `${item.project_no} ${item.project_name}`.toLowerCase().includes(keyword.value.trim().toLowerCase()))
  .sort((a, b) => Number(Boolean(b.blockers.length)) - Number(Boolean(a.blockers.length)) || new Date(b.updated_at) - new Date(a.updated_at)))

const loadSummary = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await api.get('/project/projects/workbench-summary/')
    Object.assign(summary, data)
  } catch (error) {
    errorMessage.value = error.response?.status === 403
      ? '当前账号没有批次查看权限。请联系管理员核对角色授权。'
      : '工作台数据加载失败，请检查后端服务和数据库连接。'
  } finally {
    loading.value = false
  }
}
const formatDate = (value) => value ? new Intl.DateTimeFormat('zh-CN').format(new Date(value)) : '—'
const formatDateTime = (value) => value ? new Intl.DateTimeFormat('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).format(new Date(value)) : '—'
onMounted(loadSummary)
</script>

<style scoped>
.workbench-page { width: 100%; max-width: none; margin: 0; }
.workbench-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 18px; box-shadow: none !important; }
.workbench-toolbar strong, .workbench-toolbar span { display: block; }
.workbench-toolbar strong { color: var(--erp-navy-900); font-size: 16px; }
.workbench-toolbar span { margin-top: 5px; color: var(--erp-text-muted); font-size: 13px; }
.toolbar-controls { display: flex; gap: 10px; width: min(570px, 100%); }
.toolbar-controls .el-input { flex: 1; }
.task-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }
.batch-task { display: grid; min-width: 0; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); grid-template-areas: "identity identity" "progress action" "blockers blockers" "button button"; gap: 18px 22px; align-items: start; padding: 22px; border: 1px solid var(--erp-border); border-top: 4px solid var(--erp-primary); border-radius: var(--erp-radius); background: #fff; box-shadow: var(--erp-shadow); }
.batch-task.has-blocker { border-top-color: var(--erp-warning); border-left-color: var(--erp-border); }
.batch-task__identity { grid-area: identity; min-width: 0; }
.batch-task__progress { grid-area: progress; min-width: 0; }
.batch-task__action { grid-area: action; min-width: 0; }
.batch-task__blockers { grid-area: blockers; min-width: 0; }
.batch-task__button { grid-area: button; justify-self: start; margin: 0; }
.batch-task__eyebrow { color: var(--erp-primary); font-size: 12px; font-weight: 800; letter-spacing: .08em; }
.batch-task h2 { margin: 6px 0 11px; overflow-wrap: anywhere; color: var(--erp-navy-900); font-size: 18px; line-height: 1.4; }
.batch-task__meta { display: flex; flex-wrap: wrap; gap: 8px 13px; align-items: center; color: var(--erp-text-muted); font-size: 12px; }
.batch-task__progress > div { display: flex; justify-content: space-between; margin-bottom: 9px; color: var(--erp-text-muted); font-size: 12px; }
.batch-task__progress strong { color: var(--erp-navy-800); }
.batch-task__action span, .batch-task__action strong, .batch-task__action small { display: block; }
.batch-task__action span { color: var(--erp-text-muted); font-size: 12px; font-weight: 700; }
.batch-task__action strong { margin-top: 5px; color: var(--erp-navy-900); font-size: 15px; }
.batch-task__action small { margin-top: 6px; color: var(--erp-text-muted); font-size: 12px; line-height: 1.55; }
.blocker-line, .ready-line { display: flex; gap: 8px; align-items: flex-start; margin: 5px 0; padding: 9px 10px; border-radius: 6px; background: #fff8e9; color: #6f5621; font-size: 12px; line-height: 1.5; }
.ready-line { color: var(--erp-success); }
.blocker-dot { flex: 0 0 auto; width: 7px; height: 7px; margin-top: 4px; border-radius: 50%; background: var(--erp-warning); }
.blocker-dot--danger { background: var(--erp-danger); }
.batch-task__blockers small { color: var(--erp-text-muted); font-size: 11px; }
@media (max-width: 1550px) { .task-list { grid-template-columns: 1fr; } }
@media (max-width: 820px) {
  .workbench-toolbar { display: block; }
  .toolbar-controls { margin-top: 14px; }
  .batch-task { grid-template-columns: 1fr 1fr; gap: 16px; }
  .batch-task__button { width: 100%; justify-self: stretch; }
}
@media (max-width: 540px) {
  .toolbar-controls { display: grid; }
  .batch-task { grid-template-columns: 1fr; grid-template-areas: "identity" "progress" "action" "blockers" "button"; padding: 18px; }
}
</style>
