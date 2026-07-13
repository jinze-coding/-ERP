<template>
  <div class="page-container">
    <div class="page-header"><h2>系统参数配置</h2><el-button type="primary" @click="openDialog()">+ 新增参数</el-button></div>
    <div class="filter-row">
      <el-select v-model="filterGroup" placeholder="参数分组" clearable size="small" style="width:150px" @change="loadData">
        <el-option v-for="(v,k) in groups" :key="k" :label="v" :value="k" />
      </el-select>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="key" label="参数键" width="200" />
      <el-table-column prop="label" label="显示名称" width="200" />
      <el-table-column prop="value" label="参数值" min-width="200" show-overflow-tooltip />
      <el-table-column prop="group" label="分组" width="120">
        <template #default="{row}"><el-tag size="small">{{ groups[row.group] || row.group }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'禁用' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="toggle(row)">{{ row.is_active?'禁用':'启用' }}</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑参数':'新增参数'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="参数键"><el-input v-model="editing.key" /></el-form-item>
        <el-form-item label="显示名称"><el-input v-model="editing.label" /></el-form-item>
        <el-form-item label="参数值"><el-input v-model="editing.value" type="textarea" /></el-form-item>
        <el-form-item label="分组">
          <el-select v-model="editing.group" style="width:100%">
            <el-option v-for="(v,k) in groups" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="说明"><el-input v-model="editing.description" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({}), filterGroup = ref('')
const groups = { common:'通用', settlement:'结算', weighing:'过磅', quality:'质检', payment:'收付款', alert:'预警' }
const loadData = async () => {
  const { data } = await api.get('system/configs/')
  let list = (data.results || data)
  if (filterGroup.value) list = list.filter(r => r.group === filterGroup.value)
  records.value = list
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row }; dialogVisible.value = true }
const submit = async () => {
  if (editing.value.id) await api.put(`system/configs/${editing.value.id}/`, editing.value)
  else await api.post('system/configs/', editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const toggle = async (row) => { await api.patch(`system/configs/${row.id}/`, { is_active: !row.is_active }); ElMessage.success('更新成功'); loadData() }
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
