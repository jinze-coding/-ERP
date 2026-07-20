<template>
  <div class="page-container">
    <div class="page-header">
      <h2>到站通知</h2>
      <el-button type="primary" @click="openDialog()">+ 新增通知</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="通知单号/到站" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="notice_no" label="通知单号" width="150" />
      <el-table-column prop="task_no" label="运输任务" width="140" />
      <el-table-column prop="destination_site_name" label="到站" min-width="120" />
      <el-table-column prop="estimated_arrival" label="预计到达" width="160" />
      <el-table-column prop="actual_arrival" label="实际到达" width="160" />
      <el-table-column prop="cargo_weight" label="货物重量(吨)" width="110" align="right" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="receiver_confirmed" label="收货方已确认" width="120">
        <template #default="{ row }"><el-tag :type="row.receiver_confirmed?'success':'info'" size="small">{{ row.receiver_confirmed?'是':'否' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending'" size="small" type="primary" @click="doNotify(row)">发送通知</el-button>
          <el-button v-if="row.status==='notified'" size="small" type="success" @click="doConfirm(row)">确认到站</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑到站通知':'新增到站通知'" :dirty="drawerDirty" :show-draft="false" submit-text="保存通知" @submit="submit" @cancel="drawerDirty=false">
      <el-form :model="editing" label-width="120px">
        <el-form-item label="运输任务">
          <el-select v-model="editing.task" value-key="id" style="width:100%" filterable :disabled="Boolean(editing.id)">
            <el-option v-for="t in tasks" :key="t.id" :label="t.task_no" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="到站">
          <el-select v-model="editing.destination_site" value-key="id" style="width:100%" :disabled="Boolean(editing.id)">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="预计到达"><el-date-picker v-model="editing.estimated_arrival" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item>
        <el-form-item label="货物重量(吨)"><el-input-number v-model="editing.cargo_weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="收货方联系方式"><el-input v-model="editing.receiver_contact" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const records = ref([]), tasks = ref([]), sites = ref([])
const dialogVisible = ref(false), editing = ref({})
const drawerDirty = ref(false)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { pending:'待通知', notified:'已通知', confirmed:'已确认', cancelled:'已取消' }
const statusTag = { pending:'info', notified:'warning', confirmed:'success', cancelled:'danger' }

const loadData = async () => {
  const { data } = await api.get('handling/arrival-notices/', {
    params: {
      ...transportContextParams(route.query),
      status: filterStatus.value || undefined,
      search: keyword.value?.trim() || undefined,
      page_size: 200,
    },
  })
  records.value = data.results || data
}
const loadTasks = async () => {
  const context = transportContextParams(route.query)
  if (context.task) {
    const { data } = await api.get(`logistics/tasks/${context.task}/`)
    tasks.value = [data]
    return
  }
  const { data } = await api.get('logistics/tasks/', {
    params: { ...context, page_size: 200 },
  })
  tasks.value = data.results || data
}
const loadSites = async () => {
  const { data } = await api.get('partner/sites/')
  sites.value = data.results || data
}
const openDialog = () => { editing.value = {}; drawerDirty.value = true; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, task: row.task?.id || row.task, destination_site: row.destination_site?.id || row.destination_site }; drawerDirty.value = true; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'patch' : 'post'
  const url = id ? `handling/arrival-notices/${id}/` : 'handling/arrival-notices/'
  const payload = {
    estimated_arrival: editing.value.estimated_arrival || null,
    cargo_weight: editing.value.cargo_weight ?? null,
    receiver_contact: editing.value.receiver_contact || '',
    remark: editing.value.remark || '',
  }
  if (!id) {
    payload.task = editing.value.task
    payload.destination_site = editing.value.destination_site
  }
  await api[method](url, payload)
  drawerDirty.value = false
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doNotify = async (row) => {
  await api.post(`handling/arrival-notices/${row.id}/notify/`)
  ElMessage.success('已发送通知')
  loadData()
}
const doConfirm = async (row) => {
  await api.post(`handling/arrival-notices/${row.id}/confirm-arrival/`)
  ElMessage.success('已确认到站')
  loadData()
}

onMounted(() => { loadData(); loadTasks(); loadSites() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  () => { loadData(); loadTasks() },
)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
