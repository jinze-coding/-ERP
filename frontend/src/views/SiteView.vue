<template>
  <div class="page-container">
    <div class="page-header"><h2>物流站点</h2><el-button type="primary" @click="openDialog()">+ 新增站点</el-button></div>
    <el-table :data="sites" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="站点名称" width="180" />
      <el-table-column prop="site_type" label="类型" width="120">
        <template #default="{row}">{{siteTypeMap[row.site_type]||row.site_type}}</template>
      </el-table-column>
      <el-table-column prop="address" label="地址" min-width="250" show-overflow-tooltip />
      <el-table-column prop="contact" label="联系人" width="120" />
      <el-table-column prop="phone" label="电话" width="140" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delSite(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑站点':'新增站点'" :dirty="drawerDirty" :show-draft="false" submit-text="保存" @submit="saveSite" @cancel="drawerDirty=false">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="站点名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editing.site_type" style="width:100%">
            <el-option label="发货地" value="origin" />
            <el-option label="中转站" value="transit" />
            <el-option label="目的地" value="destination" />
            <el-option label="仓库" value="warehouse" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址"><el-input v-model="editing.address" type="textarea" /></el-form-item>
        <el-form-item label="联系人"><el-input v-model="editing.contact" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editing.phone" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
const sites = ref([])
const dialogVisible = ref(false)
const drawerDirty = ref(false)
const editing = ref({})
const siteTypeMap = {origin:'发货地',transit:'中转站',destination:'目的地',warehouse:'仓库'}
const loadSites = async () => { const {data} = await api.get('partner/sites/'); sites.value = data.results || data }
const openDialog = (row) => { editing.value = row ? {...row} : {name:'',site_type:'origin',address:'',contact:'',phone:''}; drawerDirty.value = true; dialogVisible.value = true }
const saveSite = async () => {
  const id = editing.value.id
  const method = id?'put':'post'
  const url = id?`partner/sites/${id}/`:'partner/sites/'
  await api[method](url, editing.value)
  drawerDirty.value = false
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadSites()
}
const delSite = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`partner/sites/${id}/`).then(()=>{ElMessage.success('已删除');loadSites()}))
onMounted(loadSites)
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
