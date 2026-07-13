<template>
  <div class="page-container">
    <div class="page-header">
      <h2>派车任务</h2>
      <el-button type="primary" @click="openDialog()">+ 新建任务</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:140px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="任务编号/车牌号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="task_no" label="任务编号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="driver.name" label="主驾司机" width="100" />
      <el-table-column prop="escort.name" label="押运员" width="100" />
      <el-table-column prop="origin_site.name" label="发货站点" min-width="120" />
      <el-table-column prop="destination_site.name" label="目的站点" min-width="120" />
      <el-table-column prop="cargo_weight" label="载重(吨)" width="100" align="right" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="depart_at" label="发车时间" width="160" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='created'" size="small" type="primary" @click="doAction(row,'loading')">装货</el-button>
          <el-button v-if="row.status==='loaded'" size="small" type="primary" @click="doAction(row,'in_transit')">发车</el-button>
          <el-button v-if="row.status==='in_transit'" size="small" type="success" @click="doAction(row,'arrived')">到站</el-button>
          <el-button v-if="row.status==='arrived'" size="small" type="warning" @click="doAction(row,'completed')">完成</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑任务':'新建任务'" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="任务编号"><el-input v-model="editing.task_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="车辆">
          <el-select v-model="editing.vehicle" value-key="id" style="width:100%" filterable>
            <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="主驾司机">
          <el-select v-model="editing.driver" value-key="id" style="width:100%" filterable>
            <el-option v-for="d in drivers" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="押运员">
          <el-select v-model="editing.escort" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="e in escorts" :key="e.id" :label="e.name" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="发货站点">
          <el-select v-model="editing.origin_site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="目的站点">
          <el-select v-model="editing.destination_site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="载重(吨)"><el-input-number v-model="editing.cargo_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="数量"><el-input-number v-model="editing.cargo_quantity" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([]), vehicles = ref([]), drivers = ref([]), escorts = ref([]), sites = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterStatus = ref(''), keyword = ref('')
const statusMap = { created:'已创建', loading:'装货中', loaded:'已装货', in_transit:'运输中', arrived:'已到达', unloading:'卸货中', unloaded:'已卸货', completed:'已完成', cancelled:'已取消' }
const statusTag = { created:'info', loading:'', loaded:'warning', in_transit:'primary', arrived:'success', unloading:'warning', unloaded:'success', completed:'success', cancelled:'danger' }
const nextStatus = { created:'loading', loading:'loaded', loaded:'in_transit', in_transit:'arrived', arrived:'completed' }

const loadData = async () => {
  const { data } = await api.get('logistics/tasks/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.task_no||'').includes(keyword.value) || (r.vehicle?.plate_no||'').includes(keyword.value))
  records.value = list
}
const loadRefs = async () => {
  const [p, v, d, e, s] = await Promise.all([
    api.get('project/projects/').catch(() => ({ data:[] })),
    api.get('partner/vehicles/').catch(() => ({ data:[] })),
    api.get('partner/drivers/').catch(() => ({ data:[] })),
    api.get('partner/escorts/').catch(() => ({ data:[] })),
    api.get('partner/sites/').catch(() => ({ data:[] })),
  ])
  projects.value = p.data.results || p.data
  vehicles.value = v.data.results || v.data
  drivers.value = d.data.results || d.data
  escorts.value = e.data.results || e.data
  sites.value = s.data.results || s.data
}
const openDialog = () => { editing.value = { status:'created' }; dialogVisible.value = true }
const openEdit = (row) => {
  editing.value = { ...row, vehicle: row.vehicle?.id, driver: row.driver?.id, escort: row.escort?.id, origin_site: row.origin_site?.id, destination_site: row.destination_site?.id, project: row.project?.id }
  dialogVisible.value = true
}
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `logistics/tasks/${id}/` : 'logistics/tasks/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doAction = async (row, action) => {
  const updates = { status: nextStatus[row.status] }
  if (action === 'loading') updates.loading_start_at = new Date().toISOString()
  if (action === 'in_transit') updates.depart_at = new Date().toISOString()
  if (action === 'arrived') updates.arrive_at = new Date().toISOString()
  if (action === 'completed') updates.completed_at = new Date().toISOString()
  await api.patch(`logistics/tasks/${row.id}/`, updates)
  ElMessage.success(`已更新为：${statusMap[nextStatus[row.status]]}`)
  loadData()
}

onMounted(() => { loadData(); loadRefs() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
