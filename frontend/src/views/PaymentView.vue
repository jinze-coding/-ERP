<template>
  <div class="payment-page">
    <div class="page-header">
      <h2>款项结算</h2>
    </div>

    <el-tabs>
      <el-tab-pane label="付款记录">
        <div style="margin-bottom:12px">
          <el-button type="primary" size="small" @click="openPaymentDialog()">+ 新建付款记录</el-button>
        </div>
        <el-table :data="payments" stripe border>
          <el-table-column prop="payment_no" label="付款单号" width="160" />
          <el-table-column prop="contract.contract_no" label="合同号" width="140" />
          <el-table-column prop="direction" label="方向" width="80">
            <template #default="{ row }">
              <el-tag :type="row.direction === 'pay' ? 'danger' : 'success'" size="small">
                {{ row.direction === 'pay' ? '付款' : '收款' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="应付金额" width="130">
            <template #default="{ row }">
              <span style="color:#E6A23C;font-weight:bold">¥ {{ Number(row.amount).toLocaleString() }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="paid_amount" label="已付金额" width="120">
            <template #default="{ row }">
              <span style="color:#67C23A">¥ {{ Number(row.paid_amount).toLocaleString() }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="remaining_amount" label="剩余" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="payment_method" label="付款方式" width="100" />
          <el-table-column prop="paid_at" label="付款时间" width="160" />
          <el-table-column label="操作" width="140">
            <template #default="{ row }">
              <el-button size="small" @click="openPaymentDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" @click="delPayment(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="结算单">
        <div style="margin-bottom:12px">
          <el-button type="primary" size="small" @click="openSettlementDialog()">+ 新建结算单</el-button>
        </div>
        <el-table :data="settlements" stripe border>
          <el-table-column prop="settlement_no" label="结算单号" width="160" />
          <el-table-column prop="contract.contract_no" label="合同号" width="140" />
          <el-table-column prop="contract_amount" label="合同金额" width="130">
            <template #default="{ row }">¥ {{ Number(row.contract_amount).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="paid_amount" label="已付金额" width="120">
            <template #default="{ row }">¥ {{ Number(row.paid_amount).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="final_amount" label="结算金额" width="130">
            <template #default="{ row }">
              <span style="color:#E6A23C;font-weight:bold">¥ {{ Number(row.final_amount).toLocaleString() }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="difference" label="差额" width="110">
            <template #default="{ row }">
              <span :style="{ color: Number(row.difference) >= 0 ? '#67C23A' : '#F56C6C' }">
                {{ Number(row.difference) >= 0 ? '+' : '' }}{{ Number(row.difference).toLocaleString() }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="140">
            <template #default="{ row }">
              <el-button size="small" @click="openSettlementDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" @click="delSettlement(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="paymentDialogVisible" :title="editingPayment.id ? '编辑付款记录' : '新建付款记录'" width="560px">
      <el-form :model="editingPayment" label-width="110px">
        <el-form-item label="付款单号"><el-input v-model="editingPayment.payment_no" :disabled="!!editingPayment.id" /></el-form-item>
        <el-form-item label="合同">
          <el-select v-model="editingPayment.contract" value-key="id" style="width:100%" filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="方向">
          <el-radio-group v-model="editingPayment.direction">
            <el-radio label="pay">付款</el-radio>
            <el-radio label="receive">收款</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="应付金额"><el-input-number v-model="editingPayment.amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="已付金额"><el-input-number v-model="editingPayment.paid_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="状态">
          <el-select v-model="editingPayment.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="付款方式">
          <el-select v-model="editingPayment.payment_method" style="width:100%" clearable>
            <el-option label="银行转账" value="bank" />
            <el-option label="现金" value="cash" />
            <el-option label="承兑汇票" value="draft" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="paymentDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="savePayment">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="settlementDialogVisible" :title="editingSettlement.id ? '编辑结算单' : '新建结算单'" width="560px">
      <el-form :model="editingSettlement" label-width="110px">
        <el-form-item label="结算单号"><el-input v-model="editingSettlement.settlement_no" :disabled="!!editingSettlement.id" /></el-form-item>
        <el-form-item label="合同">
          <el-select v-model="editingSettlement.contract" value-key="id" style="width:100%" filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="合同金额"><el-input-number v-model="editingSettlement.contract_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="已付金额"><el-input-number v-model="editingSettlement.paid_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="结算金额"><el-input-number v-model="editingSettlement.final_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="差额"><el-input-number v-model="editingSettlement.difference" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="状态">
          <el-select v-model="editingSettlement.status" style="width:100%">
            <el-option label="草稿" value="draft" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="已开票" value="invoiced" />
            <el-option label="已完成" value="completed" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="settlementDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveSettlement">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const payments = ref([]), settlements = ref([]), contracts = ref([])
const paymentDialogVisible = ref(false), settlementDialogVisible = ref(false)
const editingPayment = ref({}), editingSettlement = ref({})
const statusMap = { pending:'待付款', partial:'部分付款', paid:'已付款' }
const statusTag = { pending:'warning', partial:'info', paid:'success' }

const loadAll = async () => {
  const [p, s, c] = await Promise.all([
    api.get('payment/payments/').then(r => r.data.results || r.data),
    api.get('payment/settlements/').then(r => r.data.results || r.data),
    api.get('contract/contracts/').then(r => r.data.results || r.data),
  ])
  payments.value = p; settlements.value = s; contracts.value = c
}

const openPaymentDialog = (row) => {
  editingPayment.value = row ? { ...row, contract: row.contract?.id } : { payment_no: '', contract: null, direction: 'pay', amount: 0, paid_amount: 0, remaining_amount: 0, status: 'pending' }
  paymentDialogVisible.value = true
}
const openSettlementDialog = (row) => {
  editingSettlement.value = row ? { ...row, contract: row.contract?.id } : { settlement_no: '', contract: null, contract_amount: 0, paid_amount: 0, final_amount: 0, difference: 0, status: 'draft' }
  settlementDialogVisible.value = true
}

const savePayment = async () => {
  const id = editingPayment.value.id
  editingPayment.value.remaining_amount = Number(editingPayment.value.amount) - Number(editingPayment.value.paid_amount)
  const payload = { ...editingPayment.value }
  const method = id ? 'put' : 'post'
  const url = id ? `payment/payments/${id}/` : 'payment/payments/'
  await api[method](url, payload)
  paymentDialogVisible.value = false
  ElMessage.success('保存成功')
  loadAll()
}
const saveSettlement = async () => {
  const id = editingSettlement.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `payment/settlements/${id}/` : 'payment/settlements/'
  await api[method](url, editingSettlement.value)
  settlementDialogVisible.value = false
  ElMessage.success('保存成功')
  loadAll()
}
const delPayment = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`payment/payments/${id}/`).then(()=>{ ElMessage.success('已删除'); loadAll() }))
const delSettlement = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`payment/settlements/${id}/`).then(()=>{ ElMessage.success('已删除'); loadAll() })))

onMounted(loadAll)
</script>

<style scoped>
.payment-page { padding: 0 8px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
