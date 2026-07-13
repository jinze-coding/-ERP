<template>
  <div class="page-container">
    <div class="page-header">
      <h2>运输异常</h2>
      <el-button type="danger" @click="openDialog()">+ 上报异常</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterType" placeholder="类型" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="异常编号/描述" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <!-- 统计 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.high }}</div><div class="stat-label">严重异常</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.handling }}</div><div class="stat-label">处理中</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.resolved }}</div><div class="stat-label">已解决</div></div></el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="exception_no" label="异常编号" width="150" />
      <el-table-column prop="task.task_no" label="运输任务" width="140" />
      <el-table-column prop="exception_type" label="类型" width="110">
        <template #default="{ row }"><el-tag size="small">{{ typeMap[row.exception_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="severity" label="严重程度" width="90">
        <template #default="{ row }"><el-tag :type="severityTag[row.severity]" size="small">{{ severityMap[row.severity] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="description" label="异常描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="occurrence_time" label="发生时间" width="160" />
      <el-table-column prop="location" label="发生地点" width="130" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="handler" label="处理人" width="100" />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='reported' || row.status==='handling'" size="small" type="success" @click="doResolve(row)">处理</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑异常':'上报异常'" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="运输任务">
          <el-select v-model="editing.task" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="t in tasks" :key="t.id" :label="t.task_no" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常类型">
          <el-select v-model="editing.exception_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="严重程度">
          <el-select v-model="editing.severity" style="width:100%">
            <el-option v-for="(v,k) in severityMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常描述"><el-input v-model="editing.description" type="textarea" :rows="3" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="发生时间"><el-date-picker v-model="editing.occurrence_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="发生地点"><el-input v-model="editing.location" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="处理结果" v-if="editing.id"><el-input v-model="editing.resolution" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 处理弹窗 -->
    <el-dialog v-model="resolveDialogVisible" title="处理异常" width="480px">
      <el-form label-width="100px">
        <el-form-item label="异常编号">{{ resolveTarget?.exception_no }}</el-form-item>
        <el-form-item label="异常描述">{{ resolveTarget?.description }}</el-form-item>
        <el-form-item label="处理人"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item label="处理结果"><el-input v-model="resolveForm.resolution" type="textarea" :rows="3" placeholder="解决或关闭异常时必填" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resolveDialogVisible=false">取消</el-button>
        <el-button type="success" @click="submitResolve">解决</el-button>
        <el-button type="danger" @click="closeException">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), tasks = ref([])
const dialogVisible = ref(false), resolveDialogVisible = ref(false)
const editing = ref({}), resolveTarget = ref(null), resolveForm = ref({})
const filterType = ref(''), filterStatus = ref(''), keyword = ref('')
const typeMap = { accident:'交通事故', vehicle_breakdown:'车辆故障', cargo_damage:'货损', delay:'延误', route_change:'路线变更', weather:'天气原因', other:'其他' }
const severityMap = { low:'轻微', medium:'中等', high:'严重' }
const severityTag = { low:'info', medium:'warning', high:'danger' }
const statusMap = { reported:'已上报', handling:'处理中', resolved:'已解决', closed:'已关闭' }
const statusTag = { reported:'danger', handling:'warning', resolved:'success', closed:'info' }

const stats = computed(() => ({
  high: records.value.filter(r => r.severity === 'high').length,
  handling: records.value.filter(r => r.status === 'handling').length,
  resolved: records.value.filter(r => r.status === 'resolved').length,
}))

const loadData = async () => {
  const { data } = await api.get('logistics/exceptions/')
  let list = (data.results || data)
  if (filterType.value) list = list.filter(r => r.exception_type === filterType.value)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.exception_no||'').includes(keyword.value) || (r.description||'').includes(keyword.value))
  records.value = list
}
const loadTasks = async () => {
  const { data } = await api.get('logistics/tasks/')
  tasks.value = data.results || data
}
const openDialog = () => { editing.value = { status:'reported', severity:'medium' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, task: row.task?.id }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `logistics/exceptions/${id}/` : 'logistics/exceptions/'
  const payload = { ...editing.value }
  ;['id', 'exception_no', 'status', 'reporter', 'handler', 'resolved_at', 'created_at', 'updated_at'].forEach((key) => delete payload[key])
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doResolve = (row) => { resolveTarget.value = row; resolveForm.value = {}; resolveDialogVisible.value = true }
const submitResolve = async () => {
  await api.post(`logistics/exceptions/${resolveTarget.value.id}/handle/`, {
    status: 'resolved',
    resolution: resolveForm.value.resolution,
  })
  resolveDialogVisible.value = false
  ElMessage.success('已解决')
  loadData()
}
const closeException = async () => {
  await api.post(`logistics/exceptions/${resolveTarget.value.id}/handle/`, { status: 'closed', resolution: resolveForm.value.resolution })
  resolveDialogVisible.value = false
  ElMessage.success('已关闭')
  loadData()
}

onMounted(() => { loadData(); loadTasks() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.danger { background:#fef0f0; } .stat-card.warning { background:#fdf6ec; }
.stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
