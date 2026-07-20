<template>
  <div class="page-container">
    <div class="page-header">
      <h2>款项阶段</h2>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="付款状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option label="待付款" value="pending" />
        <el-option label="已付款" value="paid" />
        <el-option label="已逾期" value="overdue" />
      </el-select>
      <el-input v-model="keyword" placeholder="合同号/阶段名称" size="small" style="width:200px" clearable @change="loadData" />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id" :loading="loading">
      <el-table-column prop="contract_no" label="合同号" width="150" sortable />
      <el-table-column prop="contract_title" label="合同标题" min-width="180" show-overflow-tooltip />
      <el-table-column prop="stage_name" label="阶段名称" width="160" />
      <el-table-column prop="ratio" label="比例" width="80" align="center">
        <template #default="{row}">{{ row.ratio }}%</template>
      </el-table-column>
      <el-table-column prop="amount" label="金额" width="140" align="right">
        <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.amount||0).toLocaleString() }}</b></template>
      </el-table-column>
      <el-table-column prop="due_date" label="应付日期" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}">
          <el-tag :type="row.status==='paid'?'success':'warning'" size="small">
            {{ statusMap[row.status] || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="paid_date" label="付款时间" width="130">
        <template #default="{row}">{{ row.paid_date || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="router.push(`/contract/${row.contract}/edit`)">查看合同</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination v-if="total > pageSize" style="margin-top:12px;justify-content:center"
      :page-size="pageSize" :total="total" :current-page="page"
      layout="prev,pager,next" @current-change="loadData" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'

const router = useRouter()
const loading = ref(false)
const records = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const filterStatus = ref('')

const statusMap = { pending: '待付款', paid: '已付款', overdue: '已逾期' }

const loadData = async (p = 1) => {
  loading.value = true
  page.value = p
  try {
    let url = `contract/payment-stages/?page=${p}&page_size=${pageSize.value}`
    if (filterStatus.value) url += `&status=${filterStatus.value}`
    if (keyword.value) url += `&search=${keyword.value}`
    const { data } = await api.get(url)
    const list = data.results || data
    records.value = list
    total.value = data.count || list.length
  } finally { loading.value = false }
}

onMounted(() => loadData())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
