<template>
  <div class="page-container">
    <div class="page-header">
      <h2>收货确认</h2>
      <el-button type="primary" @click="openDialog()">+ 新建收货单</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="收货单号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.pending }}</div><div class="stat-label">待确认</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.confirmed }}</div><div class="stat-label">已确认</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.disputed }}</div><div class="stat-label">有异议</div></div></el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="receipt_no" label="收货单号" width="150" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="cargo_description" label="货物描述" min-width="150" show-overflow-tooltip />
      <el-table-column prop="declared_weight" label="申报重量(吨)" width="120" align="right" />
      <el-table-column prop="actual_weight" label="实收重量(吨)" width="120" align="right" />
      <el-table-column prop="weight_difference" label="重量差(吨)" width="110" align="right">
        <template #default="{ row }">
          <span :style="{ color: Number(row.weight_difference) > 0 ? '#67C23A' : Number(row.weight_difference) < 0 ? '#F56C6C' : '#666' }">
            {{ row.weight_difference > 0 ? '+' : '' }}{{ row.weight_difference }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="receiver" label="收货人" width="100" />
      <el-table-column label="双方确认" width="150">
        <template #default="{ row }">
          <el-tag size="small" :type="row.receiver_confirmed?'success':'info'">收货方{{ row.receiver_confirmed?'✓':'×' }}</el-tag>
          <el-tag size="small" :type="row.supplier_confirmed?'success':'info'">供货方{{ row.supplier_confirmed?'✓':'×' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending'" size="small" type="success" @click="doConfirm(row)">确认收货</el-button>
          <el-button v-if="row.status==='pending'" size="small" type="danger" @click="doDispute(row)">有异议</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑收货单':'新建收货单'" size="560px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="120px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable :disabled="Boolean(editing.id)">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="卸货计划">
          <el-select v-model="editing.unloading_plan" value-key="id" style="width:100%" clearable :disabled="Boolean(editing.id)">
            <el-option v-for="u in unloadingPlans" :key="u.id" :label="u.plan_no" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="申报重量(吨)"><el-input-number v-model="editing.declared_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="实收重量(吨)"><el-input-number v-model="editing.actual_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="质检单号"><el-input v-model="editing.quality_check_no" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const records = ref([]), projects = ref([]), unloadingPlans = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { pending:'待确认', confirmed:'已确认', disputed:'有异议' }
const statusTag = { pending:'warning', confirmed:'success', disputed:'danger' }

const stats = computed(() => ({
  pending: records.value.filter(r => r.status === 'pending').length,
  confirmed: records.value.filter(r => r.status === 'confirmed').length,
  disputed: records.value.filter(r => r.status === 'disputed').length,
}))

const loadData = async () => {
  const { data } = await api.get('handling/goods-receipts/', {
    params: {
      ...transportContextParams(route.query),
      status: filterStatus.value || undefined,
      search: keyword.value?.trim() || undefined,
      page_size: 200,
    },
  })
  records.value = data.results || data
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadUnloadingPlans = async () => {
  const { data } = await api.get('handling/unloading-plans/', {
    params: { ...transportContextParams(route.query), status: 'completed', page_size: 200 },
  })
  unloadingPlans.value = (data.results || data).filter(p => p.status === 'completed')
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id || row.project, unloading_plan: row.unloading_plan?.id || row.unloading_plan }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'patch' : 'post'
  const url = id ? `handling/goods-receipts/${id}/` : 'handling/goods-receipts/'
  const payload = {
    cargo_description: editing.value.cargo_description || '',
    declared_weight: editing.value.declared_weight ?? null,
    actual_weight: editing.value.actual_weight ?? null,
    quality_check_no: editing.value.quality_check_no || '',
    remark: editing.value.remark || '',
  }
  if (!id) {
    payload.project = editing.value.project || null
    payload.unloading_plan = editing.value.unloading_plan || null
  }
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doConfirm = async (row) => {
  await api.post(`handling/goods-receipts/${row.id}/confirm/`)
  ElMessage.success('已确认收货')
  loadData()
}
const doDispute = async (row) => {
  let reason
  try {
    const result = await ElMessageBox.prompt('请填写收货异议原因', '登记异议', {
      confirmButtonText: '提交异议',
      cancelButtonText: '取消',
      inputValidator: value => Boolean(value?.trim()) || '异议原因不能为空',
    })
    reason = result.value.trim()
  } catch {
    return
  }
  await api.post(`handling/goods-receipts/${row.id}/dispute/`, { reason })
  ElMessage.success('已标记为有异议')
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadUnloadingPlans() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  () => { loadData(); loadUnloadingPlans() },
)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.warning { background:#fdf6ec; } .stat-card.success { background:#f0f9eb; }
.stat-card.danger { background:#fef0f0; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
