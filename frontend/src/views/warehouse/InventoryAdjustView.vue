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
      <el-table-column prop="project.project_no" label="批次" width="130" />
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
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}"><el-button size="small" @click="openEdit(row)">编辑</el-button></template>
      </el-table-column>
    </el-table>
    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑':'新增调整'" size="560px" :dirty="dialogVisible" :show-draft="false" submit-text="保存" @submit="submit">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="批次"><el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" /></el-form-item>
        <el-row :gutter="12"><el-col :span="12"><el-form-item label="库存类型"><el-select v-model="editing.inventory_type" style="width:100%"><el-option v-for="(v,k) in invTypeMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="调整类型"><el-select v-model="editing.adjustment_type" style="width:100%"><el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col></el-row>
        <el-row :gutter="12"><el-col :span="8"><el-form-item label="调整前数量"><el-input-number v-model="editing.before_quantity" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="调整数量"><el-input-number v-model="editing.adjustment_quantity" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="调整后数量"><el-input-number v-model="editing.after_quantity" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col></el-row>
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
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterType = ref('')
const typeMap = { increase:'盘盈', decrease:'盘亏', transfer:'调拨', lock:'锁定', unlock:'解锁', damage:'损耗', other:'其他' }
const typeTag = { increase:'success', decrease:'danger', transfer:'', lock:'warning', unlock:'success', damage:'danger', other:'info' }
const invTypeMap = { virtual:'虚拟仓', in_transit:'在途', quality_pending:'待检', physical:'实仓' }
const loadData = async () => {
  const { data } = await api.get('warehouse/adjustments/')
  let list = (data.results || data)
  if (filterType.value) list = list.filter(r => r.adjustment_type === filterType.value)
  records.value = list
}
const loadProjects = async () => { const { data } = await api.get('project/projects/'); projects.value = data.results || data }
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const payload = { ...editing.value }
  ;['operator', 'approver', 'approved_at', 'history', 'created_at', 'updated_at'].forEach((key) => delete payload[key])
  const method = id ? 'put' : 'post'
  const url = id ? `warehouse/adjustments/${id}/` : 'warehouse/adjustments/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
onMounted(() => { loadData(); loadProjects() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
