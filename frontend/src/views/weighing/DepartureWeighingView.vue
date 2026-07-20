<template>
  <div class="page-container">
    <div class="page-header">
      <h2>出发称重（皮重）</h2>
      <el-button type="primary" @click="openCreate">+ 新建行程并登记皮重</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable style="width:220px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-input v-model="keyword" placeholder="行程编号/车牌号" clearable style="width:220px" />
    </div>

    <el-table :data="filteredTrips" stripe border row-key="id">
      <el-table-column prop="trip_no" label="行程编号" width="190" />
      <el-table-column prop="project_no" label="批次" width="150" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column prop="trip_count" label="运输趟次" width="90" />
      <el-table-column label="皮重(吨)" width="110" align="right">
        <template #default="{ row }"><strong>{{ recordOf(row, 'tare')?.weight || '-' }}</strong></template>
      </el-table-column>
      <el-table-column label="过磅单号" min-width="180">
        <template #default="{ row }">{{ recordOf(row, 'tare')?.weighing_no || '-' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="120">
        <template #default="{ row }"><el-tag>{{ statusMap[row.status] || row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending_depart'" size="small" type="primary" @click="openWeigh(row)">登记皮重</el-button>
        </template>
      </el-table-column>
    </el-table>

    <FormDrawer v-model="drawerVisible" :title="targetTrip ? '登记皮重' : '新建行程并登记皮重'" size="520px" :dirty="drawerVisible" :show-draft="false" submit-text="确认登记" @submit="submit">
      <el-form :model="form" label-width="100px">
        <template v-if="!targetTrip">
          <el-form-item label="批次"><el-select v-model="form.project" filterable style="width:100%"><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
          <el-form-item label="车辆"><el-select v-model="form.vehicle" filterable style="width:100%"><el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" /></el-select></el-form-item>
          <el-form-item label="运输趟次"><el-input-number v-model="form.trip_count" :min="1" /></el-form-item>
          <el-form-item label="复磅阈值"><el-input-number v-model="form.diff_threshold" :min="0" :precision="3" /><span class="unit">吨</span></el-form-item>
        </template>
        <el-alert v-else type="info" :closable="false" :title="`${targetTrip.trip_no} / ${targetTrip.vehicle_plate}`" />
        <el-form-item label="过磅站点"><el-select v-model="form.site" clearable style="width:100%"><el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" /></el-select></el-form-item>
        <el-form-item label="皮重(吨)"><el-input-number v-model="form.weight" :min="0.001" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="行程备注"><el-input v-model="form.remark" type="textarea" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import FormDrawer from '@/components/FormDrawer.vue'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const trips = ref([]), projects = ref([]), vehicles = ref([]), sites = ref([])
const drawerVisible = ref(false), targetTrip = ref(null), form = ref({})
const filterProject = ref(''), keyword = ref('')
const statusMap = { pending_depart:'待出发称重', depart_weighed:'已登记皮重', arrival_weighed:'已登记毛重', pending_reweigh:'待复磅', reweighed:'已复磅', diff_pending:'差异待处理', completed:'已完成' }
const recordOf = (trip, type) => (trip.records || []).find((record) => record.weighing_type === type && !record.is_reweigh)
const filteredTrips = computed(() => trips.value.filter((trip) => !keyword.value || `${trip.trip_no} ${trip.vehicle_plate}`.toLowerCase().includes(keyword.value.toLowerCase())))

const loadData = async () => {
  const context = transportContextParams(route.query)
  const params = { ...context, page_size: 200 }
  if (!context.task && filterProject.value) params.project = filterProject.value
  const { data } = await api.get('weighing/trips/', { params })
  trips.value = data.results || data
}
const loadOptions = async () => {
  const [projectRes, vehicleRes, siteRes] = await Promise.all([
    api.get('project/projects/', { params: { page_size: 200 } }),
    api.get('partner/vehicles/', { params: { page_size: 200 } }),
    api.get('partner/sites/', { params: { page_size: 200 } }),
  ])
  projects.value = projectRes.data.results || projectRes.data
  vehicles.value = vehicleRes.data.results || vehicleRes.data
  sites.value = siteRes.data.results || siteRes.data
}
const openCreate = () => { targetTrip.value = null; form.value = { trip_count: 1, diff_threshold: 1 }; drawerVisible.value = true }
const openWeigh = (trip) => { targetTrip.value = trip; form.value = {}; drawerVisible.value = true }
const submit = async () => {
  if (!form.value.weight || (!targetTrip.value && (!form.value.project || !form.value.vehicle))) {
    ElMessage.warning('请填写批次、车辆和有效皮重')
    return
  }
  let trip = targetTrip.value
  if (!trip) {
    const { data } = await api.post('weighing/trips/', {
      project: form.value.project,
      vehicle: form.value.vehicle,
      trip_count: form.value.trip_count,
      diff_threshold: form.value.diff_threshold,
      remark: form.value.remark,
    })
    trip = data
  }
  await api.post(`weighing/trips/${trip.id}/weigh-depart/`, { weight: form.value.weight, site: form.value.site || null })
  drawerVisible.value = false
  ElMessage.success('皮重已登记，过磅单号由系统生成')
  loadData()
}

const restoreRouteContext = () => {
  const context = transportContextParams(route.query)
  filterProject.value = context.task ? '' : (context.project || '')
  loadData()
}

onMounted(() => { restoreRouteContext(); loadOptions() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  restoreRouteContext,
)
</script>

<style scoped>
.page-container { padding:16px }.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:14px }.page-header h2 { margin:0 }.filter-row { display:flex; gap:10px; margin-bottom:12px }.unit { margin-left:8px;color:#888 }
</style>
