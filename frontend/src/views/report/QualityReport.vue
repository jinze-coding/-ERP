<template>
  <div class="page-container">
    <div class="page-header"><h2>质检结果报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">{{ stats.qualified }}</div><div class="stat-label">合格批次</div></div></el-col>
      <el-col :span="6"><div class="stat-card danger"><div class="stat-num">{{ stats.unqualified }}</div><div class="stat-label">不合格记录</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.qualifiedRate }}%</div><div class="stat-label">合格率</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.pending }}</div><div class="stat-label">检测处理中</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="sample_no" label="样品编号" width="140" />
      <el-table-column prop="product_name" label="货品" min-width="150" />
      <el-table-column prop="submit_date" label="送检日期" width="120" />
      <el-table-column prop="report_date" label="报告日期" width="120" />
      <el-table-column prop="result" label="检测结论" min-width="150" />
      <el-table-column prop="status" label="状态" width="100" align="center">
        <template #default="{row}"><el-tag :type="row.status==='qualified'?'success':row.status==='unqualified'?'danger':'warning'" size="small">{{ statusMap[row.status] || row.status }}</el-tag></template>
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
const statusMap = { pending:'待检', sampled:'已取样', testing:'检测中', qualified:'合格', unqualified:'不合格' }
const stats = computed(() => {
  const qualified = records.value.filter(r => r.status === 'qualified').length
  const unqualified = records.value.filter(r => r.status === 'unqualified').length
  const completed = qualified + unqualified
  const pending = records.value.length - completed
  const qualifiedRate = completed ? ((qualified/completed)*100).toFixed(1) : '0.0'
  return { qualified, unqualified, pending, qualifiedRate }
})
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/quality/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '质检结果报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:16px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.danger { background:#fef0f0; }
.stat-num { font-size:28px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
