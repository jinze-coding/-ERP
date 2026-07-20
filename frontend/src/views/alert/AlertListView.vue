<template>
  <div class="page-container">
    <div class="page-header"><h2>预警列表</h2>
      <el-button type="primary" @click="openCreate">+ 新增预警</el-button>
    </div>
    <div class="filter-row">
      <el-select v-model="filterType" placeholder="预警类型" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="filterLevel" placeholder="预警级别" clearable size="small" style="width:120px" @change="loadData">
        <el-option v-for="(v,k) in levelMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="处理状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" size="small" value-format="YYYY-MM-DD" style="width:260px" @change="loadData" />
    </div>
    <el-row :gutter="12" style="margin-bottom:12px">
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.critical }}</div><div class="stat-label">紧急</div></div></el-col>
      <el-col :span="4"><div class="stat-card warning"><div class="stat-num">{{ stats.pending }}</div><div class="stat-label">待处理</div></div></el-col>
      <el-col :span="4"><div class="stat-card success"><div class="stat-num">{{ stats.resolved }}</div><div class="stat-label">已解决</div></div></el-col>
    </el-row>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id"
      @row-click="row => $router.push(`/alert/detail/${row.id}`)">
      <el-table-column prop="alert_no" label="预警编号" width="180" />
      <el-table-column prop="alert_type" label="类型" width="100">
        <template #default="{row}"><el-tag size="small">{{ typeMap[row.alert_type] || row.alert_type }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="alert_level" label="级别" width="80">
        <template #default="{row}"><el-tag :type="levelTag[row.alert_level]" size="small">{{ levelMap[row.alert_level] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="title" label="预警标题" min-width="250" />
      <el-table-column prop="project_no" label="批次" width="130" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag :type="statusTag[row.status]" size="small">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="handler" label="处理人" width="100" />
      <el-table-column prop="created_at" label="创建时间" width="160" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{row}">
          <el-button v-if="row.status==='pending' || row.status==='handling'" size="small" type="primary" @click.stop="$router.push(`/alert/handle/${row.id}`)">处理</el-button>
          <el-button size="small" @click.stop="$router.push(`/alert/detail/${row.id}`)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" title="新增预警" width="560px">
      <el-form :model="editing" label-width="100px">
        <el-row :gutter="12"><el-col :span="12"><el-form-item label="预警类型"><el-select v-model="editing.alert_type" style="width:100%"><el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="预警级别"><el-select v-model="editing.alert_level" style="width:100%"><el-option v-for="(v,k) in levelMap" :key="k" :label="v" :value="k" /></el-select></el-form-item></el-col></el-row>
        <el-form-item label="预警标题"><el-input v-model="editing.title" /></el-form-item>
        <el-form-item label="预警内容"><el-input v-model="editing.content" type="textarea" rows="3" /></el-form-item>
        <el-form-item label="关联批次"><el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable><el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" /></el-select></el-form-item>
        <el-form-item label="来源"><el-input v-model="editing.source" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'
const records = ref([]), projects = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterType = ref(''), filterLevel = ref(''), filterStatus = ref(''), dateRange = ref([])
const typeMap = { quality:'质量预警', delivery:'交货预警', payment:'付款预警', weighing:'过磅预警', transport:'运输预警', contract:'合同预警', inventory:'库存预警', safety:'安全预警' }
const levelMap = { info:'提示', warning:'警告', error:'严重', critical:'紧急' }
const levelTag = { info:'info', warning:'warning', error:'danger', critical:'danger' }
const statusMap = { pending:'待处理', handling:'处理中', resolved:'已解决', dismissed:'已驳回', closed:'已关闭' }
const statusTag = { pending:'warning', handling:'', resolved:'success', dismissed:'info', closed:'info' }
const stats = computed(() => ({
  critical: records.value.filter(r => r.alert_level === 'critical' && r.status !== 'resolved').length,
  pending: records.value.filter(r => r.status === 'pending').length,
  resolved: records.value.filter(r => r.status === 'resolved').length,
}))
const loadData = async () => {
  try {
    records.value = await fetchAllPages(api, 'alert/alerts/', {
      params: {
        alert_type: filterType.value || undefined,
        alert_level: filterLevel.value || undefined,
        status: filterStatus.value || undefined,
        start_date: dateRange.value?.[0] || undefined,
        end_date: dateRange.value?.[1] || undefined,
      },
    })
  } catch (error) {
    records.value = []
    ElMessage.error(apiErrorMessage(error, '预警列表加载失败。'))
  }
}
const loadProjects = async () => {
  try {
    projects.value = await fetchAllPages(api, 'project/projects/')
  } catch (error) {
    projects.value = []
    ElMessage.error(apiErrorMessage(error, '批次数据加载失败。'))
  }
}
const openCreate = () => { editing.value = {}; dialogVisible.value = true }
const submit = async () => {
  try {
    await api.post('alert/alerts/', editing.value)
    dialogVisible.value = false
    ElMessage.success('预警已创建')
    await loadData()
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '预警创建失败。'))
  }
}
onMounted(() => { loadData(); loadProjects() })
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:12px 10px; text-align:center }
.stat-card.danger { background:#fef0f0; } .stat-card.warning { background:#fdf6ec; } .stat-card.success { background:#f0f9eb; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
