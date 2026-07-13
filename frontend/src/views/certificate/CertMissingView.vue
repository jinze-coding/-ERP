<template>
  <div class="page-container">
    <div class="page-header">
      <h2>单证缺失看板</h2>
    </div>
    <el-alert type="warning" :closable="false" style="margin-bottom:16px">
      展示各批次缺少的必填单证。系统自动根据"单证清单配置"中设置的必填项，判断哪些证书还未上传或未归档。
    </el-alert>

    <!-- 统计汇总 -->
    <el-row :gutter="12" style="margin-bottom:16px">
      <el-col :span="4">
        <div class="stat-card warning">
          <div class="stat-num">{{ stats.totalProjects }}</div>
          <div class="stat-label">有证项目数</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card danger">
          <div class="stat-num">{{ stats.missingCount }}</div>
          <div class="stat-label">缺失证书数</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card success">
          <div class="stat-num">{{ stats.complete }}</div>
          <div class="stat-label">完整项目</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card info">
          <div class="stat-num">{{ stats.expiring }}</div>
          <div class="stat-label">30天内到期</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="stat-num">{{ stats.expired }}</div>
          <div class="stat-label">已过期</div>
        </div>
      </el-col>
    </el-row>

    <!-- 批次缺失明细 -->
    <el-table :data="projectMissing" stripe border row-key="id">
      <el-table-column prop="project_no" label="批次编号" width="150" />
      <el-table-column prop="project_name" label="项目名称" min-width="180" />
      <el-table-column prop="status" label="批次状态" width="100">
        <template #default="{ row }"><el-tag size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <!-- 动态列：各证书类型 -->
      <el-table-column v-for="tpl in templates" :key="tpl.name" :label="certTypeMap[tpl.name]" width="120" align="center">
        <template #default="{ row }">
          <el-tooltip :content="getTooltip(row, tpl.name)" placement="top">
            <div class="cert-cell" :class="getCertClass(row, tpl.name)">
              <span>{{ getCertIcon(row, tpl.name) }}</span>
            </div>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column label="缺失数量" width="100" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.missingTypes?.length" type="danger">{{ row.missingTypes.length }}</el-tag>
          <span v-else style="color:#67C23A">✓</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="goUpload(row)">去上传</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { useRouter } from 'vue-router'

const router = useRouter()
const projects = ref([])
const templates = ref([])
const records = ref([])
const certTypeMap = { quality:'质检证书', physical:'物理性能证书', radiation:'放射等级证书', origin:'产地证书', commercial:'商业发票', packing:'装箱单', customs:'报关单', insurance:'保险单', other:'其他' }

const stats = computed(() => {
  const today = new Date().toISOString().slice(0,10)
  const expiring = records.value.filter(r => r.expire_date && r.expire_date <= today && r.status !== 'archived').length
  const expired = records.value.filter(r => r.expire_date && r.expire_date < today && r.status === 'archived').length
  return {
    totalProjects: projects.value.length,
    missingCount: projectMissing.value.filter(p => p.missingTypes?.length > 0).reduce((s, p) => s + p.missingTypes.length, 0),
    complete: projects.value.filter(p => {
      const pRecs = records.value.filter(r => r.project?.id === p.id && r.status === 'archived')
      return templates.value.filter(t => t.is_required).every(t => pRecs.some(r => r.cert_type === t.name))
    }).length,
    expiring,
    expired,
  }
})

const projectMissing = computed(() => {
  const requiredTypes = templates.value.filter(t => t.is_required).map(t => t.name)
  return projects.value.map(p => {
    const pRecs = records.value.filter(r => r.project?.id === p.id && ['archived', 'approved'].includes(r.status))
    const pCerts = pRecs.map(r => r.cert_type)
    const missingTypes = requiredTypes.filter(t => !pCerts.includes(t))
    return { ...p, missingTypes }
  })
})

const getCertClass = (row, type) => {
  const rec = records.value.find(r => r.project?.id === row.id && r.cert_type === type)
  if (!rec) return 'missing'
  if (rec.status === 'archived') return 'ok'
  if (rec.status === 'approved') return 'ok'
  return 'pending'
}
const getCertIcon = (row, type) => {
  const rec = records.value.find(r => r.project?.id === row.id && r.cert_type === type)
  if (!rec) return '✗'
  if (rec.status === 'archived' || rec.status === 'approved') return '✓'
  return '○'
}
const getTooltip = (row, type) => {
  const rec = records.value.find(r => r.project?.id === row.id && r.cert_type === type)
  if (!rec) return `缺失：${certTypeMap[type]}`
  return `${certTypeMap[type]} - ${rec.status === 'archived' ? '已归档' : rec.status === 'approved' ? '已通过' : rec.status}`
}
const goUpload = (row) => { router.push(`/document/upload?project=${row.id}`) }

const loadAll = async () => {
  const [projRes, tplRes, recRes] = await Promise.all([
    api.get('project/projects/').catch(() => ({ data: { results: [] } })),
    api.get('certificate/templates/').catch(() => ({ data: { results: [] } })),
    api.get('certificate/records/').catch(() => ({ data: { results: [] } })),
  ])
  projects.value = projRes.data.results || projRes.data
  templates.value = (tplRes.data.results || tplRes.data).filter(t => t.is_required)
  records.value = recRes.data.results || recRes.data
}

onMounted(loadAll)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 12px; text-align:center }
.stat-card.warning { background:#fdf6ec }
.stat-card.danger { background:#fef0f0 }
.stat-card.success { background:#f0f9eb }
.stat-card.info { background:#f4f4f5 }
.stat-num { font-size:28px; font-weight:bold; line-height:1.2 }
.stat-label { font-size:12px; color:#888; margin-top:4px }
.cert-cell { text-align:center; font-size:16px; cursor:default }
.cert-cell.missing { color:#F56C6C }
.cert-cell.ok { color:#67C23A }
.cert-cell.pending { color:#E6A23C }
</style>
