<template>
  <div class="page-container">
    <div class="page-header"><h2>质检结果报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">{{ stats.qualified }}</div><div class="stat-label">合格批次</div></div></el-col>
      <el-col :span="6"><div class="stat-card danger"><div class="stat-num">{{ stats.unqualified }}</div><div class="stat-label">不合格批次</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.qualifiedRate }}%</div><div class="stat-label">合格率</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">检测总批次</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="sample_no" label="样品编号" width="140" />
      <el-table-column prop="product_name" label="货品" min-width="150" />
      <el-table-column prop="submit_date" label="送检日期" width="120" />
      <el-table-column prop="report_date" label="报告日期" width="120" />
      <el-table-column prop="result" label="检测结论" min-width="150" />
      <el-table-column prop="qualified" label="结果" width="100" align="center">
        <template #default="{row}"><el-tag :type="row.qualified?'success':'danger'" size="small">{{ row.qualified?'合格':'不合格' }}</el-tag></template>
      </el-table-column>
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
const records = ref([])
const stats = computed(() => {
  const qualified = records.value.filter(r => r.qualified).length
  const unqualified = records.value.filter(r => !r.qualified).length
  const total = records.value.length
  const qualifiedRate = total ? ((qualified/total)*100).toFixed(1) : '0.0'
  return { qualified, unqualified, total, qualifiedRate }
})
const loadData = async () => {
  const { data } = await api.get('report/quality/')
  records.value = (data.results || data)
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
