<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>派车任务兼容维护</h2>
        <p>本页用于补录派车信息和确认车辆发车/到达；装车、称重、卸货、签收与任务完成以现场作业中心为准。</p>
      </div>
      <div class="header-actions">
        <el-button @click="returnToCenter">返回运输中心</el-button>
        <el-button v-if="!hasExactTaskContext" type="primary" @click="openDialog">+ 手工新建兼容任务</el-button>
      </div>
    </div>

    <el-alert
      v-if="hasRouteContext"
      :title="`当前定位：${contextSummary}`"
      :description="hasExactTaskContext ? '已精确定位运输任务；任务上下文中禁止手工新建平行任务。' : '列表已按批次和列次由服务端筛选。'"
      type="info"
      :closable="false"
      show-icon
    />

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:140px" @change="loadData">
        <el-option v-for="(label, value) in statusMap" :key="value" :label="label" :value="value" />
      </el-select>
      <el-input v-model="keyword" placeholder="任务编号/批次/列次/车牌/司机" size="small" style="width:260px" clearable @change="loadData" />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="task_no" label="任务编号" width="160" />
      <el-table-column prop="project_no" label="批次" width="140" />
      <el-table-column prop="train_group_code" label="列次" width="145"><template #default="{ row }">{{ row.train_group_code || '未关联' }}</template></el-table-column>
      <el-table-column prop="request_sequence" label="申请内趟次" width="100" align="center"><template #default="{ row }">{{ row.request_sequence || '—' }}</template></el-table-column>
      <el-table-column prop="vehicle_plate" label="车牌号" width="110" />
      <el-table-column prop="driver_name" label="主驾司机" width="100" />
      <el-table-column prop="escort_name" label="押运员" width="100" />
      <el-table-column prop="origin_site_name" label="发货站点" min-width="120" />
      <el-table-column prop="destination_site_name" label="目的站点" min-width="120" />
      <el-table-column prop="cargo_weight" label="载重(吨)" width="100" align="right" />
      <el-table-column prop="status" label="任务状态" width="110">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ row.stage_label || statusMap[row.status] || row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="330" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending_assign' && row.vehicle && row.driver && canRunAction(row, 'assign')" size="small" type="primary" @click="runAction(row, 'assign', '人车已分配，现场任务包已建立')">按已填人车确认派车</el-button>
          <el-button v-if="row.status === 'pending_assign'" size="small" @click="openEdit(row)">维护派车信息</el-button>
          <el-button v-if="row.status === 'pending_depart' && canRunAction(row, 'depart')" size="small" type="primary" @click="runAction(row, 'depart', '已确认车辆发车')">确认车辆发车</el-button>
          <el-button v-if="row.status === 'in_transit' && canRunAction(row, 'arrive')" size="small" type="success" @click="runAction(row, 'arrive', '已确认车辆到达')">确认车辆到达</el-button>
          <el-button v-if="['assigned', 'arrived'].includes(row.status)" size="small" type="warning" @click="goFieldCenter(row)">{{ row.status === 'assigned' ? '进入现场装车' : '进入现场完成称重/卸货/签收' }}</el-button>
          <el-button v-if="row.status === 'exception'" size="small" type="danger" @click="goTaskCenter(row)">返回调度中心处理异常</el-button>
          <el-button v-if="['assigned', 'pending_depart', 'in_transit', 'arrived', 'exception'].includes(row.status)" size="small" @click="openEdit(row)">补充备注</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? (editing.status === 'pending_assign' ? '维护派车信息' : '补充任务备注') : '手工新建兼容任务'" width="620px">
      <el-form :model="editing" label-width="110px">
        <el-alert v-if="editing.id" title="批次、列次、来源申请、站点和货物关系创建后不可在此改绑。" type="info" :closable="false" />
        <el-form-item label="任务编号"><el-input v-model="editing.task_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" style="width:100%" clearable filterable :disabled="!!editing.id">
            <el-option v-for="project in projects" :key="project.id" :label="`${project.project_no} - ${project.project_name}`" :value="project.id" />
          </el-select>
        </el-form-item>
        <template v-if="!editing.id || editing.status === 'pending_assign'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="车辆"><el-select v-model="editing.vehicle" style="width:100%" clearable filterable><el-option v-for="vehicle in vehicles" :key="vehicle.id" :label="vehicle.plate_no" :value="vehicle.id" /></el-select></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="主驾司机"><el-select v-model="editing.driver" style="width:100%" clearable filterable><el-option v-for="driver in drivers" :key="driver.id" :label="driver.name" :value="driver.id" /></el-select></el-form-item></el-col>
          </el-row>
          <el-form-item label="押运员"><el-select v-model="editing.escort" style="width:100%" clearable filterable><el-option v-for="escort in escorts" :key="escort.id" :label="escort.name" :value="escort.id" /></el-select></el-form-item>
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="计划发车"><el-date-picker v-model="editing.planned_departure_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="计划到达"><el-date-picker v-model="editing.planned_arrival_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-row v-if="!editing.id" :gutter="12">
            <el-col :span="12"><el-form-item label="发货站点"><el-select v-model="editing.origin_site" style="width:100%"><el-option v-for="site in sites" :key="site.id" :label="site.name" :value="site.id" /></el-select></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="目的站点"><el-select v-model="editing.destination_site" style="width:100%"><el-option v-for="site in sites" :key="site.id" :label="site.name" :value="site.id" /></el-select></el-form-item></el-col>
          </el-row>
          <el-row v-else :gutter="12">
            <el-col :span="12"><el-form-item label="装货地点文本"><el-input v-model="editing.load_place" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="卸货地点文本"><el-input v-model="editing.unload_place" /></el-form-item></el-col>
          </el-row>
          <template v-if="!editing.id">
            <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
            <el-row :gutter="12">
              <el-col :span="12"><el-form-item label="载重(吨)"><el-input-number v-model="editing.cargo_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
              <el-col :span="12"><el-form-item label="数量"><el-input-number v-model="editing.cargo_quantity" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
            </el-row>
          </template>
        </template>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">{{ editing.id && editing.status === 'pending_assign' ? '保存派车信息' : '保存' }}</el-button>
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
const vehicles = ref([])
const drivers = ref([])
const escorts = ref([])
const sites = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')
const keyword = ref('')
const context = reactive(readLegacyTransportContext(route.query))
const statusMap = {
  pending_assign: '待分配', assigned: '已分配', pending_depart: '待出发',
  in_transit: '运输中', arrived: '已到达', completed: '已完成',
  exception: '异常中', cancelled: '已取消',
}
const statusTag = {
  pending_assign: 'info', assigned: '', pending_depart: 'warning', in_transit: 'primary',
  arrived: 'success', completed: 'success', exception: 'danger', cancelled: 'danger',
}

const exactTaskId = computed(() => context.task || context.focus)
const hasExactTaskContext = computed(() => Boolean(exactTaskId.value))
const hasRouteContext = computed(() => Boolean(context.project || context.trainGroup || exactTaskId.value))
const contextSummary = computed(() => {
  if (exactTaskId.value) return records.value[0]?.task_no || `运输任务 #${exactTaskId.value}`
  const project = projects.value.find((item) => item.id === context.project)
  return [project?.project_no || (context.project ? `批次 #${context.project}` : ''), context.trainGroup ? `列次 #${context.trainGroup}` : ''].filter(Boolean).join(' / ')
})
const canRunAction = (row, action) => {
  if (!Array.isArray(row.allowed_actions)) return true
  return row.allowed_actions.some((item) => (typeof item === 'string' ? item : item?.key || item?.action) === action)
}

const loadData = async () => {
  try {
    if (exactTaskId.value) {
      const { data } = await api.get(`logistics/tasks/${exactTaskId.value}/`)
      records.value = [data]
      Object.assign(context, mergeTaskTransportContext(context, data))
      return
    }
    records.value = await fetchAllPages(api, 'logistics/tasks/', {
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
    ElMessage.error(apiErrorMessage(error, '派车任务加载失败。'))
  }
}

const loadRefs = async () => {
  try {
    const values = await Promise.all([
      fetchAllPages(api, 'project/projects/', { params: { page_size: 200 } }),
      fetchAllPages(api, 'partner/vehicles/', { params: { page_size: 200 } }),
      fetchAllPages(api, 'partner/drivers/', { params: { page_size: 200 } }),
      fetchAllPages(api, 'partner/escorts/', { params: { page_size: 200 } }),
      fetchAllPages(api, 'partner/sites/', { params: { page_size: 200 } }),
    ])
    ;[projects.value, vehicles.value, drivers.value, escorts.value, sites.value] = values
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '派车任务基础数据加载失败。'))
  }
}

const restoreRouteContext = async () => {
  Object.assign(context, readLegacyTransportContext(route.query))
  await loadData()
}

const openDialog = () => {
  if (hasExactTaskContext.value) {
    ElMessage.warning('任务上下文中不能手工新建平行任务，请返回运输调度中心批量生成。')
    return
  }
  editing.value = { project: context.project, vehicle: null, driver: null, escort: null }
  dialogVisible.value = true
}

const openEdit = (row) => {
  editing.value = {
    ...row,
    project: row.project?.id || row.project,
    vehicle: row.vehicle?.id || row.vehicle,
    driver: row.driver?.id || row.driver,
    escort: row.escort?.id || row.escort,
    origin_site: row.origin_site?.id || row.origin_site,
    destination_site: row.destination_site?.id || row.destination_site,
  }
  dialogVisible.value = true
}

const createPayload = (row) => ({
  task_no: row.task_no,
  project: row.project || null,
  contract: row.contract || null,
  vehicle: row.vehicle || null,
  driver: row.driver || null,
  escort: row.escort || null,
  origin_site: row.origin_site,
  destination_site: row.destination_site,
  cargo_description: row.cargo_description || '',
  cargo_weight: row.cargo_weight ?? null,
  cargo_quantity: row.cargo_quantity ?? null,
  planned_departure_time: row.planned_departure_time || null,
  planned_arrival_time: row.planned_arrival_time || null,
  remark: row.remark || '',
})
const updatePayload = (row) => row.status === 'pending_assign' ? {
  vehicle: row.vehicle || null,
  driver: row.driver || null,
  escort: row.escort || null,
  load_place: row.load_place || '',
  unload_place: row.unload_place || '',
  planned_departure_time: row.planned_departure_time || null,
  planned_arrival_time: row.planned_arrival_time || null,
  remark: row.remark || '',
} : { remark: row.remark || '' }

const submit = async () => {
  try {
    const id = editing.value.id
    if (id) await api.patch(`logistics/tasks/${id}/`, updatePayload(editing.value))
    else await api.post('logistics/tasks/', createPayload(editing.value))
    dialogVisible.value = false
    ElMessage.success(id && editing.value.status === 'pending_assign' ? '派车信息已保存，请确认派车以建立现场任务包' : '保存成功')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '派车任务保存失败。'))
  }
}

const runAction = async (row, actionName, successMessage) => {
  try {
    await api.post(`logistics/tasks/${row.id}/${actionName}/`)
    ElMessage.success(successMessage)
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '任务状态操作失败，请按现场工作台前置步骤处理。'))
  }
}

const rowContext = (row) => ({
  project: row.project?.id || row.project || context.project,
  trainGroup: row.train_group?.id || row.train_group || context.trainGroup,
  task: row.id,
})
const goFieldCenter = (row) => router.push(transportCenterLocation(rowContext(row), { center: 'field' }))
const goTaskCenter = (row) => router.push(transportCenterLocation(rowContext(row), { tab: 'tasks' }))
const returnToCenter = () => router.push(transportCenterLocation({ ...context, task: exactTaskId.value }, { tab: 'tasks' }))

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
</style>
