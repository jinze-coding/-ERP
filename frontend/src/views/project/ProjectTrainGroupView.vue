<template>
  <div class="train-group-page">
    <PageHeader
      eyebrow="TRAIN GROUPS"
      :title="`${project.project_no || ''} 列次管理`"
      description="列次是批次下的真实执行骨架；启动后或存在铁路/送检引用时不可改动结构。"
    >
      <el-button @click="router.push(`/project/${route.params.id}/workbench`)">返回工作台</el-button>
      <el-button v-if="editable" type="primary" @click="openCreate">添加列次</el-button>
    </PageHeader>

    <el-alert v-if="!editable && project.id" type="info" :closable="false" title="当前批次已启动，列次结构只读；实际状态由下游业务事实展示。" />
    <section class="erp-panel table-panel">
      <el-table v-loading="loading" :data="trains" row-key="id" stripe>
        <el-table-column prop="train_group_code" label="列次编号" min-width="180" />
        <el-table-column prop="train_no" label="列次序号" width="120" />
        <el-table-column label="计划 / 实际数量" min-width="180">
          <template #default="{ row }"><strong>{{ formatWeight(row.planned_qty) }}</strong><span class="muted">实际 {{ formatWeight(row.actual_qty) }}</span></template>
        </el-table-column>
        <el-table-column label="铁路计划" min-width="220">
          <template #default="{ row }">
            <div v-if="row.railway_plans.length" class="fact-list"><span v-for="item in row.railway_plans" :key="item.id">{{ item.plan_no }} · {{ item.status }}</span></div>
            <span v-else class="muted">尚无关联铁路计划</span>
          </template>
        </el-table-column>
        <el-table-column label="送检任务" min-width="220">
          <template #default="{ row }">
            <div v-if="row.inspection_requests.length" class="fact-list"><span v-for="item in row.inspection_requests" :key="item.id">{{ item.request_no }} · {{ item.status }}</span></div>
            <span v-else class="muted">尚无关联送检任务</span>
          </template>
        </el-table-column>
        <el-table-column label="事实状态" width="120"><template #default="{ row }"><el-tag>{{ trainStatusLabel(row.status) }}</el-tag></template></el-table-column>
        <el-table-column prop="remark" label="备注" min-width="180" show-overflow-tooltip />
        <el-table-column v-if="editable" label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" :disabled="hasReferences(row)" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" :disabled="hasReferences(row)" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="!loading && !trains.length" class="empty-state">尚未配置列次。</div>
    </section>

    <FormDrawer
      v-model="drawerVisible"
      :title="editing.id ? '编辑列次' : '添加列次'"
      :dirty="dirty"
      :loading="saving"
      :show-draft="false"
      submit-text="保存"
      @submit="save"
    >
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <el-form-item label="列次序号" prop="train_no"><el-input v-model="editing.train_no" placeholder="例如 T01" /></el-form-item>
        <el-form-item label="计划数量(吨)"><el-input-number v-model="editing.planned_qty" :min="0" :precision="3" controls-position="right" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="4" /></el-form-item>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/axios'
import FormDrawer from '@/components/FormDrawer.vue'
import PageHeader from '@/components/PageHeader.vue'

const route = useRoute()
const router = useRouter()
const project = reactive({})
const trains = ref([])
const loading = ref(false)
const saving = ref(false)
const drawerVisible = ref(false)
const formRef = ref()
const editing = reactive({ id: null, train_no: '', planned_qty: null, remark: '' })
const snapshot = ref('')
const editable = computed(() => project.status === 'draft')
const dirty = computed(() => JSON.stringify(editing) !== snapshot.value)
const rules = { train_no: [{ required: true, message: '请填写列次序号', trigger: 'blur' }] }

const load = async () => {
  loading.value = true
  try {
    const [projectResponse, trainsResponse] = await Promise.all([
      api.get(`/project/projects/${route.params.id}/`),
      api.get('/project/train-groups/', { params: { project: route.params.id, page_size: 200 } }),
    ])
    Object.assign(project, projectResponse.data)
    trains.value = trainsResponse.data.results || trainsResponse.data
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '列次信息加载失败')
  } finally { loading.value = false }
}
const resetEditing = (value = {}) => {
  Object.assign(editing, { id: null, train_no: '', planned_qty: null, remark: '', ...value })
  snapshot.value = JSON.stringify(editing)
}
const openCreate = () => { resetEditing({ train_no: `T${String(trains.value.length + 1).padStart(2, '0')}` }); drawerVisible.value = true }
const openEdit = (row) => { resetEditing({ id: row.id, train_no: row.train_no, planned_qty: row.planned_qty, remark: row.remark || '' }); drawerVisible.value = true }
const hasReferences = (row) => row.railway_plans.length > 0 || row.inspection_requests.length > 0
const save = async () => {
  if (!(await formRef.value.validate().catch(() => false))) return
  saving.value = true
  try {
    const payload = { project: project.id, train_no: editing.train_no, planned_qty: editing.planned_qty, remark: editing.remark }
    if (editing.id) await api.patch(`/project/train-groups/${editing.id}/`, payload)
    else await api.post('/project/train-groups/', payload)
    drawerVisible.value = false
    ElMessage.success('列次已保存')
    await load()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || Object.values(error.response?.data || {})?.[0]?.[0] || '列次保存失败')
  } finally { saving.value = false }
}
const remove = async (row) => {
  try { await ElMessageBox.confirm(`确认删除列次 ${row.train_group_code}？`, '删除确认', { type: 'warning' }) } catch { return }
  try { await api.delete(`/project/train-groups/${row.id}/`); ElMessage.success('列次已删除'); await load() }
  catch (error) { ElMessage.error(error.response?.data?.detail || '列次删除失败') }
}
const formatWeight = (value) => value === null || value === undefined ? '待确认' : `${Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 3 })} 吨`
const trainStatusLabel = (value) => ({ pending: '待发运', in_transit: '运输中', arrived: '已到站', unloading: '卸货中', completed: '已完成', cancelled: '已取消' }[value] || value)
onMounted(load)
</script>

<style scoped>
.train-group-page { width: 100%; }
.table-panel { margin-top: 16px; padding: 0; overflow: hidden; }
.muted { display: block; margin-top: 4px; color: var(--erp-text-muted); font-size: 12px; }
.fact-list { display: grid; gap: 4px; color: var(--erp-navy-800); font-size: 12px; }
.empty-state { padding: 42px; text-align: center; color: var(--erp-text-muted); }
</style>
