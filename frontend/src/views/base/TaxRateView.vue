<template>
  <div class="page-container">
    <div class="page-header">
      <h2>税率模板</h2>
      <el-button type="primary" @click="openDialog()">+ 新增模板</el-button>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="模板名称" min-width="180" />
      <el-table-column prop="tax_rate" label="税率" width="100">
        <template #default="{ row }">{{ row.tax_rate }}%</template>
      </el-table-column>
      <el-table-column prop="tax_type" label="税种" width="120">
        <template #default="{ row }">{{ taxTypeMap[row.tax_type] || row.tax_type }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="200" show-overflow-tooltip />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delRecord(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑模板' : '新增模板'" width="480px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="模板名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="税率(%)"><el-input-number v-model="editing.tax_rate" :min="0" :max="100" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="税种">
          <el-select v-model="editing.tax_type" style="width:100%">
            <el-option v-for="(v,k) in taxTypeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveRecord">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const records = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const taxTypeMap = { vat: '增值税', customs: '关税', other: '其他' }

const loadRecords = async () => {
  const { data } = await api.get('templates/tax-rates/')
  records.value = data.results || data
}
const openDialog = (row) => {
  editing.value = row ? { ...row } : { name: '', tax_rate: 13, tax_type: 'vat', remark: '', is_active: true }
  dialogVisible.value = true
}
const saveRecord = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `templates/tax-rates/${id}/` : 'templates/tax-rates/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadRecords()
}
const delRecord = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`templates/tax-rates/${id}/`).then(() => { ElMessage.success('已删除'); loadRecords() }))

onMounted(loadRecords)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
