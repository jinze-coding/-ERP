<template>
  <div class="page-container">
    <div class="page-header"><h2>利润分析报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">¥{{ stats.totalSales }}</div><div class="stat-label">销售总额(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">¥{{ stats.totalPurchase }}</div><div class="stat-label">采购总额(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">¥{{ stats.totalProfit }}</div><div class="stat-label">总利润(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.avgRate }}%</div><div class="stat-label">平均利润率</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="purchase_amount" label="采购额(元)" width="130" align="right" />
      <el-table-column prop="sales_amount" label="销售额(元)" width="130" align="right" />
      <el-table-column prop="purchase_tax" label="采购税(元)" width="120" align="right" />
      <el-table-column prop="sales_tax" label="销售税(元)" width="120" align="right" />
      <el-table-column prop="reward" label="奖励(元)" width="100" align="right" />
      <el-table-column prop="penalty" label="惩罚(元)" width="100" align="right" />
      <el-table-column prop="profit" label="利润(元)" width="120" align="right">
        <template #default="{row}"><b :style="{color: Number(row.profit)>=0?'#67C23A':'#F56C6C'}">¥{{ row.profit }}</b></template>
      </el-table-column>
      <el-table-column prop="profit_rate" label="利润率(%)" width="100" align="right">
        <template #default="{row}"><el-tag :type="Number(row.profit_rate)>=0?'success':'danger'" size="small">{{ row.profit_rate }}%</el-tag></template>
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
  totalSales: (records.value.reduce((s,r) => s+Number(r.sales_amount||0), 0)/10000).toFixed(1),
  totalPurchase: (records.value.reduce((s,r) => s+Number(r.purchase_amount||0), 0)/10000).toFixed(1),
  totalProfit: (records.value.reduce((s,r) => s+Number(r.profit||0), 0)/10000).toFixed(1),
  avgRate: records.value.length ? (records.value.reduce((s,r) => s+Number(r.profit_rate||0), 0)/records.value.length).toFixed(2) : '0.00',
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/profit-analysis/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '利润分析报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:16px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
