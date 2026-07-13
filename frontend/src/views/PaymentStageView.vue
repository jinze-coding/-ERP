<template>
  <div class="page-container">
    <div class="page-header">
      <h2>款项阶段</h2>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="付款状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option label="待付款" value="unpaid" />
        <el-option label="已付款" value="paid" />
      </el-select>
      <el-input v-model="keyword" placeholder="合同号/阶段名称" size="small" style="width:200px" clearable @change="loadData" />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id" :loading="loading">
      <el-table-column prop="contract.contract_no" label="合同号" width="150" sortable />
      <el-table-column prop="contract.title" label="合同标题" min-width="180" show-overflow-tooltip />
      <el-table-column prop="stage_name" label="阶段名称" width="160" />
      <el-table-column prop="stage_ratio" label="比例" width="80" align="center">
        <template #default="{row}">{{ row.stage_ratio }}%</template>
      </el-table-column>
      <el-table-column prop="stage_amount" label="金额" width="140" align="right">
        <template #default="{row}"><b style="color:#E6A23C">¥{{ Number(row.stage_amount||0).toLocaleString() }}</b></template>
      </el-table-column>
      <el-table-column prop="trigger_type" label="触发类型" width="120">
        <template #default="{row}">
          <el-tag size="small">{{ triggerMap[row.trigger_type] || row.trigger_type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}">
          <el-tag :type="row.status==='paid'?'success':'warning'" size="small">
            {{ row.status==='paid'?'已付款':'待付款' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="paid_at" label="付款时间" width="160">
        <template #default="{row}">{{ row.paid_at || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="router.push(`/contract/purchase?id=${row.contract?.id}`)">查看合同</el-button>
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

const triggerMap = {
  contract_signed: '合同签署',
  shipment_departed: '发货离港',
  shipment_arrived: '到港',
  quality_accepted: '质检通过',
  final_delivery: '最终交货',
  manual: '手动触发',
}

const loadData = async (p = 1) => {
  loading.value = true
  page.value = p
  try {
    let url = `contract/payment-stages/?page=${p}&page_size=${pageSize.value}`
    if (filterStatus.value) url += `&status=${filterStatus.value}`
    if (keyword.value) url += `&search=${keyword.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    // Client-side filter if backend doesn't support
    if (keyword.value) {
      const kw = keyword.value.toLowerCase()
      list = list.filter(r =>
        (r.contract?.contract_no||'').toLowerCase().includes(kw) ||
        (r.stage_name||'').toLowerCase().includes(kw)
      )
    }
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
