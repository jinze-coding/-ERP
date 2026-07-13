<template>
  <div class="page-container">
    <div class="page-header">
      <h2>采购合同</h2>
      <el-button type="primary" @click="openCreate">+ 新建采购合同</el-button>
    </div>

    <!-- 筛选 -->
    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="执行状态" clearable size="small" style="width:130px" @change="loadContracts">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="搜索合同号/标题" size="small" style="width:200px" @change="loadContracts" clearable />
    </div>

    <el-table :data="contracts" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="contract_no" label="合同号" width="150" sortable />
      <el-table-column prop="title" label="合同标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="supplier.name" label="供应商" width="160" />
      <el-table-column prop="total_amount" label="合同金额" width="130" sortable>
        <template #default="{ row }">
          <span style="color:#E6A23C;font-weight:bold">¥{{ Number(row.total_amount||0).toLocaleString() }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="sign_date" label="签约日期" width="110" />
      <el-table-column prop="approval_status" label="审批状态" width="100">
        <template #default="{ row }">
          <el-tag :type="approvalTag[row.approval_status]">{{ approvalMap[row.approval_status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="执行状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDetail(row)">详情</el-button>
          <el-button size="small" type="warning" @click="openEdit(row)" v-if="row.approval_status==='pending'">编辑</el-button>
          <el-button size="small" type="danger" @click="delContract(row.id)" v-if="row.approval_status==='pending'">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <ContractForm v-model="formVisible" :contract-id="editingId" :readonly="readonly" contract-type="purchase" @saved="loadContracts" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import ContractForm from './ContractForm.vue'

const contracts = ref([])
const formVisible = ref(false)
const editingId = ref(null)
const readonly = ref(false)
const filterStatus = ref('')
const keyword = ref('')

const statusMap = { draft:'草稿', pending:'待审核', approved:'审核通过', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', approved:'success', in_progress:'primary', completed:'success', cancelled:'danger' }
const approvalMap = { pending:'待审批', approved:'已审批', rejected:'已驳回' }
const approvalTag = { pending:'warning', approved:'success', rejected:'danger' }

const loadContracts = async () => {
  let url = 'contract/contracts/?contract_type=purchase'
  if (filterStatus.value) url += `&status=${filterStatus.value}`
  if (keyword.value) url += `&search=${keyword.value}`
  const { data } = await api.get(url)
  let list = data.results || data
  if (keyword.value) {
    const kw = keyword.value.toLowerCase()
    list = list.filter(c => (c.contract_no||'').toLowerCase().includes(kw) || (c.title||'').toLowerCase().includes(kw))
  }
  contracts.value = list
}

const openCreate = () => { editingId.value = null; readonly.value = false; formVisible.value = true }
const openEdit = (row) => { editingId.value = row.id; readonly.value = false; formVisible.value = true }
const openDetail = (row) => { editingId.value = row.id; readonly.value = true; formVisible.value = true }
const delContract = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`contract/contracts/${id}/`).then(() => { ElMessage.success('已删除'); loadContracts() }))

onMounted(loadContracts)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
