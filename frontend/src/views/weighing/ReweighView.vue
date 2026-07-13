<template>
  <div class="page-container">
    <div class="page-header">
      <h2>复磅记录</h2>
      <el-button type="warning" @click="openDialog()">+ 新增复磅</el-button>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      复磅用于对称重结果有异议时重新过磅。复磅记录会关联原始记录，方便对比差异。
    </el-alert>

    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable size="small" style="width:200px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-input v-model="keyword" placeholder="原记录编号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="weighing_no" label="复磅单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="weight" label="复磅重量(吨)" width="120" align="right">
        <template #default="{ row }"><b>{{ row.weight }}</b></template>
      </el-table-column>
      <el-table-column prop="weighing_time" label="复磅时间" width="160" />
      <el-table-column prop="is_reweigh" label="复磅" width="80">
        <template #default="{ row }"><el-tag size="small" type="warning">复磅</el-tag></template>
      </el-table-column>
      <el-table-column label="与原记录差" width="130" align="right">
        <template #default="{ row }">
          <span v-if="row.original_record" :style="{ color: Math.abs(row.weight - row.original_record.weight) < 0.01 ? '#67C23A' : '#F56C6C' }">
            {{ (row.weight - row.original_record.weight) > 0 ? '+' : '' }}{{ (row.weight - row.original_record.weight).toFixed(3) }}
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column prop="operator" label="操作员" width="100" />
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑':'新增复磅记录'" size="520px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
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
        <el-form-item label="原记录">
          <el-select v-model="editing.original_record" value-key="id" style="width:100%" clearable placeholder="选择要复磅的原记录">
            <el-option v-for="r in originalRecords" :key="r.id" :label="`${r.weighing_no} - ${r.vehicle?.plate_no} - ${r.weight}吨`" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="过磅单号"><el-input v-model="editing.weighing_no" /></el-form-item>
        <el-form-item label="过磅站点">
          <el-select v-model="editing.site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="复磅重量(吨)"><el-input-number v-model="editing.weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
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

const records = ref([]), projects = ref([]), vehicles = ref([]), sites = ref([]), originalRecords = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterProject = ref(''), keyword = ref('')

const loadData = async () => {
  const { data } = await api.get('weighing/records/')
  let list = (data.results || data).filter(r => r.is_reweigh || r.original_record)
  if (filterProject.value) list = list.filter(r => r.project?.id === filterProject.value)
  if (keyword.value) list = list.filter(r => r.original_record?.weighing_no?.includes(keyword.value))
  records.value = list
}
const loadAll = async () => {
  const [p, v, s, all] = await Promise.all([
    api.get('project/projects/').catch(() => ({data:{results:[]}})),
    api.get('partner/vehicles/').catch(() => ({data:{results:[]}})),
    api.get('partner/sites/').catch(() => ({data:{results:[]}})),
    api.get('weighing/records/').catch(() => ({data:{results:[]}})),
  ])
  projects.value = p.data.results || p.data
  vehicles.value = v.data.results || v.data
  sites.value = s.data.results || s.data
  originalRecords.value = (all.data.results || all.data).filter(r => !r.is_reweigh && !r.original_record)
}
const openDialog = () => { editing.value = { is_reweigh: true, weighing_time: new Date().toISOString().slice(0,19).replace('T',' ') }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, vehicle: row.vehicle?.id, site: row.site?.id, project: row.project?.id, original_record: row.original_record?.id }; dialogVisible.value = true }
const submit = async () => {
  const payload = { ...editing.value, is_reweigh: true }
  delete payload.operator
  const id = payload.id
  const method = id ? 'put' : 'post'
  const url = id ? `weighing/records/${id}/` : 'weighing/records/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}

onMounted(() => { loadData(); loadAll() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
