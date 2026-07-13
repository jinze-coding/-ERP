<template>
  <div class="page-container">
    <div class="page-header">
      <h2>过磅计量</h2>
      <el-button type="primary" @click="openDialog()">+ 新建过磅记录</el-button>
    </div>

    <el-table :data="records" stripe border style="margin-top:12px">
      <el-table-column prop="weighing_no" label="过磅单号" width="150" />
      <el-table-column prop="project.project_no" label="项目编号" width="140" />
      <el-table-column prop="project.project_name" label="项目名称" min-width="160" show-overflow-tooltip />
      <el-table-column prop="vehicle.plate_no" label="车牌号" width="120" />
      <el-table-column prop="weighing_type" label="类型" width="130">
        <template #default="{ row }">
          <el-tag :type="typeTag[row.weighing_type]">{{ typeMap[row.weighing_type] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="weight" label="重量(吨)" width="100">
        <template #default="{ row }"><b>{{ row.weight }}</b></template>
      </el-table-column>
      <el-table-column prop="weighing_time" label="过磅时间" width="160" />
      <el-table-column prop="remark" label="备注" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="delRecord(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 计算净重提示 -->
    <el-alert v-if="netWeight" type="success" :closable="false" style="margin-top:16px">
      <template #title>
        根据当前项目最近的皮重和毛重计算：净重 = {{ netWeight.gross }} - {{ netWeight.tare }} = <b>{{ netWeight.net }} 吨</b>
      </template>
    </el-alert>

    <el-dialog v-model="dialogVisible" :title="editing.id ? '编辑过磅记录' : '新建过磅记录'" width="520px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="过磅单号"><el-input v-model="editing.weighing_no" :disabled="!!editing.id" /></el-form-item>
        <el-form-item label="项目">
          <el-select v-model="editing.project" value-key="id" style="width:100%" filterable @change="calcNet">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.project_no} - ${p.project_name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="车辆">
          <el-select v-model="editing.vehicle" value-key="id" style="width:100%">
            <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="过磅类型">
          <el-select v-model="editing.weighing_type" style="width:100%">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="重量(吨)">
          <el-input-number v-model="editing.weight" :min="0" :precision="3" style="width:100%" />
        </el-form-item>
        <el-form-item label="过磅时间">
          <el-date-picker v-model="editing.weighing_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width:100%" />
        </el-form-item>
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

const records = ref([]), projects = ref([]), vehicles = ref([])
const dialogVisible = ref(false)
const editing = ref({})
const netWeight = ref(null)

const typeMap = { tare:'皮重（空车）', gross_loaded:'毛重（装货后）', gross_arrived:'毛重（到货后）' }
const typeTag = { tare:'info', gross_loaded:'warning', gross_arrived:'success' }

const loadRecords = async () => {
  const { data } = await api.get('weighing/records/')
  records.value = data.results || data
}
const loadMeta = async () => {
  const [p, v] = await Promise.all([
    api.get('project/projects/').then(r => r.data.results || r.data),
    api.get('partner/vehicles/').then(r => r.data.results || r.data),
  ])
  projects.value = p; vehicles.value = v
}

const openDialog = (row) => {
  editing.value = row ? { ...row, project: row.project?.id, vehicle: row.vehicle?.id }
    : { weighing_no: '', project: null, vehicle: null, weighing_type: 'tare', weight: 0, weighing_time: null, remark: '' }
  dialogVisible.value = true
}

const calcNet = () => { netWeight.value = null }

const saveRecord = async () => {
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `weighing/records/${id}/` : 'weighing/records/'
  await api[method](url, editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadRecords()
}

const delRecord = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`weighing/records/${id}/`).then(() => { ElMessage.success('已删除'); loadRecords() }))

onMounted(() => { loadRecords(); loadMeta() })
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
</style>
