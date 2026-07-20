<template>
  <div class="page-container">
    <div class="page-header"><h2>单证完成率报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">单证总数</div></div></el-col>
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">{{ stats.completed }}</div><div class="stat-label">已完成</div></div></el-col>
      <el-col :span="6"><div class="stat-card warning"><div class="stat-num">{{ stats.pending }}</div><div class="stat-label">待办理</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.rate }}%</div><div class="stat-label">完成率</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="cert_type" label="单证类型" width="130" />
      <el-table-column prop="total_count" label="应办数量" width="100" align="center" />
      <el-table-column prop="completed_count" label="已完成" width="100" align="center" />
      <el-table-column prop="pending_count" label="待办理" width="100" align="center" />
      <el-table-column prop="completion_rate" label="完成率" width="100" align="center">
        <template #default="{row}"><el-tag :type="Number(row.completion_rate)>=80?'success':Number(row.completion_rate)>=50?'warning':'danger'" size="small">{{ row.completion_rate }}%</el-tag></template>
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
const stats = computed(() => {
  const total = records.value.reduce((sum, row) => sum + Number(row.total_count || 0), 0)
  const completed = records.value.reduce((sum, row) => sum + Number(row.completed_count || 0), 0)
  const pending = records.value.reduce((sum, row) => sum + Number(row.pending_count || 0), 0)
  const rate = total ? ((completed / total) * 100).toFixed(1) : '0.0'
  return { total, completed, pending, rate }
})
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/document-rate/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '单证完成率报表加载失败。'))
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
