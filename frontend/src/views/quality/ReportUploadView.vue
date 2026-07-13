<template>
  <div class="standard-page">
    <PageHeader eyebrow="QUALITY EVIDENCE" title="检验报告" description="统一上传列车检验和批次最终报告；文件信息自动采集，审核人由后端登录态记录。">
      <el-button type="primary" @click="openDrawer()">上传报告</el-button>
    </PageHeader>
    <section class="erp-panel filter-bar">
      <el-select v-model="filterStatus" placeholder="全部状态" clearable><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-select v-model="filterType" placeholder="全部类型" clearable><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索报告编号或标题" clearable />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="filteredRecords" stripe row-key="id" v-loading="loading">
        <el-table-column prop="report_no" label="报告编号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="report_type" label="报告类型" width="110"><template #default="{row}"><el-tag effect="plain">{{ typeMap[row.report_type]||row.report_type }}</el-tag></template></el-table-column>
        <el-table-column prop="report_title" label="报告标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="report_date" label="报告日期" width="115" />
        <el-table-column prop="issuer" label="出具机构" min-width="150" show-overflow-tooltip />
        <el-table-column prop="file_name" label="文件" min-width="150" show-overflow-tooltip />
        <el-table-column label="状态" width="105"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="170" fixed="right"><template #default="{row}"><el-button v-if="row.file_path" link type="primary" @click="openFile(row)">查看</el-button><el-button v-if="row.status==='uploaded'" link type="success" @click="openReview(row)">审核</el-button><el-button v-if="['pending','uploaded'].includes(row.status)" link @click="openDrawer(row)">编辑</el-button></template></el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id?'编辑检验报告':'上传检验报告'" :dirty="drawerDirty" :loading="saving" :show-draft="false" submit-text="保存报告" @submit="save" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="报告信息" description="报告编号、上传人和上传时间由后端生成。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="报告类型" prop="report_type"><el-select v-model="editing.report_type"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
          </div>
          <el-form-item label="报告标题" prop="report_title"><el-input v-model="editing.report_title" /></el-form-item>
          <div class="form-grid">
            <el-form-item label="报告日期" prop="report_date"><el-date-picker v-model="editing.report_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            <el-form-item label="出具机构" prop="issuer"><el-input v-model="editing.issuer" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="报告文件"><el-form-item prop="file_path"><FileUploader v-model="uploadedFiles" @uploaded="useUploadedFile" /></el-form-item></FormSection>
        <FormSection title="补充说明"><el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item></FormSection>
      </el-form>
    </FormDrawer>

    <el-dialog v-model="reviewVisible" title="确认审核报告" width="460px">
      <p class="review-target">{{ reviewTarget?.report_no }} · {{ reviewTarget?.report_title }}</p>
      <el-form label-position="top"><el-form-item label="审核意见"><el-input v-model="reviewReason" type="textarea" :rows="4" /></el-form-item></el-form>
      <template #footer><el-button @click="reviewVisible=false">取消</el-button><el-button type="success" @click="review">确认审核</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed,onMounted,reactive,ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import FileUploader from '@/components/FileUploader.vue'
import StatusTag from '@/components/StatusTag.vue'
const records=ref([]),projects=ref([]),loading=ref(false),saving=ref(false),drawerVisible=ref(false),drawerDirty=ref(false),uploadedFiles=ref([]),formRef=ref(),editing=reactive({})
const reviewVisible=ref(false),reviewTarget=ref(null),reviewReason=ref(''),filterStatus=ref(''),filterType=ref(''),keyword=ref('')
const statusMap={pending:'待上传',uploaded:'已上传',reviewed:'已审核',archived:'已归档'}
const typeMap={quality:'质检报告',physical:'物性报告',radiation:'放射报告',other:'其他'}
const rules={project:[{required:true,message:'请选择批次',trigger:'change'}],report_type:[{required:true,message:'请选择报告类型',trigger:'change'}],report_title:[{required:true,message:'请填写报告标题',trigger:'blur'}],report_date:[{required:true,message:'请选择报告日期',trigger:'change'}],issuer:[{required:true,message:'请填写出具机构',trigger:'blur'}],file_path:[{required:true,message:'请上传报告文件',trigger:'change'}]}
const filteredRecords=computed(()=>records.value.filter(item=>(!filterStatus.value||item.status===filterStatus.value)&&(!filterType.value||item.report_type===filterType.value)&&(!keyword.value||`${item.report_no} ${item.report_title}`.toLowerCase().includes(keyword.value.toLowerCase()))))
const loadData=async()=>{loading.value=true;try{const{data}=await api.get('/quality/reports/');records.value=data.results||data}finally{loading.value=false}}
const loadProjects=async()=>{const{data}=await api.get('/project/projects/');projects.value=data.results||data}
const openDrawer=(row)=>{Object.keys(editing).forEach(key=>delete editing[key]);Object.assign(editing,row?{...row,project:row.project?.id||row.project}:{report_type:'quality'});uploadedFiles.value=row?.file_path?[{name:row.file_name||'已上传报告',path:row.file_path,url:row.file_path,size:0}]:[];drawerDirty.value=true;drawerVisible.value=true}
const useUploadedFile=(file)=>{editing.file_path=file.url||file.path;editing.file_name=file.name;drawerDirty.value=true;formRef.value?.validateField('file_path')}
const payload=()=>{const value={...editing};['id','report_no','project_no','status','uploader','uploaded_at','reviewer','reviewed_at','created_at','updated_at'].forEach(key=>delete value[key]);return value}
const save=async()=>{const valid=await formRef.value.validate().catch(()=>false);if(!valid)return;saving.value=true;try{editing.id?await api.patch(`/quality/reports/${editing.id}/`,payload()):await api.post('/quality/reports/',payload());drawerDirty.value=false;drawerVisible.value=false;ElMessage.success('报告已保存');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'保存失败')}finally{saving.value=false}}
const openReview=(row)=>{reviewTarget.value=row;reviewReason.value='';reviewVisible.value=true}
const review=async()=>{try{await api.post(`/quality/reports/${reviewTarget.value.id}/review/`,{reason:reviewReason.value});reviewVisible.value=false;ElMessage.success('报告已审核');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'审核失败')}}
const openFile=(row)=>window.open(row.file_path,'_blank','noopener')
onMounted(()=>{loadData();loadProjects()})
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:170px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-date-editor){width:100%}.review-target{padding:12px;background:var(--erp-surface-soft);border-radius:6px;color:var(--erp-navy-800);font-weight:700}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
