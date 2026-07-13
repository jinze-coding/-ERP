<template>
  <div class="page-container">
    <div class="page-header"><h2>权限配置</h2></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      基于角色的权限控制（RBAC），勾选角色拥有的权限。修改后即时生效。
    </el-alert>
    <el-table :data="roles" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="name" label="角色" width="180" />
      <el-table-column prop="code" label="代码" width="150" />
      <el-table-column label="权限">
        <template #default="{row}">
          <div style="display:flex; flex-wrap:wrap; gap:4px">
            <el-tag v-for="p in row.permissions" :key="p" size="small" type="primary" style="margin:2px">{{ p }}</el-tag>
            <span v-if="!row.permissions?.length" style="color:#999">无</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{row}"><el-button size="small" @click="openEdit(row)">配置</el-button></template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="`配置权限 - ${editing.name}`" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="角色"><el-input v-model="editing.name" disabled /></el-form-item>
        <el-form-item label="权限列表">
          <el-checkbox-group v-model="selectedPerms">
            <el-row :gutter="8">
              <el-col v-for="group in permGroups" :key="group.label" :span="12" style="margin-bottom:8px">
                <div style="font-weight:bold; margin-bottom:4px">{{ group.label }}</div>
                <el-checkbox v-for="p in group.perms" :key="p.value" :label="p.value" style="width:120px">{{ p.label }}</el-checkbox>
              </el-col>
            </el-row>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({}), selectedPerms = ref([])
const permGroups = [
  { label:'用户权限', perms: [{label:'查看',value:'user.view'},{label:'新增',value:'user.add'},{label:'编辑',value:'user.change'},{label:'删除',value:'user.delete'}] },
  { label:'批次权限', perms: [{label:'查看',value:'project.view'},{label:'新增',value:'project.add'},{label:'编辑',value:'project.change'},{label:'删除',value:'project.delete'}] },
  { label:'合同权限', perms: [{label:'查看',value:'contract.view'},{label:'新增',value:'contract.add'},{label:'编辑',value:'contract.change'},{label:'删除',value:'contract.delete'}] },
  { label:'结算权限', perms: [{label:'查看',value:'settlement.view'},{label:'审批',value:'settlement.approve'}] },
  { label:'报表权限', perms: [{label:'查看',value:'report.view'}] },
  { label:'系统权限', perms: [{label:'配置',value:'system.config'}] },
]
const roles = ref([])
const loadData = async () => { const { data } = await api.get('system/roles/'); roles.value = (data.results || data) }
const openEdit = (row) => { editing.value = { ...row }; selectedPerms.value = row.permissions || []; dialogVisible.value = true }
const submit = async () => {
  await api.put(`system/roles/${editing.value.id}/`, { ...editing.value, permissions: selectedPerms.value })
  dialogVisible.value = false
  ElMessage.success('权限配置已保存')
  loadData()
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
