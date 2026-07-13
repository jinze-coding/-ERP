<template>
  <div class="page-container">
    <div class="page-header"><h2>库存台账</h2></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      汇总各批次货品的库存变动情况，包括虚拟仓、待检、实物三个维度的期初/入库/转出/结存。
    </el-alert>
    <el-table :data="ledger" stripe border style="margin-top:12px" row-key="key">
      <el-table-column prop="project_no" label="批次编号" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="180" />
      <el-table-column prop="warehouse_type" label="仓库类型" width="100">
        <template #default="{row}"><el-tag size="small">{{ typeMap[row.warehouse_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="in_qty" label="入库量(吨)" width="110" align="right">
        <template #default="{row}"><span style="color:#67C23A">+{{ row.in_qty }}</span></template>
      </el-table-column>
      <el-table-column prop="out_qty" label="出库量(吨)" width="110" align="right">
        <template #default="{row}"><span style="color:#F56C6C">-{{ row.out_qty }}</span></template>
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
    </el-table>
    <el-row :gutter="12" style="margin-top:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalIn }}</div><div class="stat-label">总入库(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.totalOut }}</div><div class="stat-label">总出库(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card primary"><div class="stat-num">{{ stats.totalCurrent }}</div><div class="stat-label">总库存(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.totalValue }}</div><div class="stat-label">总价值(万)</div></div></el-col>
    </el-row>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'

const virtual = ref([]), inTransit = ref([]), qualityPending = ref([]), physical = ref([])

const typeMap = { virtual:'虚拟仓', in_transit:'在途', quality_pending:'待检', physical:'实仓' }

const ledger = computed(() => {
  const items = []
  virtual.value.forEach(v => {
    const key = `${v.project?.id}-${v.product_name}-virtual`
    items.push({ key, project_no: v.project?.project_no, product_name: v.product_name, warehouse_type:'virtual',
      in_qty: v.quantity, out_qty: v.status==='transferred'?v.quantity:0, current_qty: v.status==='transferred'?0:v.quantity,
      unit_price: v.unit_price || null, current_value: v.unit_price && v.status!=='transferred' ? (v.quantity*v.unit_price/10000).toFixed(1) : null })
  })
  physical.value.forEach(p => {
    const key = `${p.project?.id}-${p.product_name}-physical`
    const existing = items.find(x => x.key === key)
    if (existing) {
      existing.in_qty += Number(p.quantity || 0)
      existing.current_qty = existing.in_qty - existing.out_qty
    } else {
      items.push({ key, project_no: p.project?.project_no, product_name: p.product_name, warehouse_type:'physical',
        in_qty: p.quantity, out_qty: 0, current_qty: p.quantity,
        unit_price: p.unit_price || null, current_value: p.unit_price ? (p.quantity*p.unit_price/10000).toFixed(1) : null })
    }
  })
  return items
})

const stats = computed(() => {
  const totalIn = ledger.value.reduce((s,r) => s+Number(r.in_qty||0), 0).toFixed(3)
  const totalOut = ledger.value.reduce((s,r) => s+Number(r.out_qty||0), 0).toFixed(3)
  const totalCurrent = ledger.value.reduce((s,r) => s+Number(r.current_qty||0), 0).toFixed(3)
  const totalValue = ledger.value.reduce((s,r) => s+Number(r.current_value||0), 0).toFixed(1)
  return { totalIn, totalOut, totalCurrent, totalValue }
})

const loadAll = async () => {
  const [v, it, qp, ph] = await Promise.all([
    api.get('warehouse/virtual/').catch(() => ({ data:[] })),
    api.get('warehouse/in-transit/').catch(() => ({ data:[] })),
    api.get('warehouse/quality-pending/').catch(() => ({ data:[] })),
    api.get('warehouse/physical/').catch(() => ({ data:[] })),
  ])
  virtual.value = v.data.results || v.data
  inTransit.value = (it.data.results || it.data)
  qualityPending.value = (qp.data.results || qp.data)
  physical.value = (ph.data.results || ph.data)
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
