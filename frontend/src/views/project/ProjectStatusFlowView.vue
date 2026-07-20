<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次状态流转</h2>
      <el-select v-model="filterProject" placeholder="选择批次" clearable size="small" style="width:200px" @change="loadFlow">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
    </div>

    <!-- 状态机全览 -->
    <div class="flow-overview">
      <div v-for="(node, key) in flowNodes" :key="key" class="flow-node" :class="{ active: node.active, completed: node.completed }">
        <div class="node-icon">{{ node.icon }}</div>
        <div class="node-name">{{ node.label }}</div>
        <div class="node-count">{{ node.count }}</div>
      </div>
    </div>

    <!-- 选中批次的详细流转 -->
    <div v-if="selectedProject">
      <el-divider content-position="left">{{ selectedProject.project_no }} — 流转详情</el-divider>

      <div class="current-status">
        <el-tag :type="statusTag[selectedProject.status]" size="large">
          {{ statusMap[selectedProject.status] }}
        </el-tag>
        <span style="margin-left:16px;color:#666">{{ selectedProject.project_name }}</span>
      </div>

      <!-- 可流转动作 -->
      <div class="action-row">
        <span style="color:#888;font-size:13px">执行动作：</span>
        <el-button
          v-for="action in availableActions"
          :key="action.action"
          :type="action.type"
          size="small"
          @click="doTransition(action)"
        >
          {{ action.label }}
        </el-button>
      </div>

      <!-- 流转历史 -->
      <el-card shadow="never" style="margin-top:16px">
        <div slot="header" style="font-weight:bold;font-size:14px">流转历史</div>
        <el-timeline>
          <el-timeline-item
            v-for="(h, i) in history"
            :key="i"
            :timestamp="h.event_time"
            placement="top"
          >
            <el-card shadow="never">
              <div style="font-weight:bold">{{ statusMap[h.from_status] || h.from_status || '-' }} → {{ statusMap[h.to_status] || h.to_status }}</div>
              <div style="color:#666;font-size:13px;margin-top:4px">{{ h.operator || '系统' }} {{ h.remark || '' }}</div>
            </el-card>
          </el-timeline-item>
          <el-timeline-item v-if="!history.length" timestamp="—" placement="top">
            <el-card shadow="never">
              <div style="color:#999">暂无流转历史</div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </el-card>
    </div>
    <el-empty v-else description="请选择上方批次查看流转详情" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const projects = ref([])
const filterProject = ref('')
const selectedProject = ref(null)
const statusMap = {
  draft:'草稿', pending_doc:'待上传资料', pending_approval:'待审核', approved:'审核通过',
  pending_payment:'待付款', paid:'已付款', pending_vehicle:'待请车', vehicle_assigned:'已派车',
  loading:'装车中', departed:'已发运', in_transit:'在途', arrived:'已到站', pending_unload:'待卸货',
  unloading:'卸货中', unloaded:'已卸货', pending_weighing:'待过磅确认', pending_quality:'待质检',
  pending_settlement:'待结算', settled:'已结算', archived:'已归档', exception:'异常处理中',
}
const statusTag = { draft:'info', pending_approval:'warning', exception:'danger', settled:'success', archived:'success' }
const statusOrder = ['draft','pending_doc','pending_approval','approved','pending_payment','paid','pending_vehicle','vehicle_assigned','loading','departed','in_transit','arrived','pending_unload','unloading','unloaded','pending_weighing','pending_quality','pending_settlement','settled','archived']

const flowNodes = computed(() => {
  const all = projects.value
  const currentIndex = statusOrder.indexOf(selectedProject.value?.status)
  return statusOrder.map((key, index) => ({
    key,
    label: statusMap[key],
    icon: index + 1,
    count: all.filter(p => p.status === key).length,
    active: selectedProject.value?.status === key,
    completed: currentIndex > index,
  }))
})

const availableActions = computed(() => {
  if (!selectedProject.value) return []
  const s = selectedProject.value.status
  const actions = {
    draft:[{ action:'submit-doc', label:'提交资料', type:'primary' }],
    pending_doc:[{ action:'request-doc-approval', label:'提交审核', type:'primary' }],
    pending_approval:[{ action:'approve-doc', label:'审核通过', type:'success' }, { action:'reject-doc', label:'退回补资料', type:'danger' }],
    approved:[{ action:'request-payment', label:'进入资金流程', type:'primary' }],
    pending_payment:[{ action:'confirm-paid', label:'确认已付款', type:'success' }],
    paid:[{ action:'request-vehicle', label:'提交请车', type:'primary' }],
    pending_vehicle:[{ action:'assign-vehicle', label:'确认派车', type:'primary' }],
    vehicle_assigned:[{ action:'start-loading', label:'开始装车', type:'primary' }],
    loading:[{ action:'depart', label:'确认发运', type:'primary' }],
    departed:[{ action:'start-transit', label:'进入在途', type:'primary' }],
    in_transit:[{ action:'arrive', label:'确认到站', type:'success' }],
    arrived:[{ action:'prepare-unload', label:'准备卸货', type:'primary' }],
    pending_unload:[{ action:'start-unload', label:'开始卸货', type:'primary' }],
    unloading:[{ action:'finish-unload', label:'卸货完成', type:'success' }],
    unloaded:[{ action:'confirm-weighing', label:'提交过磅确认', type:'primary' }],
    pending_weighing:[{ action:'submit-quality', label:'提交质检', type:'primary' }],
    pending_quality:[{ action:'finish-quality', label:'质检完成', type:'success' }],
    pending_settlement:[{ action:'settle', label:'完成结算', type:'success' }],
    settled:[{ action:'archive', label:'归档', type:'success' }],
  }
  return actions[s] || []
})

const history = computed(() => selectedProject.value?.status_history || [])

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}

const loadFlow = async (id) => {
  if (!id) { selectedProject.value = null; return }
  selectedProject.value = projects.value.find(p => p.id === id) || null
}

const doTransition = async (transition) => {
  await api.post(`project/projects/${selectedProject.value.id}/actions/${transition.action}/`, {})
  const selectedId = selectedProject.value.id
  await loadProjects()
  await loadFlow(selectedId)
  ElMessage.success(`${transition.label}成功`)
}

onMounted(loadProjects)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.flow-overview { display:flex; gap:20px; overflow-x:auto; padding:20px; background:#f5f7fa; border-radius:12px; margin-bottom:20px }
.flow-node { flex:1; min-width:100px; text-align:center; padding:16px 8px; border-radius:12px; background:#fff; border:2px solid #eee; transition:all 0.3s }
.flow-node.active { border-color:#409EFF; background:#ecf5ff }
.flow-node.completed { border-color:#67C23A; background:#f0f9eb }
.node-icon { font-size:24px; margin-bottom:6px }
.node-name { font-size:13px; font-weight:bold; color:#333 }
.node-count { font-size:22px; font-weight:bold; color:#409EFF; margin-top:4px }
.current-status { display:flex; align-items:center; margin-bottom:12px }
.action-row { display:flex; align-items:center; gap:10px; flex-wrap:wrap }
</style>
