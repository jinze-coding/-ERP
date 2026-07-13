<template>
  <div class="page-container">
    <div class="page-header">
      <h2>到达称重（毛重）</h2>
      <el-button type="primary" @click="openDialog()">+ 新增毛重记录</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable size="small" style="width:200px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-input v-model="keyword" placeholder="过磅单号/车牌号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <!-- 统计：本次净重汇总 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.totalTrips }}</div><div class="stat-label">运输趟次</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.totalNet }}</div><div class="stat-label">净重合计(吨)</div></div></el-col>
      <el-col :span="4"><div class="stat-card info"><div class="stat-num">{{ stats.avgNet }}</div><div class="stat-label">平均净重(吨)</div></div></el-col>
    </el-row>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="weighing_no" label="过磅单号" width="150" />
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="weighing_type" label="类型" width="130">
        <template #default="{ row }"><el-tag :type="row.weighing_type==='gross_loaded'?'warning':'success'" size="small">{{ typeMap[row.weighing_type] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="weight" label="毛重(吨)" width="100" align="right">
        <template #default="{ row }"><b>{{ row.weight }}</b></template>
      </el-table-column>
      <el-table-column label="关联皮重" width="130">
        <template #default="{ row }">
          <span v-if="row.trip_id">{{ row.trip_id.tare_weight || '-' }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="净重(吨)" width="100" align="right">
        <template #default="{ row }">
          <span v-if="row.net_weight" style="color:#67C23A;font-weight:bold">{{ row.net_weight }}</span>
          <span v-else style="color:#E6A23C">待算</span>
        </template>
      </el-table-column>
      <el-table-column prop="site.name" label="过磅站点" width="120" />
      <el-table-column prop="weighing_time" label="过磅时间" width="160" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="warning" @click="calcNet(row)">算净重</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 算净重的弹窗 -->
    <el-dialog v-model="calcDialogVisible" title="计算净重" width="480px">
      <el-alert type="info" :closable="false" style="margin-bottom:12px">
        选择对应的皮重记录，系统自动计算：<b>净重 = 毛重 - 皮重</b>
      </el-alert>
      <el-form label-width="100px">
        <el-form-item label="当前毛重">{{ calcTarget?.weight }} 吨</el-form-item>
        <el-form-item label="关联皮重">
          <el-select v-model="calcForm.tare_record" placeholder="选择皮重记录" style="width:100%">
            <el-option v-for="t in tareRecords" :key="t.id" :label="`${t.weighing_no} - ${t.vehicle?.plate_no} - ${t.weight}吨`" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="毛重站点">
          <el-select v-model="calcForm.gross_site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="calcForm.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="calcDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submitCalc">确认净重</el-button>
      </template>
    </el-dialog>

    <FormDrawer v-model="dialogVisible" :title="editing.id?'编辑记录':'新增毛重记录'" size="520px" :dirty="dialogVisible" :show-draft="false" submit-text="保存并算净重" @submit="submit">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="批次">
          <el-select v-model="editing.project" value-key="id" style="width:100%" filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="车辆">
          <el-select v-model="editing.vehicle" value-key="id" style="width:100%" filterable>
            <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="过磅类型">
          <el-select v-model="editing.weighing_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="过磅单号"><el-input v-model="editing.weighing_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="过磅站点">
          <el-select v-model="editing.site" value-key="id" style="width:100%">
            <el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="毛重(吨)"><el-input-number v-model="editing.weight" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="过磅时间"><el-date-picker v-model="editing.weighing_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" /></el-form-item>
        <el-form-item label="操作员"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import FormDrawer from '@/components/FormDrawer.vue'

const records = ref([]), projects = ref([]), vehicles = ref([]), sites = ref([]), tareRecords = ref([])
const dialogVisible = ref(false), calcDialogVisible = ref(false)
const editing = ref({}), calcTarget = ref(null), calcForm = ref({})
const filterProject = ref(''), keyword = ref('')
const typeMap = { gross_loaded:'毛重（装货后）', gross_arrived:'毛重（到货后）' }

const stats = computed(() => {
  const withNet = records.value.filter(r => r.net_weight)
  const total = withNet.reduce((s, r) => s + Number(r.net_weight || 0), 0)
  return {
    totalTrips: withNet.length,
    totalNet: total.toFixed(3),
    avgNet: withNet.length ? (total / withNet.length).toFixed(3) : '0',
  }
})

const loadData = async () => {
  const { data } = await api.get('weighing/records/')
  let list = (data.results || data).filter(r => r.weighing_type !== 'tare')
  if (filterProject.value) list = list.filter(r => r.project?.id === filterProject.value)
  if (keyword.value) list = list.filter(r => (r.weighing_no||'').includes(keyword.value) || (r.vehicle?.plate_no||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadVehicles = async () => {
  const { data } = await api.get('partner/vehicles/')
  vehicles.value = data.results || data
}
const loadSites = async () => {
  const { data } = await api.get('partner/sites/')
  sites.value = data.results || data
}
const loadTareRecords = async () => {
  const { data } = await api.get('weighing/records/')
  tareRecords.value = (data.results || data).filter(r => r.weighing_type === 'tare')
}
const openDialog = () => {
  editing.value = { weighing_type: 'gross_arrived', weighing_time: new Date().toISOString().slice(0,19).replace('T',' ') }
  dialogVisible.value = true
}
const openEdit = (row) => { editing.value = { ...row, vehicle: row.vehicle?.id, site: row.site?.id, project: row.project?.id }; dialogVisible.value = true }
const submit = async () => {
  const payload = { ...editing.value }
  delete payload.operator
  const id = payload.id
  const method = id ? 'put' : 'post'
  const url = id ? `weighing/records/${id}/` : 'weighing/records/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const calcNet = async (row) => {
  calcTarget.value = row
  calcForm.value = {}
  await loadTareRecords()
  calcDialogVisible.value = true
}
const submitCalc = async () => {
  if (!calcForm.value.tare_record) { ElMessage.warning('请选择皮重记录'); return }
  const tare = tareRecords.value.find(t => t.id === calcForm.value.tare_record)
  if (!tare) return
  const net = (Number(calcTarget.value.weight) - Number(tare.weight)).toFixed(3)
  // 创建或更新关联的 trip
  const tripPayload = {
    trip_no: `TRIP-${calcTarget.value.weighing_no}`,
    project: calcTarget.value.project?.id,
    vehicle: calcTarget.value.vehicle?.id,
    status: 'completed',
    tare_record: tare.id,
    gross_record: calcTarget.value.id,
    net_weight: net,
    tare_site: tare.site?.id,
    gross_site: calcForm.value.gross_site || undefined,
    remark: calcForm.value.remark,
  }
  await api.post('weighing/trips/', tripPayload)
  calcDialogVisible.value = false
  ElMessage.success(`净重计算完成：${calcTarget.value.weight} - ${tare.weight} = ${net} 吨`)
  loadData()
}

onMounted(() => { loadData(); loadProjects(); loadVehicles(); loadSites() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.success { background:#f0f9eb; } .stat-card.info { background:#f4f4f5; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
