<template>
  <div class="field-center">
    <PageHeader
      eyebrow="FIELD OPERATIONS DESK"
      title="现场作业中心"
      description="按运输任务组织装车、称重、在途、卸货和签收事实；本页用于后台补录、复核、纠错和异常管理，现场采集信息按同一任务归集。"
    >
      <el-button @click="loadData">刷新</el-button>
      <el-button v-if="has('handling.view_arrivalnotice')" type="primary" @click="router.push(legacyRoute('/handling'))">打开现场台账</el-button>
    </PageHeader>

    <TransportSubnav active="field" />

    <section class="erp-panel collection-boundary">
      <div class="collection-boundary__badge">现场后台</div>
      <div><strong>现场人员只需补充当前步骤的新事实</strong><p>批次、列次、车辆、路线等稳定信息从运输任务带入；操作人和时间按当前登录账号自动记录。</p></div>
      <div class="collection-boundary__links"><el-button v-if="has('handling.view_loadingplan')" size="small" @click="router.push(legacyRoute('/handling/loading'))">装卸台账</el-button><el-button v-if="has('weighing.view_weighingtrip') || has('weighing.view_weighingrecord')" size="small" @click="router.push(legacyRoute('/weighing/departure'))">称重台账</el-button><el-button v-if="has('logistics.view_transportexception') || has('handling.view_handlingexception')" size="small" @click="router.push(legacyRoute('/logistics/exception'))">异常台账</el-button></div>
    </section>

    <div v-if="summaryError" class="error-panel page-error"><span>{{ summaryError }}</span><el-button size="small" @click="loadSummary">重试统计</el-button></div>
    <section class="metric-grid field-metrics" v-loading="summaryLoading">
      <button type="button" @click="selectStage('')"><MetricCard label="现场任务" :value="numberValue(summary.total)" hint="当前筛选范围" /></button>
      <button type="button" @click="selectStage('loading')"><MetricCard label="待装车 / 装车中" :value="stageCount('loading')" hint="核验人车地货后开始" tone="warning" /></button>
      <button type="button" @click="selectStage('departure_weighing')"><MetricCard label="待出发称重" :value="stageCount('departure_weighing')" hint="完成后才能发车" tone="warning" /></button>
      <button type="button" @click="selectStage('arrival_weighing')"><MetricCard label="到达称重与复磅" :value="stageCount('arrival_weighing')" hint="差异进入异常队列" /></button>
      <button type="button" @click="selectStage('receipt')"><MetricCard label="待收货确认" :value="stageCount('receipt')" hint="卸货证据与签收" tone="warning" /></button>
      <button type="button" @click="selectExceptions"><MetricCard label="异常 / 争议" :value="numberValue(summary.exception_count)" :hint="`其中收货争议 ${numberValue(summary.disputed_count)} 项`" tone="danger" /></button>
    </section>

    <section class="erp-panel field-workspace">
      <div class="field-workspace__heading"><div><strong>现场任务队列</strong><small>任务卡展示下一步、阻断和当前账号可办理动作；点击任务进入完整工作台。</small></div><span>共 {{ total }} 项</span></div>
      <div class="field-filters">
        <el-input v-model="filters.search" clearable placeholder="任务 / 批次 / 列次 / 车牌 / 司机" @keyup.enter="applyFilters(true)" />
        <el-select v-model="filters.project" clearable filterable placeholder="全部批次" @change="handleProjectChange">
          <el-option v-for="item in projects" :key="item.id" :value="item.id" :label="`${item.project_no || ''} ${item.project_name || ''}`" />
        </el-select>
        <el-select v-model="filters.trainGroup" clearable filterable placeholder="全部列次" :disabled="!filters.project">
          <el-option v-for="item in trainGroups" :key="item.id" :value="item.id" :label="item.train_group_code || item.train_no || `列次 #${item.id}`" />
        </el-select>
        <el-select v-model="filters.stage" clearable placeholder="全部现场步骤">
          <el-option v-for="item in fieldStageOptions" :key="item.value" :value="item.value" :label="item.label" />
        </el-select>
        <el-select v-model="filters.status" clearable placeholder="全部任务状态">
          <el-option v-for="item in taskStatusOptions" :key="item.value" :value="item.value" :label="item.label" />
        </el-select>
        <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始日期" end-placeholder="结束日期" />
        <el-checkbox v-model="filters.hasException">仅看异常</el-checkbox>
        <div class="filter-actions"><el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button></div>
      </div>

      <div v-if="referenceError" class="reference-warning">{{ referenceError }}</div>
      <div v-if="feedError" class="error-panel page-error field-error"><span>{{ feedError }}</span><el-button size="small" @click="loadFeed">重试任务</el-button></div>

      <div v-loading="feedLoading" class="task-card-grid">
        <article v-for="row in rows" :key="taskOf(row).id" class="field-task-card" :class="{ 'has-exception': taskHasException(row) }">
          <header>
            <div><button type="button" @click="openTask(row)">{{ taskOf(row).task_no || `任务 #${taskOf(row).id}` }}</button><small>{{ taskOf(row).project_no || taskOf(row).project?.project_no || '批次待关联' }} · {{ taskOf(row).train_group_code || taskOf(row).train_group?.train_group_code || '列次待关联' }}</small></div>
            <el-tag :type="taskMeta(taskOf(row).status).type" effect="plain">{{ taskOf(row).status_label || taskMeta(taskOf(row).status).label }}</el-tag>
          </header>
          <div class="field-task-card__identity">
            <div><span>车辆</span><strong>{{ taskOf(row).vehicle_plate || taskOf(row).vehicle?.plate_no || '待分配' }}</strong></div>
            <div><span>司机</span><strong>{{ taskOf(row).driver_name || taskOf(row).driver?.name || '待分配' }}</strong></div>
            <div><span>当前步骤</span><strong>{{ stageLabelOf(row) }}</strong></div>
          </div>
          <p class="field-task-card__route">{{ taskOf(row).origin_site_name || taskOf(row).origin_text || '起点待确认' }} <i>→</i> {{ taskOf(row).destination_site_name || taskOf(row).destination_text || '终点待确认' }}</p>
          <div class="field-task-card__next">
            <div><small>NEXT</small><strong>{{ nextStepOf(row).label }}</strong><span>{{ nextStepOf(row).hint }}</span></div>
            <el-tag v-if="blockerCount(row)" type="danger" effect="plain">阻断 {{ blockerCount(row) }}</el-tag>
            <el-tag v-else type="success" effect="plain">可继续</el-tag>
          </div>
          <footer>
            <el-button link type="primary" @click="openTask(row)">任务工作台</el-button>
            <el-button v-if="firstAction(row)" size="small" type="primary" plain @click="openFirstAction(row)">{{ firstAction(row).label }}</el-button>
            <span v-else>暂无可执行动作或当前账号只读</span>
          </footer>
        </article>
        <el-empty v-if="!feedLoading && !feedError && !rows.length" description="当前筛选范围没有现场任务" />
      </div>

      <div v-if="total || rows.length" class="pagination-bar"><span>第 {{ filters.page }} 页 · 共 {{ total }} 项</span><el-pagination background layout="sizes, prev, pager, next" :total="total" :current-page="filters.page" :page-size="filters.pageSize" :page-sizes="[20, 50, 100]" @current-change="changePage" @size-change="changePageSize" /></div>
    </section>

    <TransportTaskWorkbench
      v-model="workbenchVisible"
      :task-id="selectedTaskId"
      mode="field"
      @update:model-value="handleWorkbenchVisible"
      @changed="loadData"
      @action-request="handleWorkbenchAction"
    />
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import TransportSubnav from '@/components/TransportSubnav.vue'
import TransportTaskWorkbench from '@/components/TransportTaskWorkbench.vue'
import {
  buildFieldApiParams,
  buildFieldQuery,
  fieldStageOptions,
  normalizeAllowedActions,
  normalizeFieldStage,
  readFieldQuery,
  resolveTransportWorkbenchState,
  routeForTransportAction,
  statusMeta,
  transportTaskStatusConfig,
} from '@/config/transport'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const filters = reactive(readFieldQuery(route.query))
const summary = reactive({ total: 0, by_stage: {}, exception_count: 0, disputed_count: 0 })
const rows = ref([])
const total = ref(0)
const projects = ref([])
const trainGroups = ref([])
const projectsLoaded = ref(false)
const summaryLoading = ref(false)
const feedLoading = ref(false)
const summaryError = ref('')
const feedError = ref('')
const referenceError = ref('')
const selectedTaskId = ref(null)
const workbenchVisible = ref(false)
const routeSignature = computed(() => JSON.stringify(route.query))
const sessionSignature = computed(() => JSON.stringify({
  loaded: session.loaded,
  roles: session.roles,
  permissions: session.permissions,
}))
const dateRange = computed({
  get: () => filters.dateFrom && filters.dateTo ? [filters.dateFrom, filters.dateTo] : [],
  set: (value) => { filters.dateFrom = value?.[0] || ''; filters.dateTo = value?.[1] || '' },
})
const taskStatusOptions = Object.entries(transportTaskStatusConfig).map(([value, item]) => ({ value, label: item.label }))
const has = (permission) => session.isSystemAdmin || session.hasPerm(permission)

const taskOf = (row) => row?.task || row || {}
const numberValue = (value) => Number(value || 0)
const stageGroups = {
  loading: ['pending_loading', 'loading'],
  departure_weighing: ['pending_depart_weighing'],
  arrival_weighing: ['pending_arrival_weighing', 'weighing_exception'],
  receipt: ['pending_receipt', 'receipt_disputed'],
}
const stageCount = (stage) => (stageGroups[stage] || [stage]).reduce((totalCount, key) => totalCount + Number(summary.by_stage?.[key] || 0), 0)
const taskMeta = (value) => statusMeta(value, transportTaskStatusConfig)
const stageLabel = (stage, status, statusBeforeException = '') => fieldStageOptions.find((item) => item.value === normalizeFieldStage(typeof stage === 'object' ? stage.key || stage.value : stage, status, statusBeforeException))?.label || '人车地货核验'
const stageLabelOf = (row) => {
  const task = taskOf(row)
  const statusBeforeException = row.status_before_exception || task.status_before_exception || ''
  const normalizedLabel = stageLabel(row.stage || task.stage, task.status, statusBeforeException)
  if (task.status === 'exception') return `${normalizedLabel}（异常处理中）`
  return row.stage_label || task.stage_label || normalizedLabel
}
const taskHasException = (row) => Boolean(row.has_exception || row.exception_count || taskOf(row).status === 'exception')
const blockerCount = (row) => Array.isArray(row.blockers) ? row.blockers.length : Number(row.blocker_count || 0)
const nextStepOf = (row) => {
  const value = row.next_step || taskOf(row).next_step
  if (!value) return { label: '打开工作台查看', hint: '系统根据任务状态给出当前下一步' }
  if (typeof value === 'string') return { label: value, hint: '' }
  return { label: value.label || value.title || '继续办理', hint: value.hint || value.message || '' }
}
const firstAction = (row) => normalizeAllowedActions(row.allowed_actions || taskOf(row).allowed_actions)[0] || null

const hydrateFromRoute = () => Object.assign(filters, readFieldQuery(route.query))
const loadSummary = async () => {
  summaryLoading.value = true
  summaryError.value = ''
  try {
    Object.assign(summary, (await api.get('/logistics/tasks/field-summary/', {
      params: buildFieldApiParams(filters, { includePagination: false, includeFocus: false, includeStage: false }),
    })).data)
  } catch (error) {
    Object.assign(summary, { total: 0, by_stage: {}, exception_count: 0, disputed_count: 0 })
    summaryError.value = apiErrorMessage(error, '现场任务统计加载失败，请重试。')
  } finally { summaryLoading.value = false }
}
const loadFeed = async () => {
  feedLoading.value = true
  feedError.value = ''
  try {
    const { data } = await api.get('/logistics/tasks/field-feed/', { params: buildFieldApiParams(filters) })
    rows.value = Array.isArray(data) ? data : (data.results || data.items || data.tasks || [])
    total.value = Array.isArray(data) ? data.length : Number(data.count ?? rows.value.length)
  } catch (error) {
    rows.value = []
    total.value = 0
    feedError.value = apiErrorMessage(error, '现场任务加载失败，请重试。')
  } finally { feedLoading.value = false }
}
const loadData = async () => Promise.all([loadSummary(), loadFeed()])

const applyFilters = async (resetPage = false) => {
  if (resetPage) filters.page = 1
  await router.push({ path: '/transport/field', query: buildFieldQuery(filters, { includeFocus: false }) })
}
const resetFilters = () => { Object.assign(filters, readFieldQuery({ page_size: filters.pageSize })); applyFilters(true) }
const selectStage = async (stage) => { filters.stage = stage; filters.hasException = false; await applyFilters(true) }
const selectExceptions = async () => { filters.hasException = true; filters.stage = ''; await applyFilters(true) }
const changePage = async (page) => { filters.page = page; await applyFilters(false) }
const changePageSize = async (pageSize) => { filters.pageSize = pageSize; filters.page = 1; await applyFilters(false) }
const handleProjectChange = async () => { filters.trainGroup = null; await loadTrainGroups(); await applyFilters(true) }

const loadProjects = async () => {
  if (!has('project.view_project')) { projectsLoaded.value = true; return }
  try { projects.value = await fetchAllPages(api, '/project/projects/', { params: { page_size: 200 } }) }
  catch (error) { referenceError.value = apiErrorMessage(error, '批次选项加载失败，可继续使用其他筛选条件。') }
  finally { projectsLoaded.value = true }
}
const loadTrainGroups = async () => {
  trainGroups.value = []
  if (!filters.project || !has('project.view_traingroup')) return
  try { trainGroups.value = await fetchAllPages(api, '/project/train-groups/', { params: { project: filters.project, page_size: 200 } }) }
  catch (error) { referenceError.value = apiErrorMessage(error, '列次选项加载失败。') }
}

watch([routeSignature, sessionSignature], async () => {
  hydrateFromRoute()
  if (!session.loaded) return
  if (!projectsLoaded.value) await loadProjects()
  if (filters.project) await loadTrainGroups()
  else trainGroups.value = []
  const focusState = resolveTransportWorkbenchState(filters.focus, has('logistics.view_transporttask'))
  selectedTaskId.value = focusState.taskId
  workbenchVisible.value = focusState.visible
  await loadData()
}, { immediate: true })

const legacyRoute = (path, taskId = null) => ({
  path,
  query: Object.fromEntries([
    ['project', filters.project], ['train_group', filters.trainGroup], ['task', taskId],
  ].filter(([, value]) => value !== null && value !== undefined && value !== '')),
})
const openTask = async (row) => {
  const id = taskOf(row).id || row.task_id
  if (!id) return
  filters.focus = id
  await router.push({ path: '/transport/field', query: buildFieldQuery(filters) })
}
const handleWorkbenchVisible = async (visible) => {
  workbenchVisible.value = visible
  if (!visible && filters.focus) { filters.focus = null; selectedTaskId.value = null; await router.replace({ path: '/transport/field', query: buildFieldQuery(filters) }) }
}
const taskContextQuery = (target) => ({
  tab: 'tasks',
  focus: target.id,
  project: target.project_id || (typeof target.project === 'number' ? target.project : target.project?.id),
  train_group: target.train_group_id || (typeof target.train_group === 'number' ? target.train_group : target.train_group?.id),
})
const handleWorkbenchAction = ({ action, task: target }) => {
  if (!target?.id) return
  if (action?.key === 'assign' || action?.kind === 'drawer') {
    router.push({ path: '/transport/dispatch', query: taskContextQuery(target) })
  }
}
const openFirstAction = (row) => {
  const action = firstAction(row)
  const target = taskOf(row)
  if (!action) return
  if (action.key === 'assign' || action.kind === 'drawer') {
    return router.push({ path: '/transport/dispatch', query: taskContextQuery(target) })
  }
  if (action.kind === 'direct' || ['depart', 'arrive', 'cancel', 'complete'].includes(action.key)) {
    return openTask(row)
  }
  return router.push(action.route || routeForTransportAction(action, target, 'field'))
}

</script>

<style scoped>
.field-center { width: 100%; }
.collection-boundary { display: grid; grid-template-columns: auto 1fr auto; gap: 15px; align-items: center; margin-bottom: 16px; padding: 15px 18px; border-left: 4px solid var(--erp-success) !important; }
.collection-boundary__badge { padding: 7px 9px; border: 1px solid #bde3d3; border-radius: 5px; background: #effaf5; color: var(--erp-success); font-size: 10px; font-weight: 900; letter-spacing: .1em; }
.collection-boundary strong { color: var(--erp-navy-900); font-size: 13px; }
.collection-boundary p { margin: 4px 0 0; color: var(--erp-text-muted); font-size: 11px; }
.collection-boundary__links { display: flex; gap: 6px; }
.field-metrics { grid-template-columns: repeat(6, minmax(0, 1fr)); margin-bottom: 16px; }
.field-metrics > button { padding: 0; border: 0; background: transparent; text-align: left; cursor: pointer; }
.field-metrics > button :deep(.metric-card) { height: 100%; }
.field-workspace { padding: 0; overflow: hidden; }
.field-workspace__heading { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 17px 19px; border-bottom: 1px solid var(--erp-border); }
.field-workspace__heading strong, .field-workspace__heading small { display: block; }
.field-workspace__heading strong { color: var(--erp-navy-900); }
.field-workspace__heading small, .field-workspace__heading > span { margin-top: 3px; color: var(--erp-text-muted); font-size: 11px; }
.field-filters { display: grid; grid-template-columns: minmax(200px, 1fr) minmax(170px, .8fr) minmax(145px, .65fr) 155px 145px minmax(250px, 1fr) auto auto; gap: 9px; align-items: center; padding: 14px 18px; border-bottom: 1px solid var(--erp-border); background: var(--erp-surface-soft); }
.field-filters :deep(.el-date-editor) { width: 100%; }
.filter-actions { display: flex; gap: 7px; }
.reference-warning { padding: 10px 18px; border-bottom: 1px solid #f3dfb5; background: #fff9ed; color: #8a651d; font-size: 11px; }
.page-error { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 14px; }
.field-error { margin: 14px 18px; }
.task-card-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; min-height: 220px; padding: 18px; }
.task-card-grid > .el-empty { grid-column: 1 / -1; }
.field-task-card { min-width: 0; overflow: hidden; border: 1px solid var(--erp-border); border-left: 4px solid var(--erp-primary); border-radius: 8px; background: var(--erp-surface); }
.field-task-card.has-exception { border-left-color: var(--erp-danger); }
.field-task-card > header { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; padding: 14px 15px; border-bottom: 1px solid var(--erp-border); }
.field-task-card > header button { display: block; padding: 0; border: 0; background: none; color: var(--erp-primary); font-weight: 800; cursor: pointer; }
.field-task-card > header small { display: block; margin-top: 4px; color: var(--erp-text-muted); font-size: 11px; }
.field-task-card__identity { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 7px; padding: 13px 15px 8px; }
.field-task-card__identity div { min-width: 0; padding: 8px; border-radius: 5px; background: var(--erp-surface-soft); }
.field-task-card__identity span, .field-task-card__identity strong { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.field-task-card__identity span { color: var(--erp-text-muted); font-size: 10px; }
.field-task-card__identity strong { margin-top: 3px; color: var(--erp-navy-900); font-size: 11px; }
.field-task-card__route { margin: 2px 15px 11px; overflow: hidden; color: var(--erp-steel-700); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.field-task-card__route i { margin: 0 6px; color: var(--erp-orange); font-style: normal; }
.field-task-card__next { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 0 15px 13px; padding: 11px; border-left: 3px solid var(--erp-orange); background: #fff9f4; }
.field-task-card__next div { display: grid; min-width: 0; }
.field-task-card__next small { color: var(--erp-orange); font-size: 9px; font-weight: 900; letter-spacing: .1em; }
.field-task-card__next strong { margin-top: 2px; color: var(--erp-navy-900); font-size: 12px; }
.field-task-card__next span { margin-top: 2px; overflow: hidden; color: var(--erp-text-muted); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.field-task-card > footer { display: flex; align-items: center; justify-content: flex-end; gap: 8px; min-height: 48px; padding: 8px 15px; border-top: 1px solid var(--erp-border); background: var(--erp-surface-soft); }
.field-task-card > footer > span { margin-right: auto; color: var(--erp-text-muted); font-size: 10px; }
.pagination-bar { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 14px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); font-size: 12px; }
@media (max-width: 1550px) {
  .field-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .field-filters { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .filter-actions { grid-column: 1 / -1; justify-content: flex-end; }
}
@media (max-width: 1100px) {
  .collection-boundary { grid-template-columns: auto 1fr; }
  .collection-boundary__links { grid-column: 1 / -1; }
  .task-card-grid { grid-template-columns: 1fr; }
}
</style>
