<template>
  <div class="page-container">
    <div class="page-header"><h2>账号管理</h2><el-button type="primary" @click="dialogVisible=true">+ 新增账号</el-button></div>
    <el-table :data="users" stripe border style="margin-top:12px">
      <el-table-column prop="username" label="用户名" width="140" />
      <el-table-column prop="email" label="邮箱" width="180" />
      <el-table-column prop="is_staff" label="管理员" width="80">
        <template #default="{row}"><el-tag :type="row.is_staff?'danger':''" size="small">{{row.is_staff?'是':'否'}}</el-tag></template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{row.is_active?'启用':'停用'}}</el-tag></template>
      </el-table-column>
      <el-table-column prop="date_joined" label="创建时间" width="160" />
    </el-table>
    <el-dialog v-model="dialogVisible" title="新增账号" width="400px">
      <el-form label-width="80px">
        <el-form-item label="用户名"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="form.password" type="password" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item>
        <el-form-item label="管理员"><el-switch v-model="form.is_staff" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveUser">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const users = ref([])
const dialogVisible = ref(false)
const form = ref({username:'',password:'',email:'',is_staff:false})
const loadUsers = async () => {
  const { data } = await api.get('system/users/')
  users.value = data.results || data
}
const saveUser = async () => {
  await api.post('system/users/', form.value)
  dialogVisible.value = false
  ElMessage.success('账号创建成功')
  loadUsers()
}
import { onMounted } from 'vue'
onMounted(loadUsers)
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
