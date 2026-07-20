<template>
  <div class="page-container">
    <div class="page-header"><h2>库存调整</h2><el-button type="primary" @click="openDialog()">+ 新增调整</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterType" placeholder="调整类型" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="adjustment_no" label="调整单号" width="150" />
      <el-table-column prop="target_label" label="目标库存" min-width="240" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="inventory_type" label="库存类型" width="100">
        <template #default="{row}"><el-tag size="small">{{ invTypeMap[row.inventory_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="adjustment_type" label="调整类型" width="100">
        <template #default="{row}"><el-tag :type="typeTag[row.adjustment_type]" size="small">{{ typeMap[row.adjustment_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="数量变化" width="180">
        <template #default="{row}">
          <span>{{ row.before_quantity }}</span> → <b>{{ row.after_quantity }}</b>
          <el-tag :type="Number(row.adjustment_quantity)>0?'success':'danger'" size="small" style="margin-left:4px">
            {{ Number(row.adjustment_quantity)>0?'+':'' }}{{ row.adjustment_quantity }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="operator" label="操作人" width="100" />
      <el-table-column prop="status" label="状态" width="100"><template #default="{row}"><el-tag size="small">{{ statusMap[row.status] || row.status }}</el-tag></template></el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='draft'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button v-if="row.status==='draft'" size="small" type="primary" @click="runAction(row, 'submit')">提交</el-button>
          <el-button v-if="row.status==='pending'" size="small" type="success" @click="runAction(row, 'approve')">审批</el-button>
          <el-button v-if="row.status==='pending'" size="small" type="danger" @click="rejectAction(row)">驳回</el-button>
          <el-button v-if="row.status==='approved'" size="small" type="warning" @click="runAction(row, 'execute')">执行</el-button>
        </template>
      </el-table-column>
    </el-table>
    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑':'新增调整'" size="560px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="110px">
        <template v-if="!editing.id">
          <el-row :gutter="12"><el-col :span="12"><el-form-item label="库存类型"><el-select v-model="editing.inventory_type" style="width:100%" @change="loadTargets"><el-option v-for="(v,k) in invTypeMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="调整类型"><el-select v-model="editing.adjustment_type" style="width:100%"><el-option v-for="(v,k) in editableTypeMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col></el-row>
          <el-form-item label="目标库存"><el-select v-model="editing.target_id" style="width:100%" filterable><el-option v-for="item in targets" :key="item.id" :label="`${item.project_no} - ${item.product_name} - ${item.quantity}吨`" :value="item.id" /></el-select></el-form-item>
          <el-form-item label="调整数量"><el-input-number v-model="editing.adjustment_quantity" :min="0.001" :precision="3" style="width:100%" /></el-form-item>
        </template>
        <el-form-item label="调整原因"><el-input v-model="editing.reason" type="textarea" /></el-form-item>
        <el-form-item label="操作人"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
const records = ref([]), targets = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterType = ref('')
const typeMap = { increase:'盘盈', decrease:'盘亏', transfer:'调拨', lock:'锁定', unlock:'解锁', damage:'损耗', other:'其他' }
const editableTypeMap = { increase:'盘盈', decrease:'盘亏', damage:'损耗' }
const typeTag = { increase:'success', decrease:'danger', transfer:'', lock:'warning', unlock:'success', damage:'danger', other:'info' }
const invTypeMap = { virtual:'虚拟仓', in_transit:'在途', quality_pending:'待检', physical:'实仓' }
const statusMap = { draft:'草稿', pending:'待审批', approved:'已审批', rejected:'已驳回', executed:'已执行' }
const endpointMap = { virtual:'virtual', in_transit:'in-transit', quality_pending:'quality-pending', physical:'physical' }
const loadData = async () => {
  const { data } = await api.get('warehouse/adjustments/')
  let list = (data.results || data)
  if (filterType.value) list = list.filter(r => r.adjustment_type === filterType.value)
  records.value = list
}
const loadTargets = async () => {
  const endpoint = endpointMap[editing.value.inventory_type]
  if (!endpoint) { targets.value = []; return }
  const { data } = await api.get(`warehouse/${endpoint}/`)
  targets.value = data.results || data
  editing.value.target_id = null
}
const openDialog = () => {
  editing.value = { inventory_type:'physical', adjustment_type:'increase', adjustment_quantity:0.001 }
  dialogVisible.value = true
  loadTargets()
}
const openEdit = (row) => { editing.value = { id:row.id, reason:row.reason, remark:row.remark }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const payload = id
    ? { reason: editing.value.reason || '', remark: editing.value.remark || '' }
    : { ...editing.value }
  const method = id ? 'patch' : 'post'
  const url = id ? `warehouse/adjustments/${id}/` : 'warehouse/adjustments/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const runAction = async (row, actionName) => {
  await api.post(`warehouse/adjustments/${row.id}/${actionName}/`, {})
  ElMessage.success('操作成功')
  loadData()
}
const rejectAction = async (row) => {
  const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回库存调整', { inputPattern:/\S+/, inputErrorMessage:'驳回原因不能为空' })
  await api.post(`warehouse/adjustments/${row.id}/reject/`, { reason:value })
  ElMessage.success('已驳回')
  loadData()
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
