<template>
  <div class="page-container">
    <div class="page-header">
      <h2>出发称重（皮重）</h2>
      <el-button type="primary" @click="openDialog()">+ 新增皮重记录</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable size="small" style="width:200px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-input v-model="keyword" placeholder="过磅单号/车牌号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="weighing_no" label="过磅单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="weighing_type" label="类型" width="110">
        <template #default="{ row }"><el-tag size="small">{{ typeMap[row.weighing_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="weight" label="皮重(吨)" width="100" align="right">
        <template #default="{ row }"><b>{{ row.weight }}</b></template>
      </el-table-column>
      <el-table-column prop="site.name" label="过磅站点" width="120" />
      <el-table-column prop="weighing_time" label="过磅时间" width="160" />
      <el-table-column prop="operator" label="操作员" width="100" />
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑记录':'新增皮重记录'" size="520px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="车辆">
          <el-select v-model="editing.vehicle" value-key="id" style="width:100%" filterable>
            <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="过磅单号"><el-input v-model="editing.weighing_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="过磅站点">
          <el-select v-model="editing.site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="皮重(吨)"><el-input-number v-model="editing.weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="过磅时间"><el-date-picker v-model="editing.weighing_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item>
        <el-form-item label="操作员"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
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

const records = ref([]), projects = ref([]), vehicles = ref([]), sites = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterProject = ref(''), keyword = ref('')
const typeMap = { tare:'皮重（空车）', gross_loaded:'毛重（装货后）', gross_arrived:'毛重（到货后）' }

const loadData = async () => {
  const { data } = await api.get('weighing/records/')
  let list = (data.results || data).filter(r => r.weighing_type === 'tare')
  if (filterProject.value) list = list.filter(r => r.project?.id === filterProject.value)
  if (keyword.value) list = list.filter(r => (r.weighing_no||'').includes(keyword.value) || (r.vehicle?.plate_no||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadVehicles = async () => {
  const { data } = await api.get('partner/vehicles/')
  vehicles.value = data.results || data
}
const loadSites = async () => {
  const { data } = await api.get('partner/sites/')
  sites.value = data.results || data
}
const openDialog = () => {
  editing.value = { weighing_type: 'tare', weighing_time: new Date().toISOString().slice(0,19).replace('T',' ') }
  dialogVisible.value = true
}
const openEdit = (row) => { editing.value = { ...row, vehicle: row.vehicle?.id, site: row.site?.id, project: row.project?.id }; dialogVisible.value = true }
const submit = async () => {
  const payload = { ...editing.value, weighing_type: 'tare' }
  delete payload.operator
  const id = payload.id
  const method = id ? 'put' : 'post'
  const url = id ? `weighing/records/${id}/` : 'weighing/records/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadVehicles(); loadSites() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
