<template>
  <div class="page-container">
    <div class="page-header">
      <h2>仓库/货场管理</h2>
      <el-button type="primary" @click="openDialog()">+ 新增仓库</el-button>
    </div>
    <el-table :data="warehouses" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="仓库名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="warehouse_type" label="类型" width="120">
        <template #default="{ row }">
          <el-tag size="small">{{ typeMap[row.warehouse_type] || row.warehouse_type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="address" label="地址" min-width="250" show-overflow-tooltip />
      <el-table-column prop="contact" label="联系人" width="120" />
      <el-table-column prop="phone" label="电话" width="140" />
      <el-table-column prop="capacity" label="容量(吨)" width="100" />
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delWarehouse(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑仓库' : '新增仓库'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="仓库名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editing.warehouse_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址"><el-input v-model="editing.address" type="textarea" /></el-form-item>
        <el-form-item label="联系人"><el-input v-model="editing.contact" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editing.phone" /></el-form-item>
        <el-form-item label="容量(吨)"><el-input-number v-model="editing.capacity" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveWarehouse">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const warehouses = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const typeMap = { warehouse: '仓库', yard: '货场', transit: '中转站' }

const loadWarehouses = async () => {
  const { data } = await api.get('base/warehouses/')
  warehouses.value = data.results || data
}
const openDialog = (row) => {
  editing.value = row ? { ...row } : { name: '', warehouse_type: 'warehouse', address: '', contact: '', phone: '', capacity: 0, remark: '' }
  dialogVisible.value = true
}
const saveWarehouse = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `base/warehouses/${id}/` : 'base/warehouses/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadWarehouses()
}
const delWarehouse = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`base/warehouses/${id}/`).then(() => { ElMessage.success('已删除'); loadWarehouses() }))

onMounted(loadWarehouses)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
