<template>
  <div class="page-container">
    <div class="page-header">
      <h2>在途跟踪</h2>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4">
        <div class="stat-card primary"><div class="stat-num">{{ stats.inTransit }}</div><div class="stat-label">运输中</div></div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card warning"><div class="stat-num">{{ stats.delayed }}</div><div class="stat-label">超时预警</div></div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card success"><div class="stat-num">{{ stats.loaded }}</div><div class="stat-label">已装货待发</div></div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card info"><div class="stat-num">{{ stats.arrived }}</div><div class="stat-label">已到达</div></div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card"><div class="stat-num">{{ stats.completed }}</div><div class="stat-label">今日完成</div></div>
      </el-col>
    </el-row>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:140px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="任务编号/车牌号" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="task_no" label="任务编号" width="150" />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="110" />
      <el-table-column prop="driver.name" label="主驾司机" width="100" />
      <el-table-column prop="origin_site.name" label="发货站" min-width="120" />
      <el-table-column prop="destination_site.name" label="目的站" min-width="120" />
      <el-table-column prop="cargo_weight" label="载重(吨)" width="90" align="right" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="时间节点" width="300">
        <template #default="{ row }">
          <div class="timeline-cell">
            <span v-if="row.loading_finished_at" class="time-node ok">装:{row.loading_finished_at?.slice(5,16)}</span>
            <span v-if="row.depart_at" class="time-node ok">发:{row.depart_at?.slice(5,16)}</span>
            <span v-if="row.arrive_at" class="time-node ok">到:{row.arrive_at?.slice(5,16)}</span>
            <span v-if="!row.depart_at && row.loading_finished_at" class="time-node warn">待发车</span>
            <span v-if="row.status==='in_transit' && isOverdue(row)" class="time-node danger">超时!</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDetail(row)">详情</el-button>
          <el-button size="small" type="primary" @click="openException(row)">异常</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="任务详情" width="600px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="任务编号">{{ detail.task_no }}</el-descriptions-item>
        <el-descriptions-item label="批次">{{ detail.project?.project_no }}</el-descriptions-item>
        <el-descriptions-item label="车牌号">{{ detail.vehicle?.plate_no }}</el-descriptions-item>
        <el-descriptions-item label="主驾">{{ detail.driver?.name }}</el-descriptions-item>
        <el-descriptions-item label="押运员">{{ detail.escort?.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="货物描述">{{ detail.cargo_description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="发货站点">{{ detail.origin_site?.name }}</el-descriptions-item>
        <el-descriptions-item label="目的站点">{{ detail.destination_site?.name }}</el-descriptions-item>
        <el-descriptions-item label="载重">{{ detail.cargo_weight }}吨</el-descriptions-item>
        <el-descriptions-item label="状态"><el-tag :type="statusTag[detail.status]">{{ statusMap[detail.status] }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="装货完成">{{ detail.loading_finished_at }}</el-descriptions-item>
        <el-descriptions-item label="发车时间">{{ detail.depart_at }}</el-descriptions-item>
        <el-descriptions-item label="到达时间">{{ detail.arrive_at }}</el-descriptions-item>
        <el-descriptions-item label="完成时间">{{ detail.completed_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([])
const detailVisible = ref(false), detail = ref(null)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { created:'已创建', loading:'装货中', loaded:'已装货', in_transit:'运输中', arrived:'已到达', unloading:'卸货中', unloaded:'已卸货', completed:'已完成', cancelled:'已取消' }
const statusTag = { created:'info', loading:'', loaded:'warning', in_transit:'primary', arrived:'success', unloading:'warning', unloaded:'success', completed:'success', cancelled:'danger' }

const stats = computed(() => {
  const today = new Date().toISOString().slice(0,10)
  return {
    inTransit: records.value.filter(r => r.status === 'in_transit').length,
    delayed: records.value.filter(r => r.status === 'in_transit' && isOverdue(r)).length,
    loaded: records.value.filter(r => r.status === 'loaded').length,
    arrived: records.value.filter(r => r.status === 'arrived').length,
    completed: records.value.filter(r => r.completed_at && r.completed_at.startsWith(today)).length,
  }
})

const isOverdue = (row) => {
  if (!row.depart_at) return false
  const hours = (Date.now() - new Date(row.depart_at)) / 3600000
  return hours > 24 // 运输超过24小时预警
}

const loadData = async () => {
  const { data } = await api.get('logistics/tasks/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.task_no||'').includes(keyword.value) || (r.vehicle?.plate_no||'').includes(keyword.value))
  records.value = list
}
const openDetail = async (row) => {
  const { data } = await api.get(`logistics/tasks/${row.id}/`)
  detail.value = data
  detailVisible.value = true
}
const openException = (row) => {
  // 跳转到运输异常页面
  window.location.hash = '#/logistics/exception'
}

onMounted(loadData)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.primary { background:#ecf5ff; } .stat-card.warning { background:#fdf6ec; }
.stat-card.success { background:#f0f9eb; } .stat-card.info { background:#f4f4f5; }
.stat-num { font-size:24px; font-weight:bold }
.stat-label { font-size:12px; color:#888; margin-top:4px }
.timeline-cell { display:flex; gap:6px; flex-wrap:wrap }
.time-node { font-size:11px; padding:2px 6px; border-radius:4px }
.time-node.ok { background:#f0f9eb; color:#67C23A }
.time-node.warn { background:#fdf6ec; color:#E6A23C }
.time-node.danger { background:#fef0f0; color:#F56C6C }
</style>
