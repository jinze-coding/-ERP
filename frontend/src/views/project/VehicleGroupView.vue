<template>
  <div class="page-container">
    <div class="page-header">
      <h2>车辆称重分组</h2>
      <el-select v-model="filterProject" placeholder="选择批次" clearable size="small" style="width:200px" @change="loadGroups">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      同一车辆的 <b>皮重 → 装货毛重 → 到货毛重</b> 构成一组三次过磅记录，系统自动计算净重。
    </el-alert>

    <div v-if="grouped.length">
      <div v-for="(group, idx) in grouped" :key="idx" class="vehicle-group">
        <div class="group-header">
          <span class="plate-no">{{ group.plate_no }}</span>
          <span class="driver">{{ group.driver_name }}</span>
          <span class="net-weight" v-if="group.netWeight">
            净重：<b>{{ group.netWeight }} 吨</b>
          </span>
          <el-tag v-else type="warning" size="small">数据不完整</el-tag>
        </div>
        <el-table :data="group.weighings" stripe size="small">
          <el-table-column prop="weighing_no" label="过磅单号" width="150" />
          <el-table-column prop="weighing_type" label="类型" width="130">
            <template #default="{ row }">
              <el-tag :type="typeTag[row.weighing_type]">{{ typeMap[row.weighing_type] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="weight" label="重量(吨)" width="100">
            <template #default="{ row }"><b>{{ row.weight }}</b></template>
          </el-table-column>
          <el-table-column prop="weighing_time" label="过磅时间" width="160" />
          <el-table-column prop="remark" label="备注" show-overflow-tooltip />
        </el-table>
      </div>
    </div>
    <el-empty v-else description="暂无过磅数据，请先在过磅计量页面录入数据" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'

const projects = ref([])
const filterProject = ref('')
const grouped = ref([])
const typeMap = { tare:'皮重（空车）', gross_loaded:'毛重（装货后）', gross_arrived:'毛重（到货后）' }
const typeTag = { tare:'info', gross_loaded:'warning', gross_arrived:'success' }

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const loadGroups = async () => {
  let url = 'weighing/records/'
  if (filterProject.value) url += `?project=${filterProject.value}`
  const { data } = await api.get(url)
  const records = data.results || data

  // 按车牌号分组
  const map = {}
  for (const r of records) {
    const plate = r.vehicle?.plate_no || '未知'
    if (!map[plate]) map[plate] = { plate_no: plate, driver_name: r.vehicle?.driver?.name || '-', weighings: [] }
    map[plate].weighings.push(r)
  }

  // 计算每组净重
  for (const plate in map) {
    const weighings = map[plate].weighings
    const tare = weighings.find(w => w.weighing_type === 'tare')
    const grossLoaded = weighings.find(w => w.weighing_type === 'gross_loaded')
    const grossArrived = weighings.find(w => w.weighing_type === 'gross_arrived')
    if (tare && grossLoaded) {
      map[plate].netWeight = (parseFloat(grossLoaded.weight) - parseFloat(tare.weight)).toFixed(3)
    } else if (tare && grossArrived) {
      map[plate].netWeight = (parseFloat(grossArrived.weight) - parseFloat(tare.weight)).toFixed(3)
    }
  }

  grouped.value = Object.values(map)
}

onMounted(() => { loadProjects(); loadGroups() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.vehicle-group { border:1px solid #eee; border-radius:8px; margin-bottom:16px; overflow:hidden }
.group-header { background:#f5f7fa; padding:10px 14px; display:flex; align-items:center; gap:20px; font-size:13px; border-bottom:1px solid #eee }
.plate-no { font-weight:bold; font-size:15px; color:#333 }
.driver { color:#666 }
.net-weight { margin-left:auto; color:#67C23A; font-size:14px }
</style>
