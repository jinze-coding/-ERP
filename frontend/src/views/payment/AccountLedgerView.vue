<template>
  <div class="page-container">
    <div class="page-header">
      <h2>应收应付台账</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      自动汇总各往来单位的应收（我方收款）、应付（我方付款）情况。正值=我方欠对方；负值=对方欠我方。
    </el-alert>

    <!-- 统计 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-num">{{ stats.totalReceivable }}</div>
          <div class="stat-label">应收总额(万)</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-num">{{ stats.totalPayable }}</div>
          <div class="stat-label">应付总额(万)</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card success">
          <div class="stat-num" style="color:#67C23A">{{ stats.netReceivable }}</div>
          <div class="stat-label">净应收(万)</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card info">
          <div class="stat-num">{{ stats.partnerCount }}</div>
          <div class="stat-label">往来单位数</div>
        </div>
      </el-col>
    </el-row>

    <el-table :data="ledger" stripe border row-key="id">
      <el-table-column prop="partner.name" label="往来单位" min-width="200" />
      <el-table-column prop="partner.partner_type" label="类型" width="110">
        <template #default="{ row }"><el-tag size="small">{{ partnerTypeLabel(row.partner.partner_type) }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="totalReceivable" label="应收(我方收款)" width="150" align="right">
        <template #default="{ row }"><span style="color:#67C23A">¥{{ row.totalReceivable.toLocaleString() }}</span></template>
      </el-table-column>
      <el-table-column prop="totalPayable" label="应付(我方付款)" width="150" align="right">
        <template #default="{ row }"><span style="color:#E6A23C">¥{{ row.totalPayable.toLocaleString() }}</span></template>
      </el-table-column>
      <el-table-column prop="netAmount" label="净欠款" width="150" align="right">
        <template #default="{ row }">
          <b :style="{ color: row.netAmount >= 0 ? '#F56C6C' : '#67C23A' }">
            {{ row.netAmount >= 0 ? '欠对方' : '欠我方' }} ¥{{ Math.abs(row.netAmount).toLocaleString() }}
          </b>
        </template>
      </el-table-column>
      <el-table-column prop="recordCount" label="收付款笔数" width="100" align="center" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="goPayments(row)">付款记录</el-button>
          <el-button size="small" type="success" @click="goReceivables(row)">收款记录</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const router = useRouter()
const allRecords = ref([]), partners = ref([])

const ledger = computed(() => {
  const map = {}
  const partnerMap = new Map(partners.value.map((partner) => [partner.id, partner]))
  allRecords.value.forEach(r => {
    const pid = r.partner
    if (!pid) return
    if (!map[pid]) {
      map[pid] = {
        partner: partnerMap.get(pid) || { id: pid, name: r.partner_name || '未知往来单位', partner_type: '' },
        totalReceivable: 0,
        totalPayable: 0,
        recordCount: 0,
      }
    }
    if (r.payment_no) {
      map[pid].totalPayable += Number(r.amount || 0)
      map[pid].recordCount++
    }
    if (r.receive_no) {
      map[pid].totalReceivable += Number(r.amount || 0)
      map[pid].recordCount++
    }
  })
  return Object.values(map).map(item => ({
    ...item,
    netAmount: item.totalPayable - item.totalReceivable,
  }))
})

const stats = computed(() => {
  const r = ledger.value
  const totalReceivable = (r.reduce((s, x) => s + x.totalReceivable, 0) / 10000).toFixed(1)
  const totalPayable = (r.reduce((s, x) => s + x.totalPayable, 0) / 10000).toFixed(1)
  const netReceivable = (r.reduce((s, x) => s + x.netAmount, 0) / 10000).toFixed(1)
  return { totalReceivable, totalPayable, netReceivable, partnerCount: r.length }
})

const goPayments = (row) => router.push(`/payment/record?partner=${row.partner.id}`)
const goReceivables = (row) => router.push(`/payment/receive?partner=${row.partner.id}`)
const partnerTypeLabel = (value) => ({
  supplier: '供应商', first_buyer: '第一买家', second_buyer: '第二买家',
  logistics: '物流商', receiving_unit: '收货单位', both: '供应商/客户',
}[value] || '未分类')

const loadAll = async () => {
  try {
    const [pays, recs, parts] = await Promise.all([
      fetchAllPages(api, 'payment/records/'),
      fetchAllPages(api, 'payment/receivables/'),
      fetchAllPages(api, 'partner/partners/'),
    ])
    partners.value = parts
    allRecords.value = [...pays, ...recs]
  } catch (error) {
    allRecords.value = []
    partners.value = []
    ElMessage.error(apiErrorMessage(error, '应收应付台账加载失败。'))
  }
}

onMounted(loadAll)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 12px; text-align:center }
.stat-card.success { background:#f0f9eb }
.stat-card.info { background:#f4f4f5 }
.stat-num { font-size:24px; font-weight:bold; line-height:1.2 }
.stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
