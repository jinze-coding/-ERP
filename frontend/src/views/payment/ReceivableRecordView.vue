<template>
  <div class="page-container">
    <div class="page-header">
      <h2>收款登记</h2>
      <el-button type="primary" @click="openDialog()">+ 登记收款</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable size="small" style="width:200px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-input v-model="keyword" placeholder="收款单号/凭证号" size="small" style="width:180px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="receive_no" label="收款单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="partner.name" label="付款方" min-width="150" />
      <el-table-column prop="amount" label="收款金额" width="130" align="right">
        <template #default="{ row }"><b style="color:#67C23A">¥{{ Number(row.amount).toLocaleString() }}</b></template>
      </el-table-column>
      <el-table-column prop="receive_date" label="收款日期" width="110" />
      <el-table-column prop="payment_method" label="方式" width="90">
        <template #default="{ row }">{{ methodMap[row.payment_method] || row.payment_method }}</template>
      </el-table-column>
      <el-table-column prop="voucher_no" label="凭证号" width="120" />
      <el-table-column prop="receiver_account" label="收款账户" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delRecord(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑收款记录':'登记收款'" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="收款单号"><el-input v-model="editing.receive_no" /></el-form-item>
        <el-form-item label="付款方">
          <el-select v-model="editing.partner" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in partners" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="收款金额"><el-input-number v-model="editing.amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="收款日期"><el-date-picker v-model="editing.receive_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="收款方式">
          <el-select v-model="editing.payment_method" style="width:100%">
            <el-option v-for="(v,k) in methodMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="凭证号"><el-input v-model="editing.voucher_no" /></el-form-item>
        <el-form-item label="收款账户"><el-input v-model="editing.receiver_account" /></el-form-item>
        <el-form-item label="收款银行"><el-input v-model="editing.receiver_bank" /></el-form-item>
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
import { ElMessage, ElMessageBox } from 'element-plus'

const records = ref([]), partners = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterProject = ref(''), keyword = ref('')
const methodMap = { bank:'银行转账', cash:'现金', note:'票据', other:'其他' }

const loadData = async () => {
  const { data } = await api.get('payment/receivables/')
  let list = (data.results || data)
  if (filterProject.value) list = list.filter(r => r.project?.id === filterProject.value)
  if (keyword.value) list = list.filter(r => (r.receive_no||'').includes(keyword.value) || (r.voucher_no||'').includes(keyword.value))
  records.value = list
}
const loadPartners = async () => {
  const { data } = await api.get('partner/partners/')
  partners.value = data.results || data
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, partner: row.partner?.id, project: row.project?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `payment/receivables/${id}/` : 'payment/receivables/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const delRecord = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'})
  .then(() => api.delete(`payment/receivables/${id}/`).then(() => { ElMessage.success('已删除'); loadData() }))

onMounted(() => { loadData(); loadPartners(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
