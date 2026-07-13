<template>
  <div class="page-container">
    <div class="page-header">
      <h2>结算模板</h2>
      <el-button type="primary" @click="openDialog()">+ 新增模板</el-button>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="模板名称" min-width="200" />
      <el-table-column prop="settlement_method" label="结算方式" width="120">
        <template #default="{ row }">{{ methodMap[row.settlement_method] || row.settlement_method }}</template>
      </el-table-column>
      <el-table-column prop="price_unit" label="计价单位" width="120">
        <template #default="{ row }">{{ unitMap[row.price_unit] || row.price_unit }}</template>
      </el-table-column>
      <el-table-column prop="payment_stages" label="付款阶段" min-width="250">
        <template #default="{ row }">
          <span v-if="parsedStages(row).length">
            <span v-for="(s, i) in parsedStages(row)" :key="i" style="margin-right:8px">
              {{ s.stage }}.{{ s.name }} {{ s.ratio }}%
            </span>
          </span>
          <span v-else style="color:#999">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delRecord(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑模板' : '新增模板'" width="640px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="模板名称"><el-input v-model="editing.name" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="结算方式">
              <el-select v-model="editing.settlement_method" style="width:100%">
                <el-option v-for="(v,k) in methodMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计价单位">
              <el-select v-model="editing.price_unit" style="width:100%">
                <el-option v-for="(v,k) in unitMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="付款阶段">
          <div v-for="(s, idx) in editing.stages" :key="idx" class="stage-row">
            <el-input-number v-model="s.stage" :min="1" :max="10" style="width:80px" />
            <el-input v-model="s.name" placeholder="阶段名称" style="width:120px" />
            <el-input-number v-model="s.ratio" :min="0" :max="100" :precision="0" style="width:100px" />
            <span style="color:#888;font-size:12px">%</span>
            <el-input v-model="s.trigger" placeholder="触发条件" style="flex:1" />
            <el-button type="danger" size="small" @click="editing.stages.splice(idx,1)">删</el-button>
          </div>
          <el-button size="small" @click="editing.stages.push({stage:editing.stages.length+1,name:'',ratio:0,trigger:''})">+ 添加阶段</el-button>
        </el-form-item>
        <el-form-item label="启用"><el-switch v-model="editing.is_active" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveRecord">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const records = ref([])
const dialogVisible = ref(false)
const editing = ref({ stages: [] })
const methodMap = { by_weight: '按重量', by_quantity: '按数量', by_contract: '按合同总价' }
const unitMap = { ton: '元/吨', piece: '元/块', m2: '元/平方米', lump: '总价' }

const parsedStages = (row) => { try { return JSON.parse(row.payment_stages || '[]') } catch { return [] } }

const loadRecords = async () => {
  const { data } = await api.get('templates/settlement/')
  records.value = data.results || data
}
const openDialog = (row) => {
  editing.value = row ? { ...row, stages: parsedStages(row) } : { name: '', settlement_method: 'by_weight', price_unit: 'ton', stages: [], is_active: true, remark: '' }
  dialogVisible.value = true
}
const saveRecord = async () => {
  const payload = { ...editing.value, payment_stages: JSON.stringify(editing.value.stages.filter(s => s.name)) }
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `templates/settlement/${id}/` : 'templates/settlement/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadRecords()
}
const delRecord = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`templates/settlement/${id}/`).then(() => { ElMessage.success('已删除'); loadRecords() }))

onMounted(loadRecords)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
.stage-row { display:flex; gap:8px; align-items:center; margin-bottom:8px }
</style>
