<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次重量汇总</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      按批次汇总所有过磅记录，显示皮重次数、毛重次数、净重合计、平均净重、重量标准差。
    </el-alert>

    <!-- 全局统计 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="3"><div class="stat-card"><div class="stat-num">{{ stats.totalProjects }}</div><div class="stat-label">项目总数</div></div></el-col>
      <el-col :span="3"><div class="stat-card"><div class="stat-num">{{ stats.totalTrips }}</div><div class="stat-label">运输趟次</div></div></el-col>
      <el-col :span="3"><div class="stat-card primary"><div class="stat-num">{{ stats.totalNet }}</div><div class="stat-label">净重合计(吨)</div></div></el-col>
      <el-col :span="3"><div class="stat-card success"><div class="stat-num">{{ stats.avgNet }}</div><div class="stat-label">场均净重(吨)</div></div></el-col>
    </el-row>

    <el-table :data="summary" stripe border style="margin-top:12px" row-key="project_id">
      <el-table-column prop="project_no" label="批次编号" width="150" />
      <el-table-column prop="project_name" label="项目名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="tare_count" label="皮重次数" width="100" align="center" />
      <el-table-column prop="gross_count" label="毛重次数" width="100" align="center" />
      <el-table-column prop="completed_trips" label="完成趟次" width="100" align="center">
        <template #default="{ row }"><el-tag type="success" size="small">{{ row.completed_trips }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="total_net" label="净重合计(吨)" width="130" align="right">
        <template #default="{ row }"><b style="color:#67C23A">{{ row.total_net?.toFixed(3) }}</b></template>
      </el-table-column>
      <el-table-column prop="avg_net" label="平均净重(吨)" width="120" align="right">
        <template #default="{ row }">{{ row.avg_net?.toFixed(3) }}</template>
      </el-table-column>
      <el-table-column prop="max_net" label="最大净重(吨)" width="120" align="right">
        <template #default="{ row }">{{ row.max_net?.toFixed(3) }}</template>
      </el-table-column>
      <el-table-column prop="min_net" label="最小净重(吨)" width="120" align="right">
        <template #default="{ row }">{{ row.min_net?.toFixed(3) }}</template>
      </el-table-column>
      <el-table-column label="偏差分析" width="100" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.std_dev !== null && row.std_dev > 1" type="warning" size="small">波动大</el-tag>
          <el-tag v-else-if="row.std_dev !== null" type="success" size="small">稳定</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const allProjects = ref([])
const allTrips = ref([])

const summary = computed(() => {
  const map = {}
  const projectMap = new Map(allProjects.value.map((project) => [project.id, project]))
  allTrips.value.forEach(t => {
    const pid = t.project
    if (!pid) return
    const project = projectMap.get(pid)
    if (!map[pid]) {
      map[pid] = { project_id: pid, project_no: t.project_no || project?.project_no || '', project_name: project?.project_name || '', status: project?.status || '',
        tare_count: 0, gross_count: 0, completed_trips: 0, nets: [], total_net: 0 }
    }
    if (t.net_weight) {
      map[pid].nets.push(Number(t.net_weight))
      map[pid].completed_trips++
    }
    if (t.tare_record) map[pid].tare_count++
    if (t.gross_record) map[pid].gross_count++
  })
  return Object.values(map).map(p => {
    const nets = p.nets
    const n = nets.length
    p.total_net = nets.reduce((s, v) => s + v, 0)
    p.avg_net = n ? p.total_net / n : 0
    p.max_net = n ? Math.max(...nets) : 0
    p.min_net = n ? Math.min(...nets) : 0
    p.std_dev = n > 1 ? Math.sqrt(nets.reduce((s, v) => s + Math.pow(v - p.avg_net, 2), 0) / n) : null
    return p
  }).sort((a, b) => b.total_net - a.total_net)
})

const stats = computed(() => {
  const all = summary.value
  const nets = all.map(p => p.total_net)
  const totalNet = nets.reduce((s, v) => s + v, 0)
  const totalTrips = all.reduce((s, p) => s + p.completed_trips, 0)
  return {
    totalProjects: all.length,
    totalTrips,
    totalNet: totalNet.toFixed(3),
    avgNet: totalTrips ? (totalNet / totalTrips).toFixed(3) : '0',
  }
})

const loadAll = async () => {
  try {
    ;[allProjects.value, allTrips.value] = await Promise.all([
      fetchAllPages(api, 'project/projects/'),
      fetchAllPages(api, 'weighing/trips/'),
    ])
  } catch (error) {
    allProjects.value = []
    allTrips.value = []
    ElMessage.error(apiErrorMessage(error, '批次重量汇总加载失败。'))
  }
}

onMounted(loadAll)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.primary { background:#ecf5ff; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:22px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
