<template>
  <div class="page-container">
    <div class="page-header">
      <h2>质检模板</h2>
      <el-button type="primary" @click="openDialog()">+ 新增模板</el-button>
    </div>
    <el-table :data="records" stripe border style="margin-top:12px">
      <el-table-column prop="name" label="模板名称" min-width="200" />
      <el-table-column prop="inspection_items" label="检验项目" min-width="200">
        <template #default="{ row }">
          <span v-if="parsedItems(row).length">{{ parsedItems(row).map(i=>i.item).join('、') }}</span>
          <span v-else style="color:#999">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="grade_levels" label="等级标准" width="150">
        <template #default="{ row }">
          <span v-if="parsedGrades(row).length">{{ parsedGrades(row).map(g=>g.grade).join('/') }}</span>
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
        <el-form-item label="检验项目">
          <div v-for="(item, idx) in editing.items" :key="idx" class="item-row">
            <el-input v-model="item.item" placeholder="项目名" style="width:120px" />
            <el-input v-model="item.standard" placeholder="标准" style="width:120px" />
            <el-input v-model="item.method" placeholder="方法" style="width:100px" />
            <el-button type="danger" size="small" @click="editing.items.splice(idx,1)">删</el-button>
          </div>
          <el-button size="small" @click="editing.items.push({item:'',standard:'',method:''})">+ 添加检验项</el-button>
        </el-form-item>
        <el-form-item label="等级标准">
          <div v-for="(g, idx) in editing.grades" :key="idx" class="item-row">
            <el-input v-model="g.grade" placeholder="等级" style="width:80px" />
            <el-input v-model="g.min_weight" placeholder="最小量" style="width:100px" />
            <el-input v-model="g.description" placeholder="描述" style="flex:1" />
            <el-button type="danger" size="small" @click="editing.grades.splice(idx,1)">删</el-button>
          </div>
          <el-button size="small" @click="editing.grades.push({grade:'',min_weight:'',description:''})">+ 添加等级</el-button>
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
const editing = ref({ items: [], grades: [] })

const parsedItems = (row) => { try { return JSON.parse(row.inspection_items || '[]') } catch { return [] } }
const parsedGrades = (row) => { try { return JSON.parse(row.grade_levels || '[]') } catch { return [] } }

const loadRecords = async () => {
  const { data } = await api.get('templates/quality/')
  records.value = data.results || data
}
const openDialog = (row) => {
  if (row) {
    editing.value = {
      ...row,
      items: parsedItems(row),
      grades: parsedGrades(row),
    }
  } else {
    editing.value = { name: '', items: [], grades: [], is_active: true, remark: '' }
  }
  dialogVisible.value = true
}
const saveRecord = async () => {
  const payload = {
    ...editing.value,
    inspection_items: JSON.stringify(editing.value.items.filter(i => i.item)),
    grade_levels: JSON.stringify(editing.value.grades.filter(g => g.grade)),
  }
  const id = editing.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `templates/quality/${id}/` : 'templates/quality/'
  await api[method](url, payload)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadRecords()
}
const delRecord = (id) => ElMessageBox.confirm('确认删除？', '提示', { type: 'warning' })
  .then(() => api.delete(`templates/quality/${id}/`).then(() => { ElMessage.success('已删除'); loadRecords() }))

onMounted(loadRecords)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.page-header h2 { margin:0 }
.item-row { display:flex; gap:8px; align-items:center; margin-bottom:8px }
</style>
