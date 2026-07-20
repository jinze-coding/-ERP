<template>
  <div class="page-container">
    <div class="page-header"><h2>预警处理</h2></div>

    <el-card style="margin-bottom:16px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="预警编号">{{ alert.alert_no }}</el-descriptions-item>
        <el-descriptions-item label="预警类型">{{ typeMap[alert.alert_type] || alert.alert_type }}</el-descriptions-item>
        <el-descriptions-item label="预警级别"><el-tag :type="levelTag[alert.alert_level]">{{ levelMap[alert.alert_level] }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="关联批次">{{ alert.project_no || '-' }}</el-descriptions-item>
        <el-descriptions-item label="预警标题" :span="2">{{ alert.title }}</el-descriptions-item>
        <el-descriptions-item label="预警内容" :span="2">{{ alert.content || '(无)' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card style="margin-bottom:16px">
      <template #header><b>历史处理记录</b></template>
      <el-timeline v-if="alert.handle_records?.length">
        <el-timeline-item v-for="record in alert.handle_records" :key="record.id" :timestamp="record.created_at" placement="top">
          <b>{{ record.handler }}</b>：{{ record.handle_content }}
        </el-timeline-item>
      </el-timeline>
      <el-empty v-else description="暂无处理记录" />
    </el-card>

    <el-card>
      <template #header><b>提交处理</b></template>
      <el-form :model="form" label-width="100px">
        <el-form-item label="处理方式">
          <el-radio-group v-model="form.handle_type">
            <el-radio label="resolved">处理完成</el-radio>
            <el-radio label="handling">持续处理中</el-radio>
            <el-radio label="dismissed">驳回预警</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="处理说明">
          <el-input v-model="form.handle_content" type="textarea" rows="4" placeholder="请填写处理说明..." />
        </el-form-item>
        <el-form-item label="处理人"><el-input model-value="由当前登录用户自动记录" disabled /></el-form-item>
        <el-form-item>
          <el-button type="primary" @click="submit" :loading="loading">提交处理</el-button>
          <el-button @click="$router.push('/alert/list')">取消</el-button>
        </el-form-item>
      </el-form>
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
const loading = ref(false)
const form = ref({ handle_type: 'resolved', handle_content: '' })
const typeMap = { quality:'质量预警', delivery:'交货预警', payment:'付款预警', weighing:'过磅预警', transport:'运输预警', contract:'合同预警', inventory:'库存预警', safety:'安全预警' }
const levelMap = { info:'提示', warning:'警告', error:'严重', critical:'紧急' }
const levelTag = { info:'info', warning:'warning', error:'danger', critical:'danger' }
const load = async () => {
  try {
    const { data } = await api.get(`alert/alerts/${route.params.id}/`)
    alert.value = data
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '预警详情加载失败。'))
  }
}
const submit = async () => {
  if (!form.value.handle_content.trim()) { ElMessage.warning('请填写处理说明'); return }
  loading.value = true
  try {
    await api.post(`alert/alerts/${route.params.id}/handle/`, form.value)
    ElMessage.success('处理已提交')
    router.push('/alert/list')
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '预警处理提交失败。'))
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
