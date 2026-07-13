<template>
  <div class="page-container">
    <div class="page-header">
      <h2>单证审核</h2>
    </div>
    <!-- 待审核列表 -->
    <el-tabs>
      <el-tab-pane label="待审核">
        <el-table :data="pendingList" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="cert_type" label="证书类型" width="130">
            <template #default="{ row }"><el-tag size="small">{{ certTypeMap[row.cert_type] || row.cert_type }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="certificate_no" label="证书编号" width="150" />
          <el-table-column prop="issuer" label="发证机构" min-width="150" />
          <el-table-column prop="issue_date" label="发证日期" width="110" />
          <el-table-column prop="file_path" label="文件" min-width="200" show-overflow-tooltip />
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" type="success" @click="approve(row)">通过</el-button>
              <el-button size="small" type="danger" @click="reject(row)">驳回</el-button>
              <el-button size="small" @click="openDetail(row)">详情</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="已审核">
        <el-table :data="reviewedList" stripe border style="margin-top:12px" row-key="id">
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="cert_type" label="证书类型" width="130">
            <template #default="{ row }"><el-tag size="small">{{ certTypeMap[row.cert_type] || row.cert_type }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="certificate_no" label="证书编号" width="150" />
          <el-table-column prop="status" label="结果" width="100">
            <template #default="{ row }"><el-tag :type="row.status==='approved'?'success':'danger'">{{ row.status==='approved'?'已通过':'已驳回' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="reviewer" label="审核人" width="100" />
          <el-table-column prop="reviewed_at" label="审核时间" width="160" />
          <el-table-column prop="review_remark" label="审核备注" min-width="150" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 审核弹窗 -->
    <el-dialog v-model="reviewDialogVisible" title="审核单证" width="480px">
      <el-form label-width="100px">
        <el-form-item label="批次">{{ reviewTarget?.project?.project_no }}</el-form-item>
        <el-form-item label="证书类型">{{ certTypeMap[reviewTarget?.cert_type] || reviewTarget?.cert_type }}</el-form-item>
        <el-form-item label="证书编号">{{ reviewTarget?.certificate_no }}</el-form-item>
        <el-form-item label="审核备注"><el-input v-model="reviewForm.review_remark" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewDialogVisible=false">取消</el-button>
        <el-button type="success" @click="submitReview('approved')">通过</el-button>
        <el-button type="danger" @click="submitReview('rejected')">驳回</el-button>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="单证详情" width="560px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="批次">{{ detail.project?.project_no }}</el-descriptions-item>
        <el-descriptions-item label="证书类型">{{ certTypeMap[detail.cert_type] || detail.cert_type }}</el-descriptions-item>
        <el-descriptions-item label="证书编号">{{ detail.certificate_no }}</el-descriptions-item>
        <el-descriptions-item label="发证机构">{{ detail.issuer }}</el-descriptions-item>
        <el-descriptions-item label="发证日期">{{ detail.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="到期日期">{{ detail.expire_date }}</el-descriptions-item>
        <el-descriptions-item label="文件路径" :span="2">{{ detail.file_path || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTag[detail.status]">{{ statusMap[detail.status] }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="审核备注" :span="2">{{ detail.review_remark || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'

const pendingList = ref([]), reviewedList = ref([])
const reviewDialogVisible = ref(false), detailVisible = ref(false)
const reviewTarget = ref(null), detail = ref(null)
const reviewForm = ref({ review_remark: '' })
const certTypeMap = { quality:'质检证书', physical:'物理性能证书', radiation:'放射等级证书', origin:'产地证书', commercial:'商业发票', packing:'装箱单', customs:'报关单', insurance:'保险单', other:'其他' }
const statusMap = { pending:'待上传', uploaded:'已上传', reviewing:'审核中', approved:'已通过', rejected:'已驳回', archived:'已归档', expired:'已过期' }
const statusTag = { pending:'info', uploaded:'warning', reviewing:'', approved:'success', rejected:'danger', archived:'info', expired:'danger' }

const loadData = async () => {
  const { data } = await api.get('certificate/records/')
  const list = data.results || data
  pendingList.value = list.filter(r => r.status === 'pending')
  reviewedList.value = list.filter(r => r.status === 'approved' || r.status === 'rejected')
}
const approve = (row) => { reviewTarget.value = row; reviewForm.value = { review_remark: '' }; reviewDialogVisible.value = true }
const reject = (row) => { reviewTarget.value = row; reviewForm.value = { review_remark: '' }; reviewDialogVisible.value = true }
const submitReview = async (status) => {
  if (status === 'rejected' && !reviewForm.value.review_remark.trim()) {
    ElMessage.warning('驳回时必须填写原因')
    return
  }
  const action = status === 'approved' ? 'approve' : 'reject'
  await api.post(`certificate/records/${reviewTarget.value.id}/${action}/`, {
    reason: reviewForm.value.review_remark,
  })
  reviewDialogVisible.value = false
  ElMessage.success(status === 'approved' ? '审核通过' : '已驳回')
  loadData()
}
const openDetail = async (row) => {
  const { data } = await api.get(`certificate/records/${row.id}/`)
  detail.value = data
  detailVisible.value = true
}

onMounted(loadData)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
