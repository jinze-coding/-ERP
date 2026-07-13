<template>
  <div class="page-container">
    <div class="page-header">
      <h2>货品列表</h2>
      <el-button type="primary" @click="openDialog()">+ 新增货品</el-button>
    </div>

    <!-- 分类/单位快捷管理 -->
    <div class="meta-row">
      <span>分类：</span>
      <el-tag v-for="c in categories" :key="c.id" closable @close="delCategory(c.id)" style="margin-right:6px">{{ c.name }}</el-tag>
      <el-input v-model="newCategory" placeholder="新增分类" style="width:120px" size="small" @keyup.enter="addCategory" />
      <span style="margin-left:20px">单位：</span>
      <el-tag v-for="u in units" :key="u.id" closable @close="delUnit(u.id)" style="margin-right:6px">{{ u.name }}</el-tag>
      <el-input v-model="newUnit" placeholder="新增单位" style="width:120px" size="small" @keyup.enter="addUnit" />
    </div>

    <el-table :data="products" stripe border style="margin-top:12px">
      <el-table-column prop="code" label="产品编号" width="120" />
      <el-table-column prop="name" label="产品名称" min-width="160" />
      <el-table-column prop="category.name" label="分类" width="120" />
      <el-table-column prop="spec" label="规格" width="140" />
      <el-table-column prop="color" label="颜色" width="100" />
      <el-table-column prop="unit.name" label="单位" width="80" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delProduct(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑货品':'新增货品'" width="560px">
      <el-form :model="editing" label-width="90px">
        <el-form-item label="产品编号"><el-input v-model="editing.code" /></el-form-item>
        <el-form-item label="产品名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="产品分类">
          <el-select v-model="editing.category" value-key="id" style="width:100%" filterable>
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="规格"><el-input v-model="editing.spec" /></el-form-item>
        <el-form-item label="颜色"><el-input v-model="editing.color" /></el-form-item>
        <el-form-item label="单位">
          <el-select v-model="editing.unit" value-key="id" style="width:100%">
            <el-option v-for="u in units" :key="u.id" :label="u.name" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveProduct">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const products = ref([]), categories = ref([]), units = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const newCategory = ref('')
const newUnit = ref('')

const loadProducts = async () => {
  const { data } = await api.get('common/products/')
  products.value = data.results || data
}
const loadCategories = async () => {
  const { data } = await api.get('common/categories/')
  categories.value = data.results || data
}
const loadUnits = async () => {
  const { data } = await api.get('common/units/')
  units.value = data.results || data
}

const addCategory = async () => {
  if (!newCategory.value.trim()) return
  await api.post('common/categories/', { name: newCategory.value.trim() })
  newCategory.value = ''
  ElMessage.success('分类添加成功')
  loadCategories()
}
const delCategory = async (id) => {
  await ElMessageBox.confirm('确认删除分类？', '提示', { type: 'warning' })
  await api.delete(`common/categories/${id}/`)
  ElMessage.success('已删除')
  loadCategories()
}
const addUnit = async () => {
  if (!newUnit.value.trim()) return
  await api.post('common/units/', { name: newUnit.value.trim(), code: newUnit.value.trim().slice(0, 3).toUpperCase() })
  newUnit.value = ''
  ElMessage.success('单位添加成功')
  loadUnits()
}
const delUnit = async (id) => {
  await ElMessageBox.confirm('确认删除单位？', '提示', { type: 'warning' })
  await api.delete(`common/units/${id}/`)
  ElMessage.success('已删除')
  loadUnits()
}

const openDialog = (row) => {
  editing.value = row ? { ...row, category: row.category?.id, unit: row.unit?.id }
    : { code: '', name: '', category: null, spec: '', color: '', unit: null, is_active: true }
  dialogVisible.value = true
}
const saveProduct = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `common/products/${id}/` : 'common/products/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadProducts()
}
const delProduct = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`common/products/${id}/`).then(() => { ElMessage.success('已删除'); loadProducts() }))

onMounted(() => { loadProducts(); loadCategories(); loadUnits() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.meta-row { background:#f9f9f9; border-radius:4px; padding:10px 12px; display:flex; align-items:center; flex-wrap:wrap; gap:4px; font-size:13px; color:#666; }
</style>
