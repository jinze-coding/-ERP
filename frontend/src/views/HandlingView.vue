<template>
  <div class="page-container">
    <div class="page-header">
      <h2>到站与装卸管理</h2>
    </div>

    <el-tabs v-model="activeTab" class="handling-tabs" @tab-change="loadTab">
      <!-- 到站通知 -->
      <el-tab-pane label="到站通知" name="arrival">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/arrival-notice')">+ 新建到站通知</el-button>
          <el-input v-model="arrivalKeyword" placeholder="任务编号/批次号" size="small" style="width:180px" clearable @change="loadArrival" />
        </div>
        <el-table :data="arrivalRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="notice_no" label="通知编号" width="160" />
          <el-table-column prop="task.task_no" label="运输任务" width="140" />
          <el-table-column prop="site.name" label="到站" width="130" />
          <el-table-column prop="estimated_arrival" label="预计到站" width="110" />
          <el-table-column prop="actual_arrival" label="实际到站" width="110" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/arrival-notice?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="arrivalTotal > pageSize" style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="arrivalTotal" :current-page="arrivalPage"
          layout="prev,pager,next" @current-change="loadArrival" />
      </el-tab-pane>

      <!-- 卸货条件检查 -->
      <el-tab-pane label="卸货条件检查" name="unloading-condition">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/unloading-check')">+ 新建检查记录</el-button>
        </div>
        <el-table :data="conditionRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="check_no" label="检查编号" width="160" />
          <el-table-column prop="task.task_no" label="运输任务" width="140" />
          <el-table-column prop="site.name" label="站点" width="130" />
          <el-table-column prop="check_result" label="检查结果" width="100">
            <template #default="{row}"><el-tag size="small" :type="row.check_result==='pass'?'success':'danger'">{{ row.check_result==='pass'?'通过':'不通过' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="checked_by" label="检查人" width="100" />
          <el-table-column prop="checked_at" label="检查时间" width="160" />
          <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/unloading-check?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 装车计划 -->
      <el-tab-pane label="装车计划" name="loading">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/loading-plan')">+ 新建装车计划</el-button>
        </div>
        <el-table :data="loadingRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="plan_no" label="计划编号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="site.name" label="装车站点" width="130" />
          <el-table-column prop="planned_date" label="计划日期" width="110" />
          <el-table-column prop="vehicle.plate_no" label="车辆" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/loading-plan?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 卸货计划 -->
      <el-tab-pane label="卸货计划" name="unloading">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/unloading-plan')">+ 新建卸货计划</el-button>
        </div>
        <el-table :data="unloadingRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="plan_no" label="计划编号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="site.name" label="卸货站点" width="130" />
          <el-table-column prop="planned_date" label="计划日期" width="110" />
          <el-table-column prop="vehicle.plate_no" label="车辆" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/unloading-plan?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 收货确认 -->
      <el-tab-pane label="收货确认" name="receipt">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/goods-receipt')">+ 新建收货记录</el-button>
        </div>
        <el-table :data="receiptRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="receipt_no" label="收货单号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="unloading_plan.plan_no" label="卸货计划" width="150" />
          <el-table-column prop="quantity" label="收货数量" width="100" align="right" />
          <el-table-column prop="weight" label="收货重量" width="100" align="right" />
          <el-table-column prop="signer_name" label="签字人" width="100" />
          <el-table-column prop="signed_at" label="签字时间" width="160" />
          <el-table-column prop="has_exception" label="异常" width="70">
            <template #default="{row}"><el-tag v-if="row.has_exception" type="danger" size="small">有</el-tag><span v-else>-</span></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/goods-receipt?id=${row.id}`)">详情</el-button></template>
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
const activeTab = ref('arrival')
const pageSize = ref(10)

const arrivalKeyword = ref('')
const arrivalRecords = ref([])
const arrivalTotal = ref(0)
const arrivalPage = ref(1)

const conditionRecords = ref([])
const loadingRecords = ref([])
const unloadingRecords = ref([])
const receiptRecords = ref([])

const loadArrival = async (page = 1) => {
  loading.value = true
  arrivalPage.value = page
  try {
    let url = `handling/arrival-notices/?page=${page}&page_size=${pageSize.value}`
    if (arrivalKeyword.value) url += `&search=${arrivalKeyword.value}`
    const { data } = await api.get(url)
    arrivalRecords.value = data.results || data
    arrivalTotal.value = data.count || 0
  } finally { loading.value = false }
}

const loadCondition = async () => {
  loading.value = true
  try {
    const { data } = await api.get('handling/unloading-conditions/?page_size=200')
    conditionRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadLoadingPlan = async () => {
  loading.value = true
  try {
    const { data } = await api.get('handling/loading-plans/?page_size=200')
    loadingRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadUnloadingPlan = async () => {
  loading.value = true
  try {
    const { data } = await api.get('handling/unloading-plans/?page_size=200')
    unloadingRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadReceipt = async () => {
  loading.value = true
  try {
    const { data } = await api.get('handling/goods-receipts/?page_size=200')
    receiptRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadTab = (tab) => {
  if (tab === 'arrival') loadArrival()
  else if (tab === 'unloading-condition') loadCondition()
  else if (tab === 'loading') loadLoadingPlan()
  else if (tab === 'unloading') loadUnloadingPlan()
  else if (tab === 'receipt') loadReceipt()
}

onMounted(() => loadArrival())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.handling-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
