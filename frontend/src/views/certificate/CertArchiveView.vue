<template>
  <div class="page-container">
    <div class="page-header">
      <h2>单证归档</h2>
    </div>
    <div class="filter-row">
      <el-select v-model="filterProject" placeholder="批次" clearable size="small" style="width:200px" @change="loadData">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
      </el-select>
      <el-select v-model="filterType" placeholder="证书类型" clearable size="small" style="width:150px" @change="loadData">
        <el-option v-for="(v,k) in certTypeMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="证书编号/归档位置" size="small" style="width:180px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project.project_no" label="批次" width="130" />
      <el-table-column prop="cert_type" label="证书类型" width="130">
        <template #default="{ row }"><el-tag size="small">{{ certTypeMap[row.cert_type] || row.cert_type }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="certificate_no" label="证书编号" width="150" />
      <el-table-column prop="issuer" label="发证机构" min-width="150" />
      <el-table-column prop="issue_date" label="发证日期" width="110" />
      <el-table-column prop="expire_date" label="到期日期" width="110" :class-name="isExpiringClass">
        <template #default="{ row }">
          <span :style="{ color: isExpiring(row) ? '#F56C6C' : 'inherit' }">{{ row.expire_date }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="archive_location" label="归档位置" width="150" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status==='archived'?'success':'warning'" size="small">{{ row.status==='archived'?'已归档': statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='approved'" size="small" type="primary" @click="openArchive(row)">归档</el-button>
          <el-button size="small" @click="openDetail(row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 归档弹窗 -->
    <el-dialog v-model="archiveDialogVisible" title="归档证书" width="480px">
      <el-form label-width="110px">
        <el-form-item label="证书">{{ certTypeMap[archiveTarget?.cert_type] }} - {{ archiveTarget?.certificate_no }}</el-form-item>
        <el-form-item label="归档位置"><el-input v-model="archiveForm.archive_location" placeholder="如：档案室A区-03-05" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="archiveDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submitArchive">确认归档</el-button>
      </template>
    </el-dialog>

    <!-- 详情 -->
    <el-dialog v-model="detailVisible" title="单证详情" width="560px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="批次">{{ detail.project?.project_no }}</el-descriptions-item>
        <el-descriptions-item label="证书类型">{{ certTypeMap[detail.cert_type] }}</el-descriptions-item>
        <el-descriptions-item label="证书编号">{{ detail.certificate_no }}</el-descriptions-item>
        <el-descriptions-item label="发证机构">{{ detail.issuer }}</el-descriptions-item>
        <el-descriptions-item label="发证日期">{{ detail.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="到期日期">{{ detail.expire_date }}</el-descriptions-item>
        <el-descriptions-item label="文件路径" :span="2">{{ detail.file_path || '-' }}</el-descriptions-item>
        <el-descriptions-item label="审核备注">{{ detail.review_remark || '-' }}</el-descriptions-item>
        <el-descriptions-item label="归档位置">{{ detail.archive_location || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const records = ref([]), projects = ref([])
const archiveDialogVisible = ref(false), detailVisible = ref(false)
const archiveTarget = ref(null), detail = ref(null)
const archiveForm = ref({ archive_location: '' })
const filterProject = ref(''), filterType = ref(''), keyword = ref('')
const certTypeMap = { quality:'质检证书', physical:'物理性能证书', radiation:'放射等级证书', origin:'产地证书', commercial:'商业发票', packing:'装箱单', customs:'报关单', insurance:'保险单', other:'其他' }
const statusMap = { pending:'待上传', uploaded:'已上传', reviewing:'审核中', approved:'已通过', rejected:'已驳回', archived:'已归档', expired:'已过期' }

const isExpiring = (row) => {
  if (!row.expire_date) return false
  const days = (new Date(row.expire_date) - new Date()) / 86400000
  return days <= 30 && days > 0
}
const isExpiringClass = (params) => isExpiring(params.row) ? 'expiring-cell' : ''

const loadData = async () => {
  const params = new URLSearchParams()
  if (filterProject.value) params.append('project', filterProject.value)
  const url = 'certificate/records/' + (params.toString() ? '?' + params.toString() : '')
  const { data } = await api.get(url)
  let list = data.results || data
  if (filterType.value) list = list.filter(r => r.cert_type === filterType.value)
  if (keyword.value) list = list.filter(r => (r.certificate_no||'').includes(keyword.value) || (r.archive_location||'').includes(keyword.value))
  records.value = list
}
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const openArchive = (row) => { archiveTarget.value = row; archiveForm.value = { archive_location: row.archive_location || '' }; archiveDialogVisible.value = true }
const submitArchive = async () => {
  await api.patch(`certificate/records/${archiveTarget.value.id}/`, {
    status: 'archived',
    archived_at: new Date().toISOString(),
    archive_location: archiveForm.value.archive_location,
  })
  archiveDialogVisible.value = false
  ElMessage.success('归档成功')
  loadData()
}
const openDetail = async (row) => {
  const { data } = await api.get(`certificate/records/${row.id}/`)
  detail.value = data; detailVisible.value = true
}

onMounted(() => { loadData(); loadProjects() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
