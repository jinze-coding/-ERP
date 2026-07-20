<template>
  <div class="contract-editor">
    <PageHeader
      eyebrow="CONTRACT WIZARD"
      :title="isEdit ? '修订合同草稿' : '新建合同'"
      description="复杂合同使用独立分步页面；付款比例、运输路线和数量均以当前合同为准，不预置示例业务口径。"
    >
      <el-button @click="leave">返回合同中心</el-button>
    </PageHeader>

    <div v-if="loadError" class="error-panel editor-error" role="alert">
      <span>{{ loadError }}</span><el-button size="small" type="danger" plain @click="load">重试</el-button>
    </div>

    <section class="erp-panel step-panel">
      <el-steps :active="step" finish-status="success" align-center>
        <el-step title="基本信息" /><el-step title="交易与标的" /><el-step title="资金与运输" /><el-step title="确认提交" />
      </el-steps>
    </section>
    <section class="erp-panel editor-panel" v-loading="loading">
      <el-alert v-if="submitError" class="submit-error" type="error" :closable="false" :title="submitError" />
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <template v-if="step === 0">
          <FormSection title="基本信息" description="合同号保存后不可在草稿修订中更换。">
            <div class="form-grid">
              <el-form-item label="合同类型" prop="contract_type" :error="serverErrors.contract_type">
                <el-segmented v-model="form.contract_type" :options="contractTypeOptions" />
              </el-form-item>
              <el-form-item label="合同号" prop="contract_no" :error="serverErrors.contract_no">
                <el-input v-model="form.contract_no" :disabled="isEdit" />
              </el-form-item>
            </div>
            <el-form-item label="合同标题" prop="title" :error="serverErrors.title"><el-input v-model="form.title" /></el-form-item>
            <div class="form-grid three">
              <el-form-item label="签约日期" prop="sign_date" :error="serverErrors.sign_date"><el-date-picker v-model="form.sign_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="履约开始" :error="serverErrors.start_date"><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="履约结束" :error="serverErrors.end_date"><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="生效日期" :error="serverErrors.effective_date"><el-date-picker v-model="form.effective_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            </div>
          </FormSection>
        </template>

        <template v-else-if="step === 1">
          <FormSection title="交易主体">
            <div class="form-grid">
              <el-form-item label="供应商 / 卖方" prop="supplier" :error="serverErrors.supplier">
                <el-select v-model="form.supplier" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code} - ${item.name}`" :value="item.id" /></el-select>
              </el-form-item>
              <el-form-item label="客户 / 买方" prop="customer" :error="serverErrors.customer">
                <el-select v-model="form.customer" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code} - ${item.name}`" :value="item.id" /></el-select>
              </el-form-item>
            </div>
          </FormSection>
          <FormSection title="货物与价格">
            <el-form-item label="货品名称" prop="goods_name" :error="serverErrors.goods_name"><el-input v-model="form.goods_name" placeholder="按合同填写货品名称" /></el-form-item>
            <div class="form-grid three">
              <el-form-item label="合同数量(吨)" prop="contract_qty" :error="serverErrors.contract_qty"><el-input-number v-model="form.contract_qty" :min="0.001" :precision="3" /></el-form-item>
              <el-form-item label="单价(元/吨)" :error="serverErrors.unit_price"><el-input-number v-model="form.unit_price" :min="0" :precision="2" /></el-form-item>
              <el-form-item label="合同总金额(元)" prop="total_amount" :error="serverErrors.total_amount"><el-input-number v-model="form.total_amount" :min="0" :precision="2" /></el-form-item>
            </div>
            <el-form-item label="计价方式" :error="serverErrors.pricing_mode"><el-input v-model="form.pricing_mode" placeholder="按合同原文填写；结算口径待业务确认" /></el-form-item>
          </FormSection>
        </template>

        <template v-else-if="step === 2">
          <FormSection title="付款结构" description="比例为空时不计算；两项均填写但合计不等于100%时仅提示复核。">
            <div class="form-grid">
              <el-form-item label="预付款比例(%)" :error="serverErrors.prepay_ratio"><el-input-number v-model="form.prepay_ratio" :min="0" :max="100" :precision="2" /></el-form-item>
              <el-form-item label="尾款比例(%)" :error="serverErrors.tailpay_ratio"><el-input-number v-model="form.tailpay_ratio" :min="0" :max="100" :precision="2" /></el-form-item>
            </div>
            <el-alert v-if="ratioNeedsReview" type="warning" :closable="false" :title="`两项比例合计为 ${ratioTotal}%，请按合同约定复核。`" />
          </FormSection>
          <FormSection title="运输与交付">
            <div class="form-grid">
              <el-form-item label="运输方式" :error="serverErrors.transport_mode"><el-input v-model="form.transport_mode" placeholder="按合同填写运输方式" /></el-form-item>
              <el-form-item label="发运地" :error="serverErrors.departure_place"><el-input v-model="form.departure_place" placeholder="按合同填写发运地" /></el-form-item>
              <el-form-item label="到站" :error="serverErrors.arrival_station"><el-input v-model="form.arrival_station" placeholder="按合同填写到站" /></el-form-item>
              <el-form-item label="卸货具体位置" :error="serverErrors.unload_place"><el-input v-model="form.unload_place" /></el-form-item>
            </div>
          </FormSection>
          <FormSection title="结算模板">
            <div class="form-grid three">
              <el-form-item label="税率模板" :error="serverErrors.tax_template"><el-input v-model="form.tax_template" /></el-form-item>
              <el-form-item label="质检模板" :error="serverErrors.qc_template"><el-input v-model="form.qc_template" /></el-form-item>
              <el-form-item label="奖惩模板" :error="serverErrors.reward_template"><el-input v-model="form.reward_template" /></el-form-item>
            </div>
          </FormSection>
        </template>

        <template v-else>
          <FormSection title="提交前确认" description="保存只生成草稿；保存并提交后由后端合同状态机进入待审核。">
            <dl class="review-grid">
              <div><dt>合同</dt><dd>{{ form.contract_no }} · {{ form.title }}</dd></div>
              <div><dt>类型</dt><dd>{{ typeLabel }}</dd></div>
              <div><dt>数量</dt><dd>{{ form.contract_qty == null ? '待确认' : `${Number(form.contract_qty).toLocaleString()} 吨` }}</dd></div>
              <div><dt>金额</dt><dd>¥ {{ Number(form.total_amount || 0).toLocaleString() }}</dd></div>
              <div><dt>付款</dt><dd>{{ ratioSummary }}</dd></div>
              <div><dt>路线</dt><dd>{{ form.departure_place || '待确认' }} → {{ form.arrival_station || '待确认' }} → {{ form.unload_place || '待确认' }}</dd></div>
            </dl>
            <el-form-item label="备注" :error="serverErrors.remark"><el-input v-model="form.remark" type="textarea" :rows="4" /></el-form-item>
            <el-alert v-if="ratioNeedsReview" type="warning" :closable="false" :title="`预付款与尾款合计为 ${ratioTotal}%，本次仅提示、不阻断保存。`" />
          </FormSection>
        </template>
      </el-form>
    </section>

    <footer class="editor-actions">
      <el-button @click="leave">取消</el-button>
      <el-button v-if="step > 0" @click="step--">上一步</el-button>
      <el-button v-if="step < 3" type="primary" @click="next">下一步</el-button>
      <template v-else>
        <el-button :loading="saving" @click="save(false)">保存草稿</el-button>
        <el-button type="warning" :loading="saving" @click="save(true)">保存并提交</el-button>
      </template>
    </footer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import FormSection from '@/components/FormSection.vue'
import PageHeader from '@/components/PageHeader.vue'
import { contractTypeOptions, normalizeContractFieldErrors } from '@/config/contract'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute()
const router = useRouter()
const formRef = ref()
const step = ref(0)
const loading = ref(false)
const saving = ref(false)
const partners = ref([])
const initialSnapshot = ref('')
const loadError = ref('')
const submitError = ref('')
const allowLeave = ref(false)
const serverErrors = reactive({})
const isEdit = computed(() => Boolean(route.params.id))

const emptyForm = () => ({
  contract_type: 'purchase', contract_no: '', title: '', supplier: null, customer: null,
  sign_date: '', start_date: '', end_date: '', effective_date: '', goods_name: '',
  contract_qty: null, unit_price: null, total_amount: null, pricing_mode: '',
  prepay_ratio: null, tailpay_ratio: null, transport_mode: '', departure_place: '',
  arrival_station: '', unload_place: '', tax_template: '', qc_template: '',
  reward_template: '', remark: '',
})
const form = reactive(emptyForm())
const rules = {
  contract_type: [{ required: true, message: '请选择合同类型', trigger: 'change' }],
  contract_no: [{ required: true, message: '请填写合同号', trigger: 'blur' }],
  title: [{ required: true, message: '请填写合同标题', trigger: 'blur' }],
  sign_date: [{ required: true, message: '请选择签约日期', trigger: 'change' }],
  supplier: [{ required: true, message: '请选择供应商', trigger: 'change' }],
  customer: [{ required: true, message: '请选择客户', trigger: 'change' }],
  goods_name: [{ required: true, message: '请填写货品名称', trigger: 'blur' }],
  contract_qty: [{ required: true, type: 'number', min: 0.001, message: '合同数量必须大于0', trigger: 'change' }],
  total_amount: [{ required: true, type: 'number', min: 0, message: '合同金额不能小于0', trigger: 'change' }],
}

const hasRatio = (value) => value !== null && value !== undefined && value !== ''
const ratioComplete = computed(() => hasRatio(form.prepay_ratio) && hasRatio(form.tailpay_ratio))
const ratioTotal = computed(() => ratioComplete.value ? Number(form.prepay_ratio) + Number(form.tailpay_ratio) : null)
const ratioNeedsReview = computed(() => ratioComplete.value && Math.abs(ratioTotal.value - 100) > 0.0001)
const typeLabel = computed(() => contractTypeOptions.find((item) => item.value === form.contract_type)?.label || form.contract_type)
const ratioSummary = computed(() => ratioComplete.value ? `${form.prepay_ratio}% + ${form.tailpay_ratio}%` : '待确认')
const dirty = computed(() => Boolean(initialSnapshot.value) && JSON.stringify(form) !== initialSnapshot.value)

const clearServerErrors = () => {
  Object.keys(serverErrors).forEach((key) => delete serverErrors[key])
  submitError.value = ''
}
const load = async () => {
  loading.value = true
  loadError.value = ''
  clearServerErrors()
  try {
    partners.value = await fetchAllPages(api, '/partner/partners/')
    Object.assign(form, emptyForm())
    if (isEdit.value) {
      const { data } = await api.get(`/contract/contracts/${route.params.id}/`)
      if (data.status !== 'draft') {
        allowLeave.value = true
        ElMessage.warning('只有草稿合同可以修订，已转到只读工作台。')
        await router.replace(`/contract/${route.params.id}`)
        return
      }
      Object.assign(form, data, {
        supplier: data.supplier?.id || data.supplier,
        customer: data.customer?.id || data.customer,
      })
    } else if (contractTypeOptions.some((item) => item.value === route.query.type)) {
      form.contract_type = route.query.type
    }
    initialSnapshot.value = JSON.stringify(form)
  } catch (error) {
    loadError.value = apiErrorMessage(error, '合同表单加载失败，请重试。')
  } finally {
    loading.value = false
  }
}
const next = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (valid) step.value += 1
}
const payload = () => {
  const value = { ...form }
  const readonlyFields = [
    'id', 'status', 'status_label', 'approval_status', 'approver', 'approval_date',
    'approval_remark', 'created_at', 'updated_at', 'supplier_name', 'customer_name',
    'contract_type_label', 'items', 'payment_stages', 'agreements', 'allowed_actions',
  ]
  readonlyFields.forEach((key) => delete value[key])
  if (isEdit.value) delete value.contract_no
  return value
}
const applyServerErrors = (error) => {
  const errors = normalizeContractFieldErrors(error)
  Object.assign(serverErrors, errors)
  submitError.value = errors.detail || errors.non_field_errors || ''
  const firstField = Object.keys(errors).find((key) => key !== 'detail' && key !== 'non_field_errors')
  if (firstField) formRef.value?.scrollToField?.(firstField)
  return Object.values(errors)[0] || apiErrorMessage(error, '合同保存失败，请检查表单。')
}
const save = async (submitAfter) => {
  clearServerErrors()
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    const response = isEdit.value
      ? await api.post(`/contract/contracts/${route.params.id}/revise/`, payload())
      : await api.post('/contract/contracts/', payload())
    if (submitAfter && response.data.status === 'draft') {
      try {
        await api.post(`/contract/contracts/${response.data.id}/submit/`)
      } catch (error) {
        initialSnapshot.value = JSON.stringify(form)
        allowLeave.value = true
        ElMessage.error(`草稿已保存，但提交审核失败：${apiErrorMessage(error, '请在合同工作台重试。')}`)
        await router.push(`/contract/${response.data.id}`)
        return
      }
    }
    initialSnapshot.value = JSON.stringify(form)
    allowLeave.value = true
    ElMessage.success(submitAfter ? '合同已提交审核' : '合同草稿已保存')
    await router.push(`/contract/${response.data.id}`)
  } catch (error) {
    ElMessage.error(applyServerErrors(error))
  } finally {
    saving.value = false
  }
}
const leave = () => router.push(isEdit.value ? `/contract/${route.params.id}` : '/contract')

onBeforeRouteLeave(async () => {
  if (allowLeave.value || !dirty.value) return true
  try {
    await ElMessageBox.confirm('合同内容尚未保存，确定离开吗？', '未保存提醒', { type: 'warning' })
    return true
  } catch {
    return false
  }
})
onMounted(load)
</script>

<style scoped>
.contract-editor { width: 100%; max-width: 1800px; margin: 0 auto; padding-bottom: 82px; }
.editor-error { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.step-panel { box-shadow: none !important; }
.editor-panel { min-height: 440px; margin-top: 16px; }
.submit-error { margin-bottom: 18px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 18px; }
.form-grid.three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.form-grid :deep(.el-select), .form-grid :deep(.el-date-editor), .form-grid :deep(.el-input-number) { width: 100%; }
.review-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin: 0 0 22px; }
.review-grid div { padding: 14px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.review-grid dt { color: var(--erp-text-muted); font-size: 11px; }
.review-grid dd { margin: 6px 0 0; color: var(--erp-navy-900); font-weight: 700; }
.editor-actions { position: fixed; right: 24px; bottom: 0; left: calc(var(--erp-sidebar-width) + 24px); z-index: 14; display: flex; justify-content: flex-end; gap: 8px; padding: 14px 20px; border: 1px solid var(--erp-border); border-bottom: 0; background: #fff; box-shadow: 0 -8px 24px rgba(14,31,50,.08); }
@media (max-width: 960px) { .editor-actions { right: 14px; left: 14px; } }
</style>
