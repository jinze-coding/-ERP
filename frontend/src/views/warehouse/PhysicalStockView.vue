<template>
  <div class="page-container">
    <div class="page-header"><h2>实物库存</h2><el-button type="primary" @click="openDialog()">+ 入库</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalQty }}</div><div class="stat-label">总库存(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.lockedQty }}</div><div class="stat-label">已锁定(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.totalValue }}</div><div class="stat-label">总价值(万)</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="warehouse_name" label="仓库" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="quantity" label="数量(吨)" width="100" align="right"><template #default="{row}"><b>{{ row.quantity }}</b></template></el-table-column>
      <el-table-column prop="unit_price" label="单价" width="100" align="right"><template #default="{row}">{{ row.unit_price ? '¥'+row.unit_price : '-' }}</template></el-table-column>
      <el-table-column prop="location" label="库位" width="100" />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{row}"><el-tag :type="row.locked_for_sale?'warning':statusTag[row.status]" size="small">{{ row.locked_for_sale?'销售锁定':statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="storage_date" label="入库日期" width="110" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='available' && !row.locked_for_sale" size="small" type="warning" @click="doLock(row)">锁定</el-button>
          <el-button v-if="row.locked_for_sale" size="small" type="success" @click="doUnlock(row)">解锁</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'实物入库'" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次"><el-select v-model="editing.project" value-key="id" style="width:100%" filterable><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
        <el-form-item label="仓库"><el-select v-model="editing.warehouse" value-key="id" style="width:100%" clearable><el-option v-for="w in warehouses" :key="w.id" :label="w.name" :value="w.id" /></el-select></el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" /></el-form-item>
        <el-row :gutter="12"><el-col :span="12"><el-form-item label="数量(吨)"><el-input-number v-model="editing.quantity" :disabled="Boolean(editing.id)" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="单价"><el-input-number v-model="editing.unit_price" :disabled="Boolean(editing.id)" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col></el-row>
        <el-form-item label="库位"><el-input v-model="editing.location" /></el-form-item>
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
const records = ref([]), projects = ref([]), warehouses = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref('')
const statusMap = { available:'可用', locked:'已锁定', adjusting:'调整中', delivered:'已出库' }
const statusTag = { available:'success', locked:'warning', adjusting:'warning', delivered:'info' }
const stats = computed(() => ({
  totalQty: records.value.reduce((s,r) => s + Number(r.quantity||0), 0).toFixed(3),
  lockedQty: records.value.reduce((s,r) => s + Number(r.locked_qty||0), 0).toFixed(3),
  totalValue: (records.value.reduce((s,r) => s + Number(r.quantity||0)*Number(r.unit_price||0), 0) / 10000).toFixed(1),
}))
const loadData = async () => {
  const { data } = await api.get('warehouse/physical/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  records.value = list
}
const loadProjects = async () => { const { data } = await api.get('project/projects/'); projects.value = data.results || data }
const loadWarehouses = async () => { const { data } = await api.get('warehouse/warehouses/'); warehouses.value = data.results || data }
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project, warehouse: row.warehouse }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `warehouse/physical/${id}/` : 'warehouse/physical/'
  const payload = { ...editing.value }
  ;['status', 'total_amount', 'locked_for_sale', 'locked_qty', 'locked_customer', 'project_no', 'warehouse_name', 'created_at', 'updated_at'].forEach((key) => delete payload[key])
  if (id) ['quantity', 'unit_price'].forEach((key) => delete payload[key])
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doLock = async (row) => {
  const quantity = Math.max(0, Number(row.quantity || 0) - Number(row.locked_qty || 0))
  await api.post(`warehouse/physical/${row.id}/lock/`, { quantity: quantity.toFixed(3) })
  ElMessage.success('已锁定')
  loadData()
}
const doUnlock = async (row) => { await api.post(`warehouse/physical/${row.id}/unlock/`, {}); ElMessage.success('已解锁'); loadData() }
onMounted(() => { loadData(); loadProjects(); loadWarehouses() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.warning { background:#fdf6ec; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
