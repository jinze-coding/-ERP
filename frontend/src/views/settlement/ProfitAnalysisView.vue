<template>
  <div class="page-container">
    <div class="page-header">
      <h2>利润测算</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      利润 = 销售合同金额 - 采购合同金额 - 各项税费 - 附加费 - 扣款 + 奖惩。选批次查看详细测算。
    </el-alert>

    <div class="filter-row" style="margin-bottom:16px">
      <el-select v-model="selectedProject" placeholder="选择批次查看测算" size="small" style="width:280px" @change="calc">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
    </div>

    <div v-if="result">
      <el-row :gutter="12" style="margin-bottom:16px">
        <el-col :span="4"><div class="stat-card success"><div class="stat-num">¥{{ result.salesAmount }}</div><div class="stat-label">销售收入(万)</div></div></el-col>
        <el-col :span="4"><div class="stat-card danger"><div class="stat-num">¥{{ result.purchaseAmount }}</div><div class="stat-label">采购成本(万)</div></div></el-col>
        <el-col :span="4"><div class="stat-card warning"><div class="stat-num">¥{{ result.taxAmount }}</div><div class="stat-label">税费(万)</div></div></el-col>
        <el-col :span="4"><div class="stat-card"><div class="stat-num">¥{{ result.surchargeAmount }}</div><div class="stat-label">附加费(万)</div></div></el-col>
        <el-col :span="4"><div class="stat-card"><div class="stat-num">¥{{ result.rewardPenaltyAmount }}</div><div class="stat-label">奖惩(万)</div></div></el-col>
        <el-col :span="4"><div class="stat-card primary"><div class="stat-num" :style="{ color: result.profit >= 0 ? '#67C23A' : '#F56C6C' }">¥{{ result.profit }}</div><div class="stat-label">净利润(万)</div></div></el-col>
      </el-row>

      <el-card shadow="never">
        <div slot="header" style="font-weight:bold">详细测算</div>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="销售合同金额">¥{{ result.salesAmount }}万</el-descriptions-item>
          <el-descriptions-item label="采购合同金额">¥{{ result.purchaseAmount }}万</el-descriptions-item>
          <el-descriptions-item label="销售税额">¥{{ result.salesTax }}万</el-descriptions-item>
          <el-descriptions-item label="采购税额">¥{{ result.purchaseTax }}万</el-descriptions-item>
          <el-descriptions-item label="销售附加费">¥{{ result.salesSurcharge }}万</el-descriptions-item>
          <el-descriptions-item label="采购附加费">¥{{ result.purchaseSurcharge }}万</el-descriptions-item>
          <el-descriptions-item label="采购扣款">¥{{ result.purchaseDeduction }}万</el-descriptions-item>
          <el-descriptions-item label="奖励金额">¥{{ result.rewards }}万</el-descriptions-item>
          <el-descriptions-item label="惩罚金额">¥{{ result.penalties }}万</el-descriptions-item>
          <el-descriptions-item label="净利润率">
            <b :style="{ color: result.profitRate >= 0 ? '#67C23A' : '#F56C6C' }">{{ result.profitRate }}%</b>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>
    </div>

    <el-empty v-else description="请选择批次查看利润测算" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'

const projects = ref([])
const selectedProject = ref('')
const result = ref(null)

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}

const calc = async (projectId) => {
  if (!projectId) { result.value = null; return }
  const [proj, sales, purchases, rp, salesSettlements, purchaseSettlements] = await Promise.all([
    api.get(`project/projects/${projectId}/`).catch(() => ({ data: null })),
    api.get('contract/contracts/').catch(() => ({ data: { results: [] } })),
    api.get('contract/contracts/').catch(() => ({ data: { results: [] } })),
    api.get('settlement/reward-penalty/').catch(() => ({ data: { results: [] } })),
    api.get('settlement/sales/').catch(() => ({ data: { results: [] } })),
    api.get('settlement/purchase/').catch(() => ({ data: { results: [] } })),
  ])

  const allContracts = (sales.data.results || sales.data)
  const projContracts = allContracts.filter(c => String(c.project) === String(projectId))
  const salesContracts = projContracts.filter(c => c.contract_type === 'sales')
  const purchaseContracts = projContracts.filter(c => c.contract_type === 'purchase')

  const salesAmount = salesContracts.reduce((s, c) => s + Number(c.total_amount || 0), 0) / 10000
  const purchaseAmount = purchaseContracts.reduce((s, c) => s + Number(c.total_amount || 0), 0) / 10000

  const sSettlements = (salesSettlements.data.results || salesSettlements.data).filter(s => String(s.project) === String(projectId))
  const pSettlements = (purchaseSettlements.data.results || purchaseSettlements.data).filter(s => String(s.project) === String(projectId))
  const salesTax = sSettlements.reduce((s, r) => s + Number(r.tax_amount || 0), 0) / 10000
  const purchaseTax = pSettlements.reduce((s, r) => s + Number(r.tax_amount || 0), 0) / 10000
  const salesSurcharge = sSettlements.reduce((s, r) => s + Number(r.surcharge || 0), 0) / 10000
  const purchaseSurcharge = pSettlements.reduce((s, r) => s + Number(r.surcharge || 0), 0) / 10000
  const purchaseDeduction = pSettlements.reduce((s, r) => s + Number(r.deduction_amount || 0), 0) / 10000

  const rpList = (rp.data.results || rp.data).filter(r => String(r.project) === String(projectId))
  const rewards = rpList.filter(r => r.settlement_type === 'reward').reduce((s, r) => s + Number(r.amount || 0), 0) / 10000
  const penalties = rpList.filter(r => r.settlement_type === 'penalty' || r.settlement_type === 'compensation').reduce((s, r) => s + Number(r.amount || 0), 0) / 10000
  const rewardPenaltyAmount = rewards - penalties

  const totalCost = purchaseAmount + purchaseTax + purchaseSurcharge + purchaseDeduction
  const totalIncome = salesAmount + rewardPenaltyAmount
  const profit = totalIncome - totalCost
  const profitRate = salesAmount ? (profit / salesAmount * 100).toFixed(2) : '0'

  result.value = {
    salesAmount: salesAmount.toFixed(2),
    purchaseAmount: purchaseAmount.toFixed(2),
    taxAmount: (salesTax + purchaseTax).toFixed(2),
    surchargeAmount: (salesSurcharge + purchaseSurcharge).toFixed(2),
    rewardPenaltyAmount: rewardPenaltyAmount.toFixed(2),
    profit: profit.toFixed(2),
    profitRate,
    salesTax: salesTax.toFixed(2),
    purchaseTax: purchaseTax.toFixed(2),
    salesSurcharge: salesSurcharge.toFixed(2),
    purchaseSurcharge: purchaseSurcharge.toFixed(2),
    purchaseDeduction: purchaseDeduction.toFixed(2),
    rewards: rewards.toFixed(2),
    penalties: penalties.toFixed(2),
  }
}

onMounted(loadProjects)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.danger { background:#fef0f0; }
.stat-card.warning { background:#fdf6ec; } .stat-card.primary { background:#ecf5ff; }
.stat-num { font-size:22px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
