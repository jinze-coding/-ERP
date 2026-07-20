<template>
  <div class="page-container">
    <div class="page-header"><h2>批次进度报表</h2>
      <el-button type="primary" @click="generate">生成报表</el-button>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次编号" width="150" />
      <el-table-column prop="project_name" label="批次名称" min-width="180" />
      <el-table-column prop="current_status" label="当前状态" width="120">
        <template #default="{row}"><el-tag size="small">{{ row.current_status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="progress_rate" label="进度(%)" width="150">
        <template #default="{row}">
          <el-progress :percentage="Number(row.progress_rate||0)" :color="progressColor(row.progress_rate)" />
        </template>
      </el-table-column>
      <el-table-column prop="report_date" label="报表日期" width="120" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([])
const progressColor = (v) => {
  const n = Number(v||0)
  if (n >= 80) return '#67C23A'
  if (n >= 50) return '#E6A23C'
  return '#F56C6C'
}
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/batch-progress/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '批次进度报表加载失败。'))
  }
}
const generate = async () => {
  try {
    await api.post('report/batch-progress/generate/', {})
    ElMessage.success('报表已生成')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '批次进度报表生成失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
