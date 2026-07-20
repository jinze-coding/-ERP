<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>预警详情</h2>
        <el-tag :type="levelTag[alert.alert_level]" size="large" style="margin-top:6px">{{ levelMap[alert.alert_level] }}</el-tag>
      </div>
      <div>
        <el-button v-if="alert.status==='pending' || alert.status==='handling'" type="primary" @click="$router.push(`/alert/handle/${alert.id}`)">处理</el-button>
        <el-button @click="$router.push('/alert/list')">返回</el-button>
      </div>
    </div>

    <el-descriptions :column="2" border style="margin-top:16px">
      <el-descriptions-item label="预警编号">{{ alert.alert_no }}</el-descriptions-item>
      <el-descriptions-item label="预警类型">{{ typeMap[alert.alert_type] || alert.alert_type }}</el-descriptions-item>
      <el-descriptions-item label="预警级别">{{ levelMap[alert.alert_level] }}</el-descriptions-item>
      <el-descriptions-item label="关联批次">{{ alert.project_no || '-' }}</el-descriptions-item>
      <el-descriptions-item label="状态"><el-tag :type="statusTag[alert.status]">{{ statusMap[alert.status] }}</el-tag></el-descriptions-item>
      <el-descriptions-item label="来源">{{ alert.source || '-' }}</el-descriptions-item>
      <el-descriptions-item label="处理人">{{ alert.handler || '-' }}</el-descriptions-item>
      <el-descriptions-item label="创建时间">{{ alert.created_at }}</el-descriptions-item>
      <el-descriptions-item label="处理时间">{{ alert.handle_time || '-' }}</el-descriptions-item>
      <el-descriptions-item label="解决时间">{{ alert.resolved_time || '-' }}</el-descriptions-item>
    </el-descriptions>

    <el-card style="margin-top:16px">
      <template #header><b>预警标题</b></template>
      <div style="font-size:16px">{{ alert.title }}</div>
    </el-card>

    <el-card style="margin-top:16px">
      <template #header><b>预警内容</b></template>
      <div style="color:#555;white-space:pre-wrap">{{ alert.content || '(无)' }}</div>
    </el-card>

    <el-card style="margin-top:16px">
      <template #header><b>处理记录</b></template>
      <el-timeline v-if="alert.handle_records?.length">
        <el-timeline-item v-for="record in alert.handle_records" :key="record.id" :timestamp="record.created_at" placement="top">
          <el-card shadow="never">
            <b>{{ record.handler }}</b>：{{ record.handle_content }}
          </el-card>
        </el-timeline-item>
      </el-timeline>
      <el-empty v-else description="暂无处理记录" />
    </el-card>

    <el-card style="margin-top:16px" v-if="alert.remark">
      <template #header><b>备注</b></template>
      <div style="white-space:pre-wrap">{{ alert.remark }}</div>
    </el-card>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage } from '@/utils/api'
const route = useRoute()
const router = useRouter()
const alert = ref({})
const typeMap = { quality:'质量预警', delivery:'交货预警', payment:'付款预警', weighing:'过磅预警', transport:'运输预警', contract:'合同预警', inventory:'库存预警', safety:'安全预警' }
const levelMap = { info:'提示', warning:'警告', error:'严重', critical:'紧急' }
const levelTag = { info:'info', warning:'warning', error:'danger', critical:'danger' }
const statusMap = { pending:'待处理', handling:'处理中', resolved:'已解决', dismissed:'已驳回', closed:'已关闭' }
const statusTag = { pending:'warning', handling:'', resolved:'success', dismissed:'info', closed:'info' }
const load = async () => {
  try {
    const { data } = await api.get(`alert/alerts/${route.params.id}/`)
    alert.value = data
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '预警详情加载失败。'))
  }
}
onMounted(load)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; }
.page-header h2 { margin:0 }
</style>
