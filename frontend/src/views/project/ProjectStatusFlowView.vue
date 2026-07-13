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
          :key="action.to"
          :type="action.type"
          size="small"
          @click="doTransition(action.to)"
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
            :timestamp="h.time"
            placement="top"
          >
            <el-card shadow="never">
              <div style="font-weight:bold">{{ h.from }} → {{ h.to }}</div>
              <div style="color:#666;font-size:13px;margin-top:4px">{{ h.note }}</div>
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
const flowHistory = ref({})

const statusMap = { draft:'草稿', confirmed:'已确认', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', confirmed:'', in_progress:'primary', completed:'success', cancelled:'danger' }

const flowNodes = computed(() => {
  const all = projects.value
  return {
    draft:     { label:'草稿',     icon:'📝', count: all.filter(p=>p.status==='draft').length,     active: selectedProject.value?.status==='draft',     completed: ['confirmed','in_progress','completed'].includes(selectedProject.value?.status) },
    confirmed:  { label:'已确认',    icon:'✅', count: all.filter(p=>p.status==='confirmed').length,  active: selectedProject.value?.status==='confirmed',  completed: ['in_progress','completed'].includes(selectedProject.value?.status) },
    in_progress:{ label:'执行中',    icon:'⚙️', count: all.filter(p=>p.status==='in_progress').length, active: selectedProject.value?.status==='in_progress', completed: ['completed'].includes(selectedProject.value?.status) },
    completed:  { label:'已完成',    icon:'🎉', count: all.filter(p=>p.status==='completed').length,  active: selectedProject.value?.status==='completed',  completed: false },
    cancelled:  { label:'已取消',    icon:'❌', count: all.filter(p=>p.status==='cancelled').length,  active: selectedProject.value?.status==='cancelled',  completed: false },
  }
})

const availableActions = computed(() => {
  if (!selectedProject.value) return []
  const s = selectedProject.value.status
  const actions = {
    draft:     [{ to:'confirmed',  label:'确认',      type:'primary' }],
    confirmed:  [{ to:'in_progress',label:'开始执行',   type:'warning' }, { to:'cancelled', label:'取消', type:'danger' }],
    in_progress:[{ to:'completed',  label:'完成',      type:'success' }, { to:'cancelled', label:'取消', type:'danger' }],
    completed: [],
    cancelled: [],
  }
  return actions[s] || []
})

const history = computed(() => flowHistory.value[selectedProject.value?.id] || [])

const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}

const loadFlow = async (id) => {
  if (!id) { selectedProject.value = null; return }
  selectedProject.value = projects.value.find(p => p.id === id) || null
  // 生成模拟流转历史
  const p = selectedProject.value
  if (p) {
    const h = []
    if (p.created_at) h.push({ time: p.created_at.slice(0,16), from: '-', to: '草稿', note: '批次创建' })
    if (['confirmed','in_progress','completed','cancelled'].includes(p.status)) h.push({ time: p.updated_at?.slice(0,16)||'', from: '草稿', to: '已确认', note: '管理员确认' })
    if (['in_progress','completed','cancelled'].includes(p.status)) h.push({ time: p.start_date || p.updated_at?.slice(0,16)||'', from: '已确认', to: '执行中', note: '批次开始执行' })
    if (['completed','cancelled'].includes(p.status)) h.push({ time: p.end_date || p.updated_at?.slice(0,16)||'', from: '执行中', to: p.status==='completed'?'已完成':'已取消', note: p.status==='completed'?'批次完成':'批次取消' })
    flowHistory.value[p.id] = h
  }
}

const doTransition = async (toStatus) => {
  await api.patch(`project/projects/${selectedProject.value.id}/`, { status: toStatus })
  selectedProject.value.status = toStatus
  await loadProjects()
  ElMessage.success(`状态已更新为：${statusMap[toStatus]}`)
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
