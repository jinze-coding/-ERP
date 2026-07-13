<template>
  <div class="logistics-page">
    <div class="page-header">
      <h2>物流调度</h2>
      <el-button type="primary" @click="openDialog()">+ 新建运输任务</el-button>
    </div>

    <!-- 状态筛选 -->
    <el-radio-group v-model="filterStatus" style="margin-bottom:12px" @change="loadTasks">
      <el-radio-button label="">全部</el-radio-button>
      <el-radio-button v-for="(v,k) in statusMap" :key="k" :label="k">{{ v }}</el-radio-button>
    </el-radio-group>

    <el-table :data="tasks" stripe border style="margin-top:8px" row-key="id">
      <el-table-column prop="task_no" label="任务编号" width="150" />
      <el-table-column prop="contract.contract_no" label="合同号" width="140" />
      <el-table-column prop="origin_site.name" label="发货地" width="130">
        <template #default="{ row }">{{ row.origin_site?.name }}</template>
      </el-table-column>
      <el-table-column label="目的地" width="130">
        <template #default="{ row }">{{ row.destination_site?.name }}</template>
      </el-table-column>
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="120" />
      <el-table-column prop="driver.name" label="司机" width="100" />
      <el-table-column prop="cargo_description" label="货物" min-width="150" show-overflow-tooltip />
      <el-table-column prop="cargo_weight" label="重量(吨)" width="100" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusColor[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='created'" size="small" type="warning" @click="updateStatus(row,'loading')">开始装货</el-button>
          <el-button v-if="row.status==='loading'" size="small" type="warning" @click="updateStatus(row,'loaded')">装货完成</el-button>
          <el-button v-if="row.status==='loaded'" size="small" type="primary" @click="updateStatus(row,'in_transit')">发车</el-button>
          <el-button v-if="row.status==='in_transit'" size="small" type="primary" @click="updateStatus(row,'arrived')">到达</el-button>
          <el-button v-if="row.status==='arrived'" size="small" type="success" @click="updateStatus(row,'completed')">完成</el-button>
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑任务' : '新建运输任务'" width="620px">
      <el-form :model="editing" label-width="110px" style="max-height:65vh;overflow-y:auto">
        <el-form-item label="任务编号"><el-input v-model="editing.task_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="关联合同">
          <el-select v-model="editing.contract" value-key="id" placeholder="请选择" style="width:100%" filterable>
            <el-option v-for="c in contracts" :key="c.id" :label="`${c.contract_no} - ${c.title}`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="发货地">
              <el-select v-model="editing.origin_site" value-key="id" style="width:100%">
                <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="目的地">
              <el-select v-model="editing.destination_site" value-key="id" style="width:100%">
                <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="车辆">
              <el-select v-model="editing.vehicle" value-key="id" style="width:100%">
                <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="主驾司机">
              <el-select v-model="editing.driver" value-key="id" style="width:100%">
                <el-option v-for="d in drivers" :key="d.id" :label="d.name" :value="d.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="押运员">
          <el-select v-model="editing.escort" value-key="id" style="width:100%" clearable>
            <el-option v-for="e in escorts" :key="e.id" :label="e.name" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="货物描述"><el-input v-model="editing.cargo_description" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="货物重量(吨)"><el-input-number v-model="editing.cargo_weight" :min="0" :precision="3" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="状态">
          <el-select v-model="editing.status" style="width:100%">
            <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveTask">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const tasks = ref([]), contracts = ref([]), sites = ref([]), vehicles = ref([]), drivers = ref([]), escorts = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')

const statusMap = { created:'已创建', loading:'装货中', loaded:'已装货', in_transit:'运输中', arrived:'已到达', unloading:'卸货中', unloaded:'已卸货', completed:'已完成', cancelled:'已取消' }
const statusColor = { created:'info', loading:'warning', loaded:'warning', in_transit:'primary', arrived:'primary', unloading:'warning', unloaded:'success', completed:'success', cancelled:'danger' }

const loadTasks = async () => {
  let url = 'logistics/tasks/'
  if (filterStatus.value) url += `?status=${filterStatus.value}`
  const { data } = await api.get(url)
  tasks.value = data.results || data
}

const loadMeta = async () => {
  const [c, s, v, d, e] = await Promise.all([
    api.get('contract/contracts/').then(r => r.data.results || r.data),
    api.get('partner/sites/').then(r => r.data.results || r.data),
    api.get('partner/vehicles/').then(r => r.data.results || r.data),
    api.get('partner/drivers/').then(r => r.data.results || r.data),
    api.get('partner/escorts/').then(r => r.data.results || r.data),
  ])
  contracts.value = c; sites.value = s; vehicles.value = v; drivers.value = d; escorts.value = e
}

const openDialog = (row) => {
  editing.value = row ? {
    ...row,
    contract: row.contract?.id,
    origin_site: row.origin_site?.id,
    destination_site: row.destination_site?.id,
    vehicle: row.vehicle?.id,
    driver: row.driver?.id,
    escort: row.escort?.id || null,
  } : { task_no: '', contract: null, origin_site: null, destination_site: null, vehicle: null, driver: null, escort: null, cargo_description: '', cargo_weight: null, status: 'created' }
  dialogVisible.value = true
}

const saveTask = async () => {
  const id = editing.value.id
  const payload = { ...editing.value }
  const method = id ? 'put' : 'post'
  const url = id ? `logistics/tasks/${id}/` : 'logistics/tasks/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadTasks()
}

const updateStatus = async (row, newStatus) => {
  await api.patch(`logistics/tasks/${row.id}/`, { status: newStatus })
  ElMessage.success(`状态已更新为：${statusMap[newStatus]}`)
  loadTasks()
}

onMounted(() => { loadTasks(); loadMeta() })
</script>

<style scoped>
.logistics-page { padding: 0 8px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
