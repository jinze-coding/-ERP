<template>
  <div class="contract-center">
    <PageHeader
      eyebrow="CONTRACT CENTER"
      title="合同中心"
      description="统一查看采购、销售与加工合同，合同状态由后端动作推进，履约事实从合同工作台继续下钻。"
    >
      <el-button v-if="canAddContract" type="primary" @click="router.push('/contract/new')">
        新建合同
      </el-button>
    </PageHeader>

    <section class="metric-grid contract-metrics" aria-label="合同状态统计">
      <button class="metric-button" type="button" @click="selectStatus('')">
        <MetricCard label="全部合同" :value="summary.total" :hint="typeSummary" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('draft')">
        <MetricCard label="草稿" :value="summary.by_status.draft" hint="尚未提交审核" tone="primary" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('pending')">
        <MetricCard label="待审核" :value="summary.by_status.pending" hint="等待审批处理" tone="warning" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('approved')">
        <MetricCard label="审核通过" :value="summary.by_status.approved" hint="尚未开始履约" tone="success" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('in_progress')">
        <MetricCard label="执行中" :value="summary.by_status.in_progress" hint="正在履约" tone="warning" />
      </button>
      <button class="metric-button" type="button" @click="selectStatus('ended')">
        <MetricCard label="已结束" :value="endedCount" :hint="`完成 ${summary.by_status.completed} · 作废 ${summary.by_status.cancelled}`" tone="success" />
      </button>
    </section>

    <section class="erp-panel filter-panel">
      <el-input
        v-model="filters.search"
        clearable
        placeholder="合同号、标题、货品或交易方"
        @keyup.enter="applyFilters(true)"
      />
      <el-select v-model="filters.contractType" clearable placeholder="全部合同类型">
        <el-option v-for="item in contractTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select v-model="filters.status" clearable placeholder="全部合同状态">
        <el-option v-for="item in contractStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
        <el-option label="已结束（完成/作废）" value="ended" />
      </el-select>
      <el-date-picker
        v-model="filters.signDates"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="签约开始"
        end-placeholder="签约结束"
        range-separator="至"
      />
      <el-date-picker
        v-model="filters.endDates"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="履约截止开始"
        end-placeholder="履约截止结束"
        range-separator="至"
      />
      <div class="filter-actions">
        <el-button type="primary" @click="applyFilters(true)">查询</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </section>

    <div v-if="errorMessage" class="error-panel page-error" role="alert">
      <span>{{ errorMessage }}</span>
      <el-button size="small" type="danger" plain @click="loadData">重试</el-button>
    </div>

    <section class="erp-panel table-panel" v-loading="loading">
      <el-table :data="rows" row-key="id" stripe empty-text="当前筛选下暂无合同">
        <el-table-column label="合同号 / 标题" fixed="left" min-width="240">
          <template #default="{ row }">
            <button class="contract-link" type="button" @click="openContract(row)">
              <strong>{{ row.contract_no }}</strong>
              <span>{{ row.title }}</span>
            </button>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="96">
          <template #default="{ row }">{{ row.contract_type_label || contractTypeLabels[row.contract_type] }}</template>
        </el-table-column>
        <el-table-column label="卖方 → 买方" min-width="240" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.supplier_name || '-' }} <span class="direction">→</span> {{ row.customer_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="标的 / 数量" min-width="180">
          <template #default="{ row }">
            <div class="stack-cell"><span>{{ row.goods_name || '未填写标的' }}</span><small>{{ formatQuantity(row.contract_qty) }}</small></div>
          </template>
        </el-table-column>
        <el-table-column label="合同金额" width="145" align="right">
          <template #default="{ row }"><strong class="money">¥ {{ formatMoney(row.total_amount) }}</strong></template>
        </el-table-column>
        <el-table-column label="履约期限" min-width="190">
          <template #default="{ row }">{{ row.start_date || '待确认' }} 至 {{ row.end_date || '待确认' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }"><StatusTag :value="row.status" :label="row.status_label || contractStatusLabels[row.status]" /></template>
        </el-table-column>
        <el-table-column label="关联履约" width="150">
          <template #default="{ row }">
            <div class="stack-cell"><span>{{ row.trade_chain_count }} 条交易链</span><small>{{ row.project_count }} 个批次</small></div>
          </template>
        </el-table-column>
        <el-table-column label="资金节点" width="150">
          <template #default="{ row }">
            <div class="stack-cell"><span>{{ row.payment_stage_count }} 个付款阶段</span><small>{{ row.open_payment_request_count }} 个未关闭申请</small></div>
          </template>
        </el-table-column>
        <el-table-column label="下一动作" width="110">
          <template #default="{ row }">{{ nextContractActionLabel(row.allowed_actions, canChangeContract) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="105" fixed="right">
          <template #default="{ row }"><el-button link type="primary" @click="openContract(row)">查看详情</el-button></template>
        </el-table-column>
      </el-table>

      <footer class="pagination-bar">
        <span>共 {{ total }} 份合同</span>
        <el-pagination
          :current-page="filters.page"
          :page-size="filters.pageSize"
          :page-sizes="[20, 50, 100]"
          :total="total"
          layout="sizes, prev, pager, next, jumper"
          @current-change="changePage"
          @size-change="changePageSize"
        />
      </footer>
    </section>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import {
  buildContractQuery,
  contractStatusLabels,
  contractStatusOptions,
  contractTypeLabels,
  contractTypeOptions,
  nextContractActionLabel,
  readContractQuery,
} from '@/config/contract'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage } from '@/utils/api'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const filters = reactive(readContractQuery(route.query))
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const errorMessage = ref('')
const summary = reactive({
  total: 0,
  by_status: { draft: 0, pending: 0, approved: 0, in_progress: 0, completed: 0, cancelled: 0 },
  by_type: { purchase: 0, sales: 0, processing: 0 },
})

const canAddContract = computed(() => session.hasPerm('contract.add_contract'))
const canChangeContract = computed(() => session.hasPerm('contract.change_contract'))
const endedCount = computed(() => summary.by_status.completed + summary.by_status.cancelled)
const typeSummary = computed(() => `采购 ${summary.by_type.purchase} · 销售 ${summary.by_type.sales} · 加工 ${summary.by_type.processing}`)

const hydrateFromRoute = () => Object.assign(filters, readContractQuery(route.query))
const routeQuerySignature = computed(() => JSON.stringify(route.query))

const loadData = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const listParams = buildContractQuery(filters)
    const summaryParams = buildContractQuery(filters, { includeStatus: false, includePagination: false })
    const [listResponse, summaryResponse] = await Promise.all([
      api.get('/contract/contracts/', { params: listParams }),
      api.get('/contract/contracts/summary/', { params: summaryParams }),
    ])
    rows.value = listResponse.data.results || []
    total.value = listResponse.data.count || 0
    Object.assign(summary, summaryResponse.data)
  } catch (error) {
    rows.value = []
    total.value = 0
    errorMessage.value = apiErrorMessage(error, '合同台账加载失败，请重试。')
  } finally {
    loading.value = false
  }
}

watch(routeQuerySignature, async () => {
  hydrateFromRoute()
  await loadData()
}, { immediate: true })

const applyFilters = async (resetPage = false) => {
  if (resetPage) filters.page = 1
  const query = buildContractQuery(filters)
  if (JSON.stringify(query) === JSON.stringify(route.query)) await loadData()
  else await router.push({ path: '/contract', query })
}
const resetFilters = () => {
  Object.assign(filters, readContractQuery({}))
  applyFilters(true)
}
const selectStatus = (value) => {
  filters.status = value
  applyFilters(true)
}
const changePage = (value) => {
  filters.page = value
  applyFilters(false)
}
const changePageSize = (value) => {
  filters.pageSize = value
  applyFilters(true)
}
const openContract = (row) => router.push(`/contract/${row.id}`)
const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const formatQuantity = (value) => value == null ? '数量待确认' : `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`
</script>

<style scoped>
.contract-center { width: 100%; max-width: none; }
.contract-metrics { grid-template-columns: repeat(6, minmax(0, 1fr)); margin-bottom: 18px; }
.metric-button { min-width: 0; padding: 0; border: 0; background: transparent; color: inherit; text-align: left; cursor: pointer; }
.metric-button :deep(.metric-card) { height: 100%; transition: border-color .18s ease, box-shadow .18s ease; }
.metric-button:hover :deep(.metric-card), .metric-button:focus-visible :deep(.metric-card) { border-color: var(--erp-primary); box-shadow: 0 9px 26px rgba(47,100,214,.12); outline: none; }
.filter-panel { display: grid; grid-template-columns: minmax(220px, 1.35fr) 150px 160px minmax(250px, 1fr) minmax(250px, 1fr) auto; gap: 10px; align-items: center; box-shadow: none !important; }
.filter-panel :deep(.el-date-editor), .filter-panel :deep(.el-select) { width: 100%; }
.filter-actions { display: flex; gap: 8px; }
.page-error { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-top: 14px; }
.table-panel { margin-top: 14px; padding: 0; overflow: hidden; }
.contract-link { display: grid; width: 100%; padding: 0; border: 0; background: transparent; color: inherit; text-align: left; cursor: pointer; }
.contract-link strong { color: var(--erp-primary-dark); font-size: 14px; }
.contract-link span { margin-top: 4px; overflow: hidden; color: var(--erp-text-muted); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.direction { margin: 0 6px; color: var(--erp-orange); font-weight: 800; }
.stack-cell { display: grid; gap: 3px; }
.stack-cell small { color: var(--erp-text-muted); }
.money { color: var(--erp-orange); }
.pagination-bar { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 16px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); font-size: 13px; }
@media (max-width: 1500px) { .contract-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); } .filter-panel { grid-template-columns: minmax(220px, 1fr) 150px 160px minmax(250px, 1fr); } }
@media (max-width: 1100px) { .filter-panel { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
