<template>
  <div class="page-container">
    <div class="page-header">
      <h2>重量差分析</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      分析同一批次内各次运输的重量偏差，异常偏差（超±3%）标红提示。
    </el-alert>

    <!-- 统计 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalTrips }}</div><div class="stat-label">总运输趟次</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.avgDiffPct }}%</div><div class="stat-label">平均偏差率</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.abnormalTrips }}</div><div class="stat-label">异常趟次</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.totalNet }}</div><div class="stat-label">净重合计(吨)</div></div></el-col>
    </el-row>

    <el-table :data="trips" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="trip_no" label="行程编号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="trip_count" label="第几次" width="80" align="center" />
      <el-table-column prop="tare_record.weight" label="皮重(吨)" width="100" align="right">
        <template #default="{ row }">{{ row.tare_record?.weight || '-' }}</template>
      </el-table-column>
      <el-table-column prop="gross_record.weight" label="毛重(吨)" width="100" align="right">
        <template #default="{ row }">{{ row.gross_record?.weight || '-' }}</template>
      </el-table-column>
      <el-table-column prop="net_weight" label="净重(吨)" width="100" align="right">
        <template #default="{ row }"><b>{{ row.net_weight }}</b></template>
      </el-table-column>
      <el-table-column label="偏差(吨)" width="100" align="right">
        <template #default="{ row }">
          <span v-if="row.diff_from_avg !== null" :style="{ color: Math.abs(row.diff_from_avg) > row.threshold ? '#F56C6C' : '#67C23A' }">
            {{ row.diff_from_avg > 0 ? '+' : '' }}{{ row.diff_from_avg?.toFixed(3) }}
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="偏差率" width="100" align="right">
        <template #default="{ row }">
          <span v-if="row.diff_pct !== null" :style="{ color: Math.abs(row.diff_pct) > 3 ? '#F56C6C' : '#67C23A' }">
            {{ row.diff_pct > 0 ? '+' : '' }}{{ row.diff_pct?.toFixed(2) }}%
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.diff_pct !== null && Math.abs(row.diff_pct) > 3" type="danger" size="small">异常</el-tag>
          <el-tag v-else-if="row.diff_pct !== null" type="success" size="small">正常</el-tag>
          <el-tag v-else type="info" size="small">-</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
    </el-table>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'

const trips = ref([])

const stats = computed(() => {
  const withNet = trips.value.filter(t => t.net_weight)
  const nets = withNet.map(t => Number(t.net_weight))
  const avg = nets.length ? nets.reduce((s, v) => s + v, 0) / nets.length : 0
  const threshold = avg * 0.03
  return {
    totalTrips: withNet.length,
    avgDiffPct: avg ? ((nets.reduce((s, v) => s + Math.abs(v - avg), 0) / nets.length / avg) * 100).toFixed(2) : '0',
    abnormalTrips: withNet.filter(t => Math.abs(Number(t.net_weight) - avg) > threshold).length,
    totalNet: nets.reduce((s, v) => s + v, 0).toFixed(3),
  }
})

const loadTrips = async () => {
  const { data } = await api.get('weighing/trips/')
  const list = (data.results || data).filter(t => t.net_weight)
  const nets = list.map(t => Number(t.net_weight))
  const avg = nets.length ? nets.reduce((s, v) => s + v, 0) / nets.length : 0
  const threshold = avg * 0.03
  trips.value = list.map(t => {
    const net = Number(t.net_weight)
    return {
      ...t,
      diff_from_avg: nets.length > 1 ? (net - avg) : null,
      diff_pct: nets.length > 1 && avg ? ((net - avg) / avg * 100) : null,
      threshold: threshold,
    }
  })
}

onMounted(loadTrips)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.danger { background:#fef0f0; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
