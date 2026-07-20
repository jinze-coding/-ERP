<template>
  <div class="page-container">
    <div class="page-header"><h2>应收应付报表</h2></div>
    <el-tabs>
      <el-tab-pane label="应收（客户欠我们）">
        <el-table :data="receivables" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="counterparty_name" label="客户" min-width="150" />
          <el-table-column prop="contract_amount" label="合同金额(元)" width="140" align="right" />
          <el-table-column prop="paid_amount" label="已收金额(元)" width="140" align="right"><template #default="{row}"><span style="color:#67C23A">+{{ row.paid_amount }}</span></template></el-table-column>
          <el-table-column prop="pending_amount" label="应收余额(元)" width="140" align="right"><template #default="{row}"><b style="color:#F56C6C">{{ row.pending_amount }}</b></template></el-table-column>
          <el-table-column prop="due_date" label="到期日" width="120" />
          <el-table-column prop="overdue_days" label="逾期天数" width="100" align="center"><template #default="{row}"><el-tag :type="Number(row.overdue_days)>0?'danger':'success'" size="small">{{ row.overdue_days }}天</el-tag></template></el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="应付（我们欠供应商）">
        <el-table :data="payables" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="counterparty_name" label="供应商" min-width="150" />
          <el-table-column prop="contract_amount" label="合同金额(元)" width="140" align="right" />
          <el-table-column prop="paid_amount" label="已付金额(元)" width="140" align="right"><template #default="{row}"><span style="color:#67C23A">+{{ row.paid_amount }}</span></template></el-table-column>
          <el-table-column prop="pending_amount" label="应付余额(元)" width="140" align="right"><template #default="{row}"><b style="color:#E6A23C">{{ row.pending_amount }}</b></template></el-table-column>
          <el-table-column prop="due_date" label="到期日" width="120" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const receivables = ref([]), payables = ref([])
const loadReceivable = async () => {
  try {
    receivables.value = await fetchAllPages(api, 'report/receivable/receivable/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '应收报表加载失败。'))
  }
}
const loadPayable = async () => {
  try {
    payables.value = await fetchAllPages(api, 'report/receivable/payable/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '应付报表加载失败。'))
  }
}
onMounted(() => { loadReceivable(); loadPayable() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
