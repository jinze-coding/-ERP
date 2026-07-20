<template>
  <div class="page-container">
    <div class="page-header"><h2>到站到货报表</h2><el-button type="primary" @click="loadData">刷新</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">到货记录</div></div></el-col>
      <el-col :span="4"><div class="stat-card primary"><div class="stat-num">{{ stats.inTransit }}</div><div class="stat-label">运输中</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.arrived }}</div><div class="stat-label">已到达</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="110" />
      <el-table-column prop="product_name" label="货品" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="100" align="right">
        <template #default="{row}"><b>{{ row.quantity }}</b></template>
      </el-table-column>
      <el-table-column prop="origin" label="发货地" min-width="120" />
      <el-table-column prop="destination" label="目的地" min-width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="actual_arrival_date" label="实际到货日期" width="130" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([]), filterStatus = ref('')
const statusMap = { loading:'装货中', in_transit:'运输中', arrived:'已到达', unloaded:'已卸货' }
const statusTag = { loading:'warning', in_transit:'primary', arrived:'success', unloaded:'info' }
const stats = computed(() => ({
  total: records.value.length,
  inTransit: records.value.filter(r=>r.status==='in_transit').length,
  arrived: records.value.filter(r=>r.status==='arrived'||r.status==='unloaded').length,
}))
const loadData = async () => {
  try {
    const params = { page_size: 100 }
    if (filterStatus.value) params.status = filterStatus.value
    records.value = await fetchAllPages(api, 'warehouse/in-transit/', { params })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '到站到货报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.primary { background:#ecf5ff; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
