<template>
  <div class="page-container">
    <div class="page-header"><h2>单车运输报表</h2><el-button type="primary" @click="loadData">刷新</el-button></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">运输任务</div></div></el-col>
      <el-col :span="4"><div class="stat-card primary"><div class="stat-num">{{ stats.inTransit }}</div><div class="stat-label">运输中</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.completed }}</div><div class="stat-label">已完成</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column prop="driver_name" label="司机" width="100" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="cargo_description" label="货品" min-width="150" />
      <el-table-column prop="cargo_weight" label="数量(吨)" width="100" align="right">
        <template #default="{row}"><b>{{ row.cargo_weight }}</b></template>
      </el-table-column>
      <el-table-column prop="origin_site_name" label="发货地" min-width="120" />
      <el-table-column prop="destination_site_name" label="目的地" min-width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="actual_departure_time" label="发车时间" width="160" />
      <el-table-column prop="actual_arrival_time" label="到达时间" width="160" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([])
const statusMap = { pending_assign:'待分配', assigned:'已分配', pending_depart:'待出发', in_transit:'运输中', arrived:'已到达', completed:'已完成', exception:'异常', cancelled:'已取消' }
const statusTag = { pending_assign:'warning', assigned:'info', pending_depart:'warning', in_transit:'primary', arrived:'success', completed:'success', exception:'danger', cancelled:'info' }
const stats = computed(() => ({
  total: records.value.length,
  inTransit: records.value.filter(r=>r.status==='in_transit'||r.status==='pending_depart').length,
  completed: records.value.filter(r=>r.status==='completed').length,
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'logistics/dispatch-tasks/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '单车运输报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.primary { background:#ecf5ff; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
