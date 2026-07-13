<template>
  <div class="home-page">
    <!-- ===== 1. 经营总览 ===== -->
    <div class="panel">
      <div class="panel-title">🏢 经营总览</div>
      <el-row :gutter="16">
        <el-col :span="16">
          <div class="chart-wrap">
            <div class="chart-title">项目状态分布</div>
            <div ref="projectPieRef" class="chart-box"></div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="chart-wrap">
            <div class="chart-title">合同金额统计</div>
            <div ref="contractBarRef" class="chart-box"></div>
          </div>
        </el-col>
      </el-row>
      <el-row :gutter="12" style="margin-top:16px">
        <el-col :span="4">
          <div class="stat-card primary"><div class="stat-num">{{ biz.totalProjects }}</div><div class="stat-label">项目总数</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card primary"><div class="stat-num">{{ biz.activeProjects }}</div><div class="stat-label">执行中</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card success"><div class="stat-num">{{ biz.completedProjects }}</div><div class="stat-label">已完成</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card warning"><div class="stat-num">{{ biz.totalContracts }}</div><div class="stat-label">合同总数</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card danger"><div class="stat-num">¥{{ formatAmt(biz.totalContractAmount) }}</div><div class="stat-label">合同总金额(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card info"><div class="stat-num">{{ biz.inTransitTasks }}</div><div class="stat-label">运输中</div></div>
        </el-col>
      </el-row>
    </div>

    <!-- ===== 2. 资金总览 ===== -->
    <div class="panel">
      <div class="panel-title">💰 资金总览</div>
      <el-row :gutter="16">
        <el-col :span="12">
          <div class="chart-wrap">
            <div class="chart-title">应收应付对比（万元）</div>
            <div ref="fundBarRef" class="chart-box"></div>
          </div>
        </el-col>
        <el-col :span="12">
          <div class="chart-wrap">
            <div class="chart-title">现金流分析</div>
            <div ref="fundGaugeRef" class="chart-box"></div>
          </div>
        </el-col>
      </el-row>
      <el-row :gutter="12" style="margin-top:16px">
        <el-col :span="4">
          <div class="stat-card danger"><div class="stat-num">¥{{ formatAmt(fund.totalPayable) }}</div><div class="stat-label">应付总额(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card success"><div class="stat-num">¥{{ formatAmt(fund.totalReceivable) }}</div><div class="stat-label">应收总额(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card warning"><div class="stat-num">¥{{ formatAmt(fund.paidAmount) }}</div><div class="stat-label">已付金额(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card info"><div class="stat-num">¥{{ formatAmt(fund.pendingPay) }}</div><div class="stat-label">待付款(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card primary"><div class="stat-num">¥{{ formatAmt(fund.pendingReceive) }}</div><div class="stat-label">待收款(万)</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card" :class="fund.netFlow >= 0 ? 'success' : 'danger'">
            <div class="stat-num">¥{{ formatAmt(fund.netFlow) }}</div><div class="stat-label">净现金流(万)</div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- ===== 3. 风险预警 ===== -->
    <div class="panel">
      <div class="panel-title">🚨 风险预警</div>
      <el-row :gutter="16">
        <el-col :span="12">
          <div class="chart-wrap">
            <div class="chart-title">风险雷达图</div>
            <div ref="riskRadarRef" class="chart-box"></div>
          </div>
        </el-col>
        <el-col :span="12">
          <div class="chart-wrap">
            <div class="chart-title">风险分布</div>
            <div ref="riskBarRef" class="chart-box"></div>
          </div>
        </el-col>
      </el-row>
      <el-row :gutter="12" style="margin-top:12px">
        <el-col :span="4">
          <div class="stat-card" :class="risk.overduePayments > 0 ? 'danger' : 'info'">
            <div class="stat-num">{{ risk.overduePayments }}</div><div class="stat-label">逾期付款项</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card" :class="risk.delayedProjects > 0 ? 'danger' : 'info'">
            <div class="stat-num">{{ risk.delayedProjects }}</div><div class="stat-label">延期项目</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card info"><div class="stat-num">{{ risk.inTransitLong }}</div><div class="stat-label">在途超7天</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card warning"><div class="stat-num">{{ risk.pendingQuality }}</div><div class="stat-label">待质检批次</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card info"><div class="stat-num">{{ risk.pendingSettlement }}</div><div class="stat-label">待结算合同</div></div>
        </el-col>
        <el-col :span="4">
          <div class="stat-card danger"><div class="stat-num">{{ risk.totalAlerts }}</div><div class="stat-label">风险总数</div></div>
        </el-col>
      </el-row>
    </div>

    <!-- ===== 4. 批次进度 ===== -->
    <div class="panel">
      <div class="panel-title">📦 批次进度</div>
      <el-row :gutter="16">
        <el-col :span="16">
          <div class="chart-wrap">
            <div class="chart-title">项目甘特图</div>
            <div ref="ganttRef" class="chart-box"></div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="chart-wrap">
            <div class="chart-title">批次状态占比</div>
            <div ref="batchPieRef" class="chart-box"></div>
          </div>
        </el-col>
      </el-row>
      <el-row :gutter="12" style="margin-top:12px">
        <el-col :span="3" v-for="(count, status) in batch.progress" :key="status">
          <div class="stat-card" :class="statusColor[status]">
            <div class="stat-num">{{ count }}</div><div class="stat-label">{{ statusMap[status] }}</div>
          </div>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import api from '@/api/axios'

const formatAmt = (v) => { if (!v && v !== 0) return '0'; return (Number(v) / 10000).toFixed(1) }

const projectPieRef = ref(null)
const contractBarRef = ref(null)
const fundBarRef = ref(null)
const fundGaugeRef = ref(null)
const riskRadarRef = ref(null)
const riskBarRef = ref(null)
const ganttRef = ref(null)
const batchPieRef = ref(null)

let charts = {}

const statusMap = {
  draft:'草稿', pending_doc:'待上传资料', pending_approval:'待审核', approved:'审核通过',
  pending_payment:'待付款', paid:'已付款', pending_vehicle:'待请车', vehicle_assigned:'已派车',
  loading:'装车中', departed:'已发运', in_transit:'在途', arrived:'已到站',
  pending_unload:'待卸货', unloading:'卸货中', unloaded:'已卸货',
  pending_weighing:'待过磅确认', pending_quality:'待质检', pending_settlement:'待结算',
  settled:'已结算', archived:'已归档', exception:'异常处理中',
}
const statusColor = {
  draft:'info', pending_doc:'info', pending_approval:'warning', approved:'success',
  pending_payment:'warning', paid:'success', pending_vehicle:'info', vehicle_assigned:'primary',
  loading:'primary', departed:'primary', in_transit:'primary', arrived:'success',
  pending_unload:'warning', unloading:'primary', unloaded:'success',
  pending_weighing:'info', pending_quality:'info', pending_settlement:'warning',
  settled:'success', archived:'info', exception:'danger',
}

const biz = reactive({ totalProjects:0, activeProjects:0, completedProjects:0, totalContracts:0, totalContractAmount:0, inTransitTasks:0 })
const fund = reactive({ totalPayable:0, totalReceivable:0, paidAmount:0, pendingPay:0, pendingReceive:0, netFlow:0 })
const risk = reactive({ overduePayments:0, delayedProjects:0, inTransitLong:0, pendingQuality:0, pendingSettlement:0,
  get totalAlerts() { return this.overduePayments + this.delayedProjects + this.inTransitLong + this.pendingQuality + this.pendingSettlement }
})
const batch = reactive({ progress: reactive({ draft:0, pending_doc:0, pending_approval:0, pending_payment:0, loading:0, departed:0, in_transit:0, arrived:0, unloaded:0, settled:0, archived:0, exception:0 }), projects: [] })

// ========== 图表渲染 ==========

const renderProjectPie = (projects) => {
  if (!projectPieRef.value) return
  const statusCounts = {}
  projects.forEach(p => {
    const s = p.status || 'draft'
    statusCounts[s] = (statusCounts[s] || 0) + 1
  })
  const option = {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0, textStyle: { fontSize: 11 } },
    color: ['#909399','#409EFF','#66b1ff','#67C23A','#F56C6C'],
    series: [{
      type: 'pie', radius: ['40%','70%'],
      label: { show: true, formatter: '{b}: {c}', fontSize: 11 },
      data: Object.entries(statusCounts).map(([k, v]) => ({ name: statusMap[k] || k, value: v }))
    }]
  }
  if (charts.projectPie) charts.projectPie.setOption(option)
  else { charts.projectPie = echarts.init(projectPieRef.value); charts.projectPie.setOption(option) }
}

const renderContractBar = (contracts) => {
  if (!contractBarRef.value) return
  const statusGroups = {}
  contracts.forEach(c => {
    const s = c.approval_status || 'pending'
    if (!statusGroups[s]) statusGroups[s] = 0
    statusGroups[s] += Number(c.total_amount || 0)
  })
  const statusName = { draft:'草稿', pending:'待审批', approved:'已审批', rejected:'已驳回', signed:'已签署' }
  const option = {
    tooltip: { trigger: 'axis', formatter: p => `${p[0].name}: ¥${(p[0].value/10000).toFixed(1)}万` },
    xAxis: { type: 'category', data: Object.keys(statusGroups).map(k => statusName[k] || k), axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', axisLabel: { formatter: v => `¥${v/10000}万`, fontSize: 10 } },
    series: [{ type: 'bar', data: Object.values(statusGroups), itemStyle: { color: '#409EFF' }, barWidth: '50%' }]
  }
  if (charts.contractBar) charts.contractBar.setOption(option)
  else { charts.contractBar = echarts.init(contractBarRef.value); charts.contractBar.setOption(option) }
}

const renderFundBar = () => {
  if (!fundBarRef.value) return
  const option = {
    tooltip: { trigger: 'axis', formatter: p => `${p[0].name}: ¥${p[0].value}万` },
    legend: { data: ['应付','应收'], bottom: 0, textStyle: { fontSize: 11 } },
    xAxis: { type: 'category', data: ['应付总额','已付','待付','应收总额','已收','待收'], axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value', axisLabel: { formatter: v => `¥${v}万`, fontSize: 10 } },
    series: [
      { name:'应付', type:'bar', data:[fund.totalPayable, fund.paidAmount, fund.pendingPay], itemStyle:{color:'#F56C6C'}, barWidth:'30%' },
      { name:'应收', type:'bar', data:[fund.totalReceivable, 0, 0], itemStyle:{color:'#67C23A'}, barWidth:'30%' }
    ]
  }
  if (charts.fundBar) charts.fundBar.setOption(option)
  else { charts.fundBar = echarts.init(fundBarRef.value); charts.fundBar.setOption(option) }
}

const renderFundGauge = () => {
  if (!fundGaugeRef.value) return
  const netVal = Math.abs(fund.netFlow)
  const maxVal = Math.max(netVal, 100)
  const option = {
    series: [{
      type: 'gauge', startAngle: 180, endAngle: 0, center: ['50%','75%'],
      min: 0, max: maxVal,
      splitNumber: 4,
      axisLine: { lineStyle: { width: 12, color: [[fund.netFlow >= 0 ? 1 : 1,'#67C23A'],[1,'#F56C6C']] } },
      pointer: { icon: 'path://M2090.36389,615.30999 L2## 0,615.30999 L2000,900.30999 L2000,600 L2## 0,600 Z', length: '65%', width: 8 },
      axisTick: { length: 4 },
      splitLine: { length: 8 },
      axisLabel: { formatter: v => `¥${v}万`, fontSize: 10 },
      detail: { formatter: v => `净现金流\n¥${v}万`, fontSize: 12, valueAnimation: true, offsetCenter: [0,'20%'] },
      data: [{ value: netVal, name: fund.netFlow >= 0 ? '资金盈余' : '资金缺口' }]
    }]
  }
  if (charts.fundGauge) charts.fundGauge.setOption(option)
  else { charts.fundGauge = echarts.init(fundGaugeRef.value); charts.fundGauge.setOption(option) }
}

const renderRiskRadar = () => {
  if (!riskRadarRef.value) return
  const maxVal = Math.max(risk.totalAlerts * 1.5, 5)
  const option = {
    tooltip: {},
    radar: {
      indicator: [
        { name: '逾期付款', max: maxVal }, { name: '延期项目', max: maxVal },
        { name: '在途超7天', max: maxVal }, { name: '待质检', max: maxVal }, { name: '待结算', max: maxVal }
      ],
      center: ['50%','55%'], radius: '65%'
    },
    series: [{
      type: 'radar', data: [{
        value: [risk.overduePayments, risk.delayedProjects, risk.inTransitLong, risk.pendingQuality, risk.pendingSettlement],
        name: '风险指标', areaStyle: { color: 'rgba(245,108,108,0.3)' },
        itemStyle: { color: '#F56C6C' }
      }]
    }]
  }
  if (charts.riskRadar) charts.riskRadar.setOption(option)
  else { charts.riskRadar = echarts.init(riskRadarRef.value); charts.riskRadar.setOption(option) }
}

const renderRiskBar = () => {
  if (!riskBarRef.value) return
  const option = {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: ['逾期付款','延期项目','在途超7天','待质检','待结算'], axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value', axisLabel: { fontSize: 10 } },
    series: [{
      type: 'bar',
      data: [risk.overduePayments, risk.delayedProjects, risk.inTransitLong, risk.pendingQuality, risk.pendingSettlement],
      itemStyle: {
        color: (p) => p.value > 0 ? '#F56C6C' : '#67C23A'
      },
      barWidth: '50%'
    }]
  }
  if (charts.riskBar) charts.riskBar.setOption(option)
  else { charts.riskBar = echarts.init(riskBarRef.value); charts.riskBar.setOption(option) }
}

const renderGantt = (projects) => {
  if (!ganttRef.value || !projects.length) return
  const today = new Date().getTime()
  const categories = projects.map(p => p.project_no)
  const minDate = Math.min(...projects.filter(p => p.start_date).map(p => new Date(p.start_date).getTime()))
  const maxDate = Math.max(...projects.filter(p => p.end_date).map(p => new Date(p.end_date).getTime()), today)
  const range = maxDate - minDate || 86400000

  const bars = projects.map(p => {
    const start = p.start_date ? new Date(p.start_date).getTime() : minDate
    const end = p.end_date ? new Date(p.end_date).getTime() : today
    const cur = today
    const color = p.status === 'settled' || p.status === 'archived' ? '#67C23A' : p.status === 'exception' ? '#F56C6C' : p.status === 'in_transit' || p.status === 'loading' ? '#409EFF' : '#909399'
    const percent = Math.min(100, Math.max(0, ((cur - start) / (end - start || 1)) * 100))
    return {
      name: p.project_no,
      value: [0, start, end, percent, p.status],
      itemStyle: { color, borderRadius: [0, 4, 4, 0] }
    }
  })

  const option = {
    tooltip: { formatter: p => `${p.name}<br/>开始: ${new Date(p.value[1]).toLocaleDateString()}<br/>结束: ${new Date(p.value[2]).toLocaleDateString()}` },
    grid: { left: 80, right: 30, top: 10, bottom: 30 },
    xAxis: { type: 'time', min: minDate - range * 0.05, max: maxDate + range * 0.05, axisLabel: { fontSize: 9, formatter: d => new Date(d).toLocaleDateString('zh-CN', { month:'2-digit', day:'2-digit' }) } },
    yAxis: { type: 'category', data: categories, axisLabel: { fontSize: 10 } },
    series: [{
      type: 'custom',
      renderItem: (params, api) => {
        const categoryIndex = api.value(0)
        const start = api.coord([api.value(1), categoryIndex])
        const end = api.coord([api.value(2), categoryIndex])
        const height = 14
        const top = start[1] - height / 2
        return { type: 'rect', shape: { x: start[0], y: top, width: end[0] - start[0], height, r: [2, 4, 4, 2] }, style: api.style() }
      },
      encode: { x: [1, 2], y: 0 },
      data: bars
    }]
  }
  if (charts.gantt) charts.gantt.setOption(option)
  else { charts.gantt = echarts.init(ganttRef.value); charts.gantt.setOption(option) }
}

const renderBatchPie = () => {
  if (!batchPieRef.value) return
  const option = {
    tooltip: { trigger: 'item' },
    color: ['#909399','#409EFF','#66b1ff','#67C23A','#F56C6C'],
    series: [{
      type: 'pie', radius: ['40%','70%'], center: ['50%','55%'],
      label: { show: true, formatter: '{b}: {c}', fontSize: 11 },
      data: Object.entries(batch.progress).filter(([,v]) => v > 0).map(([k, v]) => ({ name: statusMap[k] || k, value: v }))
    }]
  }
  if (charts.batchPie) charts.batchPie.setOption(option)
  else { charts.batchPie = echarts.init(batchPieRef.value); charts.batchPie.setOption(option) }
}

// ========== 数据加载 ==========

const loadDashboard = async () => {
  try {
    const today = new Date().toISOString().slice(0, 10)

    const [projRes, contRes, payRecRes, recRes, taskRes, settleRes] = await Promise.all([
      api.get('project/projects/').catch(() => ({ data: { results: [] } })),
      api.get('contract/contracts/').catch(() => ({ data: { results: [] } })),
      api.get('payment/records/').catch(() => ({ data: { results: [] } })),
      api.get('payment/receivables/').catch(() => ({ data: { results: [] } })),
      api.get('logistics/tasks/').catch(() => ({ data: { results: [] } })),
      api.get('payment/settlements/').catch(() => ({ data: { results: [] } })),
    ])

    const projects = projRes.data.results || projRes.data || []
    const contracts = contRes.data.results || contRes.data || []
    const payRecords = payRecRes.data.results || payRecRes.data || []
    const recRecords = recRes.data.results || recRes.data || []
    const tasks = taskRes.data.results || taskRes.data || []
    const settlements = settleRes.data.results || settleRes.data || []

    // 经营总览
    biz.totalProjects = projects.length
    biz.activeProjects = projects.filter(p => ['loading','departed','in_transit','arrived','pending_unload','unloading','unloaded','pending_weighing','pending_quality','pending_settlement'].includes(p.status)).length
    biz.completedProjects = projects.filter(p => ['settled','archived'].includes(p.status)).length
    biz.totalContracts = contracts.length
    biz.totalContractAmount = contracts.reduce((s, c) => s + Number(c.total_amount || 0), 0)
    biz.inTransitTasks = tasks.filter(t => ['in_transit','loading','departed'].includes(t.status)).length

    // 资金总览
    fund.totalPayable = payRecords.reduce((s, p) => s + Number(p.amount || 0), 0)
    fund.paidAmount = payRecords.filter(p => p.status === 'paid').reduce((s, p) => s + Number(p.amount || 0), 0)
    fund.pendingPay = fund.totalPayable - fund.paidAmount
    fund.totalReceivable = recRecords.reduce((s, p) => s + Number(p.amount || 0), 0)
    fund.pendingReceive = recRecords.filter(r => r.status !== 'settled').reduce((s, r) => s + Number(r.amount || 0), 0)
    fund.netFlow = fund.totalReceivable - fund.totalPayable

    // 风险预警
    risk.overduePayments = 0
    risk.delayedProjects = projects.filter(p => {
      if (!p.end_date) return false
      return !['settled','archived','draft'].includes(p.status) && new Date(p.end_date) < new Date(today)
    }).length
    const sevenDaysAgo = new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10)
    risk.inTransitLong = tasks.filter(t => t.status === 'in_transit' && t.depart_at && t.depart_at.slice(0, 10) < sevenDaysAgo).length
    risk.pendingQuality = projects.filter(p => p.status === 'pending_quality').length
    const settledIds = new Set(settlements.map(s => s.project))
    risk.pendingSettlement = projects.filter(p => p.status === 'pending_settlement' || (p.status === 'settled' && !settledIds.has(p.id))).length

    // 批次进度
    const sc = {}
    projects.forEach(p => {
      const s = p.status || 'draft'
      sc[s] = (sc[s] || 0) + 1
    })
    Object.keys(batch.progress).forEach(k => { batch.progress[k] = sc[k] || 0 })
    batch.projects = projects.slice(0, 10)

    // 渲染图表
    await nextTick()
    renderProjectPie(projects)
    renderContractBar(contracts)
    renderFundBar()
    renderFundGauge()
    renderRiskRadar()
    renderRiskBar()
    renderGantt(batch.projects)
    renderBatchPie()

  } catch (e) {
    console.error('Dashboard error:', e)
  }
}

const resizeCharts = () => {
  Object.values(charts).forEach(c => c?.resize())
}

onMounted(() => { loadDashboard(); window.addEventListener('resize', resizeCharts) })
onUnmounted(() => { window.removeEventListener('resize', resizeCharts); Object.values(charts).forEach(c => c?.dispose()) })
</script>

<style scoped>
.home-page { padding: 16px; display: flex; flex-direction: column; gap: 14px; }
.panel { background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.panel-title { font-size: 15px; font-weight: bold; color: #333; margin-bottom: 14px; padding-bottom: 8px; border-bottom: 2px solid #eee; }
.sub-title { font-size: 13px; font-weight: bold; color: #666; margin-bottom: 10px; }
.chart-wrap { padding: 4px 0; }
.chart-title { font-size: 12px; color: #888; margin-bottom: 6px; font-weight: 600; }
.chart-box { height: 200px; width: 100%; }
.stat-card { background: #f8f9fb; border-radius: 8px; padding: 14px 10px; text-align: center; }
.stat-card.primary { background: #ecf5ff; } .stat-card.success { background: #f0f9eb; }
.stat-card.warning { background: #fdf6ec; } .stat-card.danger { background: #fef0f0; }
.stat-card.info { background: #f4f4f5; }
.stat-num { font-size: 24px; font-weight: bold; line-height: 1.2; }
.stat-label { font-size: 12px; color: #888; margin-top: 4px; }
</style>
