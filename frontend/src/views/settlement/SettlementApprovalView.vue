<template>
  <div class="page-container">
    <div class="page-header">
      <h2>结算审批</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      汇总所有待审批的结算单（采购结算、销售结算），支持批量审批。
    </el-alert>

    <el-tabs>
      <el-tab-pane label="待审批">
        <el-table :data="pendingList" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="settlement_no" label="单号" width="150" />
          <el-table-column prop="settlement_type" label="类型" width="100">
            <template #default="{ row }"><el-tag size="small">{{ row.settlement_type === 'purchase' ? '采购结算' : '销售结算' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="130" align="right">
            <template #default="{ row }"><b style="color:#E6A23C">¥{{ Number(row.final_amount||0).toLocaleString() }}</b></template>
          </el-table-column>
          <el-table-column prop="supplier_name" label="对方" min-width="150" />
          <el-table-column prop="created_at" label="申请时间" width="160" />
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{ row }">
              <el-button size="small" type="success" @click="doApprove(row)">通过</el-button>
              <el-button size="small" type="danger" @click="doReject(row)">驳回</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="已审批">
        <el-table :data="approvedList" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="settlement_no" label="单号" width="150" />
          <el-table-column prop="settlement_type" label="类型" width="100">
            <template #default="{ row }"><el-tag size="small">{{ row.settlement_type === 'purchase' ? '采购结算' : '销售结算' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="130" align="right">
            <template #default="{ row }">¥{{ Number(row.final_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="approver" label="审批人" width="100" />
          <el-table-column prop="approved_at" label="审批时间" width="160" />
          <el-table-column prop="approval_remark" label="备注" min-width="150" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const pendingList = ref([])
const approvedList = ref([])

const loadAll = async () => {
  const [p, s] = await Promise.all([
    api.get('settlement/purchase/'),
    api.get('settlement/sales/'),
  ])
  const purchases = (p.data.results || p.data).map(r => ({ ...r, settlement_type: 'purchase' }))
  const sales = (s.data.results || s.data).map(r => ({ ...r, settlement_type: 'sales' }))
  const all = [...purchases, ...sales]
  pendingList.value = all.filter(r => r.status === 'pending')
  approvedList.value = all.filter(r => ['in_effect', 'approved', 'rejected'].includes(r.status))
}

const doApprove = async (row) => {
  const endpoint = row.settlement_type === 'purchase' ? 'purchase' : 'sales'
  await api.post(`settlement/${endpoint}/${row.id}/approve/`)
  ElMessage.success('已批准')
  loadAll()
}

const doReject = async (row) => {
  const endpoint = row.settlement_type === 'purchase' ? 'purchase' : 'sales'
  const { value: reason } = await ElMessageBox.prompt('请填写驳回原因', '驳回结算', {
    confirmButtonText: '确认驳回', cancelButtonText: '取消', inputType: 'textarea',
    inputValidator: (value) => Boolean(value?.trim()) || '驳回原因不能为空',
  })
  await api.post(`settlement/${endpoint}/${row.id}/reject/`, { reason })
  ElMessage.success('已驳回')
  loadAll()
}

onMounted(loadAll)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
