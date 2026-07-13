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
          <el-table-column prop="user_count" label="用户数" width="90" align="center">
            <template #default="{row}"><el-tag size="small" type="info">{{ row.user_count || 0 }}</el-tag></template>
          </el-table-column>
          <el-table-column label="权限数" width="90" align="center">
            <template #default="{row}"><el-tag size="small">{{ row.permission_count || 0 }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openRoleDialog(row)">编辑</el-button>
              <el-button size="small" type="primary" @click="router.push(`/system/permission-config?role=${row.id}`)">权限配置</el-button>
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
          <el-select v-model="logFilter" placeholder="操作类型" clearable size="small" style="width:150px" @change="loadLogs">
            <el-option label="用户管理" value="user" />
            <el-option label="角色管理" value="role" />
            <el-option label="权限变更" value="permission" />
          </el-select>
          <el-input v-model="logKeyword" placeholder="操作人/内容" size="small" style="width:180px" clearable @change="loadLogs" />
        </div>
        <el-table :data="logs" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="operator" label="操作人" width="120" />
          <el-table-column prop="action" label="操作类型" width="120">
            <template #default="{row}"><el-tag size="small">{{ row.action }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="target" label="操作对象" min-width="150" show-overflow-tooltip />
          <el-table-column prop="detail" label="详情" min-width="200" show-overflow-tooltip />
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
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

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

const permissionGroups = {
  '合同模块': ['view_contract','add_contract','change_contract','delete_contract'],
  '批次模块': ['view_project','add_project','change_project','delete_project'],
  '单证模块': ['view_certificate','add_certificate','change_certificate','delete_certificate'],
  '物流模块': ['view_transport','add_transport','change_transport'],
  '称重模块': ['view_weighing','add_weighing','change_weighing'],
  '质检模块': ['view_quality','add_quality','change_quality'],
  '结算模块': ['view_settlement','add_settlement','change_settlement'],
  '付款模块': ['view_payment','add_payment','change_payment'],
  '仓库模块': ['view_warehouse','add_warehouse','change_warehouse'],
}

const loadRoles = async () => {
  loading.value = true
  try {
    const { data } = await api.get('system/roles/')
    roles.value = data.results || data
  } finally { loading.value = false }
}

const loadLogs = async (p = 1) => {
  loading.value = true
  logPage.value = p
  try {
    let url = `system/operation-logs/?page=${p}&page_size=${pageSize.value}`
    if (logFilter.value) url += `&action=${logFilter.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    if (logKeyword.value) {
      const kw = logKeyword.value.toLowerCase()
      list = list.filter(r => (r.operator||'').toLowerCase().includes(kw) || (r.detail||'').toLowerCase().includes(kw))
    }
    logs.value = list
    logTotal.value = data.count || list.length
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
  const id = editingRole.value.id
  if (id) {
    await api.put(`system/roles/${id}/`, editingRole.value)
    ElMessage.success('更新成功')
  } else {
    await api.post('system/roles/', editingRole.value)
    ElMessage.success('创建成功')
  }
  roleDialogVisible.value = false
  loadRoles()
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
