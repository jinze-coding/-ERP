<template>
  <div class="project-editor">
    <PageHeader
      eyebrow="BATCH WIZARD"
      :title="isEdit ? (isDraft ? '修订批次草稿' : '查看批次') : '新建批次'"
      description="批次、合同关系与列次计划在同一事务中保存；启动后核心结构冻结。"
    >
      <el-button @click="leave">返回批次中心</el-button>
      <el-button v-if="isEdit && !isDraft" type="primary" @click="router.push(`/project/${route.params.id}/workbench`)">进入工作台</el-button>
    </PageHeader>

    <el-alert
      v-if="isEdit && !isDraft"
      type="info"
      :closable="false"
      title="该批次已进入执行流程，基本信息、合同关系和列次结构只读。请从工作台执行合法业务动作。"
      class="read-only-alert"
    />
    <section class="erp-panel step-panel">
      <el-steps :active="step" finish-status="success" align-center>
        <el-step title="基本信息" />
        <el-step title="合同关系" />
        <el-step title="路线与列次" />
        <el-step title="提交前检查" />
      </el-steps>
    </section>

    <section class="erp-panel editor-panel" v-loading="loading">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" :disabled="!isDraft">
        <template v-if="step === 0">
          <FormSection title="批次基本信息" description="批次编号保存后可在草稿修订时调整；如已有列次，修改编号需同步提交列次计划。">
            <div class="form-grid">
              <el-form-item label="批次编号" prop="project_no"><el-input v-model="form.project_no" placeholder="例如 BATCH-2026-001" /></el-form-item>
              <el-form-item label="批次名称" prop="project_name"><el-input v-model="form.project_name" placeholder="业务可识别的批次名称" /></el-form-item>
              <el-form-item label="交易链" prop="trade_chain">
                <el-select v-model="form.trade_chain" filterable clearable>
                  <el-option v-for="item in tradeChains" :key="item.id" :label="`${item.chain_no} · ${item.name}`" :value="item.id" />
                </el-select>
              </el-form-item>
              <el-form-item label="收货单位">
                <el-select v-model="form.receiver_partner" filterable clearable>
                  <el-option v-for="item in partners" :key="item.id" :label="`${item.code} · ${item.name}`" :value="item.id" />
                </el-select>
              </el-form-item>
            </div>
            <div class="form-grid three">
              <el-form-item label="开始日期"><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="结束日期"><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="当前状态"><el-input :model-value="projectStatusLabel(form.status)" disabled /></el-form-item>
            </div>
          </FormSection>
        </template>

        <template v-else-if="step === 1">
          <FormSection title="多合同关系" description="必须且只能设置一个主采购合同；其他合同按其业务角色挂接到同一批次。">
            <template #actions><el-button v-if="isDraft" type="primary" plain @click="addContract">添加合同</el-button></template>
            <div v-if="form.contract_bindings.length" class="relation-list">
              <article v-for="(binding, index) in form.contract_bindings" :key="binding.localKey" class="relation-row">
                <el-form-item :label="`合同 ${index + 1}`" required>
                  <el-select v-model="binding.contract" filterable @change="alignRole(binding)">
                    <el-option v-for="item in contracts" :key="item.id" :label="`${item.contract_no} · ${item.title}`" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="业务角色" required>
                  <el-select v-model="binding.role">
                    <el-option v-for="item in contractRoleOptions" :key="item.value" :label="item.label" :value="item.value" />
                  </el-select>
                </el-form-item>
                <el-form-item label="本批计划数量(吨)"><el-input-number v-model="binding.planned_qty" :min="0" :precision="3" controls-position="right" /></el-form-item>
                <el-form-item label="本批计划金额"><el-input-number v-model="binding.planned_amount" :min="0" :precision="2" controls-position="right" /></el-form-item>
                <el-checkbox v-model="binding.is_primary" label="主合同" @change="markPrimary(binding)" />
                <el-input v-model="binding.remark" placeholder="关系备注" />
                <el-button v-if="isDraft" link type="danger" @click="removeContract(index)">移除</el-button>
              </article>
            </div>
            <div v-else class="empty-state">尚未添加合同关系。</div>
          </FormSection>
        </template>

        <template v-else-if="step === 2">
          <FormSection title="路线与计划日期">
            <div class="form-grid">
              <el-form-item label="到站">
                <el-select v-model="form.arrival_station" filterable clearable>
                  <el-option v-for="item in sites" :key="item.id" :label="`${item.code || ''} ${item.name}`" :value="item.id" />
                </el-select>
              </el-form-item>
              <el-form-item label="卸货地点"><el-input v-model="form.unload_place" /></el-form-item>
            </div>
            <div class="form-grid three">
              <el-form-item label="计划发运"><el-date-picker v-model="form.plan_departure_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="计划到站"><el-date-picker v-model="form.plan_arrival_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="计划卸货"><el-date-picker v-model="form.plan_unload_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            </div>
          </FormSection>
          <FormSection title="列次计划" description="计划列数可配置，默认三列；这里仅维护草稿骨架，实际状态由铁路、到站和质检事实生成。">
            <template #actions><el-button v-if="isDraft" type="primary" plain @click="addTrain">添加列次</el-button></template>
            <el-table :data="form.train_plans" row-key="localKey">
              <el-table-column type="index" label="#" width="54" />
              <el-table-column label="列次序号" min-width="150"><template #default="{ row }"><el-input v-model="row.train_no" /></template></el-table-column>
              <el-table-column label="计划数量(吨)" min-width="180"><template #default="{ row }"><el-input-number v-model="row.planned_qty" :min="0" :precision="3" controls-position="right" /></template></el-table-column>
              <el-table-column label="备注" min-width="240"><template #default="{ row }"><el-input v-model="row.remark" /></template></el-table-column>
              <el-table-column v-if="isDraft" label="操作" width="80"><template #default="{ $index }"><el-button link type="danger" @click="removeTrain($index)">删除</el-button></template></el-table-column>
            </el-table>
          </FormSection>
        </template>

        <template v-else>
          <FormSection title="提交前检查" description="保存草稿不会启动流程；保存并提交将继续调用批次状态动作。若提交失败，草稿仍会保留。">
            <dl class="review-grid">
              <div><dt>批次</dt><dd>{{ form.project_no }} · {{ form.project_name }}</dd></div>
              <div><dt>交易链</dt><dd>{{ tradeChainLabel }}</dd></div>
              <div><dt>合同关系</dt><dd>{{ form.contract_bindings.length }} 份，主采购 {{ primaryPurchaseLabel }}</dd></div>
              <div><dt>列次计划</dt><dd>{{ form.train_plans.length }} 列，计划 {{ plannedTrainQty }}</dd></div>
              <div><dt>路线</dt><dd>{{ siteLabel }} → {{ form.unload_place || '待确认卸货地' }}</dd></div>
              <div><dt>日期</dt><dd>{{ form.plan_departure_date || '待定' }} → {{ form.plan_arrival_date || '待定' }}</dd></div>
            </dl>
            <el-form-item label="备注"><el-input v-model="form.remark" type="textarea" :rows="4" /></el-form-item>
            <el-alert v-if="validationMessage" type="warning" :closable="false" :title="validationMessage" />
            <div v-if="Object.keys(apiErrors).length" class="api-errors">
              <strong>后端校验未通过</strong>
              <p v-for="(message, field) in apiErrors" :key="field">{{ field }}：{{ message }}</p>
            </div>
          </FormSection>
        </template>
      </el-form>
    </section>

    <footer class="editor-actions">
      <el-button @click="leave">取消</el-button>
      <el-button v-if="step > 0" @click="step--">上一步</el-button>
      <el-button v-if="step < 3" type="primary" @click="next">下一步</el-button>
      <template v-else-if="isDraft">
        <el-button :loading="saving" @click="save(false)">保存草稿</el-button>
        <el-button type="warning" :loading="saving" @click="save(true)">保存并提交</el-button>
      </template>
    </footer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import FormSection from '@/components/FormSection.vue'
import PageHeader from '@/components/PageHeader.vue'
import {
  buildProjectPayload,
  contractRoleOptions,
  createDefaultTrainPlans,
  normalizeApiErrors,
  projectStatusLabel,
} from '@/config/project'

const route = useRoute()
const router = useRouter()
const formRef = ref()
const step = ref(0)
const loading = ref(false)
const saving = ref(false)
const initialSnapshot = ref('')
const tradeChains = ref([])
const contracts = ref([])
const partners = ref([])
const sites = ref([])
const apiErrors = reactive({})
let localKey = 0
const key = () => ++localKey

const isEdit = computed(() => Boolean(route.params.id))
const isDraft = computed(() => !isEdit.value || form.status === 'draft')
const form = reactive({
  project_no: '', project_name: '', status: 'draft', trade_chain: null,
  receiver_partner: null, arrival_station: null, unload_place: '',
  plan_departure_date: null, plan_arrival_date: null, plan_unload_date: null,
  start_date: null, end_date: null, remark: '',
  contract_bindings: [],
  train_plans: createDefaultTrainPlans().map((item) => ({ ...item, localKey: key() })),
})
const rules = {
  project_no: [{ required: true, message: '请填写批次编号', trigger: 'blur' }],
  project_name: [{ required: true, message: '请填写批次名称', trigger: 'blur' }],
  trade_chain: [{ required: true, message: '请选择交易链', trigger: 'change' }],
}

const selectedContract = (id) => contracts.value.find((item) => item.id === id)
const tradeChainLabel = computed(() => {
  const item = tradeChains.value.find((chain) => chain.id === form.trade_chain)
  return item ? `${item.chain_no} · ${item.name}` : '待关联'
})
const siteLabel = computed(() => sites.value.find((site) => site.id === form.arrival_station)?.name || '待确认到站')
const primaryPurchaseLabel = computed(() => {
  const binding = form.contract_bindings.find((item) => item.role === 'purchase' && item.is_primary)
  return selectedContract(binding?.contract)?.contract_no || '未设置'
})
const plannedTrainQty = computed(() => {
  const quantity = form.train_plans.reduce((total, item) => total + Number(item.planned_qty || 0), 0)
  return quantity ? `${quantity.toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨` : '待确认'
})
const validationMessage = computed(() => {
  const purchase = form.contract_bindings.filter((item) => item.role === 'purchase' && item.is_primary)
  if (purchase.length !== 1) return '必须且只能设置一个主采购合同。'
  if (!form.train_plans.length) return '当前未配置列次，请确认批次是否需要铁路执行骨架。'
  if (new Set(form.contract_bindings.map((item) => item.contract)).size !== form.contract_bindings.length) return '合同关系中存在重复合同。'
  if (new Set(form.train_plans.map((item) => item.train_no)).size !== form.train_plans.length) return '列次序号存在重复。'
  return ''
})

const addContract = () => form.contract_bindings.push({
  localKey: key(), contract: null, role: 'other', planned_qty: null,
  planned_amount: null, is_primary: false, remark: '',
})
const removeContract = (index) => form.contract_bindings.splice(index, 1)
const alignRole = (binding) => {
  const type = selectedContract(binding.contract)?.contract_type
  if (type === 'purchase' || type === 'sales' || type === 'processing') binding.role = type
}
const markPrimary = (binding) => {
  if (!binding.is_primary) return
  form.contract_bindings.forEach((item) => {
    if (item !== binding && item.role === binding.role) item.is_primary = false
  })
}
const addTrain = () => form.train_plans.push({
  localKey: key(), train_no: `T${String(form.train_plans.length + 1).padStart(2, '0')}`,
  planned_qty: null, remark: '',
})
const removeTrain = (index) => form.train_plans.splice(index, 1)

const load = async () => {
  loading.value = true
  try {
    const optionResponses = await Promise.all([
      api.get('/project/trade-chains/', { params: { page_size: 200 } }),
      api.get('/contract/contracts/', { params: { page_size: 500 } }),
      api.get('/partner/partners/', { params: { page_size: 500 } }),
      api.get('/partner/sites/', { params: { page_size: 500 } }),
    ])
    tradeChains.value = optionResponses[0].data.results || optionResponses[0].data
    contracts.value = optionResponses[1].data.results || optionResponses[1].data
    partners.value = optionResponses[2].data.results || optionResponses[2].data
    sites.value = optionResponses[3].data.results || optionResponses[3].data
    if (isEdit.value) {
      const [projectResponse, trainsResponse] = await Promise.all([
        api.get(`/project/projects/${route.params.id}/`),
        api.get('/project/train-groups/', { params: { project: route.params.id, page_size: 200 } }),
      ])
      const project = projectResponse.data
      Object.assign(form, {
        ...project,
        trade_chain: project.trade_chain?.id || project.trade_chain,
        receiver_partner: project.receiver_partner?.id || project.receiver_partner,
        arrival_station: project.arrival_station?.id || project.arrival_station,
        contract_bindings: (project.contract_links || []).map((item) => ({
          localKey: key(), contract: item.contract?.id || item.contract, role: item.role,
          planned_qty: item.planned_qty, planned_amount: item.planned_amount,
          is_primary: item.is_primary, remark: item.remark || '',
        })),
        train_plans: (trainsResponse.data.results || trainsResponse.data).map((item) => ({
          localKey: key(), train_no: item.train_no, planned_qty: item.planned_qty, remark: item.remark || '',
        })),
      })
    } else {
      addContract()
    }
    initialSnapshot.value = JSON.stringify(buildProjectPayload(form))
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '批次表单加载失败')
  } finally {
    loading.value = false
  }
}

const next = async () => {
  if (step.value === 0) {
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return
  }
  step.value += 1
}
const save = async (submitAfter) => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid || validationMessage.value) {
    step.value = validationMessage.value ? 3 : 0
    ElMessage.warning(validationMessage.value || '请补齐必填信息')
    return
  }
  Object.keys(apiErrors).forEach((field) => delete apiErrors[field])
  saving.value = true
  try {
    const payload = buildProjectPayload(form)
    const response = isEdit.value
      ? await api.post(`/project/projects/${route.params.id}/revise/`, payload)
      : await api.post('/project/projects/', payload)
    const projectId = response.data.id
    initialSnapshot.value = JSON.stringify(payload)
    if (submitAfter) {
      try {
        await api.post(`/project/projects/${projectId}/actions/submit-doc/`)
      } catch (submitError) {
        Object.assign(apiErrors, normalizeApiErrors(submitError))
        ElMessage.warning('草稿已保存，但提交检查未通过。')
        if (!isEdit.value) await router.replace(`/project/${projectId}/edit`)
        return
      }
      ElMessage.success('批次已保存并提交')
      router.push(`/project/${projectId}/workbench`)
    } else {
      ElMessage.success('批次草稿已保存')
      router.push(`/project/${projectId}/edit`)
    }
  } catch (error) {
    Object.assign(apiErrors, normalizeApiErrors(error))
    ElMessage.error('批次保存失败，请检查字段错误。')
  } finally {
    saving.value = false
  }
}
const leave = async () => {
  if (isDraft.value && JSON.stringify(buildProjectPayload(form)) !== initialSnapshot.value) {
    try {
      await ElMessageBox.confirm('批次内容尚未保存，确定离开吗？', '未保存提醒', { type: 'warning' })
    } catch { return }
  }
  router.push('/project')
}

onMounted(load)
</script>

<style scoped>
.project-editor { width: 100%; max-width: 1800px; margin: 0 auto; padding-bottom: 82px; }
.read-only-alert { margin-bottom: 16px; }
.step-panel { box-shadow: none !important; }
.editor-panel { min-height: 470px; margin-top: 16px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 18px; }
.form-grid.three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.form-grid :deep(.el-select), .form-grid :deep(.el-date-editor), .form-grid :deep(.el-input-number) { width: 100%; }
.relation-list { display: grid; gap: 12px; }
.relation-row { display: grid; grid-template-columns: minmax(250px, 1.4fr) minmax(140px, .8fr) minmax(150px, .8fr) minmax(160px, .8fr) auto minmax(180px, 1fr) auto; gap: 10px; align-items: end; padding: 14px; border: 1px solid var(--erp-border); border-radius: var(--erp-radius-sm); background: var(--erp-surface-soft); }
.relation-row :deep(.el-form-item) { margin-bottom: 0; }
.relation-row :deep(.el-select), .relation-row :deep(.el-input-number) { width: 100%; }
.review-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin: 0 0 22px; }
.review-grid div { padding: 14px; border: 1px solid var(--erp-border); border-radius: 6px; background: var(--erp-surface-soft); }
.review-grid dt { color: var(--erp-text-muted); font-size: 11px; }
.review-grid dd { margin: 6px 0 0; color: var(--erp-navy-900); font-weight: 700; }
.api-errors { margin-top: 14px; padding: 14px; border-left: 3px solid var(--erp-danger); background: #fff4f4; color: #8b3333; }
.api-errors p { margin: 6px 0 0; font-size: 12px; }
.empty-state { padding: 32px; text-align: center; color: var(--erp-text-muted); }
.editor-actions { position: fixed; right: 24px; bottom: 0; left: calc(var(--erp-sidebar-width) + 24px); z-index: 14; display: flex; justify-content: flex-end; gap: 8px; padding: 14px 20px; border: 1px solid var(--erp-border); border-bottom: 0; background: #fff; box-shadow: 0 -8px 24px rgba(14,31,50,.08); }
@media (max-width: 1500px) { .relation-row { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (max-width: 960px) { .editor-actions { right: 14px; left: 14px; } .relation-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
