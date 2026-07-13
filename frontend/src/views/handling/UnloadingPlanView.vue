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
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="destination_site.name" label="卸货站点" min-width="120" />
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
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="到站通知">
          <el-select v-model="editing.arrival_notice" value-key="id" style="width:100%" clearable>
            <el-option v-for="n in notices" :key="n.id" :label="n.notice_no" :value="n.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="卸货站点">
          <el-select v-model="editing.destination_site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="计划日期"><el-date-picker v-model="editing.planned_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="实际日期"><el-date-picker v-model="editing.actual_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="计划重量(吨)"><el-input-number v-model="editing.planned_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="实际重量(吨)"><el-input-number v-model="editing.actual_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="车牌号"><el-input v-model="editing.vehicle_plate" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="收货方签字"><el-input v-model="editing.receiver_signer" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="场地方签字"><el-input v-model="editing.site_signer" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="质检单号"><el-input v-model="editing.quality_check_no" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'

const records = ref([]), projects = ref([]), sites = ref([]), notices = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { planned:'已计划', unloading:'卸货中', completed:'已完成', cancelled:'已取消' }
const statusTag = { planned:'info', unloading:'warning', completed:'success', cancelled:'danger' }

const loadData = async () => {
  const { data } = await api.get('handling/unloading-plans/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.plan_no||'').includes(keyword.value) || (r.vehicle_plate||'').includes(keyword.value))
  records.value = list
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
  const { data } = await api.get('handling/arrival-notices/')
  notices.value = data.results || data
}
const openDialog = () => { editing.value = { status:'planned' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id, destination_site: row.destination_site?.id, arrival_notice: row.arrival_notice?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `handling/unloading-plans/${id}/` : 'handling/unloading-plans/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doStart = async (row) => {
  await api.patch(`handling/unloading-plans/${row.id}/`, { status:'unloading', unloading_start: new Date().toISOString() })
  ElMessage.success('已开始卸货')
  loadData()
}
const doComplete = async (row) => {
  await api.patch(`handling/unloading-plans/${row.id}/`, { status:'completed', unloading_end: new Date().toISOString() })
  ElMessage.success('卸货已完成')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadSites(); loadNotices() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
