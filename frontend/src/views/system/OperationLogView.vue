<template>
  <div class="page-container">
    <div class="page-header"><h2>操作日志</h2></div>
    <div class="filter-row">
      <el-select v-model="filterMethod" placeholder="请求方法" clearable size="small" style="width:120px" @change="loadData">
        <el-option label="GET" value="GET" /><el-option label="POST" value="POST" />
        <el-option label="PUT" value="PUT" /><el-option label="PATCH" value="PATCH" />
        <el-option label="DELETE" value="DELETE" />
      </el-select>
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" size="small" value-format="YYYY-MM-DD" style="width:260px" @change="loadData" />
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="created_at" label="操作时间" width="170" />
      <el-table-column prop="username" label="用户名" width="120" />
      <el-table-column prop="method" label="方法" width="80" align="center">
        <template #default="{row}"><el-tag :type="methodTag[row.method]" size="small">{{ row.method }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="path" label="请求路径" min-width="250" show-overflow-tooltip />
      <el-table-column prop="ip_address" label="IP" width="140" />
      <el-table-column prop="duration_ms" label="耗时(ms)" width="100" align="right">
        <template #default="{row}"><span :style="{color: Number(row.duration_ms)>1000?'#F56C6C':'#67C23A'}">{{ row.duration_ms }}</span></template>
      </el-table-column>
      <el-table-column prop="response_status" label="状态" width="80" align="center">
        <template #default="{row}"><el-tag :type="row.response_status>=400?'danger':row.response_status>=200?'success':'info'" size="small">{{ row.response_status||'-' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="error_message" label="错误信息" min-width="150" show-overflow-tooltip />
    </el-table>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
const records = ref([]), filterMethod = ref(''), dateRange = ref([])
const methodTag = { GET:'', POST:'success', PUT:'warning', PATCH:'warning', DELETE:'danger' }
const loadData = async () => {
  const { data } = await api.get('system/operation-logs/')
  let list = (data.results || data)
  if (filterMethod.value) list = list.filter(r => r.method === filterMethod.value)
  records.value = list
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
