<template>
  <div class="page-container">
    <div class="page-header"><h2>复磅处理</h2></div>
    <el-alert type="info" :closable="false" title="先对已登记毛重的行程发起复磅，再通过复磅动作录入新毛重；原始记录保持不可修改。" />
    <el-table :data="eligibleTrips" stripe border row-key="id" style="margin-top:14px">
      <el-table-column prop="trip_no" label="行程编号" width="190" />
      <el-table-column prop="project_no" label="批次" width="150" />
      <el-table-column prop="vehicle_plate" label="车牌号" width="120" />
      <el-table-column label="原毛重" width="110" align="right"><template #default="{row}">{{ originalGross(row)?.weight || '-' }}</template></el-table-column>
      <el-table-column label="复磅毛重" width="110" align="right"><template #default="{row}">{{ reweighRecord(row)?.weight || '-' }}</template></el-table-column>
      <el-table-column prop="net_weight" label="当前净重" width="110" align="right" />
      <el-table-column prop="status" label="状态" width="120"><template #default="{row}"><el-tag>{{ statusMap[row.status] || row.status }}</el-tag></template></el-table-column>
      <el-table-column label="操作" min-width="180" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='arrival_weighed'" size="small" type="warning" @click="requestReweigh(row)">发起复磅</el-button>
          <el-button v-if="row.status==='pending_reweigh'" size="small" type="primary" @click="openReweigh(row)">录入复磅</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="录入复磅毛重" width="460px">
      <el-form :model="form" label-width="110px">
        <el-form-item label="原毛重">{{ originalGross(target)?.weight || '-' }} 吨</el-form-item>
        <el-form-item label="复磅毛重"><el-input-number v-model="form.weight" :min="0.001" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item label="过磅站点"><el-select v-model="form.site" clearable style="width:100%"><el-option v-for="s in sites" :key="s.id" :label="s.name" :value="s.id" /></el-select></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submitReweigh">确认复磅</el-button></template>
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
const statusMap = { arrival_weighed:'可发起复磅', pending_reweigh:'待复磅', reweighed:'复磅正常', diff_pending:'复磅差异待处理', completed:'已完成' }
const eligibleTrips = computed(() => trips.value.filter((trip) => ['arrival_weighed','pending_reweigh','reweighed','diff_pending'].includes(trip.status)))
const grossRecords = (trip) => (trip?.records || []).filter((record) => record.weighing_type !== 'tare')
const originalGross = (trip) => grossRecords(trip).find((record) => !record.is_reweigh)
const reweighRecord = (trip) => grossRecords(trip).find((record) => record.is_reweigh)
const loadData = async () => {
  const { data } = await api.get('weighing/trips/', {
    params: { ...transportContextParams(route.query), page_size: 200 },
  })
  trips.value = data.results || data
}
const loadSites = async () => { const { data } = await api.get('partner/sites/', { params: { page_size: 200 } }); sites.value = data.results || data }
const requestReweigh = async (trip) => { await api.post(`weighing/trips/${trip.id}/request-reweigh/`); ElMessage.success('已发起复磅'); loadData() }
const openReweigh = (trip) => { target.value = trip; form.value = {}; dialogVisible.value = true }
const submitReweigh = async () => {
  if (!form.value.weight) return ElMessage.warning('请输入有效复磅毛重')
  await api.post(`weighing/trips/${target.value.id}/reweigh/`, { weight: form.value.weight, site: form.value.site || null })
  dialogVisible.value = false
  ElMessage.success('复磅完成，系统已判断差异')
  loadData()
}
onMounted(() => { loadData(); loadSites() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  loadData,
)
</script>

<style scoped>
.page-container { padding:16px }.page-header { margin-bottom:14px }.page-header h2 { margin:0 }
</style>
