<template>
  <div class="page-container">
    <div class="page-header">
      <h2>补充协议</h2>
      <el-button type="primary" @click="dialogVisible=true">+ 新增协议</el-button>
    </div>

    <el-table :data="agreements" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="agreement_no" label="协议编号" width="150" />
      <el-table-column prop="contract.contract_no" label="主合同号" width="140" />
      <el-table-column prop="title" label="协议标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="amount_change" label="金额变更" width="120">
        <template #default="{ row }">
          <span :style="{ color: Number(row.amount_change) >= 0 ? '#67C23A' : '#F56C6C', fontWeight: 'bold' }">
            {{ Number(row.amount_change) >= 0 ? '+' : '' }}{{ Number(row.amount_change).toLocaleString() }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="sign_date" label="签订日期" width="110" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="160" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delAgreement(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑协议' : '新增补充协议'" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="协议编号"><el-input v-model="editing.agreement_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="主合同">
          <el-select v-model="editing.contract" value-key="id" style="width:100%" filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="协议标题"><el-input v-model="editing.title" /></el-form-item>
        <el-form-item label="金额变更"><el-input-number v-model="editing.amount_change" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="签订日期"><el-date-picker v-model="editing.sign_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="协议内容"><el-input v-model="editing.content" type="textarea" :rows="4" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editing.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveAgreement">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const agreements = ref([]), contracts = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const statusMap = { draft: '草稿', approved: '已生效', cancelled: '已作废' }
const statusTag = { draft: 'info', approved: 'success', cancelled: 'danger' }

const loadAgreements = async () => {
  const { data } = await api.get('contract/agreements/')
  agreements.value = data.results || data
}
const loadContracts = async () => {
  const { data } = await api.get('contract/contracts/')
  contracts.value = data.results || data
}
const openEdit = (row) => { editing.value = { ...row, contract: row.contract?.id }; dialogVisible.value = true }
const saveAgreement = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `contract/agreements/${id}/` : 'contract/agreements/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadAgreements()
}
const delAgreement = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`contract/agreements/${id}/`).then(() => { ElMessage.success('已删除'); loadAgreements() }))

onMounted(() => { loadAgreements(); loadContracts() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
