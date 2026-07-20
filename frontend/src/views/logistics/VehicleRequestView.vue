<template>
  <div class="standard-page">
    <PageHeader
      eyebrow="DISPATCH"
      title="请车申请"
      description="批次、汽车列次、唯一站点匹配和正整数趟数是提交强校验；单证与资金当前仅提示人工核对，卸货条件在现场卸货前检查。"
    >
      <el-button @click="returnToCenter">返回运输中心</el-button>
      <el-button type="primary" @click="openDrawer()">新增请车申请</el-button>
    </PageHeader>

    <el-alert
      v-if="hasRouteContext"
      :title="`当前定位：${contextSummary}`"
      description="列表和新增表单已使用运输链接中的批次、列次或指定申请。"
      type="info"
      :closable="false"
      show-icon
    />

    <section class="erp-panel filter-bar">
      <el-select v-model="filterType" placeholder="全部类型" clearable @change="loadData"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select>
      <el-select v-model="filterStatus" placeholder="全部状态" clearable @change="loadData"><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索申请单号、批次、列次或货物" clearable @change="loadData" />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="records" stripe row-key="id" v-loading="loading">
        <el-table-column prop="request_no" label="申请单号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="145" />
        <el-table-column prop="train_group_code" label="列次" width="145"><template #default="{row}">{{ row.train_group_code || '未关联' }}</template></el-table-column>
        <el-table-column prop="request_type" label="运输类型" width="105"><template #default="{row}"><el-tag effect="plain">{{ typeMap[row.request_type] }}</el-tag></template></el-table-column>
        <el-table-column prop="requested_trip_count" label="计划趟数" width="90" align="center" />
        <el-table-column prop="cargo_description" label="货物" min-width="150" show-overflow-tooltip />
        <el-table-column prop="cargo_weight" label="重量(吨)" width="110" align="right" />
        <el-table-column prop="pickup_address" label="装货地" min-width="160" show-overflow-tooltip />
        <el-table-column prop="delivery_address" label="卸货地" min-width="160" show-overflow-tooltip />
        <el-table-column label="前置检查" min-width="180">
          <template #default="{row}">
            <span v-if="row.readiness?.blockers?.length" class="check-danger">{{ row.readiness.blockers.length }} 项阻断</span>
            <span v-else-if="row.readiness?.warnings?.length" class="check-warning">可提交，{{ row.readiness.warnings.length }} 项需人工核对</span>
            <span v-else class="check-ok">强校验通过</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="330" fixed="right">
          <template #default="{row}">
            <el-button v-if="row.status==='rejected'" link type="warning" @click="reviseRequest(row)">修订为草稿</el-button>
            <el-button v-if="row.status==='draft'" link type="primary" @click="runAction(row, submissionAction(row))">提交审批</el-button>
            <el-button v-if="row.status==='pending'" link type="success" @click="openApproval(row)">审批</el-button>
            <el-button v-if="row.status==='approved'" link type="warning" @click="goBatchGenerate(row)">到调度中心批量生成 {{ row.requested_trip_count || 1 }} 趟</el-button>
            <el-button v-if="row.status==='draft'" link @click="openDrawer(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id ? '编辑请车申请' : '新增请车申请'" :dirty="drawerDirty" :loading="saving" submit-text="保存并提交" @save-draft="save(false)" @submit="save(true)" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="业务关联" description="申请单号和申请人自动生成；汽车请车须关联批次和列次。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable @change="handleProjectChange"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="申请类型" prop="request_type"><el-select v-model="editing.request_type"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="列次" prop="train_group"><el-select v-model="editing.train_group" clearable filterable :disabled="!editing.project" @change="handleTrainChange"><el-option v-for="item in trainGroups" :key="item.id" :label="trainGroupLabel(item)" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="计划汽车趟次数" prop="requested_trip_count"><el-input-number v-model="editing.requested_trip_count" :min="1" :step="1" :precision="0" /></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="关联合同（可选）"><el-select v-model="editing.contract" clearable filterable><el-option v-for="item in contracts" :key="item.id" :label="`${item.contract_no} - ${item.title}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="来源铁路到站计划（可选）"><el-select v-model="editing.arrival_plan" clearable filterable :disabled="!editing.project"><el-option v-for="item in arrivalPlans" :key="item.id" :label="`${item.plan_no} - ${item.destination_station}`" :value="item.id" /></el-select></el-form-item>
          </div>
        </FormSection>
        <FormSection title="货物与日期">
          <el-form-item label="货物描述" prop="cargo_description"><el-input v-model="editing.cargo_description" /></el-form-item>
          <div class="form-grid">
            <el-form-item label="货物重量(吨)" prop="cargo_weight"><el-input-number v-model="editing.cargo_weight" :min="0.001" :precision="3" /></el-form-item>
            <el-form-item label="需求日期" prop="required_date"><el-date-picker v-model="editing.required_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="装卸地址" description="提交时，装货地址和卸货地址必须与基础资料中唯一物流站点的名称或地址完全一致；现场卸货条件在卸货开始前核验。">
          <el-form-item label="装货地址" prop="pickup_address"><el-input v-model="editing.pickup_address" /></el-form-item>
          <el-form-item label="卸货地址" prop="delivery_address"><el-input v-model="editing.delivery_address" /></el-form-item>
          <el-form-item label="车辆要求"><el-input v-model="editing.vehicle_requirement" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="approvalVisible" title="请车审批" width="480px">
      <p class="approval-target">{{ approvalTarget?.request_no }} · {{ approvalTarget?.requested_trip_count || 1 }} 趟 · {{ approvalTarget?.cargo_weight || 0 }} 吨</p>
      <el-alert title="单证和资金口径尚未确认，审批人仍需按公司制度人工核对；本页不会用固定比例代替审批判断。" type="warning" :closable="false" />
      <el-form label-position="top"><el-form-item label="审批意见（驳回必填）"><el-input v-model="approvalReason" type="textarea" :rows="4" /></el-form-item></el-form>
      <template #footer><el-button @click="approvalVisible=false">取消</el-button><el-button type="danger" @click="decide('reject')">驳回</el-button><el-button type="success" @click="decide('approve')">通过</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import StatusTag from '@/components/StatusTag.vue'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
import {
  mergeTaskTransportContext,
  readLegacyTransportContext,
  requestBatchGenerationLocation,
  transportCenterLocation,
} from '@/utils/legacyTransportContext'

const route = useRoute()
const router = useRouter()
const records = ref([])
const projects = ref([])
const contracts = ref([])
const trainGroups = ref([])
const arrivalPlans = ref([])
const loading = ref(false)
const saving = ref(false)
const drawerVisible = ref(false)
const drawerDirty = ref(false)
const approvalVisible = ref(false)
const approvalTarget = ref(null)
const approvalReason = ref('')
const formRef = ref()
const editing = reactive({})
const filterType = ref('')
const filterStatus = ref('')
const keyword = ref('')
const taskRecord = ref(null)
const context = reactive(readLegacyTransportContext(route.query))
const typeMap = { railway: '铁路', highway: '汽车', water: '水路' }
const statusMap = { draft: '草稿', pending: '待审批', approved: '已通过', rejected: '已驳回', task_generated: '已生成运输任务', closed: '已关闭' }
const rules = {
  project: [{ required: true, message: '请选择批次', trigger: 'change' }],
  request_type: [{ required: true, message: '请选择申请类型', trigger: 'change' }],
  train_group: [{ validator: (_rule, value, callback) => editing.request_type === 'highway' && !value ? callback(new Error('汽车请车必须选择列次')) : callback(), trigger: 'change' }],
  requested_trip_count: [{ required: true, type: 'number', min: 1, message: '计划趟次数必须为正整数', trigger: 'change' }],
  cargo_description: [{ required: true, message: '请填写货物描述', trigger: 'blur' }],
  cargo_weight: [{ required: true, type: 'number', min: .001, message: '重量必须大于0', trigger: 'change' }],
  required_date: [{ required: true, message: '请选择需求日期', trigger: 'change' }],
  pickup_address: [{ required: true, message: '请填写装货地址', trigger: 'blur' }],
  delivery_address: [{ required: true, message: '请填写卸货地址', trigger: 'blur' }],
}

const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || context.task || context.focus))
const contextSummary = computed(() => {
  const project = projects.value.find((item) => item.id === context.project)
  const train = trainGroups.value.find((item) => item.id === context.trainGroup)
  if (context.focus) return `请车申请 #${context.focus}`
  if (context.task) return `${taskRecord.value?.task_no || `运输任务 #${context.task}`} / ${project?.project_no || `批次 #${context.project || '待读取'}`}`
  return [project?.project_no || (context.project ? `批次 #${context.project}` : ''), train?.train_group_code || (context.trainGroup ? `列次 #${context.trainGroup}` : '')].filter(Boolean).join(' / ')
})
const trainGroupLabel = (item) => `${item.train_group_code || `列次 #${item.id}`}${item.train_no ? ` · ${item.train_no}` : ''}`

const loadData = async () => {
  loading.value = true
  try {
    if (context.focus) {
      const data = (await api.get(`/logistics/requests/${context.focus}/`)).data
      records.value = [data]
      const previousProject = context.project
      Object.assign(context, mergeTaskTransportContext(context, data))
      if (!previousProject && context.project) {
        await Promise.all([loadTrainGroups(context.project), loadArrivalPlans(context.project, context.trainGroup)])
      }
      return
    }
    const sourceRequest = taskRecord.value?.source_request?.id || taskRecord.value?.source_request
    if (sourceRequest) {
      records.value = [(await api.get(`/logistics/requests/${sourceRequest}/`)).data]
      return
    }
    records.value = await fetchAllPages(api, '/logistics/requests/', {
      params: {
        project: context.project || undefined,
        train_group: context.trainGroup || undefined,
        request_type: filterType.value || undefined,
        status: filterStatus.value || undefined,
        search: keyword.value.trim() || undefined,
        page_size: 200,
      },
    })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '请车申请加载失败。'))
  } finally {
    loading.value = false
  }
}

const loadBaseRefs = async () => {
  try {
    ;[projects.value, contracts.value] = await Promise.all([
      fetchAllPages(api, '/project/projects/', { params: { page_size: 200 } }),
      fetchAllPages(api, '/contract/contracts/', { params: { page_size: 200 } }),
    ])
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '请车基础数据加载失败。'))
  }
}

const loadTrainGroups = async (projectId) => {
  trainGroups.value = []
  if (!projectId) return
  try {
    trainGroups.value = await fetchAllPages(api, '/project/train-groups/', { params: { project: projectId, page_size: 200 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '列次选项加载失败。'))
  }
}

const loadArrivalPlans = async (projectId, trainGroupId) => {
  arrivalPlans.value = []
  if (!projectId) return
  try {
    arrivalPlans.value = await fetchAllPages(api, '/logistics/arrival/', {
      params: { project: projectId, train_group: trainGroupId || undefined, page_size: 200 },
    })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '来源到站计划加载失败。'))
  }
}

const restoreRouteContext = async () => {
  let next = readLegacyTransportContext(route.query)
  taskRecord.value = null
  if (next.task) {
    try {
      taskRecord.value = (await api.get(`/logistics/tasks/${next.task}/`)).data
      next = mergeTaskTransportContext(next, taskRecord.value)
    } catch (error) {
      ElMessage.error(apiErrorMessage(error, '运输任务上下文加载失败。'))
    }
  }
  Object.assign(context, next)
  await Promise.all([loadTrainGroups(context.project), loadArrivalPlans(context.project, context.trainGroup)])
  await loadData()
}

const resetEditing = (value) => {
  Object.keys(editing).forEach((key) => delete editing[key])
  Object.assign(editing, value)
}

const openDrawer = async (row) => {
  const projectId = row ? (row.project?.id || row.project) : context.project
  const trainId = row ? (row.train_group?.id || row.train_group) : context.trainGroup
  await Promise.all([loadTrainGroups(projectId), loadArrivalPlans(projectId, trainId)])
  resetEditing(row ? {
    ...row,
    project: projectId,
    contract: row.contract?.id || row.contract || null,
    train_group: trainId || null,
    arrival_plan: row.arrival_plan?.id || row.arrival_plan || null,
  } : {
    project: projectId,
    train_group: trainId,
    request_type: 'highway',
    requested_trip_count: 1,
    contract: null,
    arrival_plan: null,
  })
  drawerDirty.value = true
  drawerVisible.value = true
}

const handleProjectChange = async (projectId) => {
  editing.train_group = null
  editing.arrival_plan = null
  editing.contract = null
  await Promise.all([loadTrainGroups(projectId), loadArrivalPlans(projectId, null)])
}

const handleTrainChange = async (trainGroupId) => {
  editing.arrival_plan = null
  await loadArrivalPlans(editing.project, trainGroupId)
}

const payload = () => ({
  project: editing.project || null,
  contract: editing.contract || null,
  train_group: editing.train_group || null,
  arrival_plan: editing.arrival_plan || null,
  request_type: editing.request_type,
  requested_trip_count: editing.requested_trip_count,
  cargo_description: editing.cargo_description || '',
  cargo_weight: editing.cargo_weight ?? null,
  pickup_address: editing.pickup_address || '',
  delivery_address: editing.delivery_address || '',
  required_date: editing.required_date || null,
  vehicle_requirement: editing.vehicle_requirement || '',
  remark: editing.remark || '',
})

const save = async (submitAfter) => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    const response = editing.id
      ? await api.patch(`/logistics/requests/${editing.id}/`, payload())
      : await api.post('/logistics/requests/', payload())
    if (submitAfter && response.data.status === 'draft') {
      await api.post(`/logistics/requests/${response.data.id}/${submissionAction(response.data)}/`)
    }
    drawerDirty.value = false
    drawerVisible.value = false
    ElMessage.success(submitAfter ? '请车申请已提交；非阻断提示仍需人工核对' : '草稿已保存')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '保存失败，请核对批次、列次、趟数和站点基础资料。'))
  } finally {
    saving.value = false
  }
}

const submissionAction = (row) => row?.approver || row?.approval_remark ? 'resubmit' : 'submit'

const runAction = async (row, action) => {
  try {
    await api.post(`/logistics/requests/${row.id}/${action}/`)
    ElMessage.success('已提交审批；单证与资金提示仍需人工核对')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '提交失败，请核对强校验项。'))
  }
}

const reviseRequest = async (row) => {
  try {
    const { data } = await api.post(`/logistics/requests/${row.id}/revise/`)
    const revised = data?.id ? data : (await api.get(`/logistics/requests/${row.id}/`)).data
    if (!context.focus && filterStatus.value === 'rejected') filterStatus.value = 'draft'
    await loadData()
    ElMessage.success('申请已修订为草稿，请修改后重新提交')
    await openDrawer(revised)
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '修订失败，请确认申请仍处于已驳回状态。'))
  }
}

const goBatchGenerate = (row) => router.push(requestBatchGenerationLocation(row, context))
const openApproval = (row) => { approvalTarget.value = row; approvalReason.value = ''; approvalVisible.value = true }
const decide = async (action) => {
  if (action === 'reject' && !approvalReason.value.trim()) return ElMessage.warning('驳回时必须填写原因')
  try {
    await api.post(`/logistics/requests/${approvalTarget.value.id}/${action}/`, { reason: approvalReason.value })
    approvalVisible.value = false
    ElMessage.success(action === 'approve' ? '审批通过，请到运输调度中心批量生成趟次' : '已驳回')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '审批失败。'))
  }
}
const returnToCenter = () => router.push(transportCenterLocation(context, { tab: context.task ? 'tasks' : 'requests' }))

onMounted(async () => {
  await loadBaseRefs()
  await restoreRouteContext()
})
watch(() => JSON.stringify(route.query), restoreRouteContext)
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:170px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important;margin-top:14px}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-input-number),.form-grid :deep(.el-date-editor){width:100%}.approval-target{padding:12px;background:var(--erp-surface-soft);border-radius:6px;color:var(--erp-navy-800);font-weight:700}.check-danger{color:var(--erp-danger);font-weight:700}.check-warning{color:var(--erp-warning);font-weight:700}.check-ok{color:var(--erp-success);font-weight:700}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
