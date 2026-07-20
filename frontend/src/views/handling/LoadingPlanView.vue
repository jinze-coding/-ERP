<template>
  <div class="page-container">
    <div class="page-header">
      <h2>装车计划/执行</h2>
      <el-button type="primary" @click="openDialog()">+ 新建计划</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="计划编号/车牌号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="plan_no" label="计划编号" width="150" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="origin_site_name" label="装货站点" min-width="120" />
      <el-table-column prop="planned_date" label="计划日期" width="110" />
      <el-table-column prop="actual_date" label="实际日期" width="110" />
      <el-table-column prop="cargo_description" label="货物描述" min-width="150" show-overflow-tooltip />
      <el-table-column prop="planned_weight" label="计划重量(吨)" width="110" align="right" />
      <el-table-column prop="actual_weight" label="实际重量(吨)" width="110" align="right" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="110" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='planned'" size="small" type="primary" @click="doStart(row)">开始装货</el-button>
          <el-button v-if="row.status==='loading'" size="small" type="success" @click="doComplete(row)">完成装货</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑计划':'新建装车计划'" size="560px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable :disabled="Boolean(editing.id)">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="装货站点">
          <el-select v-model="editing.origin_site" value-key="id" style="width:100%" :disabled="Boolean(editing.id)">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="计划日期"><el-date-picker v-model="editing.planned_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
        <el-form-item label="计划重量(吨)"><el-input-number v-model="editing.planned_weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="车牌号"><el-input v-model="editing.vehicle_plate" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="completeVisible" title="完成装货" width="440px">
      <el-form label-width="120px">
        <el-form-item label="实际重量(吨)" required>
          <el-input-number v-model="completion.actual_weight" :min="0.001" :precision="3" style="width:100%" />
        </el-form-item>
        <el-alert title="完成时间和签字人将由服务器按当前登录用户记录。" type="info" :closable="false" />
      </el-form>
      <template #footer>
        <el-button @click="completeVisible=false">取消</el-button>
        <el-button type="primary" @click="submitCompletion">确认完成</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const records = ref([]), projects = ref([]), sites = ref([])
const dialogVisible = ref(false), editing = ref({})
const completeVisible = ref(false), completion = ref({}), completingRow = ref(null)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { planned:'已计划', loading:'装货中', completed:'已完成', cancelled:'已取消' }
const statusTag = { planned:'info', loading:'warning', completed:'success', cancelled:'danger' }

const loadData = async () => {
  const { data } = await api.get('handling/loading-plans/', {
    params: {
      ...transportContextParams(route.query),
      status: filterStatus.value || undefined,
      search: keyword.value?.trim() || undefined,
      page_size: 200,
    },
  })
  records.value = data.results || data
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadSites = async () => {
  const { data } = await api.get('partner/sites/')
  sites.value = data.results || data
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id || row.project, origin_site: row.origin_site?.id || row.origin_site }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'patch' : 'post'
  const url = id ? `handling/loading-plans/${id}/` : 'handling/loading-plans/'
  const payload = {
    planned_date: editing.value.planned_date || null,
    cargo_description: editing.value.cargo_description || '',
    planned_weight: editing.value.planned_weight ?? null,
    vehicle_plate: editing.value.vehicle_plate || '',
    remark: editing.value.remark || '',
  }
  if (!id) {
    payload.project = editing.value.project || null
    payload.origin_site = editing.value.origin_site
  }
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doStart = async (row) => {
  await api.post(`handling/loading-plans/${row.id}/start-loading/`)
  ElMessage.success('已开始装货')
  loadData()
}
const doComplete = async (row) => {
  completingRow.value = row
  completion.value = { actual_weight: row.actual_weight ? Number(row.actual_weight) : null }
  completeVisible.value = true
}
const submitCompletion = async () => {
  if (!completion.value.actual_weight || completion.value.actual_weight <= 0) {
    ElMessage.error('请输入大于0的实际重量')
    return
  }
  await api.post(`handling/loading-plans/${completingRow.value.id}/complete-loading/`, completion.value)
  completeVisible.value = false
  ElMessage.success('装货已完成')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadSites() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  loadData,
)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
