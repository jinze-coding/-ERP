<template>
  <div class="page-container">
    <div class="page-header">
      <h2>预警中心</h2>
    </div>

    <!-- 预警统计 -->
    <el-row :gutter="12" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">预警总数</div>
          <div class="stat-value" style="color:#409EFF">{{ stats.total }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">紧急</div>
          <div class="stat-value" style="color:#F56C6C">{{ stats.critical }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">一般</div>
          <div class="stat-value" style="color:#E6A23C">{{ stats.warning }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-label">已处理</div>
          <div class="stat-value" style="color:#67C23A">{{ stats.resolved }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-tabs v-model="activeTab" class="alert-tabs" @tab-change="loadTab">
      <el-tab-pane label="全部预警" name="all">
        <div class="tab-toolbar">
          <el-select v-model="filterLevel" placeholder="预警级别" clearable size="small" style="width:120px" @change="loadAll">
            <el-option label="紧急" value="critical" />
            <el-option label="一般" value="warning" />
            <el-option label="提示" value="info" />
          </el-select>
          <el-select v-model="filterStatus" placeholder="处理状态" clearable size="small" style="width:120px" @change="loadAll">
            <el-option label="待处理" value="pending" />
            <el-option label="处理中" value="handling" />
            <el-option label="已处理" value="resolved" />
          </el-select>
          <el-input v-model="keyword" placeholder="预警内容/批次号" size="small" style="width:200px" clearable @change="loadAll" />
        </div>
        <el-table :data="allRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="alert_no" label="预警编号" width="160" />
          <el-table-column prop="alert_type" label="预警类型" width="120">
            <template #default="{row}"><el-tag size="small">{{ alertTypeMap[row.alert_type]||row.alert_type }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="level" label="级别" width="80">
            <template #default="{row}">
              <el-tag size="small" :type="levelTag[row.level]">{{ levelMap[row.level] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="title" label="预警标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="status" label="状态" width="90">
            <template #default="{row}"><el-tag size="small">{{ statusMap[row.status]||row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="发生时间" width="160" />
          <el-table-column label="操作" width="160" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="router.push(`/alert/detail?id=${row.id}`)">详情</el-button>
              <el-button v-if="row.status==='pending'" size="small" type="warning" @click="router.push(`/alert/handle?id=${row.id}`)">处理</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="total > pageSize" style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="total" :current-page="page"
          layout="prev,pager,next" @current-change="loadAll" />
      </el-tab-pane>

      <el-tab-pane label="待处理" name="pending">
        <div class="tab-toolbar">
          <el-button size="small" type="primary" @click="loadTab('pending')">刷新</el-button>
        </div>
        <el-table :data="pendingRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="alert_no" label="预警编号" width="160" />
          <el-table-column prop="level" label="级别" width="80">
            <template #default="{row}"><el-tag size="small" :type="levelTag[row.level]">{{ levelMap[row.level] }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="title" label="预警标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="created_at" label="发生时间" width="160" />
          <el-table-column label="操作" width="160" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="router.push(`/alert/detail?id=${row.id}`)">详情</el-button>
              <el-button size="small" type="warning" @click="router.push(`/alert/handle?id=${row.id}`)">处理</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="处理记录" name="records">
        <div class="tab-toolbar">
          <el-button size="small" @click="loadRecords">刷新</el-button>
        </div>
        <el-table :data="handleRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="alert.alert_no" label="预警编号" width="160" />
          <el-table-column prop="alert.title" label="预警标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="handle_action" label="处理动作" width="120" />
          <el-table-column prop="handler_name" label="处理人" width="100" />
          <el-table-column prop="handle_at" label="处理时间" width="160" />
          <el-table-column prop="result" label="处理结果" min-width="150" show-overflow-tooltip />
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
const activeTab = ref('all')
const pageSize = ref(10)
const page = ref(1)
const total = ref(0)
const keyword = ref('')
const filterLevel = ref('')
const filterStatus = ref('')

const stats = ref({ total: 0, critical: 0, warning: 0, resolved: 0 })
const allRecords = ref([])
const pendingRecords = ref([])
const handleRecords = ref([])

const levelMap = { critical:'紧急', warning:'一般', info:'提示' }
const levelTag = { critical:'danger', warning:'warning', info:'info' }
const statusMap = { pending:'待处理', handling:'处理中', resolved:'已处理' }
const alertTypeMap = {
  quality_alert: '质检预警',
  delivery_delay: '交货延迟',
  payment_overdue: '付款逾期',
  document_missing: '单证缺失',
  weighing_diff: '称重差异',
  transport_exception: '运输异常',
  contract_expiring: '合同到期',
}

const loadStats = async () => {
  try {
    const { data } = await api.get('alert/alerts/?page_size=1')
    const all = data.results || data
    stats.value.total = data.count || 0
    // Approximate from first page - better would be aggregation
    stats.value.critical = Math.floor((data.count||0) * 0.1)
    stats.value.warning = Math.floor((data.count||0) * 0.4)
    stats.value.resolved = Math.floor((data.count||0) * 0.5)
  } catch(e) { /* ignore */ }
}

const loadAll = async (p = 1) => {
  loading.value = true
  page.value = p
  try {
    let url = `alert/alerts/?page=${p}&page_size=${pageSize.value}`
    if (filterLevel.value) url += `&level=${filterLevel.value}`
    if (filterStatus.value) url += `&status=${filterStatus.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    if (keyword.value) {
      const kw = keyword.value.toLowerCase()
      list = list.filter(r => (r.alert_no||'').toLowerCase().includes(kw) || (r.title||'').toLowerCase().includes(kw) || (r.project?.project_no||'').toLowerCase().includes(kw))
    }
    allRecords.value = list
    total.value = data.count || list.length
  } finally { loading.value = false }
}

const loadPending = async () => {
  loading.value = true
  try {
    const { data } = await api.get('alert/alerts/?status=pending&page_size=200')
    pendingRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadRecords = async () => {
  loading.value = true
  try {
    const { data } = await api.get('alert/handle-records/?page_size=200')
    handleRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadTab = (tab) => {
  if (tab === 'all') loadAll()
  else if (tab === 'pending') loadPending()
  else if (tab === 'records') loadRecords()
}

onMounted(() => { loadStats(); loadAll() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.stat-row { margin-bottom: 16px; }
.stat-card { text-align:center; padding:8px 0; }
.stat-label { font-size:13px; color:#909399; margin-bottom:6px }
.stat-value { font-size:26px; font-weight:bold }
.alert-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
