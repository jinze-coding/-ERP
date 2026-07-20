<template>
  <div class="page-container">
    <div class="page-header"><h2>补充协议</h2><el-button type="primary" @click="openCreate">+ 新增协议</el-button></div>
    <el-table :data="agreements" stripe border row-key="id">
      <el-table-column prop="supplement_no" label="协议编号" width="160" />
      <el-table-column prop="contract_no" label="主合同号" width="150" />
      <el-table-column prop="supplement_type" label="类型" width="110"><template #default="{row}">{{ typeMap[row.supplement_type] }}</template></el-table-column>
      <el-table-column prop="title" label="协议标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="sign_date" label="签订日期" width="120" />
      <el-table-column prop="status" label="状态" width="100"><template #default="{row}"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template></el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='draft'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button v-if="row.status==='draft'" size="small" type="success" @click="activate(row)">生效</el-button>
          <el-button v-if="row.status!=='cancelled'" size="small" type="danger" @click="cancel(row)">作废</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑补充协议' : '新增补充协议'" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="协议编号"><el-input v-model="editing.supplement_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="主合同"><el-select v-model="editing.contract" filterable style="width:100%"><el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" /></el-select></el-form-item>
        <el-form-item label="协议类型"><el-select v-model="editing.supplement_type" style="width:100%"><el-option v-for="(label,key) in typeMap" :key="key" :label="label" :value="key" /></el-select></el-form-item>
        <el-form-item label="协议标题"><el-input v-model="editing.title" /></el-form-item>
        <el-form-item label="签订日期"><el-date-picker v-model="editing.sign_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="协议内容"><el-input v-model="editing.content" type="textarea" :rows="5" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="save">保存草稿</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'

const agreements = ref([]), contracts = ref([]), dialogVisible = ref(false), editing = ref({})
const typeMap = { price:'价格调整', quantity:'数量变更', term:'条款变更', other:'其他' }
const statusMap = { draft:'草稿', approved:'已生效', cancelled:'已作废' }
const statusTag = { draft:'info', approved:'success', cancelled:'danger' }
const loadAgreements = async () => { const {data} = await api.get('contract/agreements/'); agreements.value = data.results || data }
const loadContracts = async () => { const {data} = await api.get('contract/contracts/', {params:{page_size:200}}); contracts.value = data.results || data }
const openCreate = () => { editing.value = { supplement_type:'other' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, contract: row.contract }; dialogVisible.value = true }
const save = async () => {
  const payload = { contract:editing.value.contract, supplement_no:editing.value.supplement_no, supplement_type:editing.value.supplement_type, title:editing.value.title, content:editing.value.content, sign_date:editing.value.sign_date }
  if (editing.value.id) await api.patch(`contract/agreements/${editing.value.id}/`, payload)
  else await api.post('contract/agreements/', payload)
  dialogVisible.value=false; ElMessage.success('协议草稿已保存'); loadAgreements()
}
const activate = async (row) => { await api.post(`contract/agreements/${row.id}/activate/`); ElMessage.success('补充协议已生效'); loadAgreements() }
const cancel = async (row) => { await ElMessageBox.confirm('确认作废该补充协议？','作废确认',{type:'warning'}); await api.post(`contract/agreements/${row.id}/cancel/`); ElMessage.success('补充协议已作废'); loadAgreements() }
onMounted(() => { loadAgreements(); loadContracts() })
</script>

<style scoped>
.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}.page-header h2{margin:0}
</style>
