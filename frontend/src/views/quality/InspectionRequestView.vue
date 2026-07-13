<template>
  <div class="standard-page">
    <PageHeader eyebrow="QUALITY" title="送检申请" description="每列火车分别送检，批次最终报告作为20%尾款和奖惩结算依据。申请人由后端登录态生成。">
      <el-button type="primary" @click="openDrawer()">新增送检申请</el-button>
    </PageHeader>
    <section class="erp-panel filter-bar">
      <el-select v-model="filterStatus" placeholder="全部状态" clearable><el-option v-for="(value,key) in statusMap" :key="key" :label="value" :value="key" /></el-select>
      <el-select v-model="filterType" placeholder="全部类型" clearable><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select>
      <el-input v-model="keyword" placeholder="搜索申请单号或检测机构" clearable />
    </section>
    <section class="erp-panel table-panel">
      <el-table :data="filteredRecords" stripe row-key="id" v-loading="loading">
        <el-table-column prop="request_no" label="申请单号" min-width="190" />
        <el-table-column prop="project_no" label="批次" width="150" />
        <el-table-column prop="request_type" label="类型" width="100"><template #default="{row}"><el-tag effect="plain">{{ typeMap[row.request_type] }}</el-tag></template></el-table-column>
        <el-table-column prop="sample_count" label="样品数" width="90" align="center" />
        <el-table-column prop="sample_description" label="样品描述" min-width="180" show-overflow-tooltip />
        <el-table-column prop="testing_agency" label="检测机构" min-width="160" show-overflow-tooltip />
        <el-table-column prop="expected_date" label="期望日期" width="115" />
        <el-table-column label="状态" width="115"><template #default="{row}"><StatusTag :value="row.status" :label="statusMap[row.status]" /></template></el-table-column>
        <el-table-column label="操作" width="160" fixed="right"><template #default="{row}"><el-button v-if="row.status==='pending'" link type="primary" @click="submitExisting(row)">提交送检</el-button><el-button v-if="row.status==='pending'" link @click="openDrawer(row)">编辑</el-button></template></el-table-column>
      </el-table>
    </section>

    <FormDrawer v-model="drawerVisible" :title="editing.id?'编辑送检申请':'新增送检申请'" :dirty="drawerDirty" :loading="saving" submit-text="保存并提交" @save-draft="save(false)" @submit="save(true)" @cancel="drawerDirty=false">
      <el-form ref="formRef" :model="editing" :rules="rules" label-position="top">
        <FormSection title="送检范围" description="申请单号和申请人由后端自动生成。">
          <div class="form-grid">
            <el-form-item label="批次" prop="project"><el-select v-model="editing.project" filterable><el-option v-for="item in projects" :key="item.id" :label="`${item.project_no} - ${item.project_name}`" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="检验类型" prop="request_type"><el-select v-model="editing.request_type"><el-option v-for="(value,key) in typeMap" :key="key" :label="value" :value="key" /></el-select></el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="样品数量" prop="sample_count"><el-input-number v-model="editing.sample_count" :min="1" :step="1" /></el-form-item>
            <el-form-item label="期望出报告日期" prop="expected_date"><el-date-picker v-model="editing.expected_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="样品与机构">
          <el-form-item label="样品描述" prop="sample_description"><el-input v-model="editing.sample_description" type="textarea" :rows="3" placeholder="注明对应列车、取样位置和样品批号" /></el-form-item>
          <el-form-item label="检测机构" prop="testing_agency"><el-input v-model="editing.testing_agency" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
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
import StatusTag from '@/components/StatusTag.vue'
const records=ref([]),projects=ref([]),loading=ref(false),saving=ref(false),drawerVisible=ref(false),drawerDirty=ref(false),formRef=ref(),editing=reactive({})
const filterStatus=ref(''),filterType=ref(''),keyword=ref('')
const statusMap={pending:'待送检',submitted:'已送检',pending_report:'待出报告',report_ready:'已出报告',confirmed:'已确认'}
const typeMap={quality:'质检',physical:'物理',radiation:'放射',other:'其他'}
const rules={project:[{required:true,message:'请选择批次',trigger:'change'}],request_type:[{required:true,message:'请选择检验类型',trigger:'change'}],sample_count:[{required:true,type:'number',min:1,message:'样品数量至少为1',trigger:'change'}],sample_description:[{required:true,message:'请填写样品描述',trigger:'blur'}],testing_agency:[{required:true,message:'请填写检测机构',trigger:'blur'}],expected_date:[{required:true,message:'请选择期望日期',trigger:'change'}]}
const filteredRecords=computed(()=>records.value.filter(item=>(!filterStatus.value||item.status===filterStatus.value)&&(!filterType.value||item.request_type===filterType.value)&&(!keyword.value||`${item.request_no} ${item.testing_agency}`.toLowerCase().includes(keyword.value.toLowerCase()))))
const loadData=async()=>{loading.value=true;try{const{data}=await api.get('/quality/requests/');records.value=data.results||data}finally{loading.value=false}}
const loadProjects=async()=>{const{data}=await api.get('/project/projects/');projects.value=data.results||data}
const openDrawer=(row)=>{Object.keys(editing).forEach(key=>delete editing[key]);Object.assign(editing,row?{...row,project:row.project?.id||row.project}:{request_type:'quality',sample_count:3});drawerDirty.value=true;drawerVisible.value=true}
const payload=()=>{const value={...editing};['id','request_no','project_no','status','applicant','submitted_at','approver','approved_at','created_at','updated_at'].forEach(key=>delete value[key]);return value}
const save=async(submitAfter)=>{const valid=await formRef.value.validate().catch(()=>false);if(!valid)return;saving.value=true;try{const response=editing.id?await api.patch(`/quality/requests/${editing.id}/`,payload()):await api.post('/quality/requests/',payload());if(submitAfter&&response.data.status==='pending')await api.post(`/quality/requests/${response.data.id}/submit/`);drawerDirty.value=false;drawerVisible.value=false;ElMessage.success(submitAfter?'已提交送检':'草稿已保存');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'保存失败')}finally{saving.value=false}}
const submitExisting=async(row)=>{try{await api.post(`/quality/requests/${row.id}/submit/`);ElMessage.success('已提交送检');loadData()}catch(error){ElMessage.error(error.response?.data?.detail||'提交失败')}}
onMounted(()=>{loadData();loadProjects()})
</script>

<style scoped>
.standard-page{width:100%;max-width:none;margin:0}.filter-bar{display:grid;grid-template-columns:170px 170px minmax(220px,1fr);gap:10px;box-shadow:none!important}.table-panel{margin-top:14px;padding:0;overflow:hidden}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}.form-grid :deep(.el-select),.form-grid :deep(.el-input-number),.form-grid :deep(.el-date-editor){width:100%}@media(max-width:680px){.filter-bar,.form-grid{grid-template-columns:1fr}}
</style>
