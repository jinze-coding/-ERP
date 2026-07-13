<template>
  <div class="page-container">
    <div class="page-header">
      <h2>采购结算</h2>
      <el-button type="primary" @click="openDialog()">+ 新建结算</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="结算单号/供应商" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">结算单数</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">¥{{ stats.totalAmount }}</div><div class="stat-label">结算总额(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">¥{{ stats.unpaid }}</div><div class="stat-label">待付款(万)</div></div></el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="settlement_no" label="结算单号" width="150" />
      <el-table-column prop="contract.contract_no" label="采购合同" width="130" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="supplier_name" label="供应商" min-width="150" show-overflow-tooltip />
      <el-table-column prop="final_amount" label="最终金额" width="130" align="right">
        <template #default="{ row }"><b style="color:#E6A23C">¥{{ Number(row.final_amount||0).toLocaleString() }}</b></template>
      </el-table-column>
      <el-table-column prop="deduction_amount" label="扣款" width="100" align="right">
        <template #default="{ row }"><span style="color:#F56C6C">¥{{ Number(row.deduction_amount||0).toLocaleString() }}</span></template>
      </el-table-column>
      <el-table-column prop="payment_status" label="付款状态" width="100">
        <template #default="{ row }"><el-tag :type="row.payment_status==='paid'?'success':'warning'" size="small">{{ row.payment_status==='paid'?'已付款':'待付款' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='draft' || row.status==='pending'" size="small" type="primary" @click="submit(row)">提交</el-button>
          <el-button size="small" @click="openDetail(row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新建采购结算'" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="结算单号"><el-input v-model="editing.settlement_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="采购合同">
          <el-select v-model="editing.contract" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.name}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="供应商"><el-input v-model="editing.supplier_name" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="8"><el-form-item label="结算金额"><el-input-number v-model="editing.settlement_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="税额"><el-input-number v-model="editing.tax_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="附加费"><el-input-number v-model="editing.surcharge" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="8"><el-form-item label="扣款"><el-input-number v-model="editing.deduction_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="结算总额"><el-input-number v-model="editing.total_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="最终金额"><el-input-number v-model="editing.final_amount" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="结算详情" width="600px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="结算单号">{{ detail.settlement_no }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detail.supplier_name }}</el-descriptions-item>
        <el-descriptions-item label="批次">{{ detail.project?.project_no }}</el-descriptions-item>
        <el-descriptions-item label="付款状态"><el-tag :type="detail.payment_status==='paid'?'success':'warning'">{{ detail.payment_status==='paid'?'已付款':'待付款' }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="结算金额">¥{{ Number(detail.settlement_amount||0).toLocaleString() }}</el-descriptions-item>
        <el-descriptions-item label="税额">¥{{ Number(detail.tax_amount||0).toLocaleString() }}</el-descriptions-item>
        <el-descriptions-item label="附加费">¥{{ Number(detail.surcharge||0).toLocaleString() }}</el-descriptions-item>
        <el-descriptions-item label="扣款">¥{{ Number(detail.deduction_amount||0).toLocaleString() }}</el-descriptions-item>
        <el-descriptions-item label="最终金额"><b style="color:#E6A23C">¥{{ Number(detail.final_amount||0).toLocaleString() }}</b></el-descriptions-item>
        <el-descriptions-item label="状态"><el-tag :type="statusTag[detail.status]">{{ statusMap[detail.status] }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="审批备注" :span="2">{{ detail.approval_remark || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detail.remark || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([]), contracts = ref([])
const dialogVisible = ref(false), detailVisible = ref(false)
const editing = ref({}), detail = ref(null)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { draft:'草稿', pending:'待审批', approved:'已审批', rejected:'已驳回', paid:'已付款', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', approved:'success', rejected:'danger', paid:'success', cancelled:'danger' }

const stats = computed(() => ({
  total: records.value.length,
  totalAmount: (records.value.reduce((s, r) => s + Number(r.final_amount || 0), 0) / 10000).toFixed(1),
  unpaid: (records.value.filter(r => r.payment_status !== 'paid').reduce((s, r) => s + Number(r.final_amount || 0), 0) / 10000).toFixed(1),
}))

const loadData = async () => {
  const { data } = await api.get('settlement/purchase/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.settlement_no||'').includes(keyword.value) || (r.supplier_name||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadContracts = async () => {
  const { data } = await api.get('contract/contracts/')
  contracts.value = (data.results || data).filter(c => c.contract_type === 'purchase')
}
const openDialog = () => { editing.value = { status:'draft' }; dialogVisible.value = true }
const openDetail = async (row) => { const { data } = await api.get(`settlement/purchase/${row.id}/`); detail.value = data; detailVisible.value = true }
const submitForm = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `settlement/purchase/${id}/` : 'settlement/purchase/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const submit = async (row) => {
  await api.post(`settlement/purchase/${row.id}/submit/`)
  ElMessage.success('已提交审批')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadContracts() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.warning { background:#fdf6ec; } .stat-card.danger { background:#fef0f0; }
.stat-num { font-size:22px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
