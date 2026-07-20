<template>
  <div class="page-container">
    <div class="page-header">
      <h2>奖惩结算</h2>
      <el-button type="primary" @click="openDialog()">+ 新增奖惩</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterType" placeholder="类型" clearable size="small" style="width:120px" @change="loadData">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>

    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.rewards }}</div><div class="stat-label">奖励总额(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.penalties }}</div><div class="stat-label">惩罚总额(万)</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.net }}</div><div class="stat-label">净奖惩(万)</div></div></el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="settlement_no" label="结算单号" width="150" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="settlement_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.settlement_type==='reward'?'success':'danger'" size="small">{{ typeMap[row.settlement_type] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="amount" label="金额" width="120" align="right">
        <template #default="{ row }">
          <b :style="{ color: row.settlement_type==='reward'?'#67C23A':'#F56C6C' }">
            {{ row.settlement_type==='reward'?'+':'-' }}¥{{ Number(row.amount||0).toLocaleString() }}
          </b>
        </template>
      </el-table-column>
      <el-table-column prop="reason" label="奖惩原因" min-width="200" show-overflow-tooltip />
      <el-table-column prop="counterparty" label="对方单位" width="150" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="210" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='draft'" size="small" type="primary" @click="doSubmit(row)">提交</el-button>
          <el-button v-if="row.status==='pending'" size="small" type="success" @click="doConfirm(row)">确认</el-button>
          <el-button v-if="row.status==='draft'" size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增奖惩'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editing.settlement_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="金额"><el-input-number v-model="editing.amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="奖惩原因"><el-input v-model="editing.reason" type="textarea" /></el-form-item>
        <el-form-item label="对方单位"><el-input v-model="editing.counterparty" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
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
const filterType = ref(''), filterStatus = ref('')
const typeMap = { reward:'奖励', penalty:'惩罚', compensation:'赔偿' }
const statusMap = { draft:'草稿', pending:'待确认', confirmed:'已确认', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', confirmed:'success', cancelled:'danger' }

const stats = computed(() => {
  const rewards = records.value.filter(r => r.settlement_type === 'reward').reduce((s, r) => s + Number(r.amount || 0), 0) / 10000
  const penalties = records.value.filter(r => r.settlement_type === 'penalty' || r.settlement_type === 'compensation').reduce((s, r) => s + Number(r.amount || 0), 0) / 10000
  return { rewards: rewards.toFixed(1), penalties: penalties.toFixed(1), net: (rewards - penalties).toFixed(1) }
})

const loadData = async () => {
  const { data } = await api.get('settlement/reward-penalty/')
  let list = (data.results || data)
  if (filterType.value) list = list.filter(r => r.settlement_type === filterType.value)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project }; dialogVisible.value = true }
const submitForm = async () => {
  const id = editing.value.id
  const payload = {
    project: editing.value.project,
    settlement_type: editing.value.settlement_type,
    reason: editing.value.reason,
    amount: editing.value.amount,
    counterparty: editing.value.counterparty,
    remark: editing.value.remark,
  }
  if (id) await api.post(`settlement/reward-penalty/${id}/revise/`, payload)
  else await api.post('settlement/reward-penalty/', payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doConfirm = async (row) => {
  await api.post(`settlement/reward-penalty/${row.id}/confirm/`)
  ElMessage.success('已确认')
  loadData()
}
const doSubmit = async (row) => {
  await api.post(`settlement/reward-penalty/${row.id}/submit/`)
  ElMessage.success('已提交确认')
  loadData()
}

onMounted(() => { loadData(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.danger { background:#fef0f0; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
