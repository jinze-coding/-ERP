<template>
  <div class="standard-page">
    <PageHeader eyebrow="DOCUMENTS" title="单证上传" description="上传报关、产地、发票、装箱、质检等资料；用户无需填写服务器路径。">
      <el-button type="primary" @click="openDrawer()">上传单证</el-button>
    </PageHeader>
    <section class="erp-panel filter-bar">
      <el-select v-model="filterProject" placeholder="全部批次" clearable><el-option v-for="item in projects" :key="item.id" :label="item.project_no" :value="item.id" /></el-select>
      <el-select v-model="filterStatus" placeholder="全部状态" clearable><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索证书编号或发证机构" clearable />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="filteredRecords" stripe row-key="id" v-loading="loading">
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="cert_type" label="资料类型" width="130"><template #default="{row}"><el-tag effect="plain">{{ certTypeMap[row.cert_type]||row.cert_type }}</el-tag></template></el-table-column>
        <el-table-column prop="certificate_no" label="资料编号" min-width="150" />
        <el-table-column prop="issuer" label="出具机构" min-width="160" show-overflow-tooltip />
        <el-table-column prop="issue_date" label="出具日期" width="115" />
        <el-table-column prop="file_name" label="文件" min-width="170" show-overflow-tooltip />
        <el-table-column label="状态" width="110"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{row}">
            <el-button v-if="row.file_path" link type="primary" @click="openFile(row)">查看</el-button>
            <el-button v-if="row.status==='uploaded'" link type="success" @click="submitReview(row)">提交审核</el-button>
            <el-button v-if="['not_uploaded','uploaded','rejected'].includes(row.status)" link @click="openDrawer(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id?'编辑单证':'上传单证'" :dirty="drawerDirty" :loading="saving" :show-draft="false" submit-text="保存资料" @submit="save" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="业务关联">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="资料类型" prop="cert_type"><el-select v-model="editing.cert_type"><el-option v-for="(value,key) in certTypeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="资料编号"><el-input v-model="editing.certificate_no" /></el-form-item>
            <el-form-item label="出具机构"><el-input v-model="editing.issuer" /></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="出具日期"><el-date-picker v-model="editing.issue_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            <el-form-item label="有效期至"><el-date-picker v-model="editing.expire_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="文件凭证" description="上传后自动保存文件名、路径、大小和类型。">
          <el-form-item prop="file_path"><FileUploader v-model="uploadedFiles" @uploaded="useUploadedFile" /></el-form-item>
        </FormSection>
        <FormSection title="补充说明"><el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item></FormSection>
      </el-form>
    </FormDrawer>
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
const filterProject=ref(''),filterStatus=ref(''),keyword=ref('')
const certTypeMap={quality:'质检证书',physical:'物理性能证书',radiation:'放射等级证书',origin:'产地证书',commercial:'商业发票',packing:'装箱单',customs:'报关单',insurance:'保险单',other:'其他'}
const statusMap={not_uploaded:'未上传',uploaded:'已上传',pending:'待审核',approved:'已通过',rejected:'已驳回',archived:'已归档'}
const rules={project:[{required:true,message:'请选择批次',trigger:'change'}],cert_type:[{required:true,message:'请选择资料类型',trigger:'change'}],file_path:[{required:true,message:'请上传资料文件',trigger:'change'}]}
const filteredRecords=computed(()=>records.value.filter(item=>(!filterProject.value||Number(item.project)===Number(filterProject.value))&&(!filterStatus.value||item.status===filterStatus.value)&&(!keyword.value||`${item.certificate_no} ${item.issuer}`.toLowerCase().includes(keyword.value.toLowerCase()))))
const loadRecords=async()=>{loading.value=true;try{const{data}=await api.get('/certificate/records/');records.value=data.results||data}finally{loading.value=false}}
const loadProjects=async()=>{const{data}=await api.get('/project/projects/');projects.value=data.results||data}
const openDrawer=(row)=>{Object.keys(editing).forEach(key=>delete editing[key]);Object.assign(editing,row?{...row,project:row.project?.id||row.project}:{level:'batch',is_required:true});uploadedFiles.value=row?.file_path?[{name:row.file_name||'已上传文件',path:row.file_path,url:row.file_path,size:0}]:[];drawerDirty.value=true;drawerVisible.value=true}
const useUploadedFile=(file)=>{editing.file_path=file.url||file.path;editing.file_name=file.name;drawerDirty.value=true;formRef.value?.validateField('file_path')}
const payload=()=>{const value={...editing};['id','project_no','status','reviewer','reviewed_at','archived_at','history','created_at','updated_at'].forEach(key=>delete value[key]);return value}
const save=async()=>{const valid=await formRef.value.validate().catch(()=>false);if(!valid)return;saving.value=true;try{editing.id?await api.patch(`/certificate/records/${editing.id}/`,payload()):await api.post('/certificate/records/',payload());drawerDirty.value=false;drawerVisible.value=false;ElMessage.success('资料已保存');loadRecords()}catch(error){ElMessage.error(error.response?.data?.detail||'保存失败')}finally{saving.value=false}}
const submitReview=async(row)=>{try{await api.post(`/certificate/records/${row.id}/submit/`);ElMessage.success('已提交审核');loadRecords()}catch(error){ElMessage.error(error.response?.data?.detail||'提交失败')}}
const openFile=(row)=>window.open(row.file_path,'_blank','noopener')
onMounted(()=>{loadRecords();loadProjects()})
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:200px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-date-editor){width:100%}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
