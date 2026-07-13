<template>
  <div class="warehouse-page">
    <div class="page-header">
      <h2>仓单管理</h2>
      <el-button type="primary" @click="openDialog()">+ 新建仓单</el-button>
    </div>

    <el-table :data="receipts" stripe border style="margin-top:12px">
      <el-table-column prop="receipt_no" label="仓单号" width="150" />
      <el-table-column prop="warehouse" label="仓库" width="160" />
      <el-table-column prop="warehouse_location" label="库位" width="100" />
      <el-table-column prop="supplier.name" label="供货方" width="160">
        <template #default="{ row }">{{ row.supplier?.name }}</template>
      </el-table-column>
      <el-table-column prop="customer.name" label="收货方" width="160">
        <template #default="{ row }">{{ row.customer?.name }}</template>
      </el-table-column>
      <el-table-column prop="product.name" label="产品" width="160">
        <template #default="{ row }">{{ row.product?.name }}</template>
      </el-table-column>
      <el-table-column prop="quantity" label="数量" width="90" />
      <el-table-column prop="weight" label="重量(吨)" width="100" />
      <el-table-column prop="has_certificate" label="证书" width="70">
        <template #default="{ row }">
          <el-tag v-if="row.has_certificate" type="success" size="small">有</el-tag>
          <span v-else style="color:#999">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="storage_date" label="入库日期" width="120" />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delReceipt(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 仓单弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑仓单' : '新建仓单'" width="640px">
      <el-form :model="editing" label-width="110px">
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="仓单号"><el-input v-model="editing.receipt_no" :disabled="!!editing.id" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="合同号"><el-input v-model="editing.contract_no" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="仓库"><el-input v-model="editing.warehouse" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="库位"><el-input v-model="editing.warehouse_location" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="供货方">
          <el-select v-model="editing.supplier" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in partners" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="收货方">
          <el-select v-model="editing.customer" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in partners" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="产品">
          <el-select v-model="editing.product" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in products" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="数量"><el-input-number v-model="editing.quantity" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="重量(吨)"><el-input-number v-model="editing.weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="有证书">
          <el-switch v-model="editing.has_certificate" />
          <el-input v-if="editing.has_certificate" v-model="editing.certificate_no" placeholder="证书编号" style="margin-left:16px;width:200px" />
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="状态">
            <el-select v-model="editing.status" style="width:100%">
              <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="入库日期"><el-date-picker v-model="editing.storage_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveReceipt">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const receipts = ref([]), partners = ref([]), products = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const statusMap = { pending:'待入库', warehoused:'已入库', reserved:'已预占', out:'已出库' }
const statusTag = { pending:'warning', warehoused:'success', reserved:'info', out:'danger' }

const loadAll = async () => {
  const [r, p, pr] = await Promise.all([
    api.get('warehouse/receipts/').then(r => r.data.results || r.data),
    api.get('partner/partners/').then(r => r.data.results || r.data),
    axios.get('/api/common/products/').then(r => r.data.results || r.data),
  ])
  receipts.value = r; partners.value = p; products.value = pr
}

const openDialog = (row) => {
  editing.value = row ? {
    ...row,
    supplier: row.supplier?.id,
    customer: row.customer?.id,
    product: row.product?.id,
  } : { receipt_no: '', contract_no: '', warehouse: '', warehouse_location: '', supplier: null, customer: null, product: null, quantity: 0, weight: null, has_certificate: false, certificate_no: '', status: 'pending', storage_date: null }
  dialogVisible.value = true
}

const saveReceipt = async () => {
  const id = editing.value.id
  const payload = { ...editing.value }
  const method = id ? 'put' : 'post'
  const url = id ? `warehouse/receipts/${id}/` : 'warehouse/receipts/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadAll()
}

const delReceipt = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`warehouse/receipts/${id}/`).then(()=>{ ElMessage.success('已删除'); loadAll() }))

onMounted(loadAll)
</script>

<style scoped>
.warehouse-page { padding: 0 8px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
