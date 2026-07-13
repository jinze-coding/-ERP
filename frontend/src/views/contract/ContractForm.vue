<template>
  <el-dialog v-model="visible" :title="form.id ? (readonly ? '合同详情' : '编辑合同') : '新建合同'" width="720px" @closed="reset">
    <el-form :model="form" label-width="100px" style="max-height:65vh;overflow-y:auto">
      <el-row :gutter="12">
        <el-col :span="12"><el-form-item label="合同号"><el-input v-model="form.contract_no" :disabled="!!form.id" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="签约日期"><el-date-picker v-model="form.sign_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
      </el-row>
      <el-form-item label="合同标题"><el-input v-model="form.title" /></el-form-item>
      <el-row :gutter="12">
        <el-col :span="12">
          <el-form-item label="供应商">
            <el-select v-model="form.supplier" value-key="id" style="width:100%" filterable>
              <el-option v-for="p in partners" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="客户">
            <el-select v-model="form.customer" value-key="id" style="width:100%" filterable>
              <el-option v-for="p in partners" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="12">
        <el-col :span="12"><el-form-item label="开始日期"><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="结束日期"><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
      </el-row>
      <el-row :gutter="12">
        <el-col :span="8"><el-form-item label="合同总金额"><el-input-number v-model="form.total_amount" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
        <el-col :span="8"><el-form-item label="执行状态"><el-tag effect="plain">{{ execStatusMap[form.status] || form.status || '草稿' }}</el-tag></el-form-item></el-col>
        <el-col :span="8"><el-form-item label="审批状态"><el-tag effect="plain">{{ approvalStatusMap[form.approval_status] || form.approval_status || '待审批' }}</el-tag></el-form-item></el-col>
      </el-row>

      <!-- 审批信息 -->
      <el-divider v-if="form.id" content-position="left">审批信息</el-divider>
      <el-row v-if="form.id" :gutter="12">
        <el-col :span="12"><el-form-item label="审批人"><el-input :model-value="form.approver || '由后端登录态记录'" disabled /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="审批时间"><el-date-picker v-model="form.approval_date" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" disabled /></el-form-item></el-col>
      </el-row>
      <el-form-item v-if="form.id" label="审批备注"><el-input v-model="form.approval_remark" type="textarea" disabled /></el-form-item>

      <!-- 合同明细 -->
      <el-divider content-position="left">合同明细</el-divider>
      <div v-if="!readonly" v-for="(item, idx) in form.items" :key="idx" class="item-block">
        <el-row :gutter="8">
          <el-col :span="8">
            <el-form-item label="产品" size="small" style="margin-bottom:8px">
              <el-select v-model="item.product" value-key="id" style="width:100%" filterable>
                <el-option v-for="p in products" :key="p.id" :label="`${p.code} - ${p.name}`" :value="p.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="5">
            <el-form-item label="数量" size="small" style="margin-bottom:8px">
              <el-input-number v-model="item.quantity" :min="0" :precision="3" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="5">
            <el-form-item label="单价" size="small" style="margin-bottom:8px">
              <el-input-number v-model="item.unit_price" :min="0" :precision="2" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="4" style="display:flex;align-items:flex-end;padding-bottom:6px">
            <el-button type="danger" size="small" @click="form.items.splice(idx,1)">删</el-button>
          </el-col>
        </el-row>
        <div style="color:#888;font-size:12px">金额：¥ {{ ((item.quantity||0)*(item.unit_price||0)).toLocaleString() }}</div>
      </div>
      <div v-if="!readonly" style="margin-top:8px">
        <el-button size="small" @click="form.items.push({product:null,quantity:1,unit_price:0})">+ 添加明细</el-button>
      </div>

      <!-- 只读时显示明细 -->
      <el-table v-if="readonly && form.items?.length" :data="form.items" stripe size="small" style="margin-top:8px">
        <el-table-column prop="product.name" label="产品" />
        <el-table-column prop="quantity" label="数量" />
        <el-table-column prop="unit_price" label="单价" />
        <el-table-column prop="amount" label="金额">
          <template #default="{ row }">¥ {{ Number(row.amount||0).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="delivered_quantity" label="已交货" />
      </el-table>

      <el-form-item label="备注" style="margin-top:12px"><el-input v-model="form.remark" type="textarea" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible=false">{{ readonly ? '关闭' : '取消' }}</el-button>
      <template v-if="!readonly">
        <el-button type="warning" @click="runAction('submit')" v-if="form.id && form.status==='draft'">提交审批</el-button>
        <el-button type="success" @click="runAction('approve')" v-if="form.id && form.status==='pending'">审批通过</el-button>
        <el-button type="danger" @click="runAction('reject')" v-if="form.id && form.status==='pending'">驳回</el-button>
        <el-button type="primary" @click="submit()">保存</el-button>
      </template>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import api from '@/api/axios'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const props = defineProps({ modelValue: Boolean, contractId: [Number, String], readonly: Boolean, contractType: String })
const emit = defineEmits(['update:modelValue', 'saved'])

const visible = ref(false)
const form = ref({ items: [] })
const partners = ref([])
const products = ref([])

const approvalStatusMap = { pending: '待审批', approved: '已审批', rejected: '已驳回' }
const execStatusMap = { draft: '草稿', pending: '待审核', approved: '审核通过', in_progress: '执行中', completed: '已完成', cancelled: '已取消' }

watch(() => props.modelValue, async (v) => {
  visible.value = v
  if (v) {
    await loadMeta()
    if (props.contractId) {
      const { data } = await api.get(`contract/contracts/${props.contractId}/`)
      form.value = { ...data, supplier: data.supplier?.id, customer: data.customer?.id }
    } else {
      form.value = { contract_type: props.contractType || 'purchase', contract_no: '', title: '', supplier: null, customer: null, sign_date: null, start_date: null, end_date: null, total_amount: 0, approval_status: 'pending', approver: '', approval_date: null, approval_remark: '', status: 'draft', remark: '', items: [] }
    }
  }
})

watch(visible, (v) => emit('update:modelValue', v))

const loadMeta = async () => {
  const [p, pr] = await Promise.all([
    api.get('partner/partners/').then(r => r.data.results || r.data),
    axios.get('/api/common/products/').then(r => r.data.results || r.data),
  ])
  partners.value = p; products.value = pr
}

const submit = async () => {
  const payload = { ...form.value }
  // 处理明细
  payload.items = (payload.items || []).filter(i => i.product).map(i => ({
    product: typeof i.product === 'object' ? i.product.id : i.product,
    quantity: i.quantity, unit_price: i.unit_price
  }))
  ;['status', 'approval_status', 'approver', 'approval_date', 'created_at', 'updated_at'].forEach(key => delete payload[key])
  const method = payload.id ? 'put' : 'post'
  const url = payload.id ? `contract/contracts/${payload.id}/` : 'contract/contracts/'
  await api[method](url, payload)
  ElMessage.success('保存成功')
  visible.value = false
  emit('saved')
}

const runAction = async (action) => {
  await api.post(`contract/contracts/${form.value.id}/${action}/`)
  ElMessage.success(action === 'approve' ? '审批通过' : action === 'reject' ? '已驳回' : '已提交审批')
  visible.value = false
  emit('saved')
}

const reset = () => { form.value = { items: [] } }
</script>

<style scoped>
.item-block { border: 1px solid #eee; border-radius: 4px; padding: 12px; margin-bottom: 8px; background: #fafafa; }
</style>
