<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次时间轴</h2>
    </div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      选择一个批次，查看其完整的生命周期时间轴（创建/状态变更/异常/运输/付款等所有事件）
    </el-alert>
    <el-table :data="projects" stripe border @row-click="goTimeline" row-key="id" style="cursor:pointer">
      <el-table-column prop="project_no" label="项目编号" width="150" />
      <el-table-column prop="project_name" label="项目名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="projectStatusType(row.status)">{{ projectStatusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="updated_at" label="更新时间" width="160" />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click.stop="goTimeline(row)">查看时间轴</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import { projectStatusLabel, projectStatusType } from '@/config/project'

const router = useRouter()
const projects = ref([])
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const goTimeline = (row) => {
  router.push(`/project/${row.id}/timeline`)
}

onMounted(loadProjects)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
