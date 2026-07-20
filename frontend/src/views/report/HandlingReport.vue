<template>
  <div class="page-container">
    <div class="page-header"><h2>装卸作业报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.totalTasks }}</div><div class="stat-label">作业总数</div></div></el-col>
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">{{ stats.completed }}</div><div class="stat-label">已完成</div></div></el-col>
      <el-col :span="6"><div class="stat-card warning"><div class="stat-num">{{ stats.avgHours }}h</div><div class="stat-label">平均作业时长</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.totalQty }}吨</div><div class="stat-label">总装卸量</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="site_name" label="作业地点" min-width="180" />
      <el-table-column prop="task_type" label="作业类型" width="100">
        <template #default="{row}">{{ row.task_type === 'loading' ? '装车' : '卸货' }}</template>
      </el-table-column>
      <el-table-column prop="quantity" label="数量(吨)" width="110" align="right" />
      <el-table-column prop="start_time" label="开始时间" width="160" />
      <el-table-column prop="end_time" label="完成时间" width="160" />
      <el-table-column prop="duration_hours" label="时长(h)" width="90" align="right" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="row.status==='completed'?'success':'warning'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([])
const stats = computed(() => ({
  totalTasks: records.value.length,
  completed: records.value.filter(r => r.status === 'completed').length,
  avgHours: records.value.length ? (records.value.reduce((s,r) => s+Number(r.duration_hours||0), 0)/records.value.length).toFixed(1) : '0.0',
  totalQty: records.value.reduce((s,r) => s+Number(r.quantity||0), 0).toFixed(1),
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/handling/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '装卸作业报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:16px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.warning { background:#fdf6ec; }
.stat-num { font-size:28px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
