<template>
  <div class="page-container">
    <div class="page-header"><h2>过磅差异报表</h2></div>
    <el-alert type="warning" :closable="false" style="margin-bottom:16px">
      当前模型未记录理论重量；本表展示真实皮重、毛重、净重、差异阈值和异常标记。
    </el-alert>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="weighing_no" label="过磅单号" width="160" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column prop="tare_weight" label="皮重(吨)" width="110" align="right" />
      <el-table-column prop="gross_weight" label="毛重(吨)" width="110" align="right" />
      <el-table-column prop="net_weight" label="净重(吨)" width="110" align="right" />
      <el-table-column prop="diff_threshold" label="差异阈值(吨)" width="130" align="right" />
      <el-table-column prop="abnormal_flag" label="异常" width="90" align="center">
        <template #default="{row}"><el-tag :type="row.abnormal_flag === 'Y' ? 'danger' : 'success'" size="small">{{ row.abnormal_flag === 'Y' ? '异常' : '正常' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="status" label="趟次状态" width="120" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([])
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/weighing-diff/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '过磅差异报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
