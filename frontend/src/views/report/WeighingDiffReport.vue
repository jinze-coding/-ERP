<template>
  <div class="page-container">
    <div class="page-header"><h2>过磅差异报表</h2></div>
    <el-alert type="warning" :closable="false" style="margin-bottom:16px">
      显示皮重、毛重、净重与理论值的差异，超过阈值的记录标红。
    </el-alert>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="weighing_no" label="过磅单号" width="160" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column prop="tare_weight" label="皮重(kg)" width="110" align="right" />
      <el-table-column prop="gross_weight" label="毛重(kg)" width="110" align="right" />
      <el-table-column prop="net_weight" label="净重(kg)" width="110" align="right" />
      <el-table-column prop="theory_weight" label="理论重量(kg)" width="130" align="right" />
      <el-table-column prop="diff_weight" label="差异(kg)" width="110" align="right">
        <template #default="{row}">
          <span :style="{color: Math.abs(Number(row.diff_weight||0)) > 500 ? '#F56C6C' : '#67C23A'}">
            {{ row.diff_weight }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="diff_rate" label="差异率(%)" width="100" align="right">
        <template #default="{row}"><el-tag :type="Math.abs(Number(row.diff_rate||0))>2?'danger':'success'" size="small">{{ row.diff_rate }}%</el-tag></template>
      </el-table-column>
    </el-table>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
const records = ref([])
const loadData = async () => {
  const { data } = await api.get('report/weighing-diff/')
  records.value = (data.results || data)
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
