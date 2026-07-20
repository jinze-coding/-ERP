<template>
  <div class="page-container">
    <div class="page-header">
      <h2>角色权限管理</h2>
    </div>

    <el-tabs v-model="activeTab" class="role-tabs" @tab-change="loadTab">
      <!-- 角色列表 -->
      <el-tab-pane label="角色管理" name="roles">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="openRoleDialog()">+ 新增角色</el-button>
        </div>
        <el-table :data="roles" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="name" label="角色名称" width="160" />
          <el-table-column prop="code" label="角色代码" width="160" />
          <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
          <el-table-column label="权限数" width="90" align="center">
            <template #default="{row}"><el-tag size="small">{{ (row.permissions || []).length }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openRoleDialog(row)">编辑</el-button>
              <el-button size="small" type="primary" @click="router.push(`/system/permission?role=${row.id}`)">权限配置</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 权限配置 -->
      <el-tab-pane label="权限配置" name="permissions">
        <div class="tab-toolbar">
          <el-select v-model="selectedRole" placeholder="选择角色" size="small" style="width:200px" @change="loadPermissions">
            <el-option v-for="r in roles" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
        </div>
        <el-card v-if="selectedRole" shadow="never" style="margin-top:12px">
          <template #header><span>权限清单 — {{ roles.find(r=>r.id===selectedRole)?.name }}</span></template>
          <div class="perm-grid">
            <div v-for="(perms, module) in permissionGroups" :key="module" class="perm-group">
              <div class="perm-module">{{ module }}</div>
              <div class="perm-items">
                <el-tag v-for="p in perms" :key="p" size="small" style="margin:3px">{{ p }}</el-tag>
              </div>
            </div>
          </div>
        </el-card>
        <el-empty v-else description="请先选择角色" />
      </el-tab-pane>

      <!-- 操作日志 -->
      <el-tab-pane label="操作日志" name="logs">
        <div class="tab-toolbar">
          <el-select v-model="logFilter" placeholder="操作类型" clearable size="small" style="width:150px" @change="() => loadLogs(1)">
            <el-option label="新增" value="POST" />
            <el-option label="修改" value="PUT" />
            <el-option label="局部修改" value="PATCH" />
            <el-option label="删除" value="DELETE" />
          </el-select>
          <el-input v-model="logKeyword" placeholder="操作人/请求路径" size="small" style="width:180px" clearable @change="() => loadLogs(1)" />
        </div>
        <el-table :data="logs" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="username" label="操作人" width="120" />
          <el-table-column prop="method" label="操作类型" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.method }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="path" label="请求路径" min-width="220" show-overflow-tooltip />
          <el-table-column prop="response_status" label="响应状态" width="100" />
          <el-table-column prop="ip_address" label="IP地址" width="130" />
          <el-table-column prop="created_at" label="时间" width="160" />
        </el-table>
        <el-pagination v-if="logTotal > pageSize" style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="logTotal" :current-page="logPage"
          layout="prev,pager,next" @current-change="loadLogs" />
      </el-tab-pane>
    </el-tabs>

    <!-- 角色新增/编辑弹窗 -->
    <el-dialog v-model="roleDialogVisible" :title="editingRole.id?'编辑角色':'新增角色'" width="480px">
      <el-form :model="editingRole" label-width="90px">
        <el-form-item label="角色名称"><el-input v-model="editingRole.name" /></el-form-item>
        <el-form-item label="角色代码"><el-input v-model="editingRole.code" :disabled="!!editingRole.id" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="editingRole.description" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveRole">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const router = useRouter()
const loading = ref(false)
const activeTab = ref('roles')
const roles = ref([])
const logs = ref([])
const selectedRole = ref('')
const logFilter = ref('')
const logKeyword = ref('')
const logTotal = ref(0)
const logPage = ref(1)
const pageSize = ref(10)
const roleDialogVisible = ref(false)
const editingRole = ref({ name:'', code:'', description:'' })

const permissionGroups = computed(() => {
  const role = roles.value.find(item => item.id === selectedRole.value)
  return (role?.permissions || []).reduce((groups, permission) => {
    const module = permission.includes('.') ? permission.split('.')[0] : '全局'
    if (!groups[module]) groups[module] = []
    groups[module].push(permission)
    return groups
  }, {})
})

const loadRoles = async () => {
  loading.value = true
  try {
    roles.value = await fetchAllPages(api, 'system/roles/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '角色列表加载失败。'))
  } finally { loading.value = false }
}

const loadLogs = async (p = 1) => {
  loading.value = true
  logPage.value = p
  try {
    const params = { page: p, page_size: pageSize.value }
    if (logFilter.value) params.method = logFilter.value
    if (logKeyword.value) params.search = logKeyword.value
    const { data } = await api.get('system/operation-logs/', { params })
    logs.value = data.results || data
    logTotal.value = data.count || logs.value.length
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '操作日志加载失败。'))
  } finally { loading.value = false }
}

const loadPermissions = async () => {
  if (!selectedRole.value) return
  // 权限已在前端静态展示，实际权限从后端role详情获取
}

const openRoleDialog = (row) => {
  editingRole.value = row ? { ...row } : { name:'', code:'', description:'' }
  roleDialogVisible.value = true
}

const saveRole = async () => {
  try {
    const id = editingRole.value.id
    if (id) {
      await api.patch(`system/roles/${id}/`, {
        name: editingRole.value.name,
        description: editingRole.value.description,
      })
      ElMessage.success('更新成功')
    } else {
      await api.post('system/roles/', {
        name: editingRole.value.name,
        code: editingRole.value.code,
        description: editingRole.value.description,
        permissions: [],
      })
      ElMessage.success('创建成功')
    }
    roleDialogVisible.value = false
    await loadRoles()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '角色保存失败。'))
  }
}

const loadTab = (tab) => {
  if (tab === 'roles') loadRoles()
  else if (tab === 'logs') loadLogs()
}

onMounted(() => loadRoles())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.role-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.perm-grid { display:grid; grid-template-columns: repeat(3,1fr); gap:16px }
.perm-module { font-weight:bold; font-size:13px; color:#409EFF; margin-bottom:8px }
.perm-items { display:flex; flex-wrap:wrap }
</style>
