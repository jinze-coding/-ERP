<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>铁路到站计划</h2>
        <p>本页维护铁路计划的到站汇总状态；汽车任务的到站通知、卸货条件和现场卸货请在现场作业中心完成。</p>
      </div>
      <div class="header-actions">
        <el-button @click="returnToCenter">返回运输中心</el-button>
        <el-button type="primary" @click="openDialog">+ 新增到站计划</el-button>
      </div>
    </div>

    <el-alert
      v-if="hasRouteContext"
      :title="`当前定位：${contextSummary}`"
      description="列表和铁路计划来源已按批次、列次或指定记录定位。"
      type="info"
      :closable="false"
      show-icon
    />

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(label, value) in statusMap" :key="value" :label="label" :value="value" />
      </el-select>
      <el-input v-model="keyword" placeholder="计划编号/批次/列次/到站" size="small" style="width:250px" clearable @change="loadData" />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="plan_no" label="计划编号" width="150" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="train_group_code" label="列次" width="145"><template #default="{ row }">{{ row.train_group_code || '未关联' }}</template></el-table-column>
      <el-table-column prop="railway_plan_no" label="来源铁路计划" width="150"><template #default="{ row }">{{ row.railway_plan_no || '未关联' }}</template></el-table-column>
      <el-table-column prop="destination_station" label="到站" min-width="120" />
      <el-table-column prop="wagon_count" label="车皮数" width="80" align="center" />
      <el-table-column prop="planned_arrival_date" label="计划到站日" width="120" />
      <el-table-column prop="actual_arrival_date" label="实际到站日" width="120" />
      <el-table-column prop="status" label="铁路到站状态" width="120">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] || row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="notify_receiver" label="已通知收货方" width="120">
        <template #default="{ row }"><el-tag :type="row.notify_receiver ? 'success' : 'info'" size="small">{{ row.notify_receiver ? '是' : '否' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="unloading_supervisor" label="铁路卸车负责人" width="130" />
      <el-table-column label="操作" width="270" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending'" size="small" type="success" @click="runAction(row, 'arrive', '已登记铁路到站')">登记铁路到站</el-button>
          <el-button v-if="row.status === 'arrived'" size="small" type="warning" @click="runAction(row, 'start-unloading', '已登记铁路卸车开始')">登记铁路卸车开始</el-button>
          <el-button v-if="row.status === 'unloading'" size="small" type="primary" @click="runAction(row, 'complete', '已登记铁路卸车完成')">登记铁路卸车完成</el-button>
          <el-button v-if="row.status !== 'completed'" size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑铁路到站计划' : '新增铁路到站计划'" width="580px">
      <el-form :model="editing" label-width="120px">
        <el-form-item label="计划编号"><el-input v-model="editing.plan_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" style="width:100%" clearable filterable @change="handleProjectChange">
            <el-option v-for="project in projects" :key="project.id" :label="`${project.project_no} - ${project.project_name}`" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="列次">
          <el-select v-model="editing.train_group" style="width:100%" clearable filterable :disabled="!editing.project" @change="handleTrainChange">
            <el-option v-for="item in trainGroups" :key="item.id" :label="trainGroupLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="来源铁路计划">
          <el-select v-model="editing.railway_plan" style="width:100%" clearable filterable :disabled="!editing.project" @change="handleRailwayPlanChange">
            <el-option v-for="plan in railwayPlans" :key="plan.id" :label="`${plan.plan_no} - ${plan.origin_station}→${plan.destination_station}`" :value="plan.id" />
          </el-select>
          <div class="field-tip">仅列出当前批次/列次的铁路计划，选择后自动带入到站和车皮数。</div>
        </el-form-item>
        <el-form-item label="到站"><el-input v-model="editing.destination_station" /></el-form-item>
        <el-form-item label="车皮数量"><el-input-number v-model="editing.wagon_count" :min="0" style="width:100%" /></el-form-item>
        <el-form-item label="计划到站日"><el-date-picker v-model="editing.planned_arrival_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="通知收货方"><el-switch v-model="editing.notify_receiver" /></el-form-item>
        <el-form-item label="收货方联系方式"><el-input v-model="editing.receiver_contact" /></el-form-item>
        <el-form-item label="铁路卸车负责人"><el-input v-model="editing.unloading_supervisor" /></el-form-item>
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
const trainGroups = ref([])
const railwayPlans = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')
const keyword = ref('')
const context = reactive(readLegacyTransportContext(route.query))
const statusMap = { pending: '待到站', arrived: '已到站', unloading: '铁路卸车中', completed: '铁路卸车完成' }
const statusTag = { pending: 'info', arrived: '', unloading: 'warning', completed: 'success' }

const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || context.task || context.focus))
const contextSummary = computed(() => {
  const project = projects.value.find((item) => item.id === context.project)
  const train = trainGroups.value.find((item) => item.id === context.trainGroup)
  if (context.focus) return `到站计划 #${context.focus}`
  return [project?.project_no || (context.project ? `批次 #${context.project}` : ''), train?.train_group_code || (context.trainGroup ? `列次 #${context.trainGroup}` : '')].filter(Boolean).join(' / ')
})
const trainGroupLabel = (item) => `${item.train_group_code || `列次 #${item.id}`}${item.train_no ? ` · ${item.train_no}` : ''}`

const loadData = async () => {
  try {
    if (context.focus) {
      const { data } = await api.get(`logistics/arrival/${context.focus}/`)
      records.value = [data]
      const previousProject = context.project
      Object.assign(context, mergeTaskTransportContext(context, data))
      if (!previousProject && context.project) {
        await Promise.all([
          loadTrainGroups(context.project),
          loadRailwayPlans(context.project, context.trainGroup, data.railway_plan?.id || data.railway_plan),
        ])
      }
      return
    }
    records.value = await fetchAllPages(api, 'logistics/arrival/', {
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
    ElMessage.error(apiErrorMessage(error, '到站计划加载失败。'))
  }
}

const loadProjects = async () => {
  try {
    projects.value = await fetchAllPages(api, 'project/projects/', { params: { page_size: 200 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '批次选项加载失败。'))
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

const loadRailwayPlans = async (projectId, trainGroupId, keepPlan = null) => {
  railwayPlans.value = []
  if (!projectId) return
  try {
    const rows = await fetchAllPages(api, 'logistics/railway/', {
      params: { project: projectId, train_group: trainGroupId || undefined, page_size: 200 },
    })
    railwayPlans.value = rows.filter((row) => ['allocated', 'shipped'].includes(row.status) || row.id === keepPlan)
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '来源铁路计划加载失败。'))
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
  await Promise.all([
    loadTrainGroups(context.project),
    loadRailwayPlans(context.project, context.trainGroup),
  ])
  await loadData()
}

const openDialog = async () => {
  await Promise.all([
    loadTrainGroups(context.project),
    loadRailwayPlans(context.project, context.trainGroup),
  ])
  editing.value = {
    project: context.project,
    train_group: context.trainGroup,
    railway_plan: null,
    notify_receiver: false,
  }
  dialogVisible.value = true
}

const openEdit = async (row) => {
  const projectId = row.project?.id || row.project
  const trainId = row.train_group?.id || row.train_group || railwayPlans.value.find((plan) => plan.id === row.railway_plan)?.train_group || null
  editing.value = { ...row, project: projectId, train_group: trainId, railway_plan: row.railway_plan?.id || row.railway_plan }
  await Promise.all([
    loadTrainGroups(projectId),
    loadRailwayPlans(projectId, trainId, editing.value.railway_plan),
  ])
  dialogVisible.value = true
}

const handleProjectChange = async (projectId) => {
  editing.value.train_group = null
  editing.value.railway_plan = null
  await Promise.all([loadTrainGroups(projectId), loadRailwayPlans(projectId, null)])
}

const handleTrainChange = async (trainGroupId) => {
  editing.value.railway_plan = null
  await loadRailwayPlans(editing.value.project, trainGroupId)
}

const handleRailwayPlanChange = (planId) => {
  const plan = railwayPlans.value.find((item) => item.id === planId)
  if (!plan) return
  editing.value.project = plan.project?.id || plan.project
  editing.value.train_group = plan.train_group?.id || plan.train_group || null
  editing.value.destination_station = plan.destination_station || editing.value.destination_station
  editing.value.wagon_count = plan.wagon_count ?? editing.value.wagon_count
}

const planPayload = (row) => ({
  plan_no: row.plan_no,
  project: row.project || null,
  railway_plan: row.railway_plan || null,
  destination_station: row.destination_station,
  wagon_count: row.wagon_count ?? null,
  planned_arrival_date: row.planned_arrival_date || null,
  notify_receiver: Boolean(row.notify_receiver),
  receiver_contact: row.receiver_contact || '',
  unloading_supervisor: row.unloading_supervisor || '',
  remark: row.remark || '',
})

const submit = async () => {
  try {
    const id = editing.value.id
    if (id) await api.patch(`logistics/arrival/${id}/`, planPayload(editing.value))
    else await api.post('logistics/arrival/', planPayload(editing.value))
    dialogVisible.value = false
    ElMessage.success('保存成功')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '到站计划保存失败。'))
  }
}

const runAction = async (row, actionName, successMessage) => {
  try {
    await api.post(`logistics/arrival/${row.id}/${actionName}/`)
    ElMessage.success(successMessage)
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '铁路到站状态操作失败。'))
  }
}

const returnToCenter = () => router.push(transportCenterLocation(context, { tab: 'arrivals' }))

onMounted(async () => {
  await loadProjects()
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
