<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次异常</h2>
      <el-button type="primary" @click="openCreate">+ 上报异常</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterType" placeholder="异常类型" clearable size="small" style="width:130px" @change="loadExceptions">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="filterSeverity" placeholder="严重程度" clearable size="small" style="width:120px" @change="loadExceptions">
        <el-option label="轻微" value="low" />
        <el-option label="中等" value="medium" />
        <el-option label="严重" value="high" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="处理状态" clearable size="small" style="width:130px" @change="loadExceptions">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
    </div>

    <el-table :data="exceptions" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="exception_no" label="异常编号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130">
        <template #default="{ row }">{{ row.project?.project_no }}</template>
      </el-table-column>
      <el-table-column prop="exception_type" label="类型" width="110">
        <template #default="{ row }">
          <el-tag size="small">{{ typeMap[row.exception_type] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="异常描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="severity" label="严重程度" width="90">
        <template #default="{ row }">
          <el-tag :type="severityTag[row.severity]" size="small">{{ severityMap[row.severity] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="处理状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="handler" label="处理人" width="100" />
      <el-table-column prop="created_at" label="上报时间" width="160" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="warning" @click="openHandle(row)">处理</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delException(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建/编辑异常 -->
    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑异常' : '上报异常'" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="异常编号"><el-input v-model="editing.exception_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常类型">
          <el-select v-model="editing.exception_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="严重程度">
          <el-select v-model="editing.severity" style="width:100%">
            <el-option label="轻微" value="low" />
            <el-option label="中等" value="medium" />
            <el-option label="严重" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常描述"><el-input v-model="editing.description" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveException">保存</el-button>
      </template>
    </el-dialog>

    <!-- 处理异常 -->
    <el-dialog v-model="handleVisible" title="处理异常" width="480px">
      <el-form :model="handleForm" label-width="100px">
        <el-form-item label="处理人"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item label="处理状态">
          <el-select v-model="handleForm.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="处理结果"><el-input v-model="handleForm.resolution" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="handleVisible=false">取消</el-button>
        <el-button type="primary" @click="submitHandle">提交处理</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const exceptions = ref([]), projects = ref([])
const dialogVisible = ref(false), handleVisible = ref(false)
const editing = ref({}), handleForm = ref({})
const filterType = ref(''), filterSeverity = ref(''), filterStatus = ref('')

const typeMap = { quality:'质量问题', transport:'运输异常', weighing:'过磅异常', document:'单证异常', damage:'货损异常', delay:'延迟异常', other:'其他' }
const typeTag = { quality:'danger', transport:'warning', weighing:'warning', document:'', damage:'danger', delay:'warning', other:'info' }
const severityMap = { low:'轻微', medium:'中等', high:'严重' }
const severityTag = { low:'info', medium:'warning', high:'danger' }
const statusMap = { reported:'已上报', handling:'处理中', resolved:'已解决', closed:'已关闭' }
const statusTag = { reported:'warning', handling:'', resolved:'success', closed:'info' }

const loadExceptions = async () => {
  const params = new URLSearchParams()
  if (filterType.value) params.append('exception_type', filterType.value)
  if (filterSeverity.value) params.append('severity', filterSeverity.value)
  if (filterStatus.value) params.append('status', filterStatus.value)
  const url = 'project/exceptions/' + (params.toString() ? '?' + params.toString() : '')
  const { data } = await api.get(url)
  exceptions.value = data.results || data
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openCreate = () => { editing.value = { exception_no: '', exception_type: 'transport', severity: 'medium', description: '', status: 'reported' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, project: row.project?.id }; dialogVisible.value = true }
const openHandle = (row) => { handleForm.value = { ...row, project: row.project?.id, status: row.status }; handleVisible.value = true }
const saveException = async () => {
  const id = editing.value.id
  const payload = { ...editing.value }
  ;['id', 'status', 'handler', 'handled_at', 'created_at'].forEach((key) => delete payload[key])
  const method = id ? 'put' : 'post'
  const url = id ? `project/exceptions/${id}/` : 'project/exceptions/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadExceptions()
}
const submitHandle = async () => {
  const id = handleForm.value.id
  await api.post(`project/exceptions/${id}/handle/`, { status: handleForm.value.status, resolution: handleForm.value.resolution })
  handleVisible.value = false
  ElMessage.success('处理完成')
  loadExceptions()
}
const delException = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(() => api.delete(`project/exceptions/${id}/`).then(()=>{ElMessage.success('已删除');loadExceptions()}))

onMounted(() => { loadExceptions(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
