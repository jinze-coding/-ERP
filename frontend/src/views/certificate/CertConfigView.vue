<template>
  <div class="standard-page">
    <PageHeader eyebrow="DOCUMENT RULES" title="单证清单规则" description="维护全局单证模板。当前缺档检查只使用“启用 + 必传 + 批次级”模板，不生成规则快照。">
      <el-button v-if="canAdd" type="primary" @click="openCreate">新增模板</el-button>
    </PageHeader>
    <DocumentSubnav />
    <el-alert type="warning" :closable="false" show-icon class="scope-alert" title="合同级和单车级目前只是模板分类标签，记录没有合同/车次外键；不得将其描述为已实现的精确归集。" />

    <section class="erp-panel filter-panel">
      <el-input v-model="filters.search" clearable placeholder="搜索类型或备注" @keyup.enter="applyFilters(true)" />
      <el-select v-model="filters.level" clearable placeholder="全部层级"><el-option v-for="item in certificateLevelOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select>
      <el-select v-model="filters.isActive" clearable placeholder="启用状态"><el-option label="启用" value="true" /><el-option label="停用" value="false" /></el-select>
      <el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="resetFilters">重置</el-button>
    </section>
    <section v-if="errorMessage" class="error-panel"><span>{{ errorMessage }}</span><el-button link type="danger" @click="loadTemplates">重试</el-button></section>
    <section class="erp-panel table-panel">
      <el-table :data="templates" stripe row-key="id" v-loading="loading">
        <el-table-column label="资料类型" min-width="170"><template #default="{ row }"><strong>{{ row.name_label || certificateTypeLabels[row.name] }}</strong><div class="cell-secondary">{{ row.name }}</div></template></el-table-column>
        <el-table-column label="层级" width="120"><template #default="{ row }">{{ row.level_label || certificateLevelLabels[row.level] }}</template></el-table-column>
        <el-table-column label="必传属性" width="120"><template #default="{ row }"><el-tag :type="row.is_required ? 'danger' : 'info'">{{ row.is_required ? '必传' : '选填' }}</el-tag></template></el-table-column>
        <el-table-column label="有效期" width="130"><template #default="{ row }">{{ row.valid_days ? `${row.valid_days} 天` : '长期/未设' }}</template></el-table-column>
        <el-table-column label="备注" prop="remark" min-width="240" show-overflow-tooltip />
        <el-table-column label="状态" width="100"><template #default="{ row }"><el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag></template></el-table-column>
        <el-table-column label="操作" width="180" fixed="right"><template #default="{ row }"><el-button v-if="canChange" link type="primary" @click="openEdit(row)">编辑</el-button><el-button v-if="canDelete" link type="danger" @click="removeTemplate(row)">删除</el-button><span v-if="!canChange && !canDelete" class="cell-secondary">只读</span></template></el-table-column>
        <template #empty><div class="empty-state">当前条件下没有模板</div></template>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="filters.page" v-model:page-size="filters.pageSize" :total="total" :page-sizes="[20,50,100]" layout="total, sizes, prev, pager, next, jumper" @current-change="applyFilters(false)" @size-change="handlePageSize" /></div>
    </section>

    <FormDrawer v-model="editorVisible" :title="editing.id ? '编辑单证模板' : '新增单证模板'" :dirty="editorDirty" :loading="saving" :show-draft="false" @submit="saveTemplate" @cancel="editorDirty = false">
      <div v-if="editorError" class="error-panel">{{ editorError }}</div>
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="模板口径" description="同一层级和资料类型只允许一个启用模板。">
          <div class="form-grid">
            <el-form-item label="资料类型" prop="name"><el-select v-model="editing.name"><el-option v-for="item in certificateTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item>
            <el-form-item label="层级" prop="level"><el-select v-model="editing.level"><el-option v-for="item in certificateLevelOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="是否必传"><el-switch v-model="editing.is_required" active-text="必传" inactive-text="选填" /></el-form-item>
            <el-form-item label="是否启用"><el-switch v-model="editing.is_active" active-text="启用" inactive-text="停用" /></el-form-item>
          </div>
          <el-form-item label="有效期天数"><el-input-number v-model="editing.valid_days" :min="1" :max="36500" controls-position="right" /><span class="field-hint">留空表示长期/未设定</span></el-form-item>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="4" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import { apiErrorMessage } from '@/utils/api'
import { useSessionStore } from '@/stores/session'
import { certificateActionErrorMessage, certificateLevelLabels, certificateLevelOptions, certificateTypeLabels, certificateTypeOptions } from '@/config/certificate'
import DocumentSubnav from '@/components/DocumentSubnav.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import PageHeader from '@/components/PageHeader.vue'

const route = useRoute(), router = useRouter(), session = useSessionStore()
const templates = ref([]), total = ref(0), loading = ref(false), errorMessage = ref('')
const filters = reactive({ search: '', level: '', isActive: '', page: 1, pageSize: 20 })
const editorVisible = ref(false), editorDirty = ref(false), saving = ref(false), editorError = ref(''), formRef = ref(), editing = reactive({})
const canAdd = computed(() => session.hasPerm('certificate.add_certificatetemplate'))
const canChange = computed(() => session.hasPerm('certificate.change_certificatetemplate'))
const canDelete = computed(() => session.hasPerm('certificate.delete_certificatetemplate'))
const rules = { name: [{ required: true, message: '请选择资料类型', trigger: 'change' }], level: [{ required: true, message: '请选择层级', trigger: 'change' }] }
const readQuery = () => {
  const page = Number.parseInt(route.query.page, 10), pageSize = Number.parseInt(route.query.page_size, 10)
  Object.assign(filters, { search: String(route.query.search || ''), level: String(route.query.level || ''), isActive: ['true','false'].includes(route.query.is_active) ? route.query.is_active : '', page: page > 0 ? page : 1, pageSize: [20,50,100].includes(pageSize) ? pageSize : 20 })
}
const buildQuery = () => { const query = { page_size: String(filters.pageSize) }; if (filters.page > 1) query.page = String(filters.page); if (filters.search.trim()) query.search = filters.search.trim(); if (filters.level) query.level = filters.level; if (filters.isActive) query.is_active = filters.isActive; return query }
const loadTemplates = async () => { loading.value = true; errorMessage.value = ''; try { const { data } = await api.get('/certificate/templates/', { params: buildQuery() }); templates.value = data.results || data; total.value = data.count ?? templates.value.length } catch (error) { templates.value = []; total.value = 0; errorMessage.value = apiErrorMessage(error, '单证模板加载失败。') } finally { loading.value = false } }
watch(() => JSON.stringify(route.query), async () => { readQuery(); await loadTemplates() }, { immediate: true })
const applyFilters = async (resetPage = false) => { if (resetPage) filters.page = 1; await router.push({ path: '/document/config', query: buildQuery() }) }
const resetFilters = () => { Object.assign(filters, { search: '', level: '', isActive: '', page: 1, pageSize: 20 }); applyFilters(true) }
const handlePageSize = () => { filters.page = 1; applyFilters(false) }
const clearEditing = () => Object.keys(editing).forEach((key) => delete editing[key])
const openCreate = () => { clearEditing(); Object.assign(editing, { name: '', level: 'batch', is_required: true, valid_days: null, remark: '', is_active: true }); editorDirty.value = false; editorError.value = ''; editorVisible.value = true }
const openEdit = (row) => { clearEditing(); Object.assign(editing, { ...row }); editorDirty.value = false; editorError.value = ''; editorVisible.value = true }
const saveTemplate = async () => { const valid = await formRef.value?.validate().catch(() => false); if (!valid) return; saving.value = true; editorError.value = ''; try { const payload = { name: editing.name, level: editing.level, is_required: editing.is_required, valid_days: editing.valid_days || null, remark: editing.remark || '', is_active: editing.is_active }; if (editing.id) await api.patch(`/certificate/templates/${editing.id}/`, payload); else await api.post('/certificate/templates/', payload); editorDirty.value = false; editorVisible.value = false; ElMessage.success('模板已保存'); await loadTemplates() } catch (error) { editorError.value = certificateActionErrorMessage(error, '模板保存失败。') } finally { saving.value = false } }
const removeTemplate = async (row) => { try { await ElMessageBox.confirm(`确认删除「${row.name_label}」模板？已有业务记录时应改为停用。`, '删除模板', { type: 'warning' }); await api.delete(`/certificate/templates/${row.id}/`); ElMessage.success('模板已删除'); await loadTemplates() } catch (error) { if (error !== 'cancel' && error !== 'close') ElMessage.error(certificateActionErrorMessage(error, '删除失败，可改为停用。')) } }
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.scope-alert{margin-bottom:14px}.filter-panel{display:grid;grid-template-columns:minmax(260px,1fr) 170px 150px auto auto;gap:10px;padding:14px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.pagination-row{display:flex;justify-content:flex-end;padding:14px 16px;border-top:1px solid var(--erp-border)}.cell-secondary{margin-top:4px;color:var(--erp-text-muted);font-size:12px}.error-panel{display:flex;justify-content:space-between;align-items:center;margin:12px 0}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select){width:100%}.field-hint{margin-left:10px;color:var(--erp-text-muted);font-size:12px}@media(max-width:1180px){.filter-panel,.form-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
