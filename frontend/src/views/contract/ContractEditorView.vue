<template>
  <div class="contract-editor">
    <PageHeader eyebrow="CONTRACT WIZARD" :title="isEdit?'编辑合同':'新建合同'" description="复杂合同使用独立分步页面；状态、审批人和审批时间不允许在表单中直接修改。">
      <el-button @click="leave">返回合同中心</el-button>
    </PageHeader>

    <section class="erp-panel step-panel"><el-steps :active="step" finish-status="success" align-center><el-step title="基本信息" /><el-step title="交易与标的" /><el-step title="资金与运输" /><el-step title="确认提交" /></el-steps></section>
    <section class="erp-panel editor-panel" v-loading="loading">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <template v-if="step===0">
          <FormSection title="基本信息" description="合同号在保存后不可重复使用。">
            <div class="form-grid">
              <el-form-item label="合同类型" prop="contract_type"><el-segmented v-model="form.contract_type" :options="typeOptions" /></el-form-item>
              <el-form-item label="合同号" prop="contract_no"><el-input v-model="form.contract_no" :disabled="isEdit" /></el-form-item>
            </div>
            <el-form-item label="合同标题" prop="title"><el-input v-model="form.title" /></el-form-item>
            <div class="form-grid three">
              <el-form-item label="签约日期" prop="sign_date"><el-date-picker v-model="form.sign_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="履约开始"><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
              <el-form-item label="履约结束"><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
            </div>
          </FormSection>
        </template>

        <template v-else-if="step===1">
          <FormSection title="交易主体">
            <div class="form-grid">
              <el-form-item label="供应商" prop="supplier"><el-select v-model="form.supplier" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code} - ${item.name}`" :value="item.id" /></el-select></el-form-item>
              <el-form-item label="客户" prop="customer"><el-select v-model="form.customer" filterable><el-option v-for="item in partners" :key="item.id" :label="`${item.code} - ${item.name}`" :value="item.id" /></el-select></el-form-item>
            </div>
          </FormSection>
          <FormSection title="货物与价格">
            <el-form-item label="货品名称" prop="goods_name"><el-input v-model="form.goods_name" placeholder="例如：老挝铁矿石" /></el-form-item>
            <div class="form-grid three">
              <el-form-item label="合同数量(吨)" prop="contract_qty"><el-input-number v-model="form.contract_qty" :min=".001" :precision="3" /></el-form-item>
              <el-form-item label="单价(元/吨)" prop="unit_price"><el-input-number v-model="form.unit_price" :min="0" :precision="2" /></el-form-item>
              <el-form-item label="合同总金额(元)" prop="total_amount"><el-input-number v-model="form.total_amount" :min="0" :precision="2" /></el-form-item>
            </div>
            <el-form-item label="计价方式"><el-input v-model="form.pricing_mode" placeholder="以进场吨位、化验结果及合同奖惩规则结算" /></el-form-item>
          </FormSection>
        </template>

        <template v-else-if="step===2">
          <FormSection title="付款结构" description="默认80%预付款、20%尾款；最终比例仍受合同、税额和质检奖惩影响。">
            <div class="form-grid">
              <el-form-item label="预付款比例(%)" prop="prepay_ratio"><el-input-number v-model="form.prepay_ratio" :min="0" :max="100" :precision="2" /></el-form-item>
              <el-form-item label="尾款比例(%)" prop="tailpay_ratio"><el-input-number v-model="form.tailpay_ratio" :min="0" :max="100" :precision="2" /></el-form-item>
            </div>
          </FormSection>
          <FormSection title="运输与交付">
            <div class="form-grid">
              <el-form-item label="运输方式"><el-input v-model="form.transport_mode" placeholder="铁路 + 到站汽车短倒" /></el-form-item>
              <el-form-item label="发运地"><el-input v-model="form.departure_place" placeholder="老挝指定铁路货场" /></el-form-item>
              <el-form-item label="到站"><el-input v-model="form.arrival_station" placeholder="青龙寺站" /></el-form-item>
              <el-form-item label="卸货具体位置"><el-input v-model="form.unload_place" /></el-form-item>
            </div>
          </FormSection>
          <FormSection title="结算模板">
            <div class="form-grid three"><el-form-item label="税率模板"><el-input v-model="form.tax_template" /></el-form-item><el-form-item label="质检模板"><el-input v-model="form.qc_template" /></el-form-item><el-form-item label="奖惩模板"><el-input v-model="form.reward_template" /></el-form-item></div>
          </FormSection>
        </template>

        <template v-else>
          <FormSection title="提交前确认" description="保存只生成草稿；保存并提交后进入后端合同状态机。">
            <dl class="review-grid">
              <div><dt>合同</dt><dd>{{ form.contract_no }} · {{ form.title }}</dd></div>
              <div><dt>类型</dt><dd>{{ typeLabel }}</dd></div>
              <div><dt>数量</dt><dd>{{ Number(form.contract_qty||0).toLocaleString() }} 吨</dd></div>
              <div><dt>金额</dt><dd>¥ {{ Number(form.total_amount||0).toLocaleString() }}</dd></div>
              <div><dt>付款</dt><dd>{{ form.prepay_ratio }}% + {{ form.tailpay_ratio }}%</dd></div>
              <div><dt>路线</dt><dd>{{ form.departure_place||'待确认' }} → {{ form.arrival_station||'待确认' }} → {{ form.unload_place||'待确认' }}</dd></div>
            </dl>
            <el-form-item label="备注"><el-input v-model="form.remark" type="textarea" :rows="4" /></el-form-item>
            <el-alert v-if="ratioTotal!==100" type="warning" :closable="false" :title="`预付款与尾款合计为 ${ratioTotal}%，请确认合同约定。`" />
          </FormSection>
        </template>
      </el-form>
    </section>

    <footer class="editor-actions">
      <el-button @click="leave">取消</el-button>
      <el-button v-if="step>0" @click="step--">上一步</el-button>
      <el-button v-if="step<3" type="primary" @click="next">下一步</el-button>
      <template v-else><el-button :loading="saving" @click="save(false)">保存草稿</el-button><el-button type="warning" :loading="saving" @click="save(true)">保存并提交</el-button></template>
    </footer>
  </div>
</template>

<script setup>
import { computed,onMounted,reactive,ref } from 'vue'
import { useRoute,useRouter } from 'vue-router'
import { ElMessage,ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import FormSection from '@/components/FormSection.vue'
const route=useRoute(),router=useRouter(),formRef=ref(),step=ref(0),loading=ref(false),saving=ref(false),partners=ref([]),initialSnapshot=ref('')
const isEdit=computed(()=>Boolean(route.params.id))
const typeOptions=[{label:'采购合同',value:'purchase'},{label:'销售合同',value:'sales'},{label:'加工合同',value:'processing'}]
const form=reactive({contract_type:'purchase',contract_no:'',title:'',supplier:null,customer:null,sign_date:'',start_date:'',end_date:'',goods_name:'老挝铁矿石',contract_qty:9000,unit_price:0,total_amount:0,pricing_mode:'',prepay_ratio:80,tailpay_ratio:20,transport_mode:'铁路 + 汽车短倒',departure_place:'老挝指定铁路货场',arrival_station:'青龙寺站',unload_place:'',tax_template:'',qc_template:'',reward_template:'',remark:''})
const rules={contract_type:[{required:true,message:'请选择合同类型',trigger:'change'}],contract_no:[{required:true,message:'请填写合同号',trigger:'blur'}],title:[{required:true,message:'请填写合同标题',trigger:'blur'}],sign_date:[{required:true,message:'请选择签约日期',trigger:'change'}],supplier:[{required:true,message:'请选择供应商',trigger:'change'}],customer:[{required:true,message:'请选择客户',trigger:'change'}],goods_name:[{required:true,message:'请填写货品名称',trigger:'blur'}],contract_qty:[{required:true,type:'number',min:.001,message:'合同数量必须大于0',trigger:'change'}],total_amount:[{required:true,type:'number',min:0,message:'合同金额不能小于0',trigger:'change'}]}
const ratioTotal=computed(()=>Number(form.prepay_ratio||0)+Number(form.tailpay_ratio||0)),typeLabel=computed(()=>typeOptions.find(item=>item.value===form.contract_type)?.label||form.contract_type)
const load=async()=>{loading.value=true;try{const partnerResponse=await api.get('/partner/partners/');partners.value=partnerResponse.data.results||partnerResponse.data;if(isEdit.value){const{data}=await api.get(`/contract/contracts/${route.params.id}/`);Object.assign(form,data,{supplier:data.supplier?.id||data.supplier,customer:data.customer?.id||data.customer})}else if(route.query.type){form.contract_type=route.query.type}initialSnapshot.value=JSON.stringify(form)}finally{loading.value=false}}
const next=async()=>{const valid=await formRef.value.validate().catch(()=>false);if(valid)step.value++}
const payload=()=>{const value={...form};['id','status','approval_status','approver','approval_date','created_at','updated_at','supplier_name','customer_name','items','payment_stages','agreements'].forEach(key=>delete value[key]);return value}
const save=async(submitAfter)=>{const valid=await formRef.value.validate().catch(()=>false);if(!valid)return;saving.value=true;try{const response=isEdit.value?await api.patch(`/contract/contracts/${route.params.id}/`,payload()):await api.post('/contract/contracts/',payload());if(submitAfter&&response.data.status==='draft')await api.post(`/contract/contracts/${response.data.id}/submit/`);initialSnapshot.value=JSON.stringify(form);ElMessage.success(submitAfter?'合同已提交审批':'合同草稿已保存');router.push('/contract')}catch(error){ElMessage.error(error.response?.data?.detail||Object.values(error.response?.data||{})?.[0]?.[0]||'合同保存失败')}finally{saving.value=false}}
const leave=async()=>{if(JSON.stringify(form)!==initialSnapshot.value){try{await ElMessageBox.confirm('合同内容尚未保存，确定离开吗？','未保存提醒',{type:'warning'})}catch{return}}router.push('/contract')}
onMounted(load)
</script>

<style scoped>
.contract-editor{width:100%;max-width:1800px;margin:0 auto;padding-bottom:82px}.step-panel{box-shadow:none!important}.editor-panel{margin-top:16px;min-height:440px}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 18px}.form-grid.three{grid-template-columns:repeat(3,minmax(0,1fr))}.form-grid :deep(.el-select),.form-grid :deep(.el-date-editor),.form-grid :deep(.el-input-number){width:100%}.review-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:0 0 22px}.review-grid div{padding:14px;border:1px solid var(--erp-border);border-radius:6px;background:var(--erp-surface-soft)}.review-grid dt{color:var(--erp-text-muted);font-size:11px}.review-grid dd{margin:6px 0 0;color:var(--erp-navy-900);font-weight:700}.editor-actions{position:fixed;right:24px;bottom:0;left:calc(var(--erp-sidebar-width) + 24px);z-index:14;display:flex;justify-content:flex-end;gap:8px;padding:14px 20px;border:1px solid var(--erp-border);border-bottom:0;background:#fff;box-shadow:0 -8px 24px rgba(14,31,50,.08)}@media(max-width:960px){.editor-actions{left:14px;right:14px}}@media(max-width:700px){.form-grid,.form-grid.three,.review-grid{grid-template-columns:1fr}.contract-editor{padding-bottom:96px}.editor-actions{padding-bottom:max(14px,env(safe-area-inset-bottom))}}
</style>
