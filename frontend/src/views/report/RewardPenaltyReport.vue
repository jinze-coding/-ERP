<template>
  <div class="page-container">
    <div class="page-header"><h2>奖惩结算报表</h2></div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6"><div class="stat-card success"><div class="stat-num">¥{{ stats.totalReward }}</div><div class="stat-label">奖励总额(元)</div></div></el-col>
      <el-col :span="6"><div class="stat-card danger"><div class="stat-num">¥{{ stats.totalPenalty }}</div><div class="stat-label">惩罚总额(元)</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">¥{{ stats.netAmount }}</div><div class="stat-label">净奖罚额(元)</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-num">{{ stats.count }}</div><div class="stat-label">结算笔数</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="reward_amount" label="奖励金额(元)" width="130" align="right">
        <template #default="{row}"><span style="color:#67C23A">+{{ row.reward_amount }}</span></template>
      </el-table-column>
      <el-table-column prop="penalty_amount" label="惩罚金额(元)" width="130" align="right">
        <template #default="{row}"><span style="color:#F56C6C">-{{ row.penalty_amount }}</span></template>
      </el-table-column>
      <el-table-column prop="net_amount" label="净奖罚额(元)" width="130" align="right">
        <template #default="{row}"><b>{{ row.net_amount }}</b></template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="report_date" label="报表日期" width="120" />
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
  totalReward: records.value.reduce((s,r) => s+Number(r.reward_amount||0), 0).toFixed(2),
  totalPenalty: records.value.reduce((s,r) => s+Number(r.penalty_amount||0), 0).toFixed(2),
  netAmount: (records.value.reduce((s,r) => s+Number(r.net_amount||0), 0)).toFixed(2),
  count: records.value.length,
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'report/reward-penalty/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '奖惩结算报表加载失败。'))
  }
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:16px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.danger { background:#fef0f0; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
