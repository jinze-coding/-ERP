<template>
  <div class="page-container">
    <div class="page-header">
      <h2>检验结果录入</h2>
      <el-button type="primary" @click="openDialog()">+ 录入结果</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" style="width:130px" @change="loadData">
        <el-option v-for="(v,k) in statusMap" :key="k" :label="v" :value="k" />
      </el-select>
      <el-input v-model="keyword" placeholder="结果单号/指标名称" size="small" style="width:200px" @change="loadData" clearable />
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="result_no" label="结果单号" width="150" />
      <el-table-column prop="sample_name" label="样品名称" min-width="150" />
      <el-table-column prop="indicator_name" label="指标名称" width="120" />
      <el-table-column prop="indicator_value" label="指标值" width="100" align="right">
        <template #default="{ row }"><b>{{ row.indicator_value }}</b></template>
      </el-table-column>
      <el-table-column prop="indicator_unit" label="单位" width="70" />
      <el-table-column prop="standard_value" label="标准值" width="100" />
      <el-table-column label="是否合格" width="100">
        <template #default="{ row }">
          <el-tag v-if="row.is_passed === true" type="success" size="small">合格</el-tag>
          <el-tag v-else-if="row.is_passed === false" type="danger" size="small">不合格</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column prop="tester" label="检测员" width="100" />
      <el-table-column prop="tested_at" label="检测时间" width="160" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusTag[row.status]">{{ statusMap[row.status] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="奖/扣/罚(元)" width="190">
        <template #default="{ row }">
          <span class="amount reward">{{ row.reward_amount || 0 }}</span> /
          <span class="amount deduction">{{ row.deduction_amount || 0 }}</span> /
          <span class="amount penalty">{{ row.penalty_amount || 0 }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="350" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status==='pending'" size="small" type="primary" @click="doComplete(row)">完成录入</el-button>
          <el-button v-if="row.status==='recorded' || row.status==='disputed'" size="small" type="success" @click="doVerify(row)">核实</el-button>
          <el-button v-if="row.status==='recorded' || row.status==='verified'" size="small" type="danger" @click="doDispute(row)">异议</el-button>
          <el-button v-if="row.status!=='pending'" size="small" type="warning" @click="openAdjustment(row)">调整金额</el-button>
          <el-button v-if="row.status==='pending'" size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑':'录入检验结果'" width="560px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="样品">
          <el-select v-model="editing.sample" value-key="id" style="width:100%" filterable :disabled="Boolean(editing.id)">
            <el-option v-for="s in samples" :key="s.id" :label="`${s.registration_no} - ${s.sample_name}`" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="指标名称"><el-input v-model="editing.indicator_name" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="指标值"><el-input-number v-model="editing.indicator_value" :precision="4" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="单位"><el-input v-model="editing.indicator_unit" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="标准值"><el-input v-model="editing.standard_value" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="标准下限"><el-input-number v-model="editing.standard_range_min" :precision="4" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="标准上限"><el-input-number v-model="editing.standard_range_max" :precision="4" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="检测方法"><el-input v-model="editing.test_method" /></el-form-item>
        <el-form-item label="是否合格"><el-switch v-model="editing.is_passed" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="adjustmentVisible" title="调整质检奖惩金额" width="500px">
      <el-form :model="adjustment" label-width="120px">
        <el-form-item label="金额类型" required>
          <el-select v-model="adjustment.field" style="width:100%">
            <el-option label="扣款金额" value="deduction_amount" />
            <el-option label="奖励金额" value="reward_amount" />
            <el-option label="罚款金额" value="penalty_amount" />
          </el-select>
        </el-form-item>
        <el-form-item label="调整后金额" required>
          <el-input-number v-model="adjustment.value" :min="0" :precision="2" style="width:100%" />
        </el-form-item>
        <el-form-item label="调整原因" required>
          <el-input v-model="adjustment.reason" type="textarea" :rows="3" />
        </el-form-item>
        <el-alert title="操作人和调整记录由服务器按当前登录用户留痕。" type="info" :closable="false" />
      </el-form>
      <template #footer>
        <el-button @click="adjustmentVisible=false">取消</el-button>
        <el-button type="primary" @click="submitAdjustment">确认调整</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const records = ref([]), samples = ref([])
const dialogVisible = ref(false), editing = ref({})
const adjustmentVisible = ref(false), adjustment = ref({}), adjustingRow = ref(null)
const filterStatus = ref(''), keyword = ref('')
const statusMap = { pending:'待录入', recorded:'已录入', verified:'已核实', disputed:'有异议' }
const statusTag = { pending:'info', recorded:'', verified:'success', disputed:'danger' }

const loadData = async () => {
  const { data } = await api.get('quality/results/')
  let list = (data.results || data)
  if (filterStatus.value) list = list.filter(r => r.status === filterStatus.value)
  if (keyword.value) list = list.filter(r => (r.result_no||'').includes(keyword.value) || (r.indicator_name||'').includes(keyword.value))
  records.value = list
}
const loadSamples = async () => {
  const { data } = await api.get('quality/samples/')
  samples.value = (data.results || data).filter(s => s.sample_status === 'completed')
}
const openDialog = () => { editing.value = {}; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, sample: row.sample?.id || row.sample }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `quality/results/${id}/` : 'quality/results/'
  const payload = {
    sample: editing.value.sample,
    indicator_name: editing.value.indicator_name,
    indicator_value: editing.value.indicator_value ?? null,
    indicator_unit: editing.value.indicator_unit || '',
    standard_value: editing.value.standard_value || '',
    standard_range_min: editing.value.standard_range_min ?? null,
    standard_range_max: editing.value.standard_range_max ?? null,
    is_passed: editing.value.is_passed ?? null,
    test_method: editing.value.test_method || '',
    remark: editing.value.remark || '',
  }
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
const doComplete = async (row) => {
  await api.post(`quality/results/${row.id}/complete/`)
  ElMessage.success('结果录入已完成')
  loadData()
}
const doVerify = async (row) => {
  await api.post(`quality/results/${row.id}/verify/`)
  ElMessage.success('结果已核实')
  loadData()
}
const doDispute = async (row) => {
  let reason
  try {
    const result = await ElMessageBox.prompt('请填写检验结果异议原因', '登记异议', {
      confirmButtonText: '提交异议',
      cancelButtonText: '取消',
      inputValidator: value => Boolean(value?.trim()) || '异议原因不能为空',
    })
    reason = result.value.trim()
  } catch {
    return
  }
  await api.post(`quality/results/${row.id}/dispute/`, { reason })
  ElMessage.success('异议已登记')
  loadData()
}
const openAdjustment = (row) => {
  adjustingRow.value = row
  adjustment.value = { field: 'deduction_amount', value: 0, reason: '' }
  adjustmentVisible.value = true
}
const submitAdjustment = async () => {
  if (!adjustment.value.reason?.trim()) {
    ElMessage.error('调整原因不能为空')
    return
  }
  await api.post(`quality/results/${adjustingRow.value.id}/adjust-amount/`, adjustment.value)
  adjustmentVisible.value = false
  ElMessage.success('金额调整已记录')
  loadData()
}

onMounted(() => { loadData(); loadSamples() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.amount.reward { color:#67c23a }
.amount.deduction, .amount.penalty { color:#f56c6c }
</style>
