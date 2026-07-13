<template>
  <div class="page-container">
    <div class="page-header"><h2>司机管理</h2><el-button type="primary" @click="openDialog()">+ 新增司机</el-button></div>
    <el-table :data="drivers" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="姓名" width="120" />
      <el-table-column prop="id_card_no" label="身份证号" width="180" />
      <el-table-column prop="phone" label="电话" width="140" />
      <el-table-column prop="license_no" label="驾驶证号" width="180" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{row.is_active?'启用':'停用'}}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delDriver(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑司机':'新增司机'" :dirty="drawerDirty" :show-draft="false" submit-text="保存" @submit="saveDriver" @cancel="drawerDirty=false">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="姓名"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="身份证号"><el-input v-model="editing.id_card_no" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editing.phone" /></el-form-item>
        <el-form-item label="驾驶证号"><el-input v-model="editing.license_no" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
const drivers = ref([])
const dialogVisible = ref(false)
const drawerDirty = ref(false)
const editing = ref({})
const loadDrivers = async () => { const {data} = await api.get('partner/drivers/'); drivers.value = data.results || data }
const openDialog = (row) => { editing.value = row ? {...row} : {name:'',id_card_no:'',phone:'',license_no:'',is_active:true}; drawerDirty.value = true; dialogVisible.value = true }
const saveDriver = async () => {
  const id = editing.value.id
  const method = id?'put':'post'
  const url = id?`partner/drivers/${id}/`:'partner/drivers/'
  await api[method](url, editing.value)
  drawerDirty.value = false
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadDrivers()
}
const delDriver = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`partner/drivers/${id}/`).then(()=>{ElMessage.success('已删除');loadDrivers()}))
onMounted(loadDrivers)
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
