<template>
  <div class="page-container">
    <div class="page-header">
      <h2>检样登记</h2>
      <el-button type="primary" @click="openDialog()">+ 新增登记</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="登记单号/样品名称" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="registration_no" label="登记单号" width="150" />
      <el-table-column prop="request_no" label="送检申请" width="140" />
      <el-table-column prop="sample_no" label="样品编号" width="120" />
      <el-table-column prop="sample_name" label="样品名称" min-width="150" />
      <el-table-column prop="sample_source" label="样品来源" min-width="120" show-overflow-tooltip />
      <el-table-column prop="sample_quantity" label="样品数量" width="100" align="center" />
      <el-table-column prop="sample_status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.sample_status]">{{ statusMap[row.sample_status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="testing_lab" label="检测实验室" min-width="120" show-overflow-tooltip />
      <el-table-column prop="sampling_time" label="采样时间" width="160" />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.sample_status==='registered'" size="small" type="primary" @click="doSend(row)">送检</el-button>
          <el-button v-if="row.sample_status==='sent'" size="small" type="warning" @click="doStartTesting(row)">开始检测</el-button>
          <el-button v-if="row.sample_status==='testing'" size="small" type="success" @click="doComplete(row)">完成检测</el-button>
          <el-button v-if="row.sample_status==='registered'" size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增检样登记'" width="560px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="送检申请">
          <el-select v-model="editing.request" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="r in requests" :key="r.id" :label="r.request_no" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="样品编号"><el-input v-model="editing.sample_no" /></el-form-item>
        <el-form-item label="样品名称"><el-input v-model="editing.sample_name" /></el-form-item>
        <el-form-item label="样品来源"><el-input v-model="editing.sample_source" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="采样时间"><el-date-picker v-model="editing.sampling_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="采样地点"><el-input v-model="editing.sampling_location" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="样品数量"><el-input-number v-model="editing.sample_quantity" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="检测实验室"><el-input v-model="editing.testing_lab" /></el-form-item>
        <el-form-item label="实验室联系人"><el-input v-model="editing.lab_contact" /></el-form-item>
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

const records = ref([]), requests = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { registered:'已登记', sent:'已送检', testing:'检测中', completed:'已完成', returned:'已退样' }
const statusTag = { registered:'info', sent:'', testing:'warning', completed:'success', returned:'danger' }

const loadData = async () => {
  const { data } = await api.get('quality/samples/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.sample_status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.registration_no||'').includes(keyword.value) || (r.sample_name||'').includes(keyword.value))
  records.value = list
}
const loadRequests = async () => {
  const { data } = await api.get('quality/requests/')
  requests.value = (data.results || data).filter(r => r.status !== 'pending')
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, request: row.request?.id || row.request }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `quality/samples/${id}/` : 'quality/samples/'
  const payload = {
    request: editing.value.request || null,
    project: editing.value.project || null,
    sample_no: editing.value.sample_no,
    sample_name: editing.value.sample_name,
    sample_source: editing.value.sample_source || '',
    sampling_time: editing.value.sampling_time || null,
    sampling_location: editing.value.sampling_location || '',
    sample_quantity: editing.value.sample_quantity ?? null,
    testing_lab: editing.value.testing_lab || '',
    lab_contact: editing.value.lab_contact || '',
    remark: editing.value.remark || '',
  }
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doSend = async (row) => {
  await api.post(`quality/samples/${row.id}/send/`)
  ElMessage.success('已标记为已送检')
  loadData()
}
const doStartTesting = async (row) => {
  await api.post(`quality/samples/${row.id}/start-testing/`)
  ElMessage.success('已开始检测')
  loadData()
}
const doComplete = async (row) => {
  await api.post(`quality/samples/${row.id}/complete/`)
  ElMessage.success('检测已完成')
  loadData()
}

onMounted(() => { loadData(); loadRequests() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
