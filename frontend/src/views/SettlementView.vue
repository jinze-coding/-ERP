<template>
  <div class="page-container">
    <div class="page-header">
      <h2>结算管理</h2>
    </div>

    <el-tabs v-model="activeTab" class="settlement-tabs" @tab-change="loadTab">
      <!-- 采购结算 -->
      <el-tab-pane label="采购结算" name="purchase">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/settlement/purchase')">+ 新建采购结算</el-button>
          <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadPurchase">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
          <el-input v-model="keyword" placeholder="结算单号/合同号" size="small" style="width:180px" clearable @change="loadPurchase" />
        </div>
        <el-table :data="purchaseRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="settlement_no" label="结算单号" width="160" sortable />
          <el-table-column prop="contract.contract_no" label="合同号" width="140" />
          <el-table-column prop="contract_amount" label="合同金额" width="130" align="right">
            <template #default="{row}">¥{{ Number(row.contract_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="paid_amount" label="已付金额" width="130" align="right">
            <template #default="{row}">¥{{ Number(row.paid_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="final_amount" label="结算金额" width="130" align="right">
            <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.final_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="difference" label="差额" width="100">
            <template #default="{row}">
              <span :style="{color: Number(row.difference)>=0?'#67C23A':'#F56C6C', fontWeight:'bold'}">
                {{ Number(row.difference)>=0?'+':'' }}{{ Number(row.difference||0).toLocaleString() }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/settlement/purchase?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="purchaseTotal > pageSize" style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="purchaseTotal" :current-page="purchasePage"
          layout="prev,pager,next" @current-change="loadPurchase" />
      </el-tab-pane>

      <!-- 销售结算 -->
      <el-tab-pane label="销售结算" name="sales">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/settlement/sales')">+ 新建销售结算</el-button>
          <el-input v-model="keyword2" placeholder="结算单号/合同号" size="small" style="width:180px" clearable @change="loadSales" />
        </div>
        <el-table :data="salesRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="settlement_no" label="结算单号" width="160" sortable />
          <el-table-column prop="contract.contract_no" label="合同号" width="140" />
          <el-table-column prop="final_amount" label="结算金额" width="130" align="right">
            <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.final_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="received_amount" label="已收金额" width="130" align="right">
            <template #default="{row}">¥{{ Number(row.received_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="difference" label="差额" width="100">
            <template #default="{row}">
              <span :style="{color: Number(row.difference)>=0?'#67C23A':'#F56C6C', fontWeight:'bold'}">
                {{ Number(row.difference)>=0?'+':'' }}{{ Number(row.difference||0).toLocaleString() }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/settlement/sales?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="salesTotal > pageSize" style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="salesTotal" :current-page="salesPage"
          layout="prev,pager,next" @current-change="loadSales" />
      </el-tab-pane>

      <!-- 奖惩结算 -->
      <el-tab-pane label="奖惩结算" name="reward">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/settlement/reward-penalty')">+ 新建奖惩</el-button>
        </div>
        <el-table :data="rewardRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="record_no" label="记录编号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="reward_amount" label="奖励金额" width="110" align="right">
            <template #default="{row}"><span style="color:#67C23A">+¥{{ Number(row.reward_amount||0).toLocaleString() }}</span></template>
          </el-table-column>
          <el-table-column prop="penalty_amount" label="惩罚金额" width="110" align="right">
            <template #default="{row}"><span style="color:#F56C6C">-¥{{ Number(row.penalty_amount||0).toLocaleString() }}</span></template>
          </el-table-column>
          <el-table-column prop="net_amount" label="净金额" width="110" align="right">
            <template #default="{row}"><b>{{ Number(row.net_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="reason" label="原因" min-width="150" show-overflow-tooltip />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 结算审批 -->
      <el-tab-pane label="结算审批" name="approval">
        <div class="tab-toolbar">
          <el-button size="small" @click="router.push('/settlement/approval')">查看待审批</el-button>
        </div>
        <el-table :data="approvalRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="settlement_no" label="结算单号" width="160" />
          <el-table-column prop="contract.contract_no" label="合同号" width="140" />
          <el-table-column prop="final_amount" label="结算金额" width="130" align="right">
            <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.final_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="approval_status" label="审批状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.approval_status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="updated_at" label="更新时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/settlement/purchase?id=${row.id}`)">审批</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 利润测算 -->
      <el-tab-pane label="利润测算" name="profit">
        <div class="tab-toolbar">
          <el-button size="small" @click="router.push('/settlement/profit')">利润分析</el-button>
        </div>
        <el-table :data="profitRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="contract_amount" label="采购成本" width="130" align="right">
            <template #default="{row}">¥{{ Number(row.contract_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="selling_amount" label="销售收入" width="130" align="right">
            <template #default="{row}">¥{{ Number(row.selling_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="logistics_cost" label="物流成本" width="120" align="right">
            <template #default="{row}">¥{{ Number(row.logistics_cost||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="profit" label="利润" width="110" align="right">
            <template #default="{row}"><b :style="{color: Number(row.profit)>=0?'#67C23A':'#F56C6C'}">{{ Number(row.profit||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="profit_rate" label="利润率" width="100" align="center">
            <template #default="{row}">{{ row.profit_rate }}%</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'

const router = useRouter()
const loading = ref(false)
const activeTab = ref('purchase')
const pageSize = ref(10)

const filterStatus = ref('')
const keyword = ref('')
const keyword2 = ref('')

const purchaseRecords = ref([])
const purchaseTotal = ref(0)
const purchasePage = ref(1)
const salesRecords = ref([])
const salesTotal = ref(0)
const salesPage = ref(1)
const rewardRecords = ref([])
const approvalRecords = ref([])
const profitRecords = ref([])

const statusMap = { pending:'待审批', approved:'已审批', rejected:'已驳回', draft:'草稿' }

const loadPurchase = async (p = 1) => {
  loading.value = true
  purchasePage.value = p
  try {
    let url = `settlement/purchase/?page=${p}&page_size=${pageSize.value}`
    if (filterStatus.value) url += `&status=${filterStatus.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    if (keyword.value) {
      const kw = keyword.value.toLowerCase()
      list = list.filter(r => (r.settlement_no||'').toLowerCase().includes(kw) || (r.contract?.contract_no||'').toLowerCase().includes(kw))
    }
    purchaseRecords.value = list
    purchaseTotal.value = data.count || list.length
  } finally { loading.value = false }
}

const loadSales = async (p = 1) => {
  loading.value = true
  salesPage.value = p
  try {
    let url = `settlement/sales/?page=${p}&page_size=${pageSize.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    if (keyword2.value) {
      const kw = keyword2.value.toLowerCase()
      list = list.filter(r => (r.settlement_no||'').toLowerCase().includes(kw) || (r.contract?.contract_no||'').toLowerCase().includes(kw))
    }
    salesRecords.value = list
    salesTotal.value = data.count || list.length
  } finally { loading.value = false }
}

const loadReward = async () => {
  loading.value = true
  try {
    const { data } = await api.get('settlement/reward-penalty/?page_size=200')
    rewardRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadApproval = async () => {
  loading.value = true
  try {
    const { data } = await api.get('settlement/purchase/?status=pending&page_size=200')
    approvalRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadProfit = async () => {
  loading.value = true
  try {
    const { data } = await api.get('project/projects/?page_size=200')
    profitRecords.value = (data.results || data).filter(p => p.status === 'completed')
  } finally { loading.value = false }
}

const loadTab = (tab) => {
  if (tab === 'purchase') loadPurchase()
  else if (tab === 'sales') loadSales()
  else if (tab === 'reward') loadReward()
  else if (tab === 'approval') loadApproval()
  else if (tab === 'profit') loadProfit()
}

onMounted(() => loadPurchase())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.settlement-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
