<template>
  <div class="page-container">
    <div class="page-header">
      <h2>单证清单配置</h2>
      <el-button type="primary" @click="openDialog()">+ 新增证书类型</el-button>
    </div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      配置项目所需的证书类型，必填项将在单证缺失看板中提示。有效期天数留空表示长期有效。
    </el-alert>
    <el-table :data="templates" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="name" label="证书类型" width="150">
        <template #default="{ row }">{{ certTypeMap[row.name] || row.name }}</template>
      </el-table-column>
      <el-table-column prop="is_required" label="是否必填" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_required?'danger':'info'" size="small">{{ row.is_required?'必填':'选填' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="valid_days" label="有效期(天)" width="110">
        <template #default="{ row }">{{ row.valid_days ?? '长期有效' }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="200" show-overflow-tooltip />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delTemplate(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增证书类型'" width="480px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="证书类型">
          <el-select v-model="editing.name" style="width:100%" :disabled="!!editing.id">
            <el-option v-for="(v,k) in certTypeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="是否必填"><el-switch v-model="editing.is_required" /></el-form-item>
        <el-form-item label="有效期(天)">
          <el-input-number v-model="editing.valid_days" :min="0" placeholder="留空=长期有效" style="width:100%" />
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveTemplate">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const templates = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const certTypeMap = {
  quality:'质检证书', physical:'物理性能证书', radiation:'放射等级证书',
  origin:'产地证书', commercial:'商业发票', packing:'装箱单',
  customs:'报关单', insurance:'保险单', other:'其他'
}

const loadTemplates = async () => {
  const { data } = await api.get('certificate/templates/')
  templates.value = data.results || data
}
const openDialog = () => { editing.value = { is_required: true, is_active: true }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row }; dialogVisible.value = true }
const saveTemplate = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `certificate/templates/${id}/` : 'certificate/templates/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadTemplates()
}
const delTemplate = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'})
  .then(() => api.delete(`certificate/templates/${id}/`).then(() => { ElMessage.success('已删除'); loadTemplates() }))

onMounted(loadTemplates)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
