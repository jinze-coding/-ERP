<template>
  <div class="page-container">
    <div class="page-header"><h2>到达称重（毛重）</h2></div>
    <el-row :gutter="12" class="stats">
      <el-col :span="6"><div class="stat-card"><strong>{{ completedTrips.length }}</strong><span>已完成趟次</span></div></el-col>
      <el-col :span="6"><div class="stat-card"><strong>{{ totalNet }}</strong><span>净重合计(吨)</span></div></el-col>
    </el-row>
    <el-table :data="trips" stripe border row-key="id">
      <el-table-column prop="trip_no" label="行程编号" width="190" />
      <el-table-column prop="project_no" label="批次" width="150" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column label="皮重" width="100" align="right"><template #default="{row}">{{ recordOf(row, 'tare')?.weight || '-' }}</template></el-table-column>
      <el-table-column label="毛重" width="100" align="right"><template #default="{row}">{{ grossRecord(row)?.weight || '-' }}</template></el-table-column>
      <el-table-column prop="net_weight" label="净重" width="100" align="right" />
      <el-table-column prop="status" label="状态" width="120"><template #default="{row}"><el-tag>{{ statusMap[row.status] || row.status }}</el-tag></template></el-table-column>
      <el-table-column label="操作" min-width="200" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='depart_weighed'" size="small" type="primary" @click="openArrival(row)">登记毛重</el-button>
          <el-button v-if="['arrival_weighed','reweighed'].includes(row.status)" size="small" type="success" @click="complete(row)">确认完成</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="登记到达毛重" width="460px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="行程">{{ target?.trip_no }} / {{ target?.vehicle_plate }}</el-form-item>
        <el-form-item label="毛重(吨)"><el-input-number v-model="form.weight" :min="0.001" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="过磅站点"><el-select v-model="form.site" clearable style="width:100%"><el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" /></el-select></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submitArrival">确认登记</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const trips = ref([]), sites = ref([]), dialogVisible = ref(false), target = ref(null), form = ref({})
const statusMap = { pending_depart:'待出发称重', depart_weighed:'待到达称重', arrival_weighed:'已登记毛重', pending_reweigh:'待复磅', reweighed:'已复磅', diff_pending:'差异待处理', completed:'已完成' }
const recordOf = (trip, type) => (trip.records || []).find((record) => record.weighing_type === type && !record.is_reweigh)
const grossRecord = (trip) => (trip.records || []).filter((record) => record.weighing_type !== 'tare').at(-1)
const completedTrips = computed(() => trips.value.filter((trip) => trip.status === 'completed'))
const totalNet = computed(() => completedTrips.value.reduce((sum, trip) => sum + Number(trip.net_weight || 0), 0).toFixed(3))
const loadData = async () => {
  const { data } = await api.get('weighing/trips/', {
    params: { ...transportContextParams(route.query), page_size: 200 },
  })
  trips.value = data.results || data
}
const loadSites = async () => { const { data } = await api.get('partner/sites/', { params: { page_size: 200 } }); sites.value = data.results || data }
const openArrival = (trip) => { target.value = trip; form.value = {}; dialogVisible.value = true }
const submitArrival = async () => {
  if (!form.value.weight) return ElMessage.warning('请输入有效毛重')
  await api.post(`weighing/trips/${target.value.id}/arrive-weigh/`, { weight: form.value.weight, site: form.value.site || null })
  dialogVisible.value = false
  ElMessage.success('毛重与净重已由系统登记')
  loadData()
}
const complete = async (trip) => { await api.post(`weighing/trips/${trip.id}/complete/`); ElMessage.success('称重行程已完成'); loadData() }
onMounted(() => { loadData(); loadSites() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  loadData,
)
</script>

<style scoped>
.page-container { padding:16px }.page-header { margin-bottom:14px }.page-header h2 { margin:0 }.stats { margin-bottom:14px }.stat-card { padding:14px;background:#f5f7fa;border-radius:8px;display:flex;flex-direction:column;text-align:center }.stat-card strong { font-size:24px }.stat-card span { color:#888;font-size:12px }
</style>
