<template>
  <el-drawer
    :model-value="modelValue"
    :title="mode === 'field' ? '现场任务工作台' : '运输任务工作台'"
    size="760px"
    class="transport-task-drawer"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div v-loading="loading" class="task-workbench">
      <div v-if="errorMessage" class="error-panel task-workbench__error">
        <span>{{ errorMessage }}</span>
        <el-button size="small" @click="loadContext">重试</el-button>
      </div>

      <template v-else-if="contextData">
        <header class="task-workbench__hero">
          <div>
            <small>{{ task.task_no || `任务 #${task.id || taskId}` }}</small>
            <h2>{{ task.project_no || task.project_name || '运输任务' }}</h2>
            <p>{{ routeText }}</p>
          </div>
          <el-tag :type="taskStatus.type" effect="plain" round>{{ task.status_label || taskStatus.label }}</el-tag>
        </header>

        <section class="task-workbench__identity">
          <div><span>列次</span><strong>{{ trainLabel }}</strong></div>
          <div><span>车辆</span><strong>{{ task.vehicle_plate || task.vehicle?.plate_no || '待分配' }}</strong></div>
          <div><span>司机</span><strong>{{ task.driver_name || task.driver?.name || '待分配' }}</strong></div>
          <div><span>货物 / 重量</span><strong>{{ task.cargo_description || '待确认' }}<template v-if="task.cargo_weight"> · {{ formatWeight(task.cargo_weight) }}</template></strong></div>
        </section>

        <section class="task-workbench__section process-section">
          <div class="section-heading"><div><strong>现场执行轨道</strong><small>已完成记录只读保留，系统根据任务状态和现场记录标记当前步骤。</small></div></div>
          <ProcessRail :stages="processStages" :active-key="activeStage" aria-label="运输现场执行阶段" />
        </section>

        <div class="task-workbench__control-grid">
          <section class="next-action-card">
            <small>NEXT ACTION</small>
            <strong>{{ primaryAction?.label || nextStep.label }}</strong>
            <p>{{ nextStep.hint || '按当前任务状态继续记录下一项现场事实。' }}</p>
            <el-button
              v-if="primaryAction"
              type="warning"
              :loading="taskActionLoading === primaryAction.key"
              :disabled="Boolean(taskActionLoading)"
              @click="openAction(primaryAction)"
            >立即办理</el-button>
            <el-button v-else-if="nextStep.route" type="warning" @click="openRoute(nextStep.route)">进入办理</el-button>
          </section>
          <section class="blocker-card">
            <div class="section-heading"><strong>当前阻断</strong><el-tag :type="blockers.length ? 'danger' : 'success'" size="small">{{ blockers.length }} 项</el-tag></div>
            <div v-if="blockers.length" class="blocker-list"><p v-for="item in blockers" :key="item.code || item.message">{{ item.message }}</p></div>
            <div v-else class="all-clear">系统未发现已确认的强阻断；单证、资金等人工提示仍需按实际业务核对。</div>
          </section>
        </div>

        <section v-if="relationCards.length" class="task-workbench__section">
          <div class="section-heading"><div><strong>上下游关联</strong><small>一次录入，沿批次、列次、申请和任务复用。</small></div></div>
          <div class="relation-grid">
            <button v-for="item in relationCards" :key="item.key" type="button" :disabled="!item.route" @click="openRoute(item.route)">
              <small>{{ item.label }}</small><strong>{{ item.title }}</strong><span>{{ item.hint }}</span>
            </button>
          </div>
        </section>

        <section v-if="readinessItems.length" class="task-workbench__section">
          <div class="section-heading"><strong>前置就绪检查</strong><small>未确认业务口径只作提示，不冒充已验证规则。</small></div>
          <div class="readiness-grid">
            <div v-for="item in readinessItems" :key="item.key" :class="{ 'is-ready': item.ready, 'is-blocked': item.ready === false, 'is-warning': item.level === 'warning' }">
              <span>{{ item.ready === true ? '✓' : item.ready === false || item.level === 'warning' ? '!' : '·' }}</span>
              <p><strong>{{ item.label }}</strong><small>{{ item.hint }}</small></p>
            </div>
          </div>
        </section>

        <section v-if="recordCards.length" class="task-workbench__section">
          <div class="section-heading"><div><strong>现场记录</strong><small>稳定信息由任务自动带入，此处用于复核、补录和纠错。</small></div></div>
          <div class="record-grid">
            <article v-for="item in recordCards" :key="item.key">
              <span>{{ item.label }}</span><strong>{{ item.value }}</strong><small>{{ item.hint }}</small>
            </article>
          </div>
        </section>

        <section v-if="canViewExceptionSection" class="task-workbench__section exception-section">
          <div class="section-heading"><div><strong>关联异常</strong><small>运输、装卸、称重和收货异常在同一任务内处理；关闭后由任务恢复动作返回原流程。</small></div><el-tag :type="exceptionItems.length ? 'danger' : 'success'" size="small">{{ exceptionItems.length }} 项</el-tag></div>
          <el-alert v-if="exceptionActionError" class="exception-action-error" type="error" :closable="false" :title="exceptionActionError" />
          <div v-if="exceptionItems.length" class="exception-list">
            <article v-for="item in exceptionItems" :key="item.key">
              <header>
                <div><el-tag :type="item.sourceMeta.type" effect="plain" size="small">{{ item.sourceMeta.label }}</el-tag><strong>{{ item.exception_no || `异常 #${item.id}` }}</strong><span>{{ severityLabel(item.severity) }}</span></div>
                <el-tag :type="item.statusMeta.type" effect="plain" size="small">{{ item.statusMeta.label }}</el-tag>
              </header>
              <p>{{ item.description || '异常说明待补充' }}</p>
              <small v-if="item.resolution">处理结果：{{ item.resolution }}</small>
              <div v-if="item.actions.length" class="exception-actions">
                <el-button
                  v-for="action in item.actions"
                  :key="action.key"
                  size="small"
                  :type="action.key === 'close' ? 'success' : 'primary'"
                  plain
                  :loading="exceptionActionLoading === `${item.key}:${action.key}`"
                  :disabled="Boolean(exceptionActionLoading)"
                  @click="executeExceptionAction(item, action)"
                >{{ action.label }}</el-button>
              </div>
            </article>
          </div>
          <el-alert v-else type="success" :closable="false" title="当前权限范围内未返回关联异常。" />
        </section>

        <section class="task-workbench__section action-section">
          <div class="section-heading"><div><strong>可办理动作</strong><small>只展示当前账号在此状态下可执行的操作，提交时系统会再次校验。</small></div></div>
          <div v-if="allowedActions.length" class="action-buttons">
            <el-button v-for="action in allowedActions" :key="action.key" type="primary" plain :loading="taskActionLoading === action.key" :disabled="Boolean(taskActionLoading)" @click="openAction(action)">{{ action.label }}</el-button>
          </div>
          <el-alert v-else type="info" :closable="false" title="当前任务暂无可执行动作，或当前账号仅有查看权限。" />
        </section>

        <section v-if="downstreamItems.length" class="task-workbench__section downstream-section">
          <div class="section-heading"><div><strong>完成后交接</strong><small>只提供入口，不自动创建质检、结算或库存事实。</small></div></div>
          <div class="action-buttons">
            <el-button v-for="item in downstreamItems" :key="item.key" type="success" plain @click="openDownstream(item)">{{ item.label }}</el-button>
          </div>
        </section>

        <footer class="permission-note">工作台仅展示当前账号有权查看和办理的内容。</footer>
      </template>
      <el-empty v-else-if="!loading" description="请选择一项运输任务" />
    </div>
  </el-drawer>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import ProcessRail from '@/components/ProcessRail.vue'
import {
  apiClientPath,
  buildExceptionActionRequest,
  buildFieldProcessStages,
  buildTransportExceptionPayload,
  exceptionSourceMeta,
  exceptionStatusConfig,
  normalizeAllowedActions,
  normalizeFieldStage,
  routeForTransportAction,
  statusMeta,
  transportTaskStatusConfig,
} from '@/config/transport'
import { apiErrorMessage } from '@/utils/api'

const props = defineProps({
  modelValue: Boolean,
  taskId: { type: [Number, String], default: null },
  mode: { type: String, default: 'field' },
})
const emit = defineEmits(['update:modelValue', 'changed', 'action-request'])

const router = useRouter()
const loading = ref(false)
const errorMessage = ref('')
const contextData = ref(null)
const exceptionActionError = ref('')
const exceptionActionLoading = ref('')
const taskActionLoading = ref('')

const task = computed(() => contextData.value?.task || {})
const taskStatus = computed(() => statusMeta(task.value.status, transportTaskStatusConfig))
const stageValue = computed(() => {
  const stage = contextData.value?.stage
  return typeof stage === 'object' ? (stage.key || stage.value || stage.stage) : stage
})
const activeStage = computed(() => normalizeFieldStage(stageValue.value, task.value.status, task.value.status_before_exception))
const processStages = computed(() => buildFieldProcessStages(stageValue.value, task.value.status, task.value.status_before_exception))
const routeText = computed(() => [
  task.value.origin_site_name || task.value.origin_site?.name || task.value.origin_text,
  task.value.destination_site_name || task.value.destination_site?.name || task.value.destination_text,
].filter(Boolean).join(' → ') || '起讫站点待确认')
const trainLabel = computed(() => task.value.train_group_code || task.value.train_no || task.value.train_group?.train_group_code || '待关联')

const nextStep = computed(() => {
  const value = contextData.value?.next_step
  if (!value) return { label: '下一步待确认', hint: '刷新后仍未显示时，请核对当前任务状态。' }
  if (typeof value === 'string') return { label: value, hint: '' }
  return {
    ...value,
    key: value.key || value.action || value.name,
    label: value.label || value.title || '继续办理',
    hint: value.hint || value.message || '',
    route: value.route,
  }
})

const blockers = computed(() => (contextData.value?.blockers || []).map((item, index) => typeof item === 'string'
  ? { code: `blocker-${index}`, message: item }
  : { code: item.code || `blocker-${index}`, message: item.message || item.label || '存在待处理阻断' }))

const relationLabels = {
  project: '批次', contract: '合同', train_group: '列次', source_request: '汽车请车申请',
  vehicle_request: '汽车请车申请', railway_plan: '铁路计划', arrival_plan: '到站计划',
}
const relationCards = computed(() => Object.entries(contextData.value?.relations || {})
  .filter(([, value]) => value && typeof value === 'object')
  .map(([key, value]) => ({
    key,
    label: relationLabels[key] || value.label || key,
    title: value.project_no || value.contract_no || value.train_group_code || value.request_no || value.plan_no || value.no || value.code || value.title || value.name || `#${value.id || ''}`,
    hint: value.project_name || value.contract_title || value.train_no || value.name || value.status_label || value.hint || '查看关联业务',
    route: value.route,
  })))

const readinessLabels = {
  documents: '单证状态', funds: '资金状态', route: '路线与站点', vehicle: '车辆与司机',
  loading: '装车事实', departure_weighing: '出发称重', arrival_weighing: '到达称重',
  unloading_conditions: '卸货条件', receipt: '收货确认', exceptions: '活动异常',
  can_submit: '确定性提交条件',
}
const readinessItems = computed(() => Object.entries(contextData.value?.readiness || {}).flatMap(([key, value]) => {
  if (Array.isArray(value)) {
    if (!value.length) return []
    return value.map((entry, index) => ({
      key: `${key}-${entry?.code || index}`,
      label: key === 'blockers' ? '申请强阻断' : key === 'warnings' ? '申请人工核对' : readinessLabels[key] || key,
      ready: key === 'blockers' ? false : null,
      level: key === 'warnings' ? 'warning' : 'blocker',
      hint: typeof entry === 'string' ? entry : entry?.message || entry?.label || '存在待核对事项',
    }))
  }
  if (typeof value === 'boolean') return { key, label: readinessLabels[key] || key, ready: value, hint: value ? '已就绪' : '待完成' }
  if (typeof value === 'string') return { key, label: readinessLabels[key] || key, ready: null, hint: value }
  return {
    key,
    label: value?.label || readinessLabels[key] || key,
    ready: value?.ready ?? value?.complete ?? null,
    hint: value?.hint || value?.message || value?.status_label || '待核对',
  }
}))

const recordLabels = {
  loading_plan: '装车计划', arrival_notice: '到站通知', unloading_conditions: '卸货条件',
  unloading_plan: '卸货计划', goods_receipt: '收货单', weighing_trip: '称重趟次',
  handling_exceptions: '装卸异常', weighing_records: '磅单记录',
}
const recordCards = computed(() => {
  const source = contextData.value?.records || contextData.value?.field?.records || contextData.value?.field || {}
  if (Array.isArray(source)) return source.map((value, index) => ({
    key: value.key || value.type || index,
    label: value.label || recordLabels[value.key || value.type] || '现场记录',
    value: value.status_label || value.status || value.title || '已记录',
    hint: value.hint || value.updated_at || value.recorded_at || '',
  }))
  return Object.entries(source).filter(([, value]) => value !== null && value !== undefined).map(([key, value]) => {
    if (Array.isArray(value)) return { key, label: recordLabels[key] || key, value: `${value.length} 条`, hint: value.length ? '查看任务详情核对记录' : '暂无记录' }
    if (typeof value !== 'object') return { key, label: recordLabels[key] || key, value: typeof value === 'boolean' ? (value ? '已完成' : '待完成') : String(value), hint: '' }
    return {
      key,
      label: value.label || recordLabels[key] || key,
      value: value.status_label || value.status || value.title || (value.count !== undefined ? `${value.count} 条` : '已建立'),
      hint: value.hint || value.updated_at || value.completed_at || value.recorded_at || '',
    }
  })
})

const canViewExceptionSection = computed(() => contextData.value?.section_permissions?.exceptions === true)
const exceptionItems = computed(() => (Array.isArray(contextData.value?.exceptions) ? contextData.value.exceptions : []).map((item) => ({
  ...item,
  key: `${item.source || 'unknown'}-${item.id}`,
  sourceMeta: exceptionSourceMeta(item.source),
  statusMeta: statusMeta(item.status, exceptionStatusConfig),
  actions: normalizeAllowedActions(item.allowed_actions),
})))
const severityLabels = { low: '轻微', medium: '中等', high: '严重' }
const severityLabel = (value) => severityLabels[value] || value || '程度待确认'

const allowedActions = computed(() => normalizeAllowedActions(contextData.value?.allowed_actions))
const primaryAction = computed(() => {
  if (!allowedActions.value.length) return null
  const nextKey = nextStep.value.key
  return allowedActions.value.find((item) => item.key === nextKey) || allowedActions.value[0]
})
const downstreamItems = computed(() => {
  const source = contextData.value?.downstream || []
  if (Array.isArray(source)) return source.map((item, index) => typeof item === 'string'
    ? { key: item, label: item === 'quality' ? '去送检' : item === 'inventory' ? '去库存' : item }
    : { key: item.key || item.type || index, label: item.label || item.title || '进入下游', route: item.route })
  return Object.entries(source).filter(([, item]) => item !== false && item !== null).map(([key, item]) => typeof item === 'object'
    ? { key, label: item.label || (key === 'quality' ? '去送检' : key === 'inventory' ? '去库存' : key), route: item.route }
    : { key, label: key === 'quality' ? '去送检' : key === 'inventory' ? '去库存' : key, route: typeof item === 'string' && item.startsWith('/') ? item : undefined })
})

const loadContext = async () => {
  if (!props.modelValue || !props.taskId) return
  loading.value = true
  errorMessage.value = ''
  exceptionActionError.value = ''
  contextData.value = null
  try {
    const suffix = props.mode === 'field' ? 'field-context' : 'workbench'
    contextData.value = (await api.get(`/logistics/tasks/${props.taskId}/${suffix}/`)).data
  } catch (error) {
    errorMessage.value = apiErrorMessage(error, '任务工作台加载失败，请重试。')
  } finally {
    loading.value = false
  }
}

const isDialogCancel = (error) => error === 'cancel' || error === 'close' || error?.action === 'cancel' || error?.action === 'close'
const promptRequiredText = async ({ title, message, value = '', placeholder }) => {
  try {
    const result = await ElMessageBox.prompt(message, title, {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      inputType: 'textarea',
      inputValue: value,
      inputPlaceholder: placeholder,
      inputValidator: (input) => Boolean(String(input || '').trim()) || '请填写说明后再提交',
    })
    return String(result.value || '').trim()
  } catch (error) {
    if (isDialogCancel(error)) return null
    throw error
  }
}

const executeExceptionAction = async (exception, action) => {
  const actionKey = action.key
  let resolution = ''
  if (actionKey !== 'start') {
    try {
      resolution = await promptRequiredText({
        title: actionKey === 'close' ? '关闭异常' : '解决异常',
        message: actionKey === 'close' ? '请确认最终处理结果；关闭后仍需按任务合法动作恢复原流程。' : '请填写本次异常的处理结果。',
        value: exception.resolution || '',
        placeholder: '填写处理措施、核对结果和相关结论',
      })
    } catch (error) {
      exceptionActionError.value = apiErrorMessage(error, '无法打开异常处理窗口。')
      return
    }
    if (resolution === null) return
  }
  const request = buildExceptionActionRequest(exception, actionKey, resolution)
  if (!request) {
    exceptionActionError.value = '无法识别当前异常来源或处理动作。'
    return
  }
  const loadingKey = `${exception.key}:${actionKey}`
  exceptionActionLoading.value = loadingKey
  exceptionActionError.value = ''
  try {
    await api.post(request.url, request.data)
    ElMessage.success(actionKey === 'start' ? '异常已开始处理' : actionKey === 'resolve' ? '异常已解决，待关闭' : '异常已关闭')
    await loadContext()
    emit('changed', { type: 'exception', taskId: props.taskId })
  } catch (error) {
    exceptionActionError.value = apiErrorMessage(error, '异常处理失败，请核对当前状态后重试。')
  } finally {
    exceptionActionLoading.value = ''
  }
}

const createTransportException = async () => {
  let description
  try {
    description = await promptRequiredText({
      title: '上报运输异常',
      message: '请说明本次异常事实。提交后任务进入异常状态，并在当前工作台继续处理。',
      placeholder: '例如：车辆故障，已停靠安全区域，等待替换车辆',
    })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '无法打开异常上报窗口。'))
    return
  }
  if (description === null) return
  taskActionLoading.value = 'enter_exception'
  try {
    await api.post('/logistics/exceptions/', buildTransportExceptionPayload(props.taskId, description))
    ElMessage.success('运输异常已上报，任务已进入异常流程')
    await loadContext()
    emit('changed', { type: 'exception-created', taskId: props.taskId })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '运输异常上报失败。'))
  } finally {
    taskActionLoading.value = ''
  }
}

const resumeTask = async () => {
  try {
    await ElMessageBox.confirm('确认所有关联异常均已关闭，并将任务恢复到异常前流程吗？', '恢复任务流程', {
      type: 'warning',
      confirmButtonText: '确认恢复',
      cancelButtonText: '取消',
    })
  } catch (error) {
    if (isDialogCancel(error)) return
    ElMessage.error(apiErrorMessage(error, '无法确认任务恢复操作。'))
    return
  }
  taskActionLoading.value = 'resume'
  try {
    await api.post(`/logistics/tasks/${props.taskId}/resume/`)
    ElMessage.success('任务已恢复到异常前流程')
    await loadContext()
    emit('changed', { type: 'task-resumed', taskId: props.taskId })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '任务恢复失败，请确认所有关联异常均已关闭。'))
  } finally {
    taskActionLoading.value = ''
  }
}

const openRoute = (target) => {
  if (!target) return
  if (typeof target === 'string' && /^\/contract\/\d+\/workbench(?:\?|$)/.test(target)) {
    return router.push(target.replace('/workbench', ''))
  }
  return router.push(target)
}
const directTaskActionKeys = new Set(['depart', 'arrive', 'cancel', 'complete'])
const directActionConfirmations = {
  depart: ['确认实际发车', '请确认车辆已完成出发称重并实际发车。'],
  arrive: ['确认实际到达', '请确认车辆已实际到达任务目的地。'],
  cancel: ['取消运输任务', '任务取消后不能继续现场流程，确认取消吗？'],
  complete: ['完成运输任务', '请确认过磅、卸货、签收和异常均已闭环。'],
}
const executeDirectTaskAction = async (action) => {
  const actionKey = action.key
  const [title, message] = directActionConfirmations[actionKey] || ['确认任务动作', `确认执行“${action.label}”吗？`]
  if (action.confirm || directActionConfirmations[actionKey]) {
    try {
      await ElMessageBox.confirm(message, title, {
        type: actionKey === 'cancel' ? 'warning' : 'info',
        confirmButtonText: '确认',
        cancelButtonText: '取消',
      })
    } catch (error) {
      if (isDialogCancel(error)) return
      ElMessage.error(apiErrorMessage(error, '无法确认当前任务动作。'))
      return
    }
  }
  taskActionLoading.value = actionKey
  try {
    await api.post(apiClientPath(action.url) || `/logistics/tasks/${props.taskId}/${actionKey}/`)
    ElMessage.success(action.success_message || `${action.label}成功`)
    await loadContext()
    emit('changed', { type: 'task-action', action: actionKey, taskId: props.taskId })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, `${action.label}失败，请核对当前任务状态。`))
  } finally {
    taskActionLoading.value = ''
  }
}
const openAction = (action) => {
  if (action.key === 'enter_exception') return createTransportException()
  if (action.key === 'resume' || action.key === 'recover') return resumeTask()
  if (action.key === 'assign' || action.kind === 'drawer') {
    emit('action-request', { action, task: task.value })
    return
  }
  if (directTaskActionKeys.has(action.key) || action.kind === 'direct') return executeDirectTaskAction(action)
  return router.push(action.route || routeForTransportAction(action, task.value, props.mode))
}
const openDownstream = (item) => {
  if (item.route) return router.push(item.route)
  const query = {
    project: task.value.project_id || (typeof task.value.project === 'number' ? task.value.project : task.value.project?.id),
    train_group: task.value.train_group_id || (typeof task.value.train_group === 'number' ? task.value.train_group : task.value.train_group?.id),
  }
  return router.push({ path: item.key === 'inventory' ? '/warehouse/quality-pending' : '/quality/request', query })
}
const formatWeight = (value) => `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`

watch(() => [props.modelValue, props.taskId, props.mode], loadContext, { immediate: true })
</script>

<style scoped>
.task-workbench { min-height: 360px; }
.task-workbench__error { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.task-workbench__hero { display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; padding-bottom: 18px; border-bottom: 1px solid var(--erp-border); }
.task-workbench__hero small { color: var(--erp-orange); font-size: 11px; font-weight: 800; letter-spacing: .08em; }
.task-workbench__hero h2 { margin: 5px 0 4px; color: var(--erp-navy-900); font-size: 22px; }
.task-workbench__hero p { margin: 0; color: var(--erp-text-muted); font-size: 13px; }
.task-workbench__identity { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin-top: 14px; }
.task-workbench__identity div { min-width: 0; padding: 11px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.task-workbench__identity span, .task-workbench__identity strong { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.task-workbench__identity span { color: var(--erp-text-muted); font-size: 11px; }
.task-workbench__identity strong { margin-top: 4px; color: var(--erp-navy-900); font-size: 12px; }
.task-workbench__section { margin-top: 24px; }
.process-section { padding: 16px; border: 1px solid var(--erp-border); border-radius: 7px; }
.section-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
.section-heading strong, .section-heading small { display: block; }
.section-heading strong { color: var(--erp-navy-900); font-size: 14px; }
.section-heading small { margin-top: 3px; color: var(--erp-text-muted); font-size: 11px; }
.task-workbench__control-grid { display: grid; grid-template-columns: .9fr 1.1fr; gap: 12px; margin-top: 16px; }
.next-action-card, .blocker-card { padding: 15px; border: 1px solid var(--erp-border); border-radius: 7px; }
.next-action-card { border-left: 4px solid var(--erp-orange); background: linear-gradient(120deg, #fff, #fff9f4); }
.next-action-card > small { color: var(--erp-orange); font-size: 10px; font-weight: 900; letter-spacing: .12em; }
.next-action-card > strong { display: block; margin-top: 6px; color: var(--erp-navy-900); }
.next-action-card p { margin: 5px 0 12px; color: var(--erp-text-muted); font-size: 11px; }
.blocker-list { display: grid; gap: 6px; }
.blocker-list p { margin: 0; padding: 8px 9px; border-left: 3px solid var(--erp-danger); background: #fff5f5; color: #8c3030; font-size: 11px; }
.all-clear { padding: 10px; border-left: 3px solid var(--erp-success); background: #effaf5; color: var(--erp-success); font-size: 11px; }
.relation-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.relation-grid button { display: grid; min-width: 0; gap: 4px; padding: 12px; border: 1px solid var(--erp-border); border-radius: 6px; background: white; text-align: left; cursor: pointer; }
.relation-grid button:disabled { cursor: default; }
.relation-grid small, .relation-grid span { overflow: hidden; color: var(--erp-text-muted); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.relation-grid strong { overflow: hidden; color: var(--erp-navy-900); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.readiness-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.readiness-grid > div { display: flex; align-items: center; gap: 9px; padding: 10px; border: 1px solid var(--erp-border); border-radius: 6px; }
.readiness-grid > div > span { display: grid; flex: 0 0 auto; place-items: center; width: 23px; height: 23px; border-radius: 50%; background: var(--erp-surface-soft); color: var(--erp-text-muted); font-weight: 800; }
.readiness-grid > div.is-ready > span { background: #eaf8f2; color: var(--erp-success); }
.readiness-grid > div.is-blocked > span { background: #fff1f1; color: var(--erp-danger); }
.readiness-grid > div.is-warning { border-color: #f4c98b; background: #fffaf2; }
.readiness-grid > div.is-warning > span { background: #fff0d8; color: var(--erp-orange); }
.readiness-grid p, .readiness-grid strong, .readiness-grid small { display: block; margin: 0; min-width: 0; }
.readiness-grid strong { color: var(--erp-navy-900); font-size: 11px; }
.readiness-grid small { margin-top: 2px; color: var(--erp-text-muted); font-size: 10px; }
.record-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.record-grid article { display: grid; gap: 4px; min-width: 0; padding: 12px; border: 1px solid var(--erp-border); border-left: 3px solid var(--erp-primary); border-radius: 6px; }
.record-grid span, .record-grid small { overflow: hidden; color: var(--erp-text-muted); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.record-grid strong { overflow: hidden; color: var(--erp-navy-900); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.exception-action-error { margin-bottom: 10px; }
.exception-list { display: grid; gap: 10px; }
.exception-list article { padding: 13px; border: 1px solid var(--erp-border); border-left: 3px solid var(--erp-danger); border-radius: 7px; background: #fff; }
.exception-list header { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.exception-list header > div { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; min-width: 0; }
.exception-list header strong { color: var(--erp-navy-900); font-size: 12px; }
.exception-list header span { color: var(--erp-text-muted); font-size: 10px; }
.exception-list p { margin: 9px 0 5px; color: var(--erp-text); font-size: 12px; line-height: 1.55; white-space: pre-wrap; }
.exception-list article > small { display: block; color: var(--erp-text-muted); font-size: 11px; line-height: 1.5; }
.exception-actions { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 11px; }
.action-buttons { display: flex; flex-wrap: wrap; gap: 8px; }
.permission-note { margin-top: 24px; padding: 11px; background: var(--erp-surface-soft); color: var(--erp-text-muted); font-size: 10px; text-align: center; }
@media (max-width: 900px) {
  .task-workbench__identity, .relation-grid, .readiness-grid, .record-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .task-workbench__control-grid { grid-template-columns: 1fr; }
}
</style>
