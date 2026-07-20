<template>
  <div class="page-container">
    <div class="page-header">
      <h2>卸货计划/执行</h2>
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
      <el-table-column prop="destination_site_name" label="卸货站点" min-width="120" />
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
          <el-button v-if="row.status==='planned'" size="small" type="primary" @click="doStart(row)">开始卸货</el-button>
          <el-button v-if="row.status==='unloading'" size="small" type="success" @click="doComplete(row)">完成卸货</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑计划':'新建卸货计划'" size="600px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable :disabled="Boolean(editing.id)">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="到站通知">
          <el-select v-model="editing.arrival_notice" value-key="id" style="width:100%" clearable :disabled="Boolean(editing.id)">
            <el-option v-for="n in notices" :key="n.id" :label="n.notice_no" :value="n.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="卸货站点">
          <el-select v-model="editing.destination_site" value-key="id" style="width:100%" :disabled="Boolean(editing.id)">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="计划日期"><el-date-picker v-model="editing.planned_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
        <el-form-item label="计划重量(吨)"><el-input-number v-model="editing.planned_weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="车牌号"><el-input v-model="editing.vehicle_plate" /></el-form-item>
        <el-form-item label="质检单号"><el-input v-model="editing.quality_check_no" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="completeVisible" title="完成卸货" width="560px">
      <el-form label-width="120px">
        <el-form-item label="实际重量(吨)" required>
          <el-input-number v-model="completion.actual_weight" :min="0.001" :precision="3" style="width:100%" />
        </el-form-item>
        <el-form-item label="收货方签字" required>
          <el-input v-model="completion.receiver_signer" maxlength="100" />
        </el-form-item>
        <el-form-item label="现场照片" required>
          <FileUploader v-model="completion.scene_photos" />
        </el-form-item>
        <el-alert title="完成时间和场地方签字人将由服务器按当前登录用户记录。" type="info" :closable="false" />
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
import FileUploader from '@/components/FileUploader.vue'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const records = ref([]), projects = ref([]), sites = ref([]), notices = ref([])
const dialogVisible = ref(false), editing = ref({})
const completeVisible = ref(false), completion = ref({}), completingRow = ref(null)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { planned:'已计划', unloading:'卸货中', completed:'已完成', cancelled:'已取消' }
const statusTag = { planned:'info', unloading:'warning', completed:'success', cancelled:'danger' }

const loadData = async () => {
  const { data } = await api.get('handling/unloading-plans/', {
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
const loadNotices = async () => {
  const { data } = await api.get('handling/arrival-notices/', {
    params: { ...transportContextParams(route.query), page_size: 200 },
  })
  notices.value = data.results || data
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id || row.project, destination_site: row.destination_site?.id || row.destination_site, arrival_notice: row.arrival_notice?.id || row.arrival_notice }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'patch' : 'post'
  const url = id ? `handling/unloading-plans/${id}/` : 'handling/unloading-plans/'
  const payload = {
    planned_date: editing.value.planned_date || null,
    cargo_description: editing.value.cargo_description || '',
    planned_weight: editing.value.planned_weight ?? null,
    vehicle_plate: editing.value.vehicle_plate || '',
    quality_check_no: editing.value.quality_check_no || '',
    remark: editing.value.remark || '',
  }
  if (!id) {
    payload.project = editing.value.project || null
    payload.arrival_notice = editing.value.arrival_notice || null
    payload.destination_site = editing.value.destination_site
  }
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doStart = async (row) => {
  await api.post(`handling/unloading-plans/${row.id}/start-unloading/`)
  ElMessage.success('已开始卸货')
  loadData()
}
const doComplete = async (row) => {
  completingRow.value = row
  completion.value = {
    actual_weight: row.actual_weight ? Number(row.actual_weight) : null,
    receiver_signer: '',
    scene_photos: [],
  }
  completeVisible.value = true
}
const submitCompletion = async () => {
  if (!completion.value.actual_weight || completion.value.actual_weight <= 0) {
    ElMessage.error('请输入大于0的实际重量')
    return
  }
  if (!completion.value.receiver_signer?.trim()) {
    ElMessage.error('请填写收货方签字')
    return
  }
  if (!completion.value.scene_photos?.length) {
    ElMessage.error('请至少上传一张现场照片')
    return
  }
  await api.post(`handling/unloading-plans/${completingRow.value.id}/complete-unloading/`, completion.value)
  completeVisible.value = false
  ElMessage.success('卸货已完成')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadSites(); loadNotices() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  () => { loadData(); loadNotices() },
)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
