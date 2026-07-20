<template>
  <div class="page-container">
    <div class="page-header"><h2>虚拟仓转实仓</h2><el-button type="primary" @click="openDialog()">+ 新增转移</el-button></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      从虚拟仓库存转移到实物仓库，系统自动更新虚拟仓状态为"已转实仓"。
    </el-alert>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="transfer_no" label="转移单号" width="160" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="product_name" label="货品名称" min-width="150" />
      <el-table-column prop="transfer_quantity" label="转移数量(吨)" width="130" align="right">
        <template #default="{row}"><b>{{ row.transfer_quantity }}</b></template>
      </el-table-column>
      <el-table-column prop="remaining_virtual_quantity" label="虚拟仓剩余" width="130" align="right" />
      <el-table-column prop="warehouse_name" label="目标仓库" width="130" />
      <el-table-column prop="transfer_date" label="转移日期" width="110" />
      <el-table-column prop="operator" label="操作人" width="100" />
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
    </el-table>
    <FormDrawer v-model="dialogVisible" title="虚拟仓转实仓" size="560px" :dirty="dialogVisible" :show-draft="false" submit-text="保存并转移" @submit="submit">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="虚拟仓">
          <el-select v-model="editing.virtual" value-key="id" style="width:100%" filterable @change="onVirtualChange">
            <el-option v-for="v in virtualStocks" :key="v.id" :label="`${v.project?.project_no} - ${v.product_name} (剩余: ${v.quantity}吨)`" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="货品名称"><el-input v-model="editing.product_name" readonly style="background:#f5f7fa" /></el-form-item>
        <el-form-item label="转移数量(吨)"><el-input-number v-model="editing.transfer_quantity" :min="0" :max="maxTransfer" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="实仓仓库">
          <el-select v-model="editing.target_warehouse" value-key="id" style="width:100%">
            <el-option v-for="w in warehouses" :key="w.id" :label="w.name" :value="w.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="转移日期"><el-input model-value="由服务端记录当前日期" disabled /></el-form-item>
        <el-form-item label="操作人"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
const records = ref([]), virtualStocks = ref([]), warehouses = ref([])
const dialogVisible = ref(false), editing = ref({})
const maxTransfer = ref(9999)
const loadData = async () => { const { data } = await api.get('warehouse/v2p/'); records.value = (data.results || data) }
const loadVirtualStocks = async () => { const { data } = await api.get('warehouse/virtual/'); virtualStocks.value = (data.results || data).filter(v => v.status === 'transferable') }
const loadWarehouses = async () => { const { data } = await api.get('warehouse/warehouses/'); warehouses.value = data.results || data }
const onVirtualChange = (virtualId) => {
  const v = virtualStocks.value.find(x => x.id === virtualId)
  if (v) { editing.value.product_name = v.product_name; maxTransfer.value = Number(v.quantity) }
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const submit = async () => {
  await api.post('warehouse/v2p/', {
    virtual: editing.value.virtual,
    target_warehouse: editing.value.target_warehouse,
    transfer_quantity: editing.value.transfer_quantity,
    remark: editing.value.remark || '',
  })
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
  loadVirtualStocks()
}
onMounted(() => { loadData(); loadVirtualStocks(); loadWarehouses() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
