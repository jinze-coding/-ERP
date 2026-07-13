<template>
  <div class="project-workbench">
    <PageHeader
      eyebrow="BATCH CONTROL TOWER"
      :title="project.project_name || '批次工作台'"
      :description="project.project_no ? `${project.project_no} · 从合同、运输到结算库存的统一执行视图` : '正在加载批次信息'"
    >
      <el-button @click="$router.push('/project')">返回批次列表</el-button>
      <el-button type="primary" @click="loadWorkbench">刷新</el-button>
    </PageHeader>

    <div v-if="errorMessage" class="error-panel">{{ errorMessage }}</div>
    <el-skeleton v-if="loading" :rows="12" animated />

    <template v-else-if="project.id">
      <section class="erp-panel batch-hero">
        <div class="batch-hero__summary">
          <StatusTag :value="project.status" :label="data.status_label" />
          <strong>{{ data.progress }}%</strong>
          <span>总体进度</span>
        </div>
        <dl>
          <div><dt>采购合同</dt><dd>{{ project.purchase_contract_no || '待关联' }}</dd></div>
          <div><dt>销售合同</dt><dd>{{ project.sale_contract_no || '待关联' }}</dd></div>
          <div><dt>收货单位</dt><dd>{{ project.receiver_name || '待确认' }}</dd></div>
          <div><dt>到站 / 卸货地</dt><dd>{{ project.arrival_station_name || '待确认' }} / {{ project.unload_place || '待确认' }}</dd></div>
          <div><dt>批次数量</dt><dd>{{ formatWeight(project.actual_qty) }}</dd></div>
          <div><dt>计划到站</dt><dd>{{ formatDate(project.plan_arrival_date) }}</dd></div>
        </dl>
      </section>

      <section class="erp-panel process-panel">
        <div class="section-title"><div><strong>批次执行链</strong><span>完成状态来自当前数据库记录，不在前端推断业务结果。</span></div></div>
        <ProcessRail :stages="data.stages" :active-key="activeStage" />
      </section>

      <div class="control-grid">
        <section class="erp-panel next-action-panel">
          <div class="panel-kicker">NEXT ACTION</div>
          <h2>{{ data.next_action.title }}</h2>
          <p>{{ data.next_action.hint }}</p>
          <el-button type="warning" @click="openStageRoute">进入办理页面</el-button>
        </section>
        <section class="erp-panel blockers-panel">
          <div class="section-title"><strong>阻断条件</strong><span>{{ data.blockers.length }} 项</span></div>
          <div v-if="data.blockers.length" class="blocker-stack">
            <div v-for="blocker in data.blockers" :key="blocker.code" :class="`blocker blocker--${blocker.level}`">
              {{ blocker.message }}
            </div>
          </div>
          <div v-else class="all-clear">当前无系统已识别的阻断条件</div>
        </section>
      </div>

      <section class="metric-grid operational-metrics">
        <MetricCard label="必传资料" :value="`${metrics.documents?.approved || 0}/${metrics.documents?.required || 0}`" hint="已审核 / 应上传" :tone="metrics.documents?.missing_or_unapproved ? 'warning' : 'success'" />
        <MetricCard label="铁路列车" :value="`${metrics.railway?.arrived_train_groups || 0}/${metrics.railway?.train_groups || 0}`" hint="已到站 / 已建组" />
        <MetricCard label="汽车任务" :value="`${metrics.transport?.completed_tasks || 0}/${metrics.transport?.tasks || 0}`" hint="已完成 / 总任务" />
        <MetricCard label="称重记录" :value="metrics.weighing?.records || 0" :hint="`异常 ${metrics.weighing?.abnormal_records || 0} 条`" :tone="metrics.weighing?.abnormal_records ? 'danger' : 'success'" />
        <MetricCard label="质检报告" :value="metrics.quality?.reports || 0" :hint="`结算依据 ${metrics.quality?.settlement_reports || 0} 份`" />
        <MetricCard label="结算单" :value="(metrics.settlement?.purchase || 0) + (metrics.settlement?.sales || 0)" :hint="`已闭环 ${metrics.settlement?.completed || 0}`" />
        <MetricCard label="实物库存" :value="metrics.inventory?.physical || 0" hint="当前实物库存记录" />
        <MetricCard label="到站签收" :value="`${metrics.handling?.confirmed_receipts || 0}/${metrics.handling?.receipts || 0}`" hint="已确认 / 总收货单" />
      </section>

      <div class="detail-grid">
        <section class="erp-panel">
          <div class="section-title"><strong>三列火车进度</strong><el-button link type="primary" @click="$router.push('/project/vehicle-group')">管理列车组</el-button></div>
          <div v-if="data.train_groups.length" class="train-list">
            <article v-for="(train, index) in data.train_groups" :key="train.id" class="train-card">
              <span class="train-index">0{{ index + 1 }}</span>
              <div><strong>{{ train.train_group_code }}</strong><small>{{ train.train_no || '未填写车次' }}</small></div>
              <div><span>计划</span><strong>{{ formatWeight(train.planned_qty) }}</strong></div>
              <div><span>实际</span><strong>{{ formatWeight(train.actual_qty) }}</strong></div>
              <StatusTag :value="train.status" :label="trainStatusLabel(train.status)" />
            </article>
          </div>
          <div v-else class="empty-state">尚未建立列车组。</div>
        </section>

        <section class="erp-panel">
          <div class="section-title"><strong>时间轴与审计</strong><el-button link type="primary" @click="$router.push(`/project/timeline/${project.id}`)">完整时间轴</el-button></div>
          <el-timeline v-if="data.timeline.length" class="audit-timeline">
            <el-timeline-item v-for="item in [...data.timeline].reverse().slice(0, 6)" :key="item.id" :timestamp="formatDateTime(item.event_time)" placement="top">
              <strong>{{ item.remark || eventLabel(item.event_type) }}</strong>
              <p>{{ item.operator ? `操作人：${item.operator}` : '系统记录' }}</p>
            </el-timeline-item>
          </el-timeline>
          <div v-else class="empty-state">暂无状态历史。</div>
        </section>
      </div>

      <section class="erp-panel quick-links">
        <div class="section-title"><strong>按阶段继续办理</strong><span>专业人员仍可进入集中处理中心</span></div>
        <div class="quick-link-grid">
          <button v-for="link in stageLinks" :key="link.path" type="button" @click="$router.push(link.path)">
            <strong>{{ link.label }}</strong><span>{{ link.hint }}</span>
          </button>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import ProcessRail from '@/components/ProcessRail.vue'
import MetricCard from '@/components/MetricCard.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const errorMessage = ref('')
const data = reactive({ project: {}, status_label: '', progress: 0, next_action: {}, blockers: [], stages: [], metrics: {}, train_groups: [], timeline: [], exceptions: [] })
const project = computed(() => data.project || {})
const metrics = computed(() => data.metrics || {})
const activeStage = computed(() => data.stages.find((stage) => !stage.complete)?.key || 'settlement')
const stageLinks = [
  { label: '合同与单证', hint: '核对合同、必传资料和审核状态', path: '/document/upload' },
  { label: '80%资金', hint: '付款申请、登记和收款核对', path: '/payment/request' },
  { label: '铁路与请车', hint: '计划、请车和三列车组织', path: '/logistics/request' },
  { label: '到站与装卸', hint: '到站通知、条件、短倒和签收', path: '/handling' },
  { label: '两端过磅', hint: '出发、到达和异常复磅', path: '/weighing/departure' },
  { label: '质检与结算', hint: '列车送检、最终报告和尾款', path: '/quality' },
]
const stageRoute = {
  contract: '/contract', documents: '/document/upload', funds: '/payment/request', vehicle: '/logistics/request',
  railway: '/logistics/railway', arrival: '/handling/arrival-notice', weighing: '/weighing/departure',
  quality: '/quality/request', settlement: '/settlement',
}

const loadWorkbench = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const response = await api.get(`/project/projects/${route.params.id}/workbench/`)
    Object.assign(data, response.data)
  } catch (error) {
    errorMessage.value = error.response?.status === 404 ? '批次不存在或当前账号不可见。' : '批次工作台加载失败，请检查服务状态。'
  } finally {
    loading.value = false
  }
}
const openStageRoute = () => router.push(stageRoute[activeStage.value] || '/project')
const formatWeight = (value) => value === null || value === undefined || value === '' ? '待确认' : `${Number(value).toLocaleString('zh-CN', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} 吨`
const formatDate = (value) => value ? new Intl.DateTimeFormat('zh-CN').format(new Date(value)) : '待确认'
const formatDateTime = (value) => value ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '—'
const trainStatusLabel = (value) => ({ pending: '待发运', in_transit: '运输中', arrived: '已到站', unloading: '卸货中', completed: '已完成', cancelled: '已取消' }[value] || value)
const eventLabel = (value) => ({ created: '创建批次', status_change: '状态变更', exception_reported: '异常上报', exception_resolved: '异常解决' }[value] || value)
onMounted(loadWorkbench)
</script>

<style scoped>
.project-workbench { width: 100%; max-width: none; margin: 0; }
.batch-hero { display: grid; grid-template-columns: 150px 1fr; gap: 26px; align-items: center; }
.batch-hero__summary { display: grid; place-items: center; padding: 14px; border-right: 1px solid var(--erp-border); }
.batch-hero__summary strong { margin-top: 13px; color: var(--erp-navy-900); font-size: 34px; }
.batch-hero__summary span:last-child { color: var(--erp-text-muted); font-size: 12px; }
.batch-hero dl { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 17px 28px; margin: 0; }
.batch-hero dt { color: var(--erp-text-muted); font-size: 12px; }
.batch-hero dd { margin: 5px 0 0; color: var(--erp-navy-900); font-size: 14px; font-weight: 700; }
.process-panel { margin-top: 16px; }
.section-title { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 16px; }
.section-title strong, .section-title span { display: block; }
.section-title strong { color: var(--erp-navy-900); font-size: 15px; }
.section-title span { margin-top: 4px; color: var(--erp-text-muted); font-size: 12px; }
.control-grid { display: grid; grid-template-columns: minmax(280px, .8fr) minmax(420px, 1.7fr); gap: 16px; margin-top: 16px; }
.next-action-panel { border-left: 4px solid var(--erp-orange) !important; background: linear-gradient(110deg, #fff, #fff9f4); }
.panel-kicker { color: var(--erp-orange); font-size: 11px; font-weight: 800; letter-spacing: .15em; }
.next-action-panel h2 { margin: 9px 0 6px; color: var(--erp-navy-900); font-size: 20px; }
.next-action-panel p { margin: 0 0 16px; color: var(--erp-text-muted); font-size: 13px; }
.blocker-stack { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
.blocker { padding: 11px 12px; border-left: 3px solid var(--erp-warning); border-radius: 4px; background: #fff9eb; color: #76571a; font-size: 12px; }
.blocker--danger { border-left-color: var(--erp-danger); background: #fff4f4; color: #8b3333; }
.all-clear { padding: 14px; border-left: 3px solid var(--erp-success); background: #effaf5; color: var(--erp-success); font-size: 12px; }
.operational-metrics { margin-top: 16px; }
.detail-grid { display: grid; grid-template-columns: 1.2fr .8fr; gap: 16px; margin-top: 16px; }
.train-list { display: grid; gap: 9px; }
.train-card { display: grid; grid-template-columns: 42px 1fr .75fr .75fr auto; gap: 14px; align-items: center; padding: 13px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.train-index { color: var(--erp-border-strong); font-size: 20px; font-weight: 900; }
.train-card strong, .train-card small, .train-card div > span { display: block; }
.train-card small, .train-card div > span { margin-top: 3px; color: var(--erp-text-muted); font-size: 12px; }
.audit-timeline { padding-left: 4px; }
.audit-timeline strong { font-size: 13px; }
.audit-timeline p { margin: 5px 0 0; color: var(--erp-text-muted); font-size: 12px; }
.quick-links { margin-top: 16px; }
.quick-link-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.quick-link-grid button { padding: 14px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); color: inherit; text-align: left; cursor: pointer; }
.quick-link-grid button:hover { border-color: var(--erp-primary); background: #f3f8fc; }
.quick-link-grid strong, .quick-link-grid span { display: block; }
.quick-link-grid strong { color: var(--erp-navy-800); font-size: 13px; }
.quick-link-grid span { margin-top: 5px; color: var(--erp-text-muted); font-size: 12px; line-height: 1.5; }
@media (max-width: 1100px) { .detail-grid { grid-template-columns: 1fr; } .batch-hero dl { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 760px) {
  .batch-hero { grid-template-columns: 1fr; }
  .batch-hero__summary { display: flex; justify-content: flex-start; gap: 12px; border-right: 0; border-bottom: 1px solid var(--erp-border); }
  .batch-hero__summary strong { margin: 0 0 0 auto; font-size: 25px; }
  .batch-hero dl { grid-template-columns: 1fr; }
  .control-grid { grid-template-columns: 1fr; }
  .blocker-stack, .quick-link-grid { grid-template-columns: 1fr; }
  .train-card { grid-template-columns: 34px 1fr auto; }
  .train-card > div:nth-of-type(2), .train-card > div:nth-of-type(3) { display: none; }
}
</style>
