<template>
  <div class="page-container">
    <div class="page-header"><h2>权限配置</h2></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      权限选项由后端已注册的模型权限生成，保存时会拒绝无效权限码。
    </el-alert>

    <el-table :data="roles" :loading="loading" stripe border row-key="id">
      <el-table-column prop="name" label="角色" width="180" />
      <el-table-column prop="code" label="代码" width="160" />
      <el-table-column label="权限">
        <template #default="{row}">
          <div class="tag-list">
            <el-tag v-for="permission in row.permissions" :key="permission" size="small">
              {{ permission }}
            </el-tag>
            <span v-if="!row.permissions?.length" class="empty-text">无</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openEdit(row)">配置</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="`配置权限 - ${editing.name || ''}`" width="880px">
      <el-alert
        v-if="legacyPermissions.length"
        type="warning"
        :closable="false"
        style="margin-bottom:12px"
        :title="`发现旧版无效权限码：${legacyPermissions.join('、')}；本次保存将移除。`"
      />
      <el-form label-width="90px">
        <el-form-item label="角色">
          <el-input :model-value="editing.name" disabled />
        </el-form-item>
        <el-form-item label="权限列表">
          <el-checkbox-group v-model="selectedPerms" class="permission-groups">
            <section v-for="group in permGroups" :key="group.key" class="permission-group">
              <div class="group-title">{{ group.label }}</div>
              <div class="group-options">
                <el-checkbox
                  v-for="permission in group.permissions"
                  :key="permission.code"
                  :value="permission.code"
                  :disabled="permissionDisabled(permission.code)"
                >
                  {{ permission.name }}
                  <span class="permission-code">{{ permission.code }}</span>
                </el-checkbox>
              </div>
            </section>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute()
const roles = ref([])
const permissionOptions = ref([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref({})
const selectedPerms = ref([])
const legacyPermissions = ref([])
const initialRoleHandled = ref(false)

const moduleNames = {
  '全局': '全局', alert: '预警', base_info: '基础信息', certificate: '单证',
  common: '通用资料', contract: '合同', handling: '装卸与签收', logistics: '物流',
  partner: '合作方与车辆', payment: '收付款', project: '批次', quality: '质检',
  report: '报表', settlement: '结算', templates: '模板', warehouse: '仓储', weighing: '称重',
}

const optionCodeSet = computed(() => new Set(permissionOptions.value.map(item => item.code)))
const permGroups = computed(() => {
  const groups = new Map()
  permissionOptions.value.forEach((permission) => {
    const key = permission.app_label
    if (!groups.has(key)) {
      groups.set(key, { key, label: moduleNames[key] || key, permissions: [] })
    }
    groups.get(key).permissions.push(permission)
  })
  return [...groups.values()]
})

const permissionDisabled = (code) => {
  if (code === '*') return selectedPerms.value.some(item => item !== '*')
  return selectedPerms.value.includes('*')
}

const openEdit = (row) => {
  editing.value = { ...row }
  const existing = row.permissions || []
  selectedPerms.value = existing.filter(permission => optionCodeSet.value.has(permission))
  legacyPermissions.value = existing.filter(permission => !optionCodeSet.value.has(permission))
  dialogVisible.value = true
}

const loadData = async () => {
  loading.value = true
  try {
    const [roleRows, optionResponse] = await Promise.all([
      fetchAllPages(api, 'system/roles/', { params: { page_size: 100 } }),
      api.get('system/roles/permission-options/'),
    ])
    roles.value = roleRows
    permissionOptions.value = optionResponse.data

    const requestedRole = Array.isArray(route.query.role) ? route.query.role[0] : route.query.role
    if (requestedRole && !initialRoleHandled.value) {
      initialRoleHandled.value = true
      const target = roles.value.find(role => String(role.id) === String(requestedRole))
      if (target) openEdit(target)
      else ElMessage.warning('链接中指定的角色不存在。')
    }
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '权限配置加载失败。'))
  } finally {
    loading.value = false
  }
}

const submit = async () => {
  saving.value = true
  try {
    await api.patch(`system/roles/${editing.value.id}/`, { permissions: selectedPerms.value })
    dialogVisible.value = false
    ElMessage.success('权限配置已保存')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '权限配置保存失败。'))
  } finally {
    saving.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.tag-list { display:flex; flex-wrap:wrap; gap:4px }
.empty-text { color:#999 }
.permission-groups { width:100%; max-height:58vh; overflow:auto; padding-right:8px }
.permission-group { margin-bottom:16px }
.group-title { font-weight:600; margin-bottom:8px; color:#303133 }
.group-options { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px 16px }
.group-options :deep(.el-checkbox) { height:auto; align-items:flex-start; white-space:normal; margin-right:0 }
.permission-code { display:block; color:#909399; font-size:11px; line-height:16px }
</style>
