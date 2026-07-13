<template>
  <div class="page-container">
    <div class="page-header"><h2>单证管理</h2><el-button type="primary" @click="dialogVisible=true">+ 新增证书</el-button></div>
    <el-alert type="info" :closable="false" style="margin:12px 0">
      质检证书、物理性能证书、放射等级证书等。支持上传附件。
    </el-alert>
    <el-table :data="certificates" stripe border style="margin-top:12px">
      <el-table-column prop="cert_no" label="证书编号" width="150" />
      <el-table-column prop="cert_type" label="证书类型" width="120">
        <template #default="{row}">{{certTypeMap[row.cert_type]||row.cert_type}}</template>
      </el-table-column>
      <el-table-column prop="project.project_name" label="关联项目" min-width="160" />
      <el-table-column prop="issue_date" label="发证日期" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{row}"><el-tag size="small">{{row.status}}</el-tag></template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="160" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button size="small">查看</el-button>
          <el-button size="small" type="danger">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="新增证书" width="520px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="证书编号"><el-input v-model="editing.cert_no" /></el-form-item>
        <el-form-item label="证书类型">
          <el-select v-model="editing.cert_type" style="width:100%">
            <el-option v-for="(v,k) in certTypeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联项目">
          <el-select v-model="editing.project" value-key="id" style="width:100%" clearable filterable>
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="发证日期"><el-date-picker v-model="editing.issue_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveCert">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const certificates = ref([]), projects = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const certTypeMap = { quality:'质检证书', physical:'物理性能证书', radiation:'放射等级证书', other:'其他证书' }

const loadCerts = async () => { certificates.value = [] }
const loadProjects = async () => {
  const { data } = await api.get('project/projects/')
  projects.value = data.results || data
}
const saveCert = async () => {
  ElMessage.success('证书保存成功（模块开发中）')
  dialogVisible.value = false
}
onMounted(() => { loadCerts(); loadProjects() })
</script>
<style scoped>.page-container{padding:16px}.page-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.page-header h2{margin:0}</style>
