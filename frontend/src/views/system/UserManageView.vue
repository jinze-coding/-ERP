<template>
  <div class="page-container">
    <div class="page-header"><h2>用户管理</h2><el-button type="primary" @click="openDialog()">+ 新增用户</el-button></div>
    <div class="filter-row">
      <el-input v-model="keyword" placeholder="用户名/手机/工号" size="small" style="width:200px" @change="loadData" clearable />
      <el-select v-model="filterActive" placeholder="状态" clearable size="small" style="width:120px" @change="loadData">
        <el-option label="启用" :value="true" />
        <el-option label="禁用" :value="false" />
      </el-select>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="username" label="用户名" width="150" />
      <el-table-column prop="email" label="邮箱" min-width="180" />
      <el-table-column prop="profile.phone" label="手机" width="130" />
      <el-table-column prop="profile.department" label="部门" width="120" />
      <el-table-column prop="profile.employee_no" label="工号" width="100" />
      <el-table-column label="角色" min-width="200">
        <template #default="{row}">
          <el-tag v-for="r in row.profile?.roles||[]" :key="r.id" size="small" type="primary" style="margin-right:4px">{{ r.name }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'禁用' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="toggleActive(row)">{{ row.is_active?'禁用':'启用' }}</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑用户':'新增用户'" width="600px">
      <el-form :model="editing" label-width="90px">
        <el-form-item label="用户名"><el-input v-model="editing.username" /></el-form-item>
        <el-form-item :label="editing.id ? '重置密码' : '初始密码'" :required="!editing.id">
          <el-input
            v-model="editing.password"
            type="password"
            show-password
            :placeholder="editing.id ? '不修改请留空' : '请设置初始密码'"
          />
        </el-form-item>
        <el-form-item label="邮箱"><el-input v-model="editing.email" /></el-form-item>
        <el-form-item label="手机"><el-input v-model="editing.profile_fields.phone" /></el-form-item>
        <el-form-item label="部门"><el-input v-model="editing.profile_fields.department" /></el-form-item>
        <el-form-item label="工号"><el-input v-model="editing.profile_fields.employee_no" /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="editing.role_ids" multiple placeholder="选择角色" style="width:100%">
            <el-option v-for="r in allRoles" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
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

const records = ref([])
const allRoles = ref([])
const keyword = ref('')
const filterActive = ref('')
const dialogVisible = ref(false)
const editing = ref({ password: '', profile_fields: {}, role_ids: [] })

const loadData = async () => {
  const { data } = await api.get('system/users/')
  let list = (data.results || data)
  if (keyword.value) list = list.filter(r => (r.username||'').includes(keyword.value) || (r.profile?.phone||'').includes(keyword.value) || (r.profile?.employee_no||'').includes(keyword.value))
  if (filterActive.value !== '') list = list.filter(r => r.is_active === filterActive.value)
  records.value = list
}

const loadRoles = async () => {
  const { data } = await api.get('system/roles/')
  allRoles.value = (data.results || data)
}

const openDialog = () => {
  editing.value = { username: '', password: '', email: '', is_active: true, profile_fields: {}, role_ids: [] }
  dialogVisible.value = true
}

const openEdit = (row) => {
  editing.value = {
    ...row,
    password: '',
    profile_fields: {
      phone: row.profile?.phone || '',
      department: row.profile?.department || '',
      employee_no: row.profile?.employee_no || '',
    },
    role_ids: (row.profile?.roles || []).map(r => r.id),
  }
  dialogVisible.value = true
}

const submit = async () => {
  const id = editing.value.id
  if (!id && !editing.value.password) {
    ElMessage.warning('请设置初始密码')
    return
  }
  const payload = { ...editing.value }
  if (!payload.password) delete payload.password
  if (id) {
    await api.put(`system/users/${id}/`, payload)
  } else {
    await api.post('system/users/', payload)
  }
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}

const toggleActive = async (row) => {
  await api.patch(`system/users/${row.id}/`, { is_active: !row.is_active })
  ElMessage.success(row.is_active ? '已禁用' : '已启用')
  loadData()
}

onMounted(() => { loadData(); loadRoles() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
