<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>待检库存</h2>
        <p>运输完成后的交接入口只负责带入批次上下文，不会自动创建库存；待检库存目前按批次管理，尚无结构化列次或运输任务字段。</p>
      </div>
      <div class="header-actions">
        <el-button @click="returnToCenter">返回运输中心</el-button>
        <el-button type="primary" @click="openDialog()">登记待检库存</el-button>
      </div>
    </div>

    <el-alert
      v-if="hasRouteContext"
      :title="`运输交接：${contextSummary}`"
      description="列表和新增表单已按批次定位；列次与任务仅作为本次页面交接上下文，不会写入当前待检库存模型。"
      type="info"
      :closable="false"
      show-icon
    />

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="搜索批次、货品、样品编号或结论" clearable size="small" style="width:260px" @change="loadData" />
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="100" align="right"><template #default="{row}"><b>{{ row.quantity }}</b></template></el-table-column>
      <el-table-column prop="sample_no" label="样品编号" width="120" />
      <el-table-column prop="warehouse_name" label="仓库名称" width="130" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="result" label="检测结论" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="240" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='pending'" size="small" type="primary" @click="doSample(row)">登记取样</el-button>
          <el-button v-if="row.status==='sampled'" size="small" type="primary" @click="doStartTesting(row)">确认开始检测</el-button>
          <el-button v-if="row.status==='testing'" size="small" type="success" @click="doQualified(row)">登记合格结论</el-button>
          <el-button v-if="row.status==='testing'" size="small" type="danger" @click="doUnqualified(row)">登记不合格结论</el-button>
          <el-button size="small" @click="openEdit(row)">查看/补充备注</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'查看并补充待检备注':'登记待检库存'" width="540px">
      <el-form :model="editing" label-width="100px">
        <el-alert v-if="editing.id" title="批次、货品、数量和仓库创建后不能通过普通编辑修改；数量与状态须通过库存业务动作维护。" type="info" :closable="false" />
        <el-form-item label="批次"><el-select v-model="editing.project" value-key="id" style="width:100%" filterable :disabled="Boolean(editing.id)"><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" :disabled="Boolean(editing.id)" /></el-form-item>
        <el-form-item label="数量(吨)"><el-input-number v-model="editing.quantity" :disabled="Boolean(editing.id)" :min="0.001" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="仓库名称"><el-input v-model="editing.warehouse_name" :disabled="Boolean(editing.id)" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">{{ editing.id ? '保存备注' : '确认登记' }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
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
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')
const keyword = ref('')
const taskRecord = ref(null)
const context = reactive(readLegacyTransportContext(route.query))
const statusMap = { pending: '待检', sampled: '已取样', testing: '检测中', qualified: '合格', unqualified: '不合格' }
const statusTag = { pending: 'info', sampled: 'warning', testing: '', qualified: 'success', unqualified: 'danger' }

const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || context.task || context.focus))
const contextSummary = computed(() => {
  const project = projects.value.find((item) => item.id === context.project)
  const train = trainGroups.value.find((item) => item.id === context.trainGroup)
  if (context.focus) return `待检库存 #${context.focus}`
  return [taskRecord.value?.task_no, project?.project_no || (context.project ? `批次 #${context.project}` : ''), taskRecord.value?.train_group_code || train?.train_group_code || (context.trainGroup ? `列次 #${context.trainGroup}` : '')].filter(Boolean).join(' / ')
})

const loadData = async () => {
  try {
    if (context.focus) {
      const data = (await api.get(`warehouse/quality-pending/${context.focus}/`)).data
      records.value = [data]
      const previousProject = context.project
      Object.assign(context, mergeTaskTransportContext(context, data))
      if (!previousProject && context.project) await loadTrainGroups(context.project)
      return
    }
    records.value = await fetchAllPages(api, 'warehouse/quality-pending/', {
      params: {
        project: context.project || undefined,
        status: filterStatus.value || undefined,
        search: keyword.value.trim() || undefined,
        page_size: 200,
      },
    })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '待检库存加载失败。'))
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
    ElMessage.error(apiErrorMessage(error, '列次上下文加载失败。'))
  }
}

const restoreRouteContext = async () => {
  let next = readLegacyTransportContext(route.query)
  taskRecord.value = null
  if (next.task) {
    try {
      taskRecord.value = (await api.get(`logistics/tasks/${next.task}/`)).data
      next = mergeTaskTransportContext(next, taskRecord.value)
    } catch (error) {
      ElMessage.error(apiErrorMessage(error, '运输任务上下文加载失败。'))
    }
  }
  Object.assign(context, next)
  await loadTrainGroups(context.project)
  await loadData()
}

const openDialog = () => {
  editing.value = { project: context.project || null, product_name: '', quantity: null, warehouse_name: '', remark: '' }
  dialogVisible.value = true
}
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id || row.project }; dialogVisible.value = true }
const submit = async () => {
  try {
    const id = editing.value.id
    if (id) {
      await api.patch(`warehouse/quality-pending/${id}/`, { remark: editing.value.remark || '' })
    } else {
      if (!editing.value.project || !editing.value.product_name?.trim() || !editing.value.quantity || editing.value.quantity <= 0) {
        ElMessage.warning('请填写批次、货品名称和大于0的数量')
        return
      }
      await api.post('warehouse/quality-pending/', {
        project: editing.value.project,
        product_name: editing.value.product_name.trim(),
        quantity: editing.value.quantity,
        warehouse_name: editing.value.warehouse_name || '',
        remark: editing.value.remark || '',
      })
    }
    dialogVisible.value = false
    ElMessage.success(id ? '备注已保存' : '待检库存已登记')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '待检库存保存失败。'))
  }
}
const doSample = async (row) => {
  try {
    const { value } = await ElMessageBox.prompt('请输入样品编号', '登记取样', { inputPattern: /\S+/, inputErrorMessage: '样品编号不能为空' })
    await api.post(`warehouse/quality-pending/${row.id}/mark-sampled/`, { sample_no: value })
    ElMessage.success('已登记取样')
    await loadData()
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(apiErrorMessage(error, '登记取样失败。'))
  }
}
const doStartTesting = async (row) => {
  try {
    await api.post(`warehouse/quality-pending/${row.id}/start-testing/`, {})
    ElMessage.success('已确认开始检测')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '开始检测失败。'))
  }
}
const doQualified = async (row) => {
  try {
    await api.post(`warehouse/quality-pending/${row.id}/qualify/`, { result: '合格' })
    ElMessage.success('已登记合格结论')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '登记检测结论失败。'))
  }
}
const doUnqualified = async (row) => {
  try {
    const { value } = await ElMessageBox.prompt('请输入不合格结论', '登记不合格结论', { inputPattern: /\S+/, inputErrorMessage: '结论不能为空' })
    await api.post(`warehouse/quality-pending/${row.id}/reject-quality/`, { result: value })
    ElMessage.success('已登记不合格结论')
    await loadData()
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(apiErrorMessage(error, '登记检测结论失败。'))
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
.page-container { padding: 16px; }
.page-header { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:12px }
.page-header h2 { margin:0 }
.page-header p { margin:6px 0 0; color:var(--erp-text-muted); font-size:13px; }
.header-actions { display:flex; gap:8px; }
.filter-row { display:flex; gap:10px; align-items:center; margin:12px 0 8px }
</style>
