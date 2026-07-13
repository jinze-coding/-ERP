<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次列表</h2>
      <el-button type="primary" @click="openCreate">+ 新建批次</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="批次状态" clearable size="small" style="width:130px" @change="loadProjects">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="项目编号/名称" size="small" style="width:200px" @change="loadProjects" clearable />
    </div>

    <el-table :data="projects" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="项目编号" width="150" />
      <el-table-column prop="project_name" label="项目名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="contract.contract_no" label="关联合同" width="140">
        <template #default="{ row }">{{ row.contract?.contract_no || '-' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="批次状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="start_date" label="开始日期" width="110" />
      <el-table-column prop="end_date" label="结束日期" width="110" />
      <el-table-column prop="exceptions" label="异常" width="70">
        <template #default="{ row }">
          <el-badge :value="row.exceptions?.length || 0" :max="9" :hidden="!row.exceptions?.length" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="300" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="router.push(`/project/${row.id}/workbench`)">工作台</el-button>
          <el-button size="small" @click="openDetail(row)">详情</el-button>
          <el-button size="small" @click="openTimeline(row)">时间轴</el-button>
          <el-button size="small" type="warning" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑批次' : '新建批次'" width="560px">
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
        <el-form-item label="批次状态">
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

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="批次详情" width="600px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="项目编号">{{ detail.project_no }}</el-descriptions-item>
        <el-descriptions-item label="批次状态">
          <el-tag :type="statusTag[detail.status]">{{ statusMap[detail.status] }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="项目名称" :span="2">{{ detail.project_name }}</el-descriptions-item>
        <el-descriptions-item label="关联合同">{{ detail.contract?.contract_no || '-' }}</el-descriptions-item>
        <el-descriptions-item label="开始日期">{{ detail.start_date || '-' }}</el-descriptions-item>
        <el-descriptions-item label="结束日期">{{ detail.end_date || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detail.remark || '-' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ detail.created_at }}</el-descriptions-item>
      </el-descriptions>
      <el-divider>关联异常</el-divider>
      <el-table :data="detail.exceptions || []" stripe size="small">
        <el-table-column prop="exception_no" label="异常编号" width="130" />
        <el-table-column prop="exception_type" label="类型" width="100" />
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }"><el-tag size="small">{{ row.status }}</el-tag></template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const projects = ref([]), contracts = ref([])
const dialogVisible = ref(false), detailVisible = ref(false)
const editing = ref({}), detail = ref(null)
const filterStatus = ref(''), keyword = ref('')

const statusMap = { draft:'草稿', confirmed:'已确认', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', confirmed:'', in_progress:'primary', completed:'success', cancelled:'danger' }

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  let list = data.results || data
  if (filterStatus.value) list = list.filter(p => p.status === filterStatus.value)
  if (keyword.value) {
    const kw = keyword.value.toLowerCase()
    list = list.filter(p => (p.project_no||'').toLowerCase().includes(kw) || (p.project_name||'').toLowerCase().includes(kw))
  }
  projects.value = list
}
const loadContracts = async () => {
  const { data } = await api.get('contract/contracts/')
  contracts.value = data.results || data
}
const openCreate = () => { editing.value = { status: 'draft' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, contract: row.contract?.id }; dialogVisible.value = true }
const openDetail = async (row) => {
  const { data } = await api.get(`project/projects/${row.id}/`)
  detail.value = data; detailVisible.value = true
}
const openTimeline = (row) => { router.push(`/project/timeline/${row.id}`) }
const saveProject = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `project/projects/${id}/` : 'project/projects/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadProjects()
}
onMounted(() => { loadProjects(); loadContracts() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
