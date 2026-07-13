<template>
  <div class="page-container">
    <div class="page-header"><h2>车辆管理</h2><el-button type="primary" @click="openDialog()">+ 新增车辆</el-button></div>
    <el-table :data="vehicles" stripe border style="margin-top:12px">
      <el-table-column prop="plate_no" label="车牌号" width="130" />
      <el-table-column prop="vehicle_type" label="车型" width="120" />
      <el-table-column prop="capacity" label="载重(吨)" width="100" />
      <el-table-column prop="driver" label="主驾司机" width="120"><template #default="{row}">{{row.driver?.name||'-'}}</template></el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{row.is_active?'启用':'停用'}}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delVehicle(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑车辆':'新增车辆'" :dirty="drawerDirty" :show-draft="false" submit-text="保存" @submit="saveVehicle" @cancel="drawerDirty=false">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="车牌号"><el-input v-model="editing.plate_no" /></el-form-item>
        <el-form-item label="车型"><el-input v-model="editing.vehicle_type" /></el-form-item>
        <el-form-item label="载重(吨)"><el-input-number v-model="editing.capacity" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="主驾司机">
          <el-select v-model="editing.driver" value-key="id" style="width:100%" clearable>
            <el-option v-for="d in drivers" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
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
const vehicles = ref([]), drivers = ref([])
const dialogVisible = ref(false)
const drawerDirty = ref(false)
const editing = ref({})
const loadVehicles = async () => { const {data} = await api.get('partner/vehicles/'); vehicles.value = data.results || data }
const loadDrivers = async () => { const {data} = await api.get('partner/drivers/'); drivers.value = data.results || data }
const openDialog = (row) => { editing.value = row ? {...row, driver: row.driver?.id || row.driver} : {plate_no:'',vehicle_type:'',capacity:0,driver:null,is_active:true}; drawerDirty.value = true; dialogVisible.value = true }
const saveVehicle = async () => {
  const id = editing.value.id
  const method = id?'put':'post'
  const url = id?`partner/vehicles/${id}/`:'partner/vehicles/'
  await api[method](url, editing.value)
  drawerDirty.value = false
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadVehicles()
}
const delVehicle = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`partner/vehicles/${id}/`).then(()=>{ElMessage.success('已删除');loadVehicles()}))
onMounted(()=>{loadVehicles();loadDrivers()})
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
