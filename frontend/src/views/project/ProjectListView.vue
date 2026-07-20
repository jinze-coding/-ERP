<template>
  <div class="project-list-page">
    <PageHeader
      eyebrow="BATCH CENTER"
      title="批次中心"
      description="按交易链、合同与九阶段投影查看批次执行状态。"
    >
      <el-button type="primary" @click="router.push('/project/new')">新建批次</el-button>
    </PageHeader>

    <section class="erp-panel filter-panel">
      <el-input
        v-model="filters.search"
        clearable
        placeholder="批次编号、名称、交易链或合同"
        class="search-input"
        @keyup.enter="applyFilters"
        @clear="applyFilters"
      />
      <el-select v-model="filters.status" clearable placeholder="全部状态" @change="applyFilters">
        <el-option v-for="item in projectStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select v-model="filters.trade_chain" clearable filterable placeholder="全部交易链" @change="applyFilters">
        <el-option v-for="item in tradeChains" :key="item.id" :label="`${item.chain_no} · ${item.name}`" :value="item.id" />
      </el-select>
      <el-select v-model="filters.contract" clearable filterable placeholder="全部合同" @change="applyFilters">
        <el-option v-for="item in contracts" :key="item.id" :label="`${item.contract_no} · ${item.title}`" :value="item.id" />
      </el-select>
      <el-select v-model="filters.has_exception" clearable placeholder="异常状态" @change="applyFilters">
        <el-option label="存在未关闭异常" value="true" />
        <el-option label="无未关闭异常" value="false" />
      </el-select>
      <el-button type="primary" plain @click="applyFilters">查询</el-button>
    </section>

    <section class="erp-panel table-panel">
      <el-table v-loading="loading" :data="projects" row-key="id" stripe>
        <el-table-column label="批次 / 交易链" min-width="250" fixed="left">
          <template #default="{ row }">
            <button class="batch-link" type="button" @click="openWorkbench(row)">{{ row.project_no }}</button>
            <strong class="batch-name">{{ row.project_name }}</strong>
            <span class="muted">{{ row.trade_chain_no || '待关联交易链' }}<template v-if="row.trade_chain_name"> · {{ row.trade_chain_name }}</template></span>
          </template>
        </el-table-column>
        <el-table-column label="合同摘要" min-width="230">
          <template #default="{ row }">
            <div v-if="row.contracts?.length" class="contract-stack">
              <span v-for="item in row.contracts.slice(0, 3)" :key="item.id">
                <em>{{ item.role_label }}</em>{{ item.contract_no }}<b v-if="item.is_primary">主</b>
              </span>
              <small v-if="row.contracts.length > 3">另有 {{ row.contracts.length - 3 }} 份合同</small>
            </div>
            <span v-else class="muted">待关联合同</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="126">
          <template #default="{ row }">
            <el-tag :type="projectStatusType(row.status)">{{ projectStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="计划 / 实收" width="150" align="right">
          <template #default="{ row }">
            <strong>{{ formatWeight(row.planned_qty) }}</strong>
            <span class="muted">实收 {{ formatWeight(row.actual_qty) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="九阶段" min-width="270">
          <template #default="{ row }">
            <div class="stage-strip" :title="stageSummary(row)">
              <span v-for="stage in row.stages" :key="stage.key" :class="`stage-dot stage-dot--${stage.state}`" />
              <strong>{{ row.progress }}%</strong>
            </div>
            <span class="muted next-action">下一步：{{ row.next_action?.title || '查看批次' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="阻断 / 异常" min-width="180">
          <template #default="{ row }">
            <el-tag v-if="row.blockers?.length" type="danger" effect="plain">{{ row.blockers.length }} 项阻断</el-tag>
            <el-tag v-else type="success" effect="plain">无系统阻断</el-tag>
            <span class="muted">未关闭异常 {{ row.active_exception_count || 0 }} 项</span>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="150">
          <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openWorkbench(row)">工作台</el-button>
            <el-button link @click="router.push(`/project/${row.id}/edit`)">{{ row.status === 'draft' ? '编辑' : '查看' }}</el-button>
            <el-button link @click="router.push(`/project/${row.id}/timeline`)">时间轴</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="!loading && !projects.length" class="empty-state">没有符合当前筛选条件的批次。</div>
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @current-change="loadProjects"
        @size-change="changePageSize"
      />
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import {
  projectStatusLabel,
  projectStatusOptions,
  projectStatusType,
  stageStateLabel,
} from '@/config/project'

const router = useRouter()
const loading = ref(false)
const projects = ref([])
const contracts = ref([])
const tradeChains = ref([])
const filters = reactive({ search: '', status: '', trade_chain: '', contract: '', has_exception: '' })
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })

const loadProjects = async () => {
  loading.value = true
  try {
    const { data } = await api.get('/project/projects/', {
      params: {
        page: pagination.page,
        page_size: pagination.pageSize,
        ...Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== '' && value !== null)),
      },
    })
    projects.value = data.results || data
    pagination.total = data.count ?? projects.value.length
  } catch (error) {
    projects.value = []
    ElMessage.error(error.response?.data?.detail || '批次列表加载失败')
  } finally {
    loading.value = false
  }
}

const loadOptions = async () => {
  const [chainResponse, contractResponse] = await Promise.all([
    api.get('/project/trade-chains/', { params: { page_size: 200 } }),
    api.get('/contract/contracts/', { params: { page_size: 500 } }),
  ])
  tradeChains.value = chainResponse.data.results || chainResponse.data
  contracts.value = contractResponse.data.results || contractResponse.data
}

const applyFilters = () => { pagination.page = 1; loadProjects() }
const changePageSize = () => { pagination.page = 1; loadProjects() }
const openWorkbench = (row) => router.push(`/project/${row.id}/workbench`)
const formatWeight = (value) => value === null || value === undefined || value === ''
  ? '待确认'
  : `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`
const formatDateTime = (value) => value
  ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(value))
  : '—'
const stageSummary = (row) => (row.stages || []).map((item) => `${item.label}：${stageStateLabel(item.state)}`).join('；')

onMounted(async () => {
  await Promise.allSettled([loadOptions(), loadProjects()])
})
</script>

<style scoped>
.project-list-page { width: 100%; }
.filter-panel { display: grid; grid-template-columns: minmax(260px, 1.5fr) repeat(4, minmax(150px, 1fr)) auto; gap: 10px; align-items: center; margin-bottom: 16px; }
.filter-panel :deep(.el-select) { width: 100%; }
.table-panel { padding: 0; overflow: hidden; }
.table-panel :deep(.el-table) { border-radius: var(--erp-radius-md); }
.table-panel :deep(.el-pagination) { justify-content: flex-end; padding: 16px; border-top: 1px solid var(--erp-border); }
.batch-link { padding: 0; border: 0; background: none; color: var(--erp-primary); font-weight: 800; cursor: pointer; }
.batch-name, .muted { display: block; }
.batch-name { margin-top: 4px; color: var(--erp-navy-900); font-size: 13px; }
.muted { margin-top: 4px; color: var(--erp-text-muted); font-size: 12px; line-height: 1.45; }
.contract-stack { display: grid; gap: 4px; }
.contract-stack span { color: var(--erp-navy-800); font-size: 12px; }
.contract-stack em { display: inline-block; min-width: 44px; color: var(--erp-text-muted); font-style: normal; }
.contract-stack b { margin-left: 5px; padding: 1px 4px; border-radius: 3px; background: #eaf3fb; color: var(--erp-primary); font-size: 10px; }
.contract-stack small { color: var(--erp-text-muted); }
.stage-strip { display: flex; align-items: center; gap: 5px; }
.stage-strip strong { margin-left: 6px; color: var(--erp-navy-900); font-size: 12px; }
.stage-dot { width: 18px; height: 7px; border-radius: 8px; background: #dce2e8; }
.stage-dot--complete, .stage-dot--not_applicable { background: var(--erp-success); }
.stage-dot--in_progress { background: var(--erp-primary); }
.stage-dot--manual_confirm { background: var(--erp-warning); }
.stage-dot--blocked { background: var(--erp-danger); }
.next-action { max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.empty-state { padding: 42px; text-align: center; color: var(--erp-text-muted); }
@media (max-width: 1550px) {
  .filter-panel { grid-template-columns: minmax(260px, 2fr) repeat(2, minmax(160px, 1fr)) auto; }
  .filter-panel > :nth-child(4), .filter-panel > :nth-child(5) { grid-row: 2; }
}
</style>
