<template>
  <div class="page-container">
    <div class="page-header"><h2>在途库存</h2><el-button type="primary" @click="openDialog()">+ 新增</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="100" align="right">
        <template #default="{row}"><b>{{ row.quantity }}</b></template>
      </el-table-column>
      <el-table-column prop="vehicle_plate" label="车牌号" width="110" />
      <el-table-column prop="origin" label="发货地" min-width="120" />
      <el-table-column prop="destination" label="目的地" min-width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="depart_date" label="发车日期" width="110" />
      <el-table-column prop="eta_date" label="预计到达" width="110" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='in_transit'" size="small" type="primary" @click="runAction(row, 'arrive')">确认到达</el-button>
          <el-button v-if="row.status==='arrived'" size="small" type="success" @click="runAction(row, 'finish-unloading')">确认卸货</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增在途'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" /></el-form-item>
        <el-form-item label="数量(吨)"><el-input-number v-model="editing.quantity" :disabled="Boolean(editing.id)" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="车牌号"><el-input v-model="editing.vehicle_plate" /></el-form-item>
        <el-form-item label="发货地"><el-input v-model="editing.origin" /></el-form-item>
        <el-form-item label="目的地"><el-input v-model="editing.destination" /></el-form-item>
        <el-form-item label="发车日期"><el-date-picker v-model="editing.depart_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="预计到达"><el-date-picker v-model="editing.eta_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref('')
const statusMap = { loading:'装货中', in_transit:'运输中', arrived:'已到达', unloaded:'已卸货' }
const statusTag = { loading:'warning', in_transit:'primary', arrived:'success', unloaded:'info' }
const loadData = async () => {
  const { data } = await api.get('warehouse/in-transit/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  records.value = list
}
const loadProjects = async () => { const { data } = await api.get('project/projects/'); projects.value = data.results || data }
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `warehouse/in-transit/${id}/` : 'warehouse/in-transit/'
  const payload = { ...editing.value }
  ;['status', 'actual_arrival_date', 'project_no', 'created_at', 'updated_at'].forEach((key) => delete payload[key])
  if (id) delete payload.quantity
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const runAction = async (row, actionName) => {
  await api.post(`warehouse/in-transit/${row.id}/${actionName}/`, {})
  ElMessage.success('库存状态已更新')
  loadData()
}
onMounted(() => { loadData(); loadProjects() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
