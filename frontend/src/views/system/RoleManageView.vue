<template>
  <div class="page-container">
    <div class="page-header"><h2>角色管理</h2><el-button type="primary" @click="openDialog()">+ 新增角色</el-button></div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="code" label="角色代码" width="150" />
      <el-table-column prop="name" label="角色名称" min-width="150" />
      <el-table-column prop="permissions" label="权限数量" width="100" align="center">
        <template #default="{row}"><el-tag size="small">{{ (row.permissions||[]).length }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'禁用' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{row}"><el-button size="small" @click="openEdit(row)">编辑</el-button></template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑角色':'新增角色'" width="560px">
      <el-form :model="editing" label-width="90px">
        <el-form-item label="角色代码"><el-input v-model="editing.code" /></el-form-item>
        <el-form-item label="角色名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="权限">
          <el-select v-model="editing.permissions" multiple filterable allow-create style="width:100%">
            <el-option v-for="p in allPermissions" :key="p.value" :label="p.label" :value="p.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述"><el-input v-model="editing.description" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({ permissions: [] })
const allPermissions = [
  { label:'用户-查看', value:'user.view' }, { label:'用户-新增', value:'user.add' }, { label:'用户-编辑', value:'user.change' }, { label:'用户-删除', value:'user.delete' },
  { label:'批次-查看', value:'project.view' }, { label:'批次-新增', value:'project.add' }, { label:'批次-编辑', value:'project.change' },
  { label:'合同-查看', value:'contract.view' }, { label:'合同-新增', value:'contract.add' }, { label:'合同-编辑', value:'contract.change' },
  { label:'结算-查看', value:'settlement.view' }, { label:'结算-审批', value:'settlement.approve' },
  { label:'报表-查看', value:'report.view' }, { label:'系统-配置', value:'system.config' },
]
const loadData = async () => { const { data } = await api.get('system/roles/'); records.value = (data.results || data) }
const openDialog = () => { editing.value = { permissions: [] }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, permissions: row.permissions || [] }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  if (id) await api.put(`system/roles/${id}/`, editing.value)
  else await api.post('system/roles/', editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
