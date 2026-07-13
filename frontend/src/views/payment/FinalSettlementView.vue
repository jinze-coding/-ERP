<template>
  <div class="page-container">
    <div class="page-header">
      <h2>尾款计算</h2>
      <el-button type="primary" @click="openCreate">+ 生成结算单</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>

    <!-- 统计汇总 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-num">{{ stats.total }}</div>
          <div class="stat-label">结算单总数</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card warning">
          <div class="stat-num" style="color:#E6A23C">{{ stats.pending }}</div>
          <div class="stat-label">待确认</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card danger">
          <div class="stat-num" style="color:#F56C6C">{{ stats.owedToOthers }}</div>
          <div class="stat-label">我方应付(万)</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card success">
          <div class="stat-num" style="color:#67C23A">{{ stats.owedToUs }}</div>
          <div class="stat-label">对方应付(万)</div>
        </div>
      </el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="settlement_no" label="结算单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="contract_amount" label="合同总额" width="130" align="right">
        <template #default="{ row }">¥{{ Number(row.contract_amount||0).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column prop="received_amount" label="已收款" width="130" align="right">
        <template #default="{ row }"><span style="color:#67C23A">¥{{ Number(row.received_amount||0).toLocaleString() }}</span></template>
      </el-table-column>
      <el-table-column prop="paid_amount" label="已付款" width="130" align="right">
        <template #default="{ row }"><span style="color:#E6A23C">¥{{ Number(row.paid_amount||0).toLocaleString() }}</span></template>
      </el-table-column>
      <el-table-column prop="final_amount" label="尾差金额" width="130" align="right">
        <template #default="{ row }">
          <b :style="{ color: Number(row.final_amount) >= 0 ? '#F56C6C' : '#67C23A' }">
            {{ Number(row.final_amount) >= 0 ? '欠对方' : '对方欠我' }} ¥{{ Math.abs(row.final_amount||0).toLocaleString() }}
          </b>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button v-if="row.status==='pending'" size="small" type="success" @click="confirm(row)">确认</el-button>
          <el-button size="small" type="primary" @click="autoCalc(row)">自动算账</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 生成/编辑结算单弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑结算单':'生成结算单'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" :disabled="!!editing.id" filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="合同总额"><el-input-number v-model="editing.contract_amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="已收款"><el-input-number v-model="editing.received_amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="已付款"><el-input-number v-model="editing.paid_amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="尾差金额">
          <el-input-number v-model="editing.final_amount" :precision="2" style="width:100%" />
          <div style="color:#888;font-size:12px;margin-top:4px">正值=我方应付对方；负值=对方应付我方</div>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editing.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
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
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref('')
const statusMap = { pending:'待确认', confirmed:'已确认', settled:'已结清', disputed:'有争议' }
const statusTag = { pending:'warning', confirmed:'', settled:'success', disputed:'danger' }

const stats = computed(() => ({
  total: records.value.length,
  pending: records.value.filter(r => r.status === 'pending').length,
  owedToOthers: (records.value.filter(r => Number(r.final_amount) > 0).reduce((s, r) => s + Number(r.final_amount), 0) / 10000).toFixed(1),
  owedToUs: (records.value.filter(r => Number(r.final_amount) < 0).reduce((s, r) => s + Math.abs(Number(r.final_amount)), 0) / 10000).toFixed(1),
}))

const loadData = async () => {
  const { data } = await api.get('payment/settlements/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openCreate = () => { editing.value = { status:'pending', contract_amount:0, received_amount:0, paid_amount:0, final_amount:0 }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `payment/settlements/${id}/` : 'payment/settlements/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const confirm = async (row) => {
  await api.patch(`payment/settlements/${row.id}/`, { status: 'confirmed' })
  ElMessage.success('已确认')
  loadData()
}
const autoCalc = async (row) => {
  // 自动从已付款、已收款记录计算尾差
  const [pays, recs] = await Promise.all([
    api.get(`payment/records/?project=${row.project?.id}`).catch(() => ({ data: [] })),
    api.get(`payment/receivables/?project=${row.project?.id}`).catch(() => ({ data: [] })),
  ])
  const paid = (pays.data.results || pays.data).reduce((s, r) => s + Number(r.amount||0), 0)
  const received = (recs.data.results || recs.data).reduce((s, r) => s + Number(r.amount||0), 0)
  await api.patch(`payment/settlements/${row.id}/`, {
    paid_amount: paid.toFixed(2),
    received_amount: received.toFixed(2),
    final_amount: (paid - received).toFixed(2),
  })
  ElMessage.success('已自动算账')
  loadData()
}

onMounted(() => { loadData(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 12px; text-align:center }
.stat-card.warning { background:#fdf6ec }
.stat-card.danger { background:#fef0f0 }
.stat-card.success { background:#f0f9eb }
.stat-num { font-size:24px; font-weight:bold; line-height:1.2 }
.stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
