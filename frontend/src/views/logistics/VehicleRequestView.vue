<template>
  <div class="standard-page">
    <PageHeader eyebrow="DISPATCH" title="请车申请" description="资料、80%资金、到站与卸货条件满足后提交请车；申请与审批身份由后端记录。">
      <el-button type="primary" @click="openDrawer()">新增请车申请</el-button>
    </PageHeader>
    <section class="erp-panel filter-bar">
      <el-select v-model="filterType" placeholder="全部类型" clearable><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select>
      <el-select v-model="filterStatus" placeholder="全部状态" clearable><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索申请单号或货物" clearable />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="filteredRecords" stripe row-key="id" v-loading="loading">
        <el-table-column prop="request_no" label="申请单号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="request_type" label="运输类型" width="105"><template #default="{row}"><el-tag effect="plain">{{ typeMap[row.request_type] }}</el-tag></template></el-table-column>
        <el-table-column prop="cargo_description" label="货物" min-width="150" show-overflow-tooltip />
        <el-table-column prop="cargo_weight" label="重量(吨)" width="110" align="right" />
        <el-table-column prop="pickup_address" label="装货地" min-width="160" show-overflow-tooltip />
        <el-table-column prop="delivery_address" label="卸货地" min-width="160" show-overflow-tooltip />
        <el-table-column prop="required_date" label="需求日期" width="115" />
        <el-table-column label="状态" width="110"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{row}">
            <el-button v-if="row.status==='draft'" link type="primary" @click="runAction(row,'submit')">提交</el-button>
            <el-button v-if="row.status==='pending'" link type="success" @click="openApproval(row)">审批</el-button>
            <el-button v-if="row.status==='approved'" link type="warning" @click="runAction(row,'generate-task')">生成派车任务</el-button>
            <el-button v-if="row.status==='draft'" link @click="openDrawer(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id ? '编辑请车申请' : '新增请车申请'" :dirty="drawerDirty" :loading="saving" submit-text="保存并提交" @save-draft="save(false)" @submit="save(true)" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="业务关联" description="申请单号和申请人由后端生成。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="申请类型" prop="request_type"><el-select v-model="editing.request_type"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
          </div>
        </FormSection>
        <FormSection title="货物与日期">
          <el-form-item label="货物描述" prop="cargo_description"><el-input v-model="editing.cargo_description" /></el-form-item>
          <div class="form-grid">
            <el-form-item label="货物重量(吨)" prop="cargo_weight"><el-input-number v-model="editing.cargo_weight" :min="0.001" :precision="3" /></el-form-item>
            <el-form-item label="需求日期" prop="required_date"><el-date-picker v-model="editing.required_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="装卸条件" description="卸货具体位置未明确时，系统会阻止提交。">
          <el-form-item label="装货地址" prop="pickup_address"><el-input v-model="editing.pickup_address" /></el-form-item>
          <el-form-item label="卸货地址" prop="delivery_address"><el-input v-model="editing.delivery_address" /></el-form-item>
          <el-form-item label="车辆要求"><el-input v-model="editing.vehicle_requirement" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="approvalVisible" title="请车审批" width="480px">
      <p class="approval-target">{{ approvalTarget?.request_no }} · {{ approvalTarget?.cargo_weight || 0 }} 吨</p>
      <el-form label-position="top"><el-form-item label="审批意见（驳回必填）"><el-input v-model="approvalReason" type="textarea" :rows="4" /></el-form-item></el-form>
      <template #footer><el-button @click="approvalVisible=false">取消</el-button><el-button type="danger" @click="decide('reject')">驳回</el-button><el-button type="success" @click="decide('approve')">通过</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import StatusTag from '@/components/StatusTag.vue'

const records=ref([]), projects=ref([]), loading=ref(false), saving=ref(false)
const drawerVisible=ref(false), drawerDirty=ref(false), approvalVisible=ref(false), approvalTarget=ref(null), approvalReason=ref('')
const formRef=ref(), editing=reactive({}), filterType=ref(''), filterStatus=ref(''), keyword=ref('')
const typeMap={ railway:'铁路', highway:'公路', water:'水路' }
const statusMap={ draft:'草稿', pending:'待审批', approved:'已通过', rejected:'已驳回', task_generated:'已生成派车任务', closed:'已关闭' }
const rules={
  project:[{required:true,message:'请选择批次',trigger:'change'}], request_type:[{required:true,message:'请选择申请类型',trigger:'change'}],
  cargo_description:[{required:true,message:'请填写货物描述',trigger:'blur'}], cargo_weight:[{required:true,type:'number',min:.001,message:'重量必须大于0',trigger:'change'}],
  required_date:[{required:true,message:'请选择需求日期',trigger:'change'}], pickup_address:[{required:true,message:'请填写装货地址',trigger:'blur'}], delivery_address:[{required:true,message:'请填写卸货地址',trigger:'blur'}],
}
const filteredRecords=computed(()=>records.value.filter(item=>(!filterType.value||item.request_type===filterType.value)&&(!filterStatus.value||item.status===filterStatus.value)&&(!keyword.value||`${item.request_no} ${item.cargo_description}`.toLowerCase().includes(keyword.value.toLowerCase()))))
const loadData=async()=>{loading.value=true;try{const{data}=await api.get('/logistics/requests/');records.value=data.results||data}finally{loading.value=false}}
const loadProjects=async()=>{const{data}=await api.get('/project/projects/');projects.value=data.results||data}
const openDrawer=(row)=>{Object.keys(editing).forEach(key=>delete editing[key]);Object.assign(editing,row?{...row,project:row.project?.id||row.project}:{request_type:'highway'});drawerDirty.value=true;drawerVisible.value=true}
const payload=()=>{const value={...editing};['id','request_no','project_no','status','applicant','submitted_at','approver','approved_at','created_at','updated_at'].forEach(key=>delete value[key]);return value}
const save=async(submitAfter)=>{const valid=await formRef.value.validate().catch(()=>false);if(!valid)return;saving.value=true;try{const response=editing.id?await api.patch(`/logistics/requests/${editing.id}/`,payload()):await api.post('/logistics/requests/',payload());if(submitAfter&&response.data.status==='draft')await api.post(`/logistics/requests/${response.data.id}/submit/`);drawerDirty.value=false;drawerVisible.value=false;ElMessage.success(submitAfter?'请车申请已提交':'草稿已保存');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'保存失败，请核对请车前置条件')}finally{saving.value=false}}
const runAction=async(row,action)=>{try{await api.post(`/logistics/requests/${row.id}/${action}/`);ElMessage.success(action==='submit'?'已提交审批':'派车任务已生成');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'操作失败')}}
const openApproval=(row)=>{approvalTarget.value=row;approvalReason.value='';approvalVisible.value=true}
const decide=async(action)=>{if(action==='reject'&&!approvalReason.value.trim())return ElMessage.warning('驳回时必须填写原因');try{await api.post(`/logistics/requests/${approvalTarget.value.id}/${action}/`,{reason:approvalReason.value});approvalVisible.value=false;ElMessage.success(action==='approve'?'审批通过':'已驳回');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'审批失败')}}
onMounted(()=>{loadData();loadProjects()})
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:170px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-input-number),.form-grid :deep(.el-date-editor){width:100%}.approval-target{padding:12px;background:var(--erp-surface-soft);border-radius:6px;color:var(--erp-navy-800);font-weight:700}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
