<template>
  <div class="page-container">
    <div class="page-header">
      <h2>合同管理</h2>
    </div>

    <!-- 概览指标 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">采购合同</div>
          <div class="stat-value">{{ stats.purchase.total }}</div>
          <div class="stat-sub">待审批 <span class="num">{{ stats.purchase.pending }}</span></div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">销售合同</div>
          <div class="stat-value">{{ stats.sales.total }}</div>
          <div class="stat-sub">待审批 <span class="num">{{ stats.sales.pending }}</span></div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">执行中</div>
          <div class="stat-value">{{ stats.inProgress }}</div>
          <div class="stat-sub">采购+销售</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">本月新增</div>
          <div class="stat-value">{{ stats.thisMonth }}</div>
          <div class="stat-sub">合同总数</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- tabs: 采购 / 销售 / 补充协议 -->
    <el-tabs v-model="activeTab" class="contract-tabs" @tab-change="loadTab">
      <el-tab-pane label="采购合同" name="purchase">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/contract/new?type=purchase')">+ 新建采购合同</el-button>
          <el-button size="small" @click="router.push('/contract/kanban')">合同执行看板</el-button>
        </div>
        <el-table :data="purchaseContracts" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="contract_no" label="合同号" width="150" sortable />
          <el-table-column prop="title" label="合同标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="supplier_name" label="供应商" width="140" show-overflow-tooltip />
          <el-table-column prop="total_amount" label="合同金额" width="130" align="right">
            <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.total_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="sign_date" label="签约日期" width="110" />
          <el-table-column prop="approval_status" label="审批状态" width="100">
            <template #default="{row}"><el-tag size="small" :type="approvalTag[row.approval_status]">{{ approvalMap[row.approval_status]||row.approval_status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="status" label="执行状态" width="110">
            <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="router.push(`/contract/${row.id}/edit`)">详情</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="purchaseTotal > pageSize" style="margin-top:12px;justify-content:center"
          v-model:page-size="pageSize" :total="purchaseTotal" v-model:current-page="purchasePage"
          layout="prev,pager,next" @current-change="loadPurchase" />
      </el-tab-pane>

      <el-tab-pane label="销售合同" name="sales">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/contract/new?type=sales')">+ 新建销售合同</el-button>
          <el-button size="small" @click="router.push('/contract/kanban')">合同执行看板</el-button>
        </div>
        <el-table :data="salesContracts" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="contract_no" label="合同号" width="150" sortable />
          <el-table-column prop="title" label="合同标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="customer_name" label="客户" width="140" show-overflow-tooltip />
          <el-table-column prop="total_amount" label="合同金额" width="130" align="right">
            <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.total_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="sign_date" label="签约日期" width="110" />
          <el-table-column prop="approval_status" label="审批状态" width="100">
            <template #default="{row}"><el-tag size="small" :type="approvalTag[row.approval_status]">{{ approvalMap[row.approval_status]||row.approval_status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="status" label="执行状态" width="110">
            <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="router.push(`/contract/${row.id}/edit`)">详情</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="salesTotal > pageSize" style="margin-top:12px;justify-content:center"
          v-model:page-size="pageSize" :total="salesTotal" v-model:current-page="salesPage"
          layout="prev,pager,next" @current-change="loadSales" />
      </el-tab-pane>

      <el-tab-pane label="补充协议" name="supplementary">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/contract/supplementary')">+ 新建补充协议</el-button>
        </div>
        <el-table :data="agreements" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="agreement_no" label="协议编号" width="160" />
          <el-table-column prop="title" label="协议标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="contract.contract_no" label="关联合同" width="150">
            <template #default="{row}">{{ row.contract?.contract_no||'-' }}</template>
          </el-table-column>
          <el-table-column prop="sign_date" label="签订日期" width="110" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small" :type="statusTag[row.status]">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="router.push(`/contract/supplementary?id=${row.id}`)">详情</el-button>
            </template>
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
import { ElMessage } from 'element-plus'

const router = useRouter()
const loading = ref(false)
const activeTab = ref('purchase')
const pageSize = ref(10)

// Purchase
const purchaseContracts = ref([])
const purchaseTotal = ref(0)
const purchasePage = ref(1)

// Sales
const salesContracts = ref([])
const salesTotal = ref(0)
const salesPage = ref(1)

// Supplementary
const agreements = ref([])

// Stats
const stats = ref({ purchase:{total:0,pending:0}, sales:{total:0,pending:0}, inProgress:0, thisMonth:0 })

const statusMap = { draft:'草稿', pending:'待审核', approved:'审核通过', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', approved:'success', in_progress:'primary', completed:'success', cancelled:'danger' }
const approvalMap = { pending:'待审批', approved:'已审批', rejected:'已驳回' }
const approvalTag = { pending:'warning', approved:'success', rejected:'danger' }

const loadStats = async () => {
  try {
    const [p, s, pp, sp] = await Promise.all([
      api.get('contract/contracts/?contract_type=purchase&page_size=1'),
      api.get('contract/contracts/?contract_type=sales&page_size=1'),
      api.get('contract/contracts/?contract_type=purchase&status=pending&page_size=1'),
      api.get('contract/contracts/?contract_type=sales&status=pending&page_size=1'),
    ])
    const pData = p.data
    const sData = s.data
    stats.value = {
      purchase: { total: pData.count || 0, pending: pp.data.count || 0 },
      sales: { total: sData.count || 0, pending: sp.data.count || 0 },
      inProgress: 0,
      thisMonth: (pData.count || 0) + (sData.count || 0),
    }
  } catch(e) { /* ignore */ }
}

const loadPurchase = async () => {
  loading.value = true
  try {
    const { data } = await api.get(`contract/contracts/?contract_type=purchase&page=${purchasePage.value}&page_size=${pageSize.value}`)
    purchaseContracts.value = data.results || data
    purchaseTotal.value = data.count || 0
  } finally { loading.value = false }
}

const loadSales = async () => {
  loading.value = true
  try {
    const { data } = await api.get(`contract/contracts/?contract_type=sales&page=${salesPage.value}&page_size=${pageSize.value}`)
    salesContracts.value = data.results || data
    salesTotal.value = data.count || 0
  } finally { loading.value = false }
}

const loadAgreements = async () => {
  loading.value = true
  try {
    const { data } = await api.get('contract/agreements/?page_size=200')
    agreements.value = data.results || data
  } finally { loading.value = false }
}

const loadTab = (tab) => {
  if (tab === 'purchase') loadPurchase()
  else if (tab === 'sales') loadSales()
  else if (tab === 'supplementary') loadAgreements()
}

onMounted(() => { loadStats(); loadPurchase() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.stat-row { margin-bottom: 16px; }
.stat-card { text-align:center; padding: 8px 0; }
.stat-label { font-size:13px; color:#909399; margin-bottom:6px }
.stat-value { font-size:28px; font-weight:bold; color:#303133 }
.stat-sub { font-size:12px; color:#909399; margin-top:4px }
.stat-sub .num { color:#E6A23C; font-weight:bold }
.contract-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center }
</style>
