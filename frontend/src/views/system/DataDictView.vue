<template>
  <div class="page-container">
    <div class="page-header"><h2>数据字典</h2><el-button type="primary" @click="openDialog()">+ 新增字典</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterCategory" placeholder="分类" clearable size="small" style="width:150px" @change="loadData">
        <el-option v-for="cat in categories" :key="cat" :label="cat" :value="cat" />
      </el-select>
      <el-input v-model="keyword" placeholder="键/值搜索" size="small" style="width:180px" @change="loadData" clearable />
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="category" label="分类" width="150" />
      <el-table-column prop="key" label="键" width="200" />
      <el-table-column prop="value" label="值" min-width="250" show-overflow-tooltip />
      <el-table-column prop="sort_order" label="排序" width="80" align="center" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'禁用' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="200" show-overflow-tooltip />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="toggle(row)">{{ row.is_active?'禁用':'启用' }}</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑字典':'新增字典'" width="520px">
      <el-form :model="editing" label-width="90px">
        <el-form-item label="分类"><el-input v-model="editing.category" /></el-form-item>
        <el-form-item label="键"><el-input v-model="editing.key" /></el-form-item>
        <el-form-item label="值"><el-input v-model="editing.value" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="editing.sort_order" :min="0" style="width:100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({}), filterCategory = ref(''), keyword = ref('')
const categories = ref([])
const loadData = async () => {
  const { data } = await api.get('system/data-dictionaries/')
  let list = (data.results || data)
  if (filterCategory.value) list = list.filter(r => r.category === filterCategory.value)
  if (keyword.value) list = list.filter(r => (r.key||'').includes(keyword.value) || (r.value||'').includes(keyword.value))
  records.value = list
  const cats = [...new Set(list.map(r => r.category))]
  if (cats.length) categories.value = cats
}
const openDialog = () => { editing.value = { sort_order: 0 }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row }; dialogVisible.value = true }
const submit = async () => {
  if (editing.value.id) await api.put(`system/data-dictionaries/${editing.value.id}/`, editing.value)
  else await api.post('system/data-dictionaries/', editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const toggle = async (row) => { await api.patch(`system/data-dictionaries/${row.id}/`, { is_active: !row.is_active }); ElMessage.success('更新成功'); loadData() }
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
