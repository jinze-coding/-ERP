<template>
  <div class="page-container">
    <div class="page-header"><h2>库存状态报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.virtualQty }}</div><div class="stat-label">虚拟仓(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.inTransitQty }}</div><div class="stat-label">在途(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card info"><div class="stat-num">{{ stats.qualityQty }}</div><div class="stat-label">待检(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.physicalQty }}</div><div class="stat-label">实仓(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalValue }}万</div><div class="stat-label">总价值</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="key">
      <el-table-column prop="project_no" label="批次" width="140" />
      <el-table-column prop="product_name" label="货品" min-width="180" />
      <el-table-column prop="warehouse_type" label="仓库类型" width="110">
        <template #default="{row}"><el-tag size="small">{{ typeMap[row.warehouse_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="current_qty" label="当前库存(吨)" width="140" align="right">
        <template #default="{row}"><b>{{ row.current_qty }}</b></template>
      </el-table-column>
      <el-table-column prop="unit_price" label="单价(元)" width="110" align="right" />
      <el-table-column prop="current_value" label="当前价值(万)" width="140" align="right">
        <template #default="{row}">{{ row.current_value == null ? '-' : (Number(row.current_value) / 10000).toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="库存状态" width="120" />
    </el-table>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([])
const typeMap = { virtual:'虚拟仓', in_transit:'在途', quality_pending:'待检', physical:'实仓' }
const stats = computed(() => ({
  virtualQty: records.value.filter(r=>r.warehouse_type==='virtual').reduce((s,r)=>s+Number(r.current_qty||0),0).toFixed(1),
  inTransitQty: records.value.filter(r=>r.warehouse_type==='in_transit').reduce((s,r)=>s+Number(r.current_qty||0),0).toFixed(1),
  qualityQty: records.value.filter(r=>r.warehouse_type==='quality_pending').reduce((s,r)=>s+Number(r.current_qty||0),0).toFixed(1),
  physicalQty: records.value.filter(r=>r.warehouse_type==='physical').reduce((s,r)=>s+Number(r.current_qty||0),0).toFixed(1),
  totalValue: (records.value.reduce((s,r)=>s+Number(r.current_value||0),0) / 10000).toFixed(1),
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/inventory-status/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '库存状态报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:16px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.warning { background:#fdf6ec; } .stat-card.info { background:#ecf5ff; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
