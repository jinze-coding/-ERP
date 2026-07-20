<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>铁路发运计划</h2>
        <p>铁路计划负责请车审批、配车和发运；汽车用车请在运输调度中心办理。</p>
      </div>
      <div class="header-actions">
        <el-button @click="returnToCenter">返回运输中心</el-button>
        <el-button type="primary" @click="openDialog">+ 新增计划</el-button>
      </div>
    </div>

    <el-alert
      v-if="hasRouteContext"
      :title="`当前定位：${contextSummary}`"
      description="列表和新增表单已按链接中的批次、列次或记录进行定位。"
      type="info"
      :closable="false"
      show-icon
    />

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(label, value) in statusMap" :key="value" :label="label" :value="value" />
      </el-select>
      <el-input v-model="keyword" placeholder="计划编号/批次/列次/发站/到站" size="small" style="width:260px" clearable @change="loadData" />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="plan_no" label="计划编号" width="150" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="train_group_code" label="列次" width="145"><template #default="{ row }">{{ row.train_group_code || '未关联' }}</template></el-table-column>
      <el-table-column prop="origin_station" label="发站" min-width="100" />
      <el-table-column prop="destination_station" label="到站" min-width="100" />
      <el-table-column prop="cargo_type" label="货物品名" width="120" />
      <el-table-column prop="wagon_count" label="车皮数" width="80" align="center" />
      <el-table-column prop="wagon_type" label="车种" width="80" />
      <el-table-column prop="planned_ship_date" label="计划发运日" width="120" />
      <el-table-column prop="actual_ship_date" label="实际发运日" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] || row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="railway_bill_no" label="铁路运单号" width="130" />
      <el-table-column label="操作" width="230" fixed="right">
        <template #default="{ row }">
          <el-button v-if="['draft', 'rejected'].includes(row.status)" size="small" type="primary" @click="runAction(row, 'submit', '已提交申请')">提交</el-button>
          <el-button v-if="row.status === 'submitted'" size="small" type="success" @click="runAction(row, 'approve', '已批准')">批准</el-button>
          <el-button v-if="row.status === 'approved'" size="small" type="warning" @click="runAction(row, 'allocate', '已配车')">登记铁路配车</el-button>
          <el-button v-if="row.status === 'allocated'" size="small" type="primary" @click="runAction(row, 'ship', '已发运')">确认铁路发运</el-button>
          <el-button v-if="!['shipped', 'cancelled'].includes(row.status)" size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑铁路计划' : '新增铁路发运计划'" width="600px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="计划编号"><el-input v-model="editing.plan_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" style="width:100%" clearable filterable @change="handleProjectChange">
            <el-option v-for="project in projects" :key="project.id" :label="`${project.project_no} - ${project.project_name}`" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="列次">
          <el-select v-model="editing.train_group" style="width:100%" clearable filterable :disabled="!editing.project">
            <el-option v-for="item in trainGroups" :key="item.id" :label="trainGroupLabel(item)" :value="item.id" />
          </el-select>
          <div class="field-tip">列次选项随批次联动；铁路计划保存后将作为到站计划的来源。</div>
        </el-form-item>
        <el-form-item label="合同">
          <el-select v-model="editing.contract" style="width:100%" clearable filterable>
            <el-option v-for="contract in contracts" :key="contract.id" :label="`${contract.contract_no} - ${contract.title}`" :value="contract.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="发站"><el-input v-model="editing.origin_station" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="到站"><el-input v-model="editing.destination_station" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="货物品名"><el-input v-model="editing.cargo_type" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="车皮数量"><el-input-number v-model="editing.wagon_count" :min="0" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="车种"><el-input v-model="editing.wagon_type" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="计划发运日"><el-date-picker v-model="editing.planned_ship_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="铁路运单号"><el-input v-model="editing.railway_bill_no" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
import {
  mergeTaskTransportContext,
  readLegacyTransportContext,
  transportCenterLocation,
} from '@/utils/legacyTransportContext'

const route = useRoute()
const router = useRouter()
const records = ref([])
const projects = ref([])
const contracts = ref([])
const trainGroups = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')
const keyword = ref('')
const context = reactive(readLegacyTransportContext(route.query))
const statusMap = { draft: '草稿', submitted: '已申请', approved: '已批准', rejected: '已驳回', allocated: '已配车', shipped: '已发运', cancelled: '已取消' }
const statusTag = { draft: 'info', submitted: '', approved: 'success', rejected: 'danger', allocated: 'warning', shipped: 'primary', cancelled: 'danger' }

const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || context.task || context.focus))
const contextSummary = computed(() => {
  const project = projects.value.find((item) => item.id === context.project)
  const train = trainGroups.value.find((item) => item.id === context.trainGroup)
  if (context.focus) return `铁路计划 #${context.focus}`
  return [project?.project_no || (context.project ? `批次 #${context.project}` : ''), train?.train_group_code || (context.trainGroup ? `列次 #${context.trainGroup}` : '')].filter(Boolean).join(' / ')
})
const trainGroupLabel = (item) => `${item.train_group_code || `列次 #${item.id}`}${item.train_no ? ` · ${item.train_no}` : ''}`

const loadData = async () => {
  try {
    if (context.focus) {
      const { data } = await api.get(`logistics/railway/${context.focus}/`)
      records.value = [data]
      const previousProject = context.project
      Object.assign(context, mergeTaskTransportContext(context, data))
      if (!previousProject && context.project) await loadTrainGroups(context.project)
      return
    }
    records.value = await fetchAllPages(api, 'logistics/railway/', {
      params: {
        project: context.project || undefined,
        train_group: context.trainGroup || undefined,
        status: filterStatus.value || undefined,
        search: keyword.value.trim() || undefined,
        page_size: 200,
      },
    })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '铁路计划加载失败。'))
  }
}

const loadRefs = async () => {
  try {
    ;[projects.value, contracts.value] = await Promise.all([
      fetchAllPages(api, 'project/projects/', { params: { page_size: 200 } }),
      fetchAllPages(api, 'contract/contracts/', { params: { page_size: 200 } }),
    ])
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '铁路计划基础数据加载失败。'))
  }
}

const loadTrainGroups = async (projectId) => {
  trainGroups.value = []
  if (!projectId) return
  try {
    trainGroups.value = await fetchAllPages(api, 'project/train-groups/', { params: { project: projectId, page_size: 200 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '列次选项加载失败。'))
  }
}

const restoreRouteContext = async () => {
  let next = readLegacyTransportContext(route.query)
  if (next.task && (!next.project || !next.trainGroup)) {
    try {
      const { data } = await api.get(`logistics/tasks/${next.task}/`)
      next = mergeTaskTransportContext(next, data)
    } catch (error) {
      ElMessage.error(apiErrorMessage(error, '运输任务上下文加载失败。'))
    }
  }
  Object.assign(context, next)
  await loadTrainGroups(context.project)
  await loadData()
}

const openDialog = async () => {
  await loadTrainGroups(context.project)
  editing.value = { project: context.project, train_group: context.trainGroup, contract: null }
  dialogVisible.value = true
}

const openEdit = async (row) => {
  editing.value = { ...row, project: row.project?.id || row.project, train_group: row.train_group?.id || row.train_group }
  await loadTrainGroups(editing.value.project)
  dialogVisible.value = true
}

const handleProjectChange = async (projectId) => {
  editing.value.train_group = null
  await loadTrainGroups(projectId)
}

const planPayload = (row) => ({
  plan_no: row.plan_no,
  project: row.project || null,
  train_group: row.train_group || null,
  contract: row.contract || null,
  origin_station: row.origin_station,
  destination_station: row.destination_station,
  cargo_type: row.cargo_type || '',
  wagon_count: row.wagon_count ?? null,
  wagon_type: row.wagon_type || '',
  planned_ship_date: row.planned_ship_date || null,
  railway_bill_no: row.railway_bill_no || '',
  remark: row.remark || '',
})

const submit = async () => {
  try {
    const id = editing.value.id
    if (id) await api.patch(`logistics/railway/${id}/`, planPayload(editing.value))
    else await api.post('logistics/railway/', planPayload(editing.value))
    dialogVisible.value = false
    ElMessage.success('保存成功')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '铁路计划保存失败。'))
  }
}

const runAction = async (row, actionName, successMessage) => {
  try {
    await api.post(`logistics/railway/${row.id}/${actionName}/`)
    ElMessage.success(successMessage)
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '铁路计划状态操作失败。'))
  }
}

const returnToCenter = () => router.push(transportCenterLocation(context, { tab: 'railway' }))

onMounted(async () => {
  await loadRefs()
  await restoreRouteContext()
})
watch(() => JSON.stringify(route.query), restoreRouteContext)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:12px; }
.page-header h2 { margin:0; }
.page-header p { margin:6px 0 0; color:var(--erp-text-muted); font-size:13px; }
.header-actions { display:flex; gap:8px; }
.filter-row { display:flex; gap:10px; align-items:center; margin:12px 0 8px; }
.field-tip { margin-top:5px; color:var(--erp-text-muted); font-size:12px; line-height:1.5; }
</style>
