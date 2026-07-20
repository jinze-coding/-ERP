<template>
  <div class="standard-page">
    <PageHeader
      eyebrow="QUALITY"
      title="送检申请"
      description="按批次记录送检事实，并可关联具体列次；检验频次、批次终检口径及其结算用途尚待确认，系统不会自动认定尾款或奖惩依据。"
    >
      <el-button @click="returnToCenter">返回运输中心</el-button>
      <el-button type="primary" @click="openDrawer()">新增送检申请</el-button>
    </PageHeader>

    <el-alert
      v-if="hasRouteContext"
      :title="`运输交接：${contextSummary}`"
      description="列表和新增表单已按交接链接中的批次、列次、任务或指定送检申请定位；本操作不会自动创建检验结果。"
      type="info"
      :closable="false"
      show-icon
    />

    <section class="erp-panel filter-bar">
      <el-select v-model="filterStatus" placeholder="全部状态" clearable @change="loadData"><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-select v-model="filterType" placeholder="全部类型" clearable @change="loadData"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索申请单号、批次、列次或检测机构" clearable @change="loadData" />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="records" stripe row-key="id" v-loading="loading">
        <el-table-column prop="request_no" label="申请单号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="train_group_code" label="列次" width="150"><template #default="{row}">{{ row.train_group_code || '批次级/未关联' }}</template></el-table-column>
        <el-table-column prop="request_type" label="类型" width="100"><template #default="{row}"><el-tag effect="plain">{{ typeMap[row.request_type] }}</el-tag></template></el-table-column>
        <el-table-column prop="sample_count" label="样品数" width="90" align="center" />
        <el-table-column prop="sample_description" label="样品描述" min-width="180" show-overflow-tooltip />
        <el-table-column prop="testing_agency" label="检测机构" min-width="160" show-overflow-tooltip />
        <el-table-column prop="expected_date" label="期望日期" width="115" />
        <el-table-column label="状态" width="115"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="180" fixed="right"><template #default="{row}"><el-button v-if="row.status==='pending'" link type="primary" @click="submitExisting(row)">确认提交送检</el-button><el-button v-if="row.status==='pending'" link @click="openDrawer(row)">编辑</el-button></template></el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id?'编辑送检申请':'新增送检申请'" :dirty="drawerDirty" :loading="saving" submit-text="保存并提交" @save-draft="save(false)" @submit="save(true)" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="送检范围" description="申请单号和申请人由后端自动生成；列次关联用于追溯，不代表已确认必须一列一检。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable @change="handleProjectChange"><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="列次（建议关联）"><el-select v-model="editing.train_group" clearable filterable :disabled="!editing.project"><el-option v-for="item in trainGroups" :key="item.id" :label="trainGroupLabel(item)" :value="item.id" /></el-select></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="检验类型" prop="request_type"><el-select v-model="editing.request_type"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
            <el-form-item label="样品数量" prop="sample_count"><el-input-number v-model="editing.sample_count" :min="1" :step="1" /></el-form-item>
          </div>
          <el-form-item label="期望出报告日期" prop="expected_date"><el-date-picker v-model="editing.expected_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
        </FormSection>
        <FormSection title="样品与机构">
          <el-form-item label="样品描述" prop="sample_description"><el-input v-model="editing.sample_description" type="textarea" :rows="3" placeholder="注明对应列次（如有）、取样位置和样品批号" /></el-form-item>
          <el-form-item label="检测机构" prop="testing_agency"><el-input v-model="editing.testing_agency" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>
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
  transportCenterLocation,
} from '@/utils/legacyTransportContext'

const route = useRoute()
const router = useRouter()
const records = ref([])
const projects = ref([])
const trainGroups = ref([])
const loading = ref(false)
const saving = ref(false)
const drawerVisible = ref(false)
const drawerDirty = ref(false)
const formRef = ref()
const editing = reactive({})
const filterStatus = ref('')
const filterType = ref('')
const keyword = ref('')
const taskRecord = ref(null)
const context = reactive(readLegacyTransportContext(route.query))
const statusMap = { pending: '待送检', submitted: '已送检', pending_report: '待出报告', report_ready: '已出报告', confirmed: '已确认' }
const typeMap = { quality: '质检', physical: '物理', radiation: '放射', other: '其他' }
const rules = {
  project: [{ required: true, message: '请选择批次', trigger: 'change' }],
  request_type: [{ required: true, message: '请选择检验类型', trigger: 'change' }],
  sample_count: [{ required: true, type: 'number', min: 1, message: '样品数量至少为1', trigger: 'change' }],
  sample_description: [{ required: true, message: '请填写样品描述', trigger: 'blur' }],
  testing_agency: [{ required: true, message: '请填写检测机构', trigger: 'blur' }],
  expected_date: [{ required: true, message: '请选择期望日期', trigger: 'change' }],
}

const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || context.task || context.focus))
const contextSummary = computed(() => {
  const project = projects.value.find((item) => item.id === context.project)
  const train = trainGroups.value.find((item) => item.id === context.trainGroup)
  if (context.focus) return `送检申请 #${context.focus}`
  return [taskRecord.value?.task_no, project?.project_no || (context.project ? `批次 #${context.project}` : ''), train?.train_group_code || (context.trainGroup ? `列次 #${context.trainGroup}` : '')].filter(Boolean).join(' / ')
})
const trainGroupLabel = (item) => `${item.train_group_code || `列次 #${item.id}`}${item.train_no ? ` · ${item.train_no}` : ''}`

const loadData = async () => {
  loading.value = true
  try {
    if (context.focus) {
      const data = (await api.get(`/quality/requests/${context.focus}/`)).data
      records.value = [data]
      const previousProject = context.project
      Object.assign(context, mergeTaskTransportContext(context, data))
      if (!previousProject && context.project) await loadTrainGroups(context.project)
      return
    }
    records.value = await fetchAllPages(api, '/quality/requests/', {
      params: {
        project: context.project || undefined,
        train_group: context.trainGroup || undefined,
        status: filterStatus.value || undefined,
        request_type: filterType.value || undefined,
        search: keyword.value.trim() || undefined,
        page_size: 200,
      },
    })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '送检申请加载失败。'))
  } finally {
    loading.value = false
  }
}

const loadProjects = async () => {
  try {
    projects.value = await fetchAllPages(api, '/project/projects/', { params: { page_size: 200 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '批次选项加载失败。'))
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
  await loadTrainGroups(context.project)
  await loadData()
}

const resetEditing = (value) => {
  Object.keys(editing).forEach((key) => delete editing[key])
  Object.assign(editing, value)
}
const openDrawer = async (row) => {
  const projectId = row ? (row.project?.id || row.project) : context.project
  await loadTrainGroups(projectId)
  resetEditing(row ? {
    ...row,
    project: projectId,
    train_group: row.train_group?.id || row.train_group || null,
  } : {
    project: projectId,
    train_group: context.trainGroup,
    request_type: 'quality',
    sample_count: 1,
  })
  drawerDirty.value = true
  drawerVisible.value = true
}
const handleProjectChange = async (projectId) => {
  editing.train_group = null
  await loadTrainGroups(projectId)
}
const payload = () => ({
  project: editing.project || null,
  train_group: editing.train_group || null,
  request_type: editing.request_type,
  sample_count: editing.sample_count,
  sample_description: editing.sample_description || '',
  testing_agency: editing.testing_agency || '',
  expected_date: editing.expected_date || null,
  remark: editing.remark || '',
})
const save = async (submitAfter) => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    const response = editing.id ? await api.patch(`/quality/requests/${editing.id}/`, payload()) : await api.post('/quality/requests/', payload())
    if (submitAfter && response.data.status === 'pending') await api.post(`/quality/requests/${response.data.id}/submit/`)
    drawerDirty.value = false
    drawerVisible.value = false
    ElMessage.success(submitAfter ? '已提交送检' : '送检申请已保存')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '送检申请保存失败。'))
  } finally {
    saving.value = false
  }
}
const submitExisting = async (row) => {
  try {
    await api.post(`/quality/requests/${row.id}/submit/`)
    ElMessage.success('已提交送检')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '提交送检失败。'))
  }
}
const returnToCenter = () => router.push(transportCenterLocation(context, { center: 'field' }))

onMounted(async () => {
  await loadProjects()
  await restoreRouteContext()
})
watch(() => JSON.stringify(route.query), restoreRouteContext)
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:170px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important;margin-top:14px}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-input-number),.form-grid :deep(.el-date-editor){width:100%}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
