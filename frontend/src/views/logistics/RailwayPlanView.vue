<template>
  <div class="page-container">
    <div class="page-header">
      <h2>铁路发运计划</h2>
      <el-button type="primary" @click="openDialog()">+ 新增计划</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="计划编号/发站/到站" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="plan_no" label="计划编号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="origin_station" label="发站" min-width="100" />
      <el-table-column prop="destination_station" label="到站" min-width="100" />
      <el-table-column prop="cargo_type" label="货物品名" width="120" />
      <el-table-column prop="wagon_count" label="车皮数" width="80" align="center" />
      <el-table-column prop="wagon_type" label="车种" width="80" />
      <el-table-column prop="planned_ship_date" label="计划发运日" width="120" />
      <el-table-column prop="actual_ship_date" label="实际发运日" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="railway_bill_no" label="铁路运单号" width="130" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='draft'" size="small" type="primary" @click="submitApprove(row)">提交</el-button>
          <el-button v-if="row.status==='submitted'" size="small" type="success" @click="doApprove(row)">批准</el-button>
          <el-button v-if="row.status==='approved'" size="small" type="warning" @click="doAllocate(row)">配车</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增铁路发运计划'" width="560px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="合同">
          <el-select v-model="editing.contract" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.name}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="发站"><el-input v-model="editing.origin_station" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="到站"><el-input v-model="editing.destination_station" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="货物品名"><el-input v-model="editing.cargo_type" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="车皮数量"><el-input-number v-model="editing.wagon_count" :min="0" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="车种"><el-input v-model="editing.wagon_type" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="计划发运日"><el-date-picker v-model="editing.planned_ship_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="实际发运日"><el-date-picker v-model="editing.actual_ship_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="铁路运单号"><el-input v-model="editing.railway_bill_no" /></el-form-item>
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

const records = ref([]), projects = ref([]), contracts = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { draft:'草稿', submitted:'已申请', approved:'已批准', rejected:'已驳回', allocated:'已配车', shipped:'已发运', cancelled:'已取消' }
const statusTag = { draft:'info', submitted:'', approved:'success', rejected:'danger', allocated:'warning', shipped:'primary', cancelled:'danger' }

const loadData = async () => {
  const { data } = await api.get('logistics/railway/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.plan_no||'').includes(keyword.value) || (r.origin_station||'').includes(keyword.value) || (r.destination_station||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadContracts = async () => {
  const { data } = await api.get('contract/contracts/')
  contracts.value = data.results || data
}
const openDialog = () => { editing.value = { status:'draft' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id, contract: row.contract?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `logistics/railway/${id}/` : 'logistics/railway/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const submitApprove = async (row) => {
  await api.patch(`logistics/railway/${row.id}/`, { status: 'submitted' })
  ElMessage.success('已提交申请')
  loadData()
}
const doApprove = async (row) => {
  await api.patch(`logistics/railway/${row.id}/`, { status: 'approved' })
  ElMessage.success('已批准')
  loadData()
}
const doAllocate = async (row) => {
  await api.patch(`logistics/railway/${row.id}/`, { status: 'allocated' })
  ElMessage.success('已配车')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadContracts() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
