<template>
  <div class="page-container">
    <div class="page-header">
      <h2>税额调整</h2>
      <el-button type="primary" @click="openDialog()">+ 新增调整</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterType" placeholder="调整类型" clearable size="small" style="width:120px" @change="loadData">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="adjustment_no" label="调整单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="tax_type" label="税种" width="120" />
      <el-table-column prop="adjustment_type" label="调整类型" width="100">
        <template #default="{ row }"><el-tag :type="typeTag[row.adjustment_type]">{{ typeMap[row.adjustment_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="税率变化" width="180">
        <template #default="{ row }">
          <span>{{ row.original_tax_rate }}% → {{ row.new_tax_rate }}%</span>
        </template>
      </el-table-column>
      <el-table-column prop="taxable_amount" label="计税金额" width="130" align="right">
        <template #default="{ row }">¥{{ Number(row.taxable_amount||0).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column prop="tax_difference" label="税额差额" width="120" align="right">
        <template #default="{ row }">
          <b :style="{ color: Number(row.tax_difference) > 0 ? '#F56C6C' : '#67C23A' }">
            {{ Number(row.tax_difference) > 0 ? '+' : '' }}¥{{ Number(row.tax_difference||0).toLocaleString() }}
          </b>
        </template>
      </el-table-column>
      <el-table-column prop="reason" label="调整原因" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'新增税额调整'" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="税种"><el-input v-model="editing.tax_type" /></el-form-item>
        <el-form-item label="调整类型">
          <el-select v-model="editing.adjustment_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="8"><el-form-item label="原税率(%)"><el-input-number v-model="editing.original_tax_rate" :min="0" :precision="4" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="新税率(%)"><el-input-number v-model="editing.new_tax_rate" :min="0" :precision="4" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="计税金额"><el-input-number v-model="editing.taxable_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="税额差额"><el-input-number v-model="editing.tax_difference" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="调整原因"><el-input v-model="editing.reason" type="textarea" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterType = ref('')
const typeMap = { increase:'增税', reduction:'减税', refund:'退税' }
const typeTag = { increase:'danger', reduction:'success', refund:'warning' }

const loadData = async () => {
  const { data } = await api.get('settlement/tax/')
  let list = (data.results || data)
  if (filterType.value) list = list.filter(r => r.adjustment_type === filterType.value)
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id }; dialogVisible.value = true }
const submitForm = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `settlement/tax/${id}/` : 'settlement/tax/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}

onMounted(() => { loadData(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
