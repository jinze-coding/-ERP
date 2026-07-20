<template>
  <div class="project-workbench">
    <PageHeader
      eyebrow="BATCH CONTROL TOWER"
      :title="project.project_name || '批次工作台'"
      :description="project.project_no ? `${project.project_no} · 多合同与九阶段统一执行视图` : '正在加载批次信息'"
    >
      <el-button @click="router.push('/project')">返回批次列表</el-button>
      <el-button v-if="project.id" @click="router.push(`/project/${project.id}/edit`)">{{ project.status === 'draft' ? '编辑草稿' : '查看资料' }}</el-button>
      <el-button type="primary" @click="loadWorkbench">刷新</el-button>
    </PageHeader>

    <div v-if="errorMessage" class="error-panel">{{ errorMessage }}</div>
    <el-skeleton v-if="loading" :rows="12" animated />

    <template v-else-if="project.id">
      <section class="erp-panel batch-hero">
        <div class="batch-hero__summary">
          <el-tag :type="projectStatusType(project.status)">{{ projectStatusLabel(project.status) }}</el-tag>
          <strong>{{ data.progress }}%</strong>
          <span>九阶段完成度</span>
        </div>
        <div class="hero-content">
          <dl>
            <div><dt>交易链</dt><dd>{{ project.trade_chain_no || '待关联' }}</dd></div>
            <div><dt>收货单位</dt><dd>{{ project.receiver_name || '待确认' }}</dd></div>
            <div><dt>到站 / 卸货地</dt><dd>{{ project.arrival_station_name || '待确认' }} / {{ project.unload_place || '待确认' }}</dd></div>
            <div><dt>计划 / 实收数量</dt><dd>{{ formatWeight(data.metrics?.railway?.train_groups ? plannedQty : null) }} / {{ formatWeight(project.actual_qty) }}</dd></div>
            <div><dt>计划发运</dt><dd>{{ formatDate(project.plan_departure_date) }}</dd></div>
            <div><dt>计划到站</dt><dd>{{ formatDate(project.plan_arrival_date) }}</dd></div>
          </dl>
          <div class="contract-summary">
            <span v-for="item in data.contracts" :key="item.id"><em>{{ item.role_label }}</em><strong>{{ item.contract_no }}</strong><small>{{ item.contract_title }}<b v-if="item.is_primary">主合同</b></small></span>
            <span v-if="!data.contracts.length" class="empty-state">尚无合同关系</span>
          </div>
        </div>
      </section>

      <section class="erp-panel process-panel">
        <div class="section-title"><div><strong>九阶段执行链</strong><span>已完成和明确不适用计入进度；待人工确认不会自动形成强阻断。</span></div></div>
        <ProcessRail :stages="data.stages" :active-key="activeStage" />
        <div class="stage-detail-grid">
          <button v-for="stage in data.stages" :key="stage.key" type="button" :class="`stage-card stage-card--${stage.state}`" @click="openRoute(stage.route)">
            <span>{{ stage.label }}</span><el-tag size="small" :type="stageStateType(stage.state)">{{ stageStateLabel(stage.state) }}</el-tag><p>{{ stage.summary }}</p>
          </button>
        </div>
      </section>

      <div class="control-grid">
        <section class="erp-panel next-action-panel">
          <div class="panel-kicker">NEXT ACTION</div>
          <h2>{{ data.next_action.title }}</h2>
          <p>{{ data.next_action.hint }}</p>
          <el-button type="warning" @click="openRoute(data.next_action.route)">进入办理页面</el-button>
        </section>
        <section class="erp-panel blockers-panel">
          <div class="section-title"><strong>强阻断</strong><span>{{ data.blockers.length }} 项</span></div>
          <div v-if="data.blockers.length" class="blocker-stack"><div v-for="blocker in data.blockers" :key="blocker.code" class="blocker blocker--danger">{{ blocker.message }}</div></div>
          <div v-else class="all-clear">当前无系统已确认的强阻断条件</div>
        </section>
      </div>

      <section class="metric-grid operational-metrics">
        <MetricCard label="必传单证" :value="`${metrics.documents?.approved || 0}/${metrics.documents?.required || 0}`" hint="已审核 / 已配置必传" />
        <MetricCard label="列次 / 铁路计划" :value="`${metrics.railway?.train_groups || 0}/${metrics.railway?.plans || 0}`" hint="列次 / 计划" />
        <MetricCard label="汽车运输" :value="`${metrics.transport?.completed_tasks || 0}/${metrics.transport?.tasks || 0}`" hint="已完成 / 总任务" />
        <MetricCard label="称重记录" :value="metrics.weighing?.records || 0" :hint="`异常 ${metrics.weighing?.abnormal_records || 0} 条`" :tone="metrics.weighing?.abnormal_records ? 'danger' : 'success'" />
        <MetricCard label="质检报告" :value="metrics.quality?.reports || 0" :hint="`已审核 ${metrics.quality?.reviewed_reports || 0} 份`" />
        <MetricCard label="分合同结算" :value="(metrics.settlement?.purchase || 0) + (metrics.settlement?.sales || 0)" hint="采购 + 销售，不使用固定张数判断" />
        <MetricCard label="实物库存" :value="metrics.inventory?.physical || 0" hint="当前实物库存记录" />
        <MetricCard label="到站签收" :value="`${metrics.handling?.confirmed_receipts || 0}/${metrics.handling?.receipts || 0}`" hint="已确认 / 总收货单" />
      </section>

      <div class="detail-grid">
        <section class="erp-panel">
          <div class="section-title"><div><strong>列次进度</strong><span>计划数量可配置，不固定为三列。</span></div><el-button link type="primary" @click="router.push(`/project/${project.id}/trains`)">管理列次</el-button></div>
          <div v-if="data.train_groups.length" class="train-list">
            <article v-for="(train, index) in data.train_groups" :key="train.id" class="train-card">
              <span class="train-index">{{ String(index + 1).padStart(2, '0') }}</span>
              <div><strong>{{ train.train_group_code }}</strong><small>{{ train.train_no || '未填写列次' }}</small></div>
              <div><span>计划</span><strong>{{ formatWeight(train.planned_qty) }}</strong></div>
              <div><span>实际</span><strong>{{ formatWeight(train.actual_qty) }}</strong></div>
              <el-tag>{{ trainStatusLabel(train.status) }}</el-tag>
            </article>
          </div>
          <div v-else class="empty-state">尚未建立列次。</div>
        </section>

        <section class="erp-panel">
          <div class="section-title"><strong>异常预览</strong><el-button link type="primary" @click="router.push(`/project/exception?project=${project.id}`)">处理异常</el-button></div>
          <div v-if="activeExceptions.length" class="exception-list">
            <article v-for="item in activeExceptions.slice(0, 5)" :key="item.id"><el-tag type="danger" size="small">{{ item.severity }}</el-tag><div><strong>{{ item.exception_no }}</strong><p>{{ item.description }}</p></div></article>
          </div>
          <div v-else class="empty-state">当前无未关闭异常。</div>
        </section>
      </div>

      <section class="erp-panel timeline-preview">
        <div class="section-title"><strong>统一时间轴</strong><el-button link type="primary" @click="router.push(`/project/${project.id}/timeline`)">完整时间轴</el-button></div>
        <el-timeline v-if="data.timeline.length" class="audit-timeline">
          <el-timeline-item v-for="item in data.timeline.slice(0, 6)" :key="`${item.source_type}-${item.source_id}`" :timestamp="formatDateTime(item.happened_at)" placement="top">
            <strong>{{ item.title }}</strong><p>{{ item.summary }}<template v-if="item.operator"> · {{ item.operator }}</template></p>
          </el-timeline-item>
        </el-timeline>
        <div v-else class="empty-state">暂无跨模块业务事件。</div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProcessRail from '@/components/ProcessRail.vue'
import {
  projectStatusLabel, projectStatusType, stageStateLabel, stageStateType,
} from '@/config/project'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const errorMessage = ref('')
const data = reactive({ project: {}, status_label: '', contracts: [], progress: 0, next_action: {}, blockers: [], stages: [], metrics: {}, train_groups: [], timeline: [], exceptions: [] })
const project = computed(() => data.project || {})
const metrics = computed(() => data.metrics || {})
const activeStage = computed(() => data.stages.find((stage) => !['complete', 'not_applicable'].includes(stage.state))?.key || 'settlement')
const activeExceptions = computed(() => data.exceptions.filter((item) => !['resolved', 'closed'].includes(item.status)))
const plannedQty = computed(() => data.contracts.find((item) => item.role === 'purchase' && item.is_primary)?.planned_qty
  || data.train_groups.reduce((sum, item) => sum + Number(item.planned_qty || 0), 0) || null)

const loadWorkbench = async () => {
  loading.value = true
  errorMessage.value = ''
  try { Object.assign(data, (await api.get(`/project/projects/${route.params.id}/workbench/`)).data) }
  catch (error) { errorMessage.value = error.response?.status === 404 ? '批次不存在或当前账号不可见。' : '批次工作台加载失败，请检查服务状态。' }
  finally { loading.value = false }
}
const openRoute = (target) => {
  if (!target) return
  const [path, queryString = ''] = target.split('?')
  const params = new URLSearchParams(queryString)
  if (!params.has('project')) params.set('project', project.value.id)
  const primary = data.contracts.find((item) => item.is_primary)
  if (primary && !params.has('contract')) params.set('contract', primary.contract)
  if (data.train_groups[0] && !params.has('train_group')) params.set('train_group', data.train_groups[0].id)
  router.push(`${path}?${params.toString()}`)
}
const formatWeight = (value) => value === null || value === undefined || value === '' ? '待确认' : `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`
const formatDate = (value) => value ? new Intl.DateTimeFormat('zh-CN').format(new Date(value)) : '待确认'
const formatDateTime = (value) => value ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '—'
const trainStatusLabel = (value) => ({ pending: '待发运', in_transit: '运输中', arrived: '已到站', unloading: '卸货中', completed: '已完成', cancelled: '已取消' }[value] || value)
onMounted(loadWorkbench)
</script>

<style scoped>
.project-workbench { width: 100%; max-width: none; margin: 0; }
.batch-hero { display: grid; grid-template-columns: 150px 1fr; gap: 24px; align-items: stretch; }
.batch-hero__summary { display: grid; place-items: center; align-content: center; padding: 14px; border-right: 1px solid var(--erp-border); }
.batch-hero__summary strong { margin-top: 13px; color: var(--erp-navy-900); font-size: 34px; }
.batch-hero__summary span { color: var(--erp-text-muted); font-size: 12px; }
.hero-content { display: grid; gap: 16px; }
.hero-content dl { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 15px 26px; margin: 0; }
.hero-content dt { color: var(--erp-text-muted); font-size: 12px; }
.hero-content dd { margin: 5px 0 0; color: var(--erp-navy-900); font-size: 14px; font-weight: 700; }
.contract-summary { display: flex; flex-wrap: wrap; gap: 8px; }
.contract-summary > span { min-width: 210px; padding: 9px 11px; border: 1px solid var(--erp-border); border-radius: 5px; background: var(--erp-surface-soft); }
.contract-summary em, .contract-summary strong, .contract-summary small { display: block; }
.contract-summary em { color: var(--erp-primary); font-size: 10px; font-style: normal; }
.contract-summary strong { margin-top: 2px; color: var(--erp-navy-900); font-size: 12px; }
.contract-summary small { margin-top: 2px; color: var(--erp-text-muted); }
.contract-summary b { margin-left: 6px; color: var(--erp-orange); }
.process-panel, .operational-metrics, .timeline-preview { margin-top: 16px; }
.section-title { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 16px; }
.section-title strong, .section-title span { display: block; }
.section-title strong { color: var(--erp-navy-900); font-size: 15px; }
.section-title span { margin-top: 4px; color: var(--erp-text-muted); font-size: 12px; }
.stage-detail-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-top: 18px; }
.stage-card { display: grid; grid-template-columns: 1fr auto; gap: 6px; padding: 11px; border: 1px solid var(--erp-border); border-left-width: 3px; border-radius: 5px; background: #fff; text-align: left; cursor: pointer; }
.stage-card--complete { border-left-color: var(--erp-success); }.stage-card--in_progress { border-left-color: var(--erp-primary); }.stage-card--manual_confirm { border-left-color: var(--erp-warning); }.stage-card--blocked { border-left-color: var(--erp-danger); }
.stage-card > span { color: var(--erp-navy-900); font-size: 12px; font-weight: 800; }
.stage-card p { grid-column: 1 / -1; margin: 0; color: var(--erp-text-muted); font-size: 11px; line-height: 1.45; }
.control-grid { display: grid; grid-template-columns: minmax(300px, .85fr) minmax(420px, 1.6fr); gap: 16px; margin-top: 16px; }
.next-action-panel { border-left: 4px solid var(--erp-orange) !important; background: linear-gradient(110deg, #fff, #fff9f4); }
.panel-kicker { color: var(--erp-orange); font-size: 11px; font-weight: 800; letter-spacing: .15em; }
.next-action-panel h2 { margin: 9px 0 6px; color: var(--erp-navy-900); font-size: 20px; }
.next-action-panel p { margin: 0 0 16px; color: var(--erp-text-muted); font-size: 13px; }
.blocker-stack { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
.blocker { padding: 11px 12px; border-left: 3px solid var(--erp-danger); border-radius: 4px; background: #fff4f4; color: #8b3333; font-size: 12px; }
.all-clear { padding: 14px; border-left: 3px solid var(--erp-success); background: #effaf5; color: var(--erp-success); font-size: 12px; }
.detail-grid { display: grid; grid-template-columns: 1.15fr .85fr; gap: 16px; margin-top: 16px; }
.train-list { display: grid; gap: 9px; }
.train-card { display: grid; grid-template-columns: 42px 1fr .75fr .75fr auto; gap: 14px; align-items: center; padding: 13px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.train-index { color: var(--erp-border-strong); font-size: 20px; font-weight: 900; }
.train-card strong, .train-card small, .train-card div > span { display: block; }
.train-card small, .train-card div > span { margin-top: 3px; color: var(--erp-text-muted); font-size: 12px; }
.exception-list { display: grid; gap: 8px; }
.exception-list article { display: flex; gap: 9px; padding: 10px; border: 1px solid var(--erp-border); border-radius: 5px; }
.exception-list strong { color: var(--erp-navy-900); font-size: 12px; }.exception-list p { margin: 4px 0 0; color: var(--erp-text-muted); font-size: 11px; }
.audit-timeline { padding-left: 4px; }.audit-timeline strong { font-size: 13px; }.audit-timeline p { margin: 5px 0 0; color: var(--erp-text-muted); font-size: 12px; }
.empty-state { padding: 20px; color: var(--erp-text-muted); text-align: center; }
@media (max-width: 1250px) { .detail-grid { grid-template-columns: 1fr; } .stage-detail-grid { grid-template-columns: repeat(2, 1fr); } }
</style>
