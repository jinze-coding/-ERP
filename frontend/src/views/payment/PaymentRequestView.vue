<template>
  <div class="standard-page">
    <PageHeader eyebrow="FUNDS" title="付款申请" description="资料审核通过后发起资金申请；申请人、审批人和审批时间均由后端登录态记录。">
      <el-button type="primary" @click="openDrawer()">新增申请</el-button>
    </PageHeader>

    <section class="erp-panel filter-bar">
      <el-select v-model="filterStatus" placeholder="全部状态" clearable @change="loadData">
        <el-option v-for="(value, key) in statusMap" :key="key" :label="value" :value="key" />
      </el-select>
      <el-select v-model="filterType" placeholder="全部类型" clearable @change="loadData">
        <el-option v-for="(value, key) in typeMap" :key="key" :label="value" :value="key" />
      </el-select>
      <el-input v-model="keyword" placeholder="搜索申请单号或用途" clearable @input="applyFilters" />
    </section>

    <section class="erp-panel table-panel">
      <el-table :data="filteredRecords" stripe row-key="id" v-loading="loading">
        <el-table-column prop="request_no" label="申请单号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="partner_name" label="收款方" min-width="160" show-overflow-tooltip />
        <el-table-column prop="payment_type" label="类型" width="100"><template #default="{ row }"><el-tag effect="plain">{{ typeMap[row.payment_type] }}</el-tag></template></el-table-column>
        <el-table-column prop="amount" label="申请金额" width="150" align="right"><template #default="{ row }"><strong class="money">¥ {{ formatMoney(row.amount) }}</strong></template></el-table-column>
        <el-table-column prop="purpose" label="用途" min-width="160" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="105"><template #default="{ row }"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column prop="applicant" label="申请人" width="100" />
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" link type="success" @click="openApproval(row)">审批</el-button>
            <el-button v-if="row.status === 'draft'" link type="primary" @click="submitExisting(row)">提交</el-button>
            <el-button v-if="row.status === 'draft'" link @click="openDrawer(row)">编辑</el-button>
            <el-button v-if="row.status === 'draft'" link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <FormDrawer
      v-model="drawerVisible"
      :title="editing.id ? '编辑付款申请' : '新增付款申请'"
      :dirty="drawerDirty"
      :loading="saving"
      submit-text="保存并提交"
      show-continue
      @save-draft="saveRequest(false)"
      @save-continue="saveAndContinue"
      @submit="saveRequest(true)"
      @cancel="drawerDirty = false"
    >
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="业务关联" description="申请单号由后端自动生成。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="收款方" prop="partner"><el-select v-model="editing.partner" filterable><el-option v-for="item in partners" :key="item.id" :label="item.name" :value="item.id" /></el-select></el-form-item>
          </div>
        </FormSection>
        <FormSection title="金额与时间" description="金额单位为人民币元；80%比例需与合同保持一致。">
          <div class="form-grid">
            <el-form-item label="付款类型" prop="payment_type"><el-select v-model="editing.payment_type"><el-option v-for="(value, key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
            <el-form-item label="付款比例(%)"><el-input-number v-model="editing.ratio" :min="0" :max="100" :precision="2" /></el-form-item>
            <el-form-item label="申请金额(元)" prop="amount"><el-input-number v-model="editing.amount" :min="0.01" :precision="2" /></el-form-item>
            <el-form-item label="计划付款日期"><el-date-picker v-model="editing.plan_pay_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="付款信息">
          <el-form-item label="付款用途" prop="purpose"><el-input v-model="editing.purpose" /></el-form-item>
          <div class="form-grid">
            <el-form-item label="收款账户"><el-input v-model="editing.bank_account" /></el-form-item>
            <el-form-item label="开户银行"><el-input v-model="editing.bank_name" /></el-form-item>
          </div>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="approvalVisible" title="审批付款申请" width="480px">
      <div class="approval-summary"><span>{{ approvalTarget?.request_no }}</span><strong>¥ {{ formatMoney(approvalTarget?.amount) }}</strong></div>
      <el-form label-position="top"><el-form-item label="审批意见（驳回必填）"><el-input v-model="approvalReason" type="textarea" :rows="4" /></el-form-item></el-form>
      <template #footer>
        <el-button @click="approvalVisible = false">取消</el-button>
        <el-button type="danger" @click="decide('reject')">驳回</el-button>
        <el-button type="success" @click="decide('approve')">通过</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import StatusTag from '@/components/StatusTag.vue'

const records = ref([]), partners = ref([]), projects = ref([])
const loading = ref(false), saving = ref(false), drawerVisible = ref(false), drawerDirty = ref(false)
const approvalVisible = ref(false), approvalTarget = ref(null), approvalReason = ref('')
const formRef = ref(), editing = reactive({})
const filterStatus = ref(''), filterType = ref(''), keyword = ref('')
const statusMap = { draft: '草稿', pending: '待审批', approved: '已审批', rejected: '已驳回', paid: '已付款', cancelled: '已取消' }
const typeMap = { prepay: '预付款', installment: '进度款', final: '尾款', advance: '垫资款', other: '其他' }
const rules = {
  project: [{ required: true, message: '请选择关联批次', trigger: 'change' }],
  partner: [{ required: true, message: '请选择收款方', trigger: 'change' }],
  payment_type: [{ required: true, message: '请选择付款类型', trigger: 'change' }],
  amount: [{ required: true, type: 'number', min: 0.01, message: '申请金额必须大于0', trigger: 'change' }],
  purpose: [{ required: true, message: '请填写付款用途', trigger: 'blur' }],
}
const filteredRecords = computed(() => records.value.filter((item) =>
  (!filterStatus.value || item.status === filterStatus.value)
  && (!filterType.value || item.payment_type === filterType.value)
  && (!keyword.value || `${item.request_no} ${item.purpose}`.toLowerCase().includes(keyword.value.toLowerCase()))))

const loadData = async () => {
  loading.value = true
  try { const { data } = await api.get('/payment/requests/'); records.value = data.results || data } finally { loading.value = false }
}
const loadOptions = async () => {
  const [partnerResponse, projectResponse] = await Promise.all([api.get('/partner/partners/'), api.get('/project/projects/')])
  partners.value = partnerResponse.data.results || partnerResponse.data
  projects.value = projectResponse.data.results || projectResponse.data
}
const applyFilters = () => undefined
const openDrawer = (row) => {
  Object.keys(editing).forEach((key) => delete editing[key])
  Object.assign(editing, row ? { ...row, partner: row.partner?.id || row.partner, project: row.project?.id || row.project } : { payment_type: 'prepay', ratio: 80, amount: 0 })
  drawerDirty.value = Boolean(row) || true
  drawerVisible.value = true
}
const cleanPayload = () => {
  const payload = { ...editing }
  ;['id', 'request_no', 'status', 'applicant', 'applied_at', 'approver', 'approved_at', 'created_at', 'updated_at', 'partner_name', 'project_no'].forEach((key) => delete payload[key])
  return payload
}
const persist = async () => editing.id
  ? (await api.patch(`/payment/requests/${editing.id}/`, cleanPayload())).data
  : (await api.post('/payment/requests/', cleanPayload())).data
const saveRequest = async (submitAfter) => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    const saved = await persist()
    if (submitAfter && saved.status === 'draft') await api.post(`/payment/requests/${saved.id}/submit/`)
    drawerDirty.value = false
    drawerVisible.value = false
    ElMessage.success(submitAfter ? '申请已提交' : '草稿已保存')
    await loadData()
  } catch (error) { ElMessage.error(error.response?.data?.detail || '保存失败，请检查必填项和业务前置条件') } finally { saving.value = false }
}
const saveAndContinue = async () => { await saveRequest(false); if (!drawerVisible.value) openDrawer() }
const submitExisting = async (row) => {
  try { await api.post(`/payment/requests/${row.id}/submit/`); ElMessage.success('已提交审批'); loadData() } catch (error) { ElMessage.error(error.response?.data?.detail || '提交失败') }
}
const openApproval = (row) => { approvalTarget.value = row; approvalReason.value = ''; approvalVisible.value = true }
const decide = async (action) => {
  if (action === 'reject' && !approvalReason.value.trim()) return ElMessage.warning('驳回时必须填写原因')
  try {
    await api.post(`/payment/requests/${approvalTarget.value.id}/${action}/`, { reason: approvalReason.value })
    approvalVisible.value = false
    ElMessage.success(action === 'approve' ? '审批通过' : '已驳回')
    loadData()
  } catch (error) { ElMessage.error(error.response?.data?.detail || '审批失败') }
}
const remove = async (row) => {
  await ElMessageBox.confirm(`确认删除草稿 ${row.request_no}？`, '删除确认', { type: 'warning' })
  await api.delete(`/payment/requests/${row.id}/`)
  ElMessage.success('已删除')
  loadData()
}
const formatMoney = (value) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
onMounted(() => { loadData(); loadOptions() })
</script>

<style scoped>
.standard-page { width: 100%; max-width: none; margin: 0; }
.filter-bar { display: grid; grid-template-columns: 170px 170px minmax(220px, 1fr); gap: 10px; box-shadow: none !important; }
.table-panel { margin-top: 14px; padding: 0; overflow: hidden; }
.money { color: var(--erp-orange); }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.form-grid :deep(.el-select), .form-grid :deep(.el-input-number), .form-grid :deep(.el-date-editor) { width: 100%; }
.approval-summary { display: flex; justify-content: space-between; margin-bottom: 18px; padding: 14px; background: var(--erp-surface-soft); border-radius: 6px; }
.approval-summary strong { color: var(--erp-orange); }
@media (max-width: 680px) { .filter-bar, .form-grid { grid-template-columns: 1fr; } }
</style>
