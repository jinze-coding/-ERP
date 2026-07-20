<template>
  <div class="page-container">
    <div class="page-header"><h2>合同执行报表</h2>
      <el-button type="primary" @click="generate">生成报表</el-button>
    </div>
    <div class="filter-row">
      <el-select v-model="filterType" placeholder="合同类型" clearable size="small" style="width:130px" @change="loadData">
        <el-option label="采购合同" value="purchase" />
        <el-option label="销售合同" value="sales" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="执行状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" size="small" value-format="YYYY-MM-DD" style="width:260px" @change="loadData" />
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="contract_no" label="合同编号" width="160" />
      <el-table-column prop="contract_type" label="合同类型" width="100">
        <template #default="{row}"><el-tag size="small">{{ row.contract_type==='purchase'?'采购':'销售' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="product_name" label="货品" min-width="150" />
      <el-table-column prop="total_quantity" label="合同总量(吨)" width="130" align="right" />
      <el-table-column prop="delivered_quantity" label="已交货量(吨)" width="130" align="right" />
      <el-table-column prop="delivery_rate" label="交货率(%)" width="110" align="right">
        <template #default="{row}"><el-tag :type="Number(row.delivery_rate)>=80?'success':Number(row.delivery_rate)>=50?'warning':'danger'" size="small">{{ row.delivery_rate }}%</el-tag></template>
      </el-table-column>
      <el-table-column prop="status" label="执行状态" width="110">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
    </el-table>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([]), filterType = ref(''), filterStatus = ref(''), dateRange = ref([])
const statusMap = { draft:'草稿', pending:'待审核', approved:'审核通过', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', approved:'success', in_progress:'primary', completed:'success', cancelled:'danger' }
const loadData = async () => {
  const params = { page_size: 100 }
  if (filterType.value) params.contract_type = filterType.value
  if (filterStatus.value) params.status = filterStatus.value
  if (dateRange.value?.length === 2) {
    params.start_date = dateRange.value[0]
    params.end_date = dateRange.value[1]
  }
  try {
    records.value = await fetchAllPages(api, 'report/contract-execution/', { params })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '合同执行报表加载失败。'))
  }
}
const generate = async () => {
  try {
    await api.post('report/contract-execution/generate/', {})
    ElMessage.success('报表已生成')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '合同执行报表生成失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
