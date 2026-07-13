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
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="product_name" label="货品" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="100" align="right">
        <template #default="{row}"><b>{{ row.quantity }}</b></template>
      </el-table-column>
      <el-table-column prop="origin" label="发货地" min-width="120" />
      <el-table-column prop="destination" label="目的地" min-width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="depart_time" label="发车时间" width="160" />
      <el-table-column prop="arrive_time" label="到达时间" width="160" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
const records = ref([])
const statusMap = { assigned:'已分配', loading:'装货中', in_transit:'运输中', arrived:'已到达', completed:'已完成' }
const statusTag = { assigned:'info', loading:'warning', in_transit:'primary', arrived:'success', completed:'success' }
const stats = computed(() => ({
  total: records.value.length,
  inTransit: records.value.filter(r=>r.status==='in_transit'||r.status==='loading').length,
  completed: records.value.filter(r=>r.status==='completed').length,
}))
const loadData = async () => {
  const { data } = await api.get('logistics/dispatch-tasks/').catch(()=>({data:{results:[]}}))
  records.value = (data.results||data)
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
