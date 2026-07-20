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
          <el-input v-model="arrivalKeyword" placeholder="任务编号/批次号" size="small" style="width:180px" clearable @change="() => loadArrival(1)" />
        </div>
        <el-table :data="arrivalRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="notice_no" label="通知编号" width="160" />
          <el-table-column prop="task_no" label="运输任务" width="140" />
          <el-table-column prop="destination_site_name" label="到站" width="130" />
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
          <el-table-column prop="notice_no" label="到站通知" width="160" />
          <el-table-column prop="task_no" label="运输任务" width="140" />
          <el-table-column prop="destination_site_name" label="站点" width="130" />
          <el-table-column prop="check_result" label="检查结果" width="100">
            <template #default="{row}"><el-tag size="small" :type="row.check_result==='pass'?'success':'danger'">{{ row.check_result==='pass'?'通过':'不通过' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="checker" label="检查人" width="100" />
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
          <el-button type="primary" size="small" @click="router.push('/handling/loading')">+ 新建装车计划</el-button>
        </div>
        <el-table :data="loadingRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="plan_no" label="计划编号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="origin_site_name" label="装车站点" width="130" />
          <el-table-column prop="planned_date" label="计划日期" width="110" />
          <el-table-column prop="vehicle_plate" label="车辆" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/loading?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 卸货计划 -->
      <el-tab-pane label="卸货计划" name="unloading">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/unloading')">+ 新建卸货计划</el-button>
        </div>
        <el-table :data="unloadingRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="plan_no" label="计划编号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="destination_site_name" label="卸货站点" width="130" />
          <el-table-column prop="planned_date" label="计划日期" width="110" />
          <el-table-column prop="vehicle_plate" label="车辆" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/unloading?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 收货确认 -->
      <el-tab-pane label="收货确认" name="receipt">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/handling/receipt')">+ 新建收货记录</el-button>
        </div>
        <el-table :data="receiptRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="receipt_no" label="收货单号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="unloading_plan_no" label="卸货计划" width="150" />
          <el-table-column prop="declared_weight" label="申报重量" width="110" align="right" />
          <el-table-column prop="actual_weight" label="实收重量" width="110" align="right" />
          <el-table-column prop="receiver" label="收货人" width="100" />
          <el-table-column prop="receiver_confirmed_at" label="确认时间" width="160" />
          <el-table-column prop="status" label="状态" width="90">
            <template #default="{row}"><el-tag :type="row.status === 'disputed' ? 'danger' : row.status === 'confirmed' ? 'success' : 'warning'" size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/handling/receipt?id=${row.id}`)">详情</el-button></template>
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
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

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
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '到站通知加载失败。'))
  } finally { loading.value = false }
}

const loadCondition = async () => {
  loading.value = true
  try {
    conditionRecords.value = await fetchAllPages(api, 'handling/unloading-conditions/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '卸货条件加载失败。'))
  } finally { loading.value = false }
}

const loadLoadingPlan = async () => {
  loading.value = true
  try {
    loadingRecords.value = await fetchAllPages(api, 'handling/loading-plans/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '装车计划加载失败。'))
  } finally { loading.value = false }
}

const loadUnloadingPlan = async () => {
  loading.value = true
  try {
    unloadingRecords.value = await fetchAllPages(api, 'handling/unloading-plans/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '卸货计划加载失败。'))
  } finally { loading.value = false }
}

const loadReceipt = async () => {
  loading.value = true
  try {
    receiptRecords.value = await fetchAllPages(api, 'handling/goods-receipts/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '收货记录加载失败。'))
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
