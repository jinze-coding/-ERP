<template>
  <div class="page-container">
    <div class="page-header"><h2>虚拟仓库存</h2><el-button type="primary" @click="openDialog()">+ 入库</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="批次/货品" size="small" style="width:200px" @change="loadData" clearable />
    </div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalQty }}</div><div class="stat-label">总库存(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.reservedQty }}</div><div class="stat-label">可转实仓(吨)</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="110" align="right"><template #default="{row}"><b>{{ row.quantity }}</b></template></el-table-column>
      <el-table-column prop="unit_price" label="单价" width="100" align="right"><template #default="{row}">{{ row.unit_price ? '¥'+row.unit_price : '-' }}</template></el-table-column>
      <el-table-column prop="warehouse_name" label="仓库名称" width="130" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="storage_date" label="入库日期" width="110" />
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{row}">
          <el-button v-if="nextActions[row.status]" size="small" type="primary" @click="runStatusAction(row)">{{ nextActions[row.status].label }}</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'虚拟仓入库'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次"><el-select v-model="editing.project" value-key="id" style="width:100%" filterable><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" /></el-form-item>
        <el-row :gutter="12"><el-col :span="12"><el-form-item label="数量(吨)"><el-input-number v-model="editing.quantity" :disabled="Boolean(editing.id)" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="单价"><el-input-number v-model="editing.unit_price" :disabled="Boolean(editing.id)" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col></el-row>
        <el-form-item label="仓库名称"><el-input v-model="editing.warehouse_name" /></el-form-item>
        <el-form-item label="入库日期"><el-date-picker v-model="editing.storage_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { in_transit:'在途', arrived_unload:'已到站待卸', unloading:'卸货中', pending_quality:'待检', pending_settlement:'待结算', transferable:'可转实仓', transferred:'已转实仓', cleared:'已结清' }
const statusTag = { in_transit:'primary', arrived_unload:'warning', unloading:'warning', pending_quality:'', pending_settlement:'warning', transferable:'success', transferred:'success', cleared:'info' }
const nextActions = {
  in_transit: { path:'arrive-unload', label:'确认到站' },
  arrived_unload: { path:'start-unload', label:'开始卸货' },
  unloading: { path:'submit-quality', label:'提交质检' },
  pending_quality: { path:'finish-settlement', label:'进入结算' },
  pending_settlement: { path:'mark-transferable', label:'可转实仓' },
  transferred: { path:'clear', label:'结清' },
}
const stats = computed(() => ({
  totalQty: records.value.reduce((s,r) => s + Number(r.quantity||0), 0).toFixed(3),
  reservedQty: records.value.filter(r=>r.status==='transferable').reduce((s,r) => s + Number(r.quantity||0), 0).toFixed(3),
}))
const loadData = async () => {
  const { data } = await api.get('warehouse/virtual/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.project_no||'').includes(keyword.value) || (r.product_name||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => { const { data } = await api.get('project/projects/'); projects.value = data.results || data }
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `warehouse/virtual/${id}/` : 'warehouse/virtual/'
  const payload = { ...editing.value }
  ;['status', 'total_amount', 'project_no', 'created_at', 'updated_at'].forEach((key) => delete payload[key])
  if (id) ['quantity', 'unit_price'].forEach((key) => delete payload[key])
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const runStatusAction = async (row) => {
  const config = nextActions[row.status]
  if (!config) return
  await api.post(`warehouse/virtual/${row.id}/${config.path}/`, {})
  ElMessage.success(config.label + '成功')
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
.stat-card.warning { background:#fdf6ec; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
