<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次管理</h2>
      <el-button type="primary" @click="openDialog()">+ 新建项目</el-button>
    </div>

    <el-table :data="projects" stripe border style="margin-top:12px">
      <el-table-column prop="project_no" label="项目编号" width="160" />
      <el-table-column prop="project_name" label="项目名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="contract.contract_no" label="关联合同" width="140">
        <template #default="{ row }">{{ row.contract?.contract_no || '-' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="start_date" label="开始日期" width="120" />
      <el-table-column prop="end_date" label="结束日期" width="120" />
      <el-table-column prop="created_at" label="创建时间" width="160" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delProject(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑项目' : '新建项目'" width="520px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="项目编号"><el-input v-model="editing.project_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="项目名称"><el-input v-model="editing.project_name" /></el-form-item>
        <el-form-item label="关联合同">
          <el-select v-model="editing.contract" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="开始日期"><el-date-picker v-model="editing.start_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="结束日期"><el-date-picker v-model="editing.end_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="状态">
          <el-select v-model="editing.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveProject">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const projects = ref([]), contracts = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const statusMap = { draft:'草稿', confirmed:'已确认', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', confirmed:'', in_progress:'primary', completed:'success', cancelled:'danger' }

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadContracts = async () => {
  const { data } = await api.get('contract/contracts/')
  contracts.value = data.results || data
}

const openDialog = (row) => {
  editing.value = row ? { ...row, contract: row.contract?.id } : { project_no: '', project_name: '', contract: null, status: 'draft', start_date: null, end_date: null, remark: '' }
  dialogVisible.value = true
}

const saveProject = async () => {
  const id = editing.value.id
  const payload = { ...editing.value }
  const method = id ? 'put' : 'post'
  const url = id ? `project/projects/${id}/` : 'project/projects/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadProjects()
}

const delProject = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`project/projects/${id}/`).then(() => { ElMessage.success('已删除'); loadProjects() }))

onMounted(() => { loadProjects(); loadContracts() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
