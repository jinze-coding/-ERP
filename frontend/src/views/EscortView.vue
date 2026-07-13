<template>
  <div class="page-container">
    <div class="page-header"><h2>押运员管理</h2><el-button type="primary" @click="openDialog()">+ 新增押运员</el-button></div>
    <el-table :data="escorts" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="姓名" width="120" />
      <el-table-column prop="id_card_no" label="身份证号" width="180" />
      <el-table-column prop="phone" label="电话" width="140" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{row.is_active?'启用':'停用'}}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delEscort(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑押运员':'新增押运员'" width="480px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="姓名"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="身份证号"><el-input v-model="editing.id_card_no" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editing.phone" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveEscort">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
const escorts = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const loadEscorts = async () => { const {data} = await api.get('partner/escorts/'); escorts.value = data.results || data }
const openDialog = (row) => { editing.value = row ? {...row} : {name:'',id_card_no:'',phone:'',is_active:true}; dialogVisible.value = true }
const saveEscort = async () => {
  const id = editing.value.id
  const method = id?'put':'post'
  const url = id?`partner/escorts/${id}/`:'partner/escorts/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadEscorts()
}
const delEscort = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`partner/escorts/${id}/`).then(()=>{ElMessage.success('已删除');loadEscorts()}))
onMounted(loadEscorts)
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
