<template>
  <div class="page-container">
    <div class="page-header"><h2>审批流配置</h2><el-button type="primary" @click="openDialog()">+ 新增审批流</el-button></div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="name" label="流名称" min-width="180" />
      <el-table-column prop="flow_type" label="业务类型" width="150" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="steps" label="步骤数" width="80" align="center">
        <template #default="{row}"><el-tag size="small">{{ (row.steps||[]).length }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="200" show-overflow-tooltip />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button v-if="row.status!=='active'" size="small" type="success" @click="activate(row)">启用</el-button>
          <el-button v-if="row.status==='active'" size="small" type="danger" @click="disable(row)">禁用</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑审批流':'新增审批流'" width="640px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="流名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="业务类型">
          <el-select v-model="editing.flow_type" style="width:100%">
            <el-option v-for="(v,k) in flowTypes" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="步骤">
          <div v-for="(step, idx) in steps" :key="idx" style="display:flex; gap:8px; align-items:center; margin-bottom:8px; background:#f5f7fa; padding:8px; border-radius:4px">
            <span style="width:20px">{{ idx+1 }}.</span>
            <el-input v-model="step.role" placeholder="角色" size="small" style="width:120px" />
            <el-input v-model="step.approvers" placeholder="审批人(逗号分隔)" size="small" style="flex:1" />
            <el-button size="small" type="danger" @click="steps.splice(idx,1)">删除</el-button>
          </div>
          <el-button size="small" @click="steps.push({order:steps.length+1, role:'', approvers:''})">+ 添加步骤</el-button>
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({}), steps = ref([])
const statusMap = { draft:'草稿', active:'生效', disabled:'禁用' }
const statusTag = { draft:'info', active:'success', disabled:'danger' }
const flowTypes = { settlement:'结算审批', purchase:'采购审批', sales:'销售审批', payment:'付款审批', quality:'质量审批' }
const loadData = async () => { const { data } = await api.get('system/approval-flows/'); records.value = (data.results || data) }
const openDialog = () => { editing.value = {}; steps.value = []; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row }; steps.value = row.steps ? row.steps.map(s=>({...s})) : []; dialogVisible.value = true }
const submit = async () => {
  const payload = {
    name: editing.value.name,
    flow_type: editing.value.flow_type,
    steps: steps.value,
    remark: editing.value.remark || '',
  }
  if (editing.value.id) await api.put(`system/approval-flows/${editing.value.id}/`, payload)
  else await api.post('system/approval-flows/', payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const activate = async (row) => { await api.post(`system/approval-flows/${row.id}/activate/`); ElMessage.success('已启用'); loadData() }
const disable = async (row) => { await api.post(`system/approval-flows/${row.id}/disable/`); ElMessage.success('已禁用'); loadData() }
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
