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
      <el-table-column prop="contract_no" label="合同号" width="140" />
      <el-table-column prop="origin_site_name" label="发货地" width="130" />
      <el-table-column prop="destination_site_name" label="目的地" width="130" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column prop="driver_name" label="司机" width="100" />
      <el-table-column prop="cargo_description" label="货物" min-width="150" show-overflow-tooltip />
      <el-table-column prop="cargo_weight" label="重量(吨)" width="100" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusColor[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending_assign'" size="small" type="primary" @click="runAction(row,'assign')">确认分配</el-button>
          <el-button v-if="row.status==='assigned'" size="small" type="warning" @click="runAction(row,'complete-loading')">装车完成</el-button>
          <el-button v-if="row.status==='pending_depart'" size="small" type="primary" @click="runAction(row,'depart')">发车</el-button>
          <el-button v-if="row.status==='in_transit'" size="small" type="primary" @click="runAction(row,'arrive')">到达</el-button>
          <el-button v-if="row.status==='arrived'" size="small" type="success" @click="runAction(row,'complete')">完成</el-button>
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
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const tasks = ref([]), contracts = ref([]), sites = ref([]), vehicles = ref([]), drivers = ref([]), escorts = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const filterStatus = ref('')

const statusMap = { pending_assign:'待分配', assigned:'已分配', pending_depart:'待出发', in_transit:'运输中', arrived:'已到达', completed:'已完成', exception:'异常中', cancelled:'已取消' }
const statusColor = { pending_assign:'info', assigned:'', pending_depart:'warning', in_transit:'primary', arrived:'primary', completed:'success', exception:'danger', cancelled:'danger' }

const loadTasks = async () => {
  try {
    tasks.value = await fetchAllPages(api, 'logistics/tasks/', {
      params: { status: filterStatus.value || undefined },
    })
  } catch (error) {
    tasks.value = []
    ElMessage.error(apiErrorMessage(error, '运输任务加载失败。'))
  }
}

const loadMeta = async () => {
  try {
    const values = await Promise.all([
      fetchAllPages(api, 'contract/contracts/'),
      fetchAllPages(api, 'partner/sites/'),
      fetchAllPages(api, 'partner/vehicles/'),
      fetchAllPages(api, 'partner/drivers/'),
      fetchAllPages(api, 'partner/escorts/'),
    ])
    ;[contracts.value, sites.value, vehicles.value, drivers.value, escorts.value] = values
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '物流基础数据加载失败。'))
  }
}

const openDialog = (row) => {
  editing.value = row ? {
    ...row,
  } : { task_no: '', contract: null, origin_site: null, destination_site: null, vehicle: null, driver: null, escort: null, cargo_description: '', cargo_weight: null }
  dialogVisible.value = true
}

const saveTask = async () => {
  try {
    const id = editing.value.id
    const payload = {
      task_no: editing.value.task_no,
      contract: editing.value.contract || null,
      origin_site: editing.value.origin_site,
      destination_site: editing.value.destination_site,
      vehicle: editing.value.vehicle || null,
      driver: editing.value.driver || null,
      escort: editing.value.escort || null,
      cargo_description: editing.value.cargo_description || '',
      cargo_weight: editing.value.cargo_weight ?? null,
    }
    if (id) await api.patch(`logistics/tasks/${id}/`, payload)
    else await api.post('logistics/tasks/', payload)
    dialogVisible.value = false
    ElMessage.success('保存成功')
    await loadTasks()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '运输任务保存失败。'))
  }
}

const runAction = async (row, actionName) => {
  try {
    await api.post(`logistics/tasks/${row.id}/${actionName}/`)
    ElMessage.success('任务状态已更新')
    await loadTasks()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '运输任务状态操作失败。'))
  }
}

onMounted(() => { loadTasks(); loadMeta() })
</script>

<style scoped>
.logistics-page { padding: 0 8px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
