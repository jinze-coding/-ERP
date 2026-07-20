<template>
  <div class="page-container">
    <div class="page-header"><h2>库存台账</h2></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      展示虚拟仓、在途、待检和实物库存的当前快照。未建立库存流水前，不推算期初、入库或出库量。
    </el-alert>
    <el-table :data="ledger" stripe border style="margin-top:12px" row-key="key">
      <el-table-column prop="project_no" label="批次编号" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="180" />
      <el-table-column prop="warehouse_type" label="仓库类型" width="100">
        <template #default="{row}"><el-tag size="small">{{ typeMap[row.warehouse_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="current_qty" label="当前库存(吨)" width="130" align="right">
        <template #default="{row}"><b>{{ row.current_qty }}</b></template>
      </el-table-column>
      <el-table-column prop="unit_price" label="单价" width="100" align="right">
        <template #default="{row}">{{ row.unit_price ? '¥'+row.unit_price : '-' }}</template>
      </el-table-column>
      <el-table-column prop="current_value" label="当前价值(万)" width="130" align="right">
        <template #default="{row}">{{ row.current_value ? '¥'+row.current_value : '-' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="110" />
    </el-table>
    <el-row :gutter="12" style="margin-top:16px">
      <el-col :span="6"><div class="stat-card primary"><div class="stat-num">{{ stats.totalCurrent }}</div><div class="stat-label">总库存(吨)</div></div></el-col>
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">{{ stats.totalValue }}</div><div class="stat-label">总价值(万)</div></div></el-col>
    </el-row>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const records = ref([])

const typeMap = { virtual:'虚拟仓', in_transit:'在途', quality_pending:'待检', physical:'实仓' }

const ledger = computed(() => records.value.map((row) => ({
  ...row,
  current_value: row.current_value == null ? null : (Number(row.current_value) / 10000).toFixed(1),
})))

const stats = computed(() => {
  const totalCurrent = ledger.value.reduce((s,r) => s+Number(r.current_qty||0), 0).toFixed(3)
  const totalValue = ledger.value.reduce((s,r) => s+Number(r.current_value||0), 0).toFixed(1)
  return { totalCurrent, totalValue }
})

const loadAll = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/inventory-status/', { params: { page_size: 100 } })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '库存台账加载失败。'))
  }
}

onMounted(loadAll)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.primary { background:#ecf5ff; } .stat-card.success { background:#f0f9eb; } .stat-card.danger { background:#fef0f0; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
