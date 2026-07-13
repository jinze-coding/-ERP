<template>
  <div class="page-container">
    <div class="page-header">
      <h2>到站计划</h2>
      <el-button type="primary" @click="openDialog()">+ 新增到站计划</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="计划编号/到站" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="plan_no" label="计划编号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="destination_station" label="到站" min-width="120" />
      <el-table-column prop="wagon_count" label="车皮数" width="80" align="center" />
      <el-table-column prop="planned_arrival_date" label="计划到站日" width="120" />
      <el-table-column prop="actual_arrival_date" label="实际到站日" width="120" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="notify_receiver" label="已通知收货方" width="120">
        <template #default="{ row }"><el-tag :type="row.notify_receiver?'success':'info'" size="small">{{ row.notify_receiver?'是':'否' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="unloading_supervisor" label="卸车负责人" width="120" />
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending'" size="small" type="success" @click="doArrive(row)">确认到站</el-button>
          <el-button v-if="row.status==='arrived'" size="small" type="warning" @click="doUnload(row)">开始卸货</el-button>
          <el-button v-if="row.status==='unloading'" size="small" type="primary" @click="doComplete(row)">完成卸货</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增到站计划'" width="520px">
      <el-form :model="editing" label-width="120px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="铁路发运计划">
          <el-select v-model="editing.railway_plan" value-key="id" style="width:100%" clearable>
            <el-option v-for="r in railwayPlans" :key="r.id" :label="`${r.plan_no} - ${r.origin_station}→${r.destination_station}`" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="到站"><el-input v-model="editing.destination_station" /></el-form-item>
        <el-form-item label="车皮数量"><el-input-number v-model="editing.wagon_count" :min="0" style="width:100%" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="计划到站日"><el-date-picker v-model="editing.planned_arrival_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="实际到站日"><el-date-picker v-model="editing.actual_arrival_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="通知收货方"><el-switch v-model="editing.notify_receiver" /></el-form-item>
        <el-form-item label="收货方联系方式"><el-input v-model="editing.receiver_contact" /></el-form-item>
        <el-form-item label="卸车负责人"><el-input v-model="editing.unloading_supervisor" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([]), railwayPlans = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { pending:'待到站', arrived:'已到站', unloading:'卸货中', completed:'卸货完成' }
const statusTag = { pending:'info', arrived:'', unloading:'warning', completed:'success' }

const loadData = async () => {
  const { data } = await api.get('logistics/arrival/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.plan_no||'').includes(keyword.value) || (r.destination_station||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadRailwayPlans = async () => {
  const { data } = await api.get('logistics/railway/')
  railwayPlans.value = (data.results || data).filter(r => r.status === 'shipped' || r.status === 'allocated')
}
const openDialog = () => { editing.value = { status:'pending', notify_receiver:false }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id, railway_plan: row.railway_plan?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `logistics/arrival/${id}/` : 'logistics/arrival/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doArrive = async (row) => {
  await api.patch(`logistics/arrival/${row.id}/`, { status: 'arrived', actual_arrival_date: new Date().toISOString().slice(0,10) })
  ElMessage.success('已确认到站')
  loadData()
}
const doUnload = async (row) => {
  await api.patch(`logistics/arrival/${row.id}/`, { status: 'unloading' })
  ElMessage.success('已开始卸货')
  loadData()
}
const doComplete = async (row) => {
  await api.patch(`logistics/arrival/${row.id}/`, { status: 'completed' })
  ElMessage.success('卸货完成')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadRailwayPlans() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
