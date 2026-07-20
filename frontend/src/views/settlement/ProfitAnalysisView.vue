<template>
  <div class="page-container">
    <div class="page-header">
      <h2>利润测算</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      展示服务端利润分析报表快照。利润数据由后端业务规则产生，本页不在浏览器内自行推算。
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
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const projects = ref([])
const selectedProject = ref('')
const result = ref(null)

const loadProjects = async () => {
  try {
    projects.value = await fetchAllPages(api, 'project/projects/')
  } catch (error) {
    projects.value = []
    ElMessage.error(apiErrorMessage(error, '批次数据加载失败。'))
  }
}

const calc = async (projectId) => {
  if (!projectId) { result.value = null; return }
  try {
    const rows = await fetchAllPages(api, 'report/profit-analysis/', { params: { project: projectId } })
    if (!rows.length) {
      result.value = null
      ElMessage.warning('该批次尚未生成利润分析报表。')
      return
    }
    const row = rows[0]
    const toWan = (value) => (Number(value || 0) / 10000).toFixed(2)
    result.value = {
      salesAmount: toWan(row.sales_amount),
      purchaseAmount: toWan(row.purchase_amount),
      taxAmount: toWan(Number(row.sales_tax || 0) + Number(row.purchase_tax || 0)),
      surchargeAmount: toWan(Number(row.sales_extra || 0) + Number(row.purchase_extra || 0)),
      rewardPenaltyAmount: toWan(Number(row.reward || 0) - Number(row.penalty || 0)),
      profit: toWan(row.profit),
      profitRate: Number(row.profit_rate || 0).toFixed(2),
      salesTax: toWan(row.sales_tax),
      purchaseTax: toWan(row.purchase_tax),
      salesSurcharge: toWan(row.sales_extra),
      purchaseSurcharge: toWan(row.purchase_extra),
      rewards: toWan(row.reward),
      penalties: toWan(row.penalty),
    }
  } catch (error) {
    result.value = null
    ElMessage.error(apiErrorMessage(error, '利润分析加载失败。'))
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
