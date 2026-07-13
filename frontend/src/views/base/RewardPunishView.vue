<template>
  <div class="page-container">
    <div class="page-header">
      <h2>奖惩模板</h2>
      <el-button type="primary" @click="openDialog()">+ 新增模板</el-button>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="模板名称" min-width="200" />
      <el-table-column prop="rules" label="奖惩规则" min-width="300">
        <template #default="{ row }">
          <span v-if="parsedRules(row).length">
            <span v-for="(r, i) in parsedRules(row)" :key="i">
              <el-tag :type="r.type==='reward'?'success':'danger'" size="small" style="margin-right:4px">
                {{ r.type==='reward'?'奖':'惩'}}
              </el-tag>{{ r.condition }} {{ r.amount }}元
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

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑模板' : '新增模板'" width="600px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="模板名称"><el-input v-model="editing.name" /></el-form-item>
        <el-form-item label="奖惩规则">
          <div v-for="(r, idx) in editing.rules" :key="idx" class="rule-row">
            <el-select v-model="r.type" style="width:90px">
              <el-option label="奖励" value="reward" />
              <el-option label="惩罚" value="punishment" />
            </el-select>
            <el-input v-model="r.condition" placeholder="触发条件（如：提前1天）" style="flex:1" />
            <el-input v-model.number="r.amount" placeholder="金额（元）" style="width:120px" type="number" />
            <el-button type="danger" size="small" @click="editing.rules.splice(idx,1)">删</el-button>
          </div>
          <el-button size="small" @click="editing.rules.push({type:'reward',condition:'',amount:0})">+ 添加规则</el-button>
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
const editing = ref({ rules: [] })

const parsedRules = (row) => { try { return JSON.parse(row.rules || '[]') } catch { return [] } }

const loadRecords = async () => {
  const { data } = await api.get('templates/reward-punishment/')
  records.value = data.results || data
}
const openDialog = (row) => {
  editing.value = row ? { ...row, rules: parsedRules(row) } : { name: '', rules: [{type:'reward',condition:'',amount:0}], is_active: true, remark: '' }
  dialogVisible.value = true
}
const saveRecord = async () => {
  const payload = { ...editing.value, rules: JSON.stringify(editing.value.rules.filter(r => r.condition)) }
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `templates/reward-punishment/${id}/` : 'templates/reward-punishment/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadRecords()
}
const delRecord = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`templates/reward-punishment/${id}/`).then(() => { ElMessage.success('已删除'); loadRecords() }))

onMounted(loadRecords)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
.rule-row { display:flex; gap:8px; align-items:center; margin-bottom:8px }
</style>
