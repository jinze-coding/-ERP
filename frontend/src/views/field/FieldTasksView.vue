<template>
  <div class="field-page">
    <PageHeader eyebrow="FIELD MOBILE" title="现场任务" description="面向装车、卸货、过磅、拍照和签收的移动任务入口。">
      <el-button @click="load">刷新</el-button>
    </PageHeader>

    <div class="field-summary">
      <div><strong>{{ pendingItems.length }}</strong><span>待处理批次</span></div>
      <div><strong>{{ blockedCount }}</strong><span>存在阻断</span></div>
    </div>

    <div v-if="errorMessage" class="error-panel">{{ errorMessage }}</div>
    <el-skeleton v-if="loading" :rows="7" animated />
    <section v-else class="field-task-list">
      <article v-for="item in pendingItems" :key="item.id" class="field-task-card">
        <header>
          <div><span>{{ item.project_no }}</span><h2>{{ item.project_name }}</h2></div>
          <StatusTag :value="item.status" :label="item.status_label" />
        </header>
        <div class="field-next"><span>当前任务</span><strong>{{ item.next_action.title }}</strong><p>{{ item.next_action.hint }}</p></div>
        <div v-if="item.blockers.length" class="field-blocker">{{ item.blockers[0].message }}</div>
        <el-button type="primary" size="large" @click="$router.push(`/project/${item.id}/workbench`)">打开批次任务</el-button>
      </article>
      <div v-if="!pendingItems.length" class="erp-panel empty-state">当前没有现场待办批次。</div>
    </section>

    <nav class="field-actions" aria-label="现场快捷操作">
      <button v-for="action in actions" :key="action.path" type="button" @click="$router.push(action.path)">
        <span>{{ action.icon }}</span><strong>{{ action.label }}</strong>
      </button>
    </nav>
  </div>
</template>

<script setup>
import { computed,onMounted,ref } from 'vue'
import api from '@/api/axios'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
const loading=ref(true),errorMessage=ref(''),items=ref([])
const fieldStatuses=['vehicle_assigned','loading','departed','in_transit','arrived','pending_unload','unloading','unloaded','pending_weighing','exception']
const pendingItems=computed(()=>items.value.filter(item=>fieldStatuses.includes(item.status)))
const blockedCount=computed(()=>pendingItems.value.filter(item=>item.blockers.length).length)
const actions=[{label:'装车',icon:'装',path:'/handling/loading'},{label:'卸货',icon:'卸',path:'/handling/unloading'},{label:'出发称重',icon:'出',path:'/weighing/departure'},{label:'到达称重',icon:'到',path:'/weighing/arrival'},{label:'复磅',icon:'复',path:'/weighing/reweigh'},{label:'签收',icon:'签',path:'/handling/receipt'}]
const load=async()=>{loading.value=true;errorMessage.value='';try{const{data}=await api.get('/project/projects/workbench-summary/');items.value=data.items||[]}catch(error){errorMessage.value=error.response?.status===403?'当前角色没有现场工作台权限。':'现场任务加载失败，请检查网络和服务状态。'}finally{loading.value=false}}
onMounted(load)
</script>

<style scoped>
.field-page { width: 100%; max-width: none; margin: 0; }
.field-summary { display: grid; grid-template-columns: repeat(2, minmax(220px, 300px)); gap: 14px; margin-bottom: 18px; }
.field-summary div { padding: 18px 20px; border: 1px solid var(--erp-border); border-radius: var(--erp-radius); background: #fff; box-shadow: var(--erp-shadow); }
.field-summary strong, .field-summary span { display: block; }
.field-summary strong { color: var(--erp-navy-900); font-size: 28px; line-height: 1; }
.field-summary span { margin-top: 8px; color: var(--erp-text-muted); font-size: 13px; }
.field-task-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.field-task-card { display: flex; min-width: 0; flex-direction: column; padding: 20px; border: 1px solid var(--erp-border); border-top: 4px solid var(--erp-orange); border-radius: var(--erp-radius); background: #fff; box-shadow: var(--erp-shadow); }
.field-task-card header { display: flex; justify-content: space-between; gap: 12px; }
.field-task-card header > div { min-width: 0; }
.field-task-card header span { color: var(--erp-primary); font-size: 12px; font-weight: 800; }
.field-task-card h2 { margin: 6px 0 0; overflow-wrap: anywhere; color: var(--erp-navy-900); font-size: 18px; line-height: 1.45; }
.field-next { margin: 18px 0; padding: 15px; border: 1px solid #e7edf6; border-radius: 8px; background: var(--erp-surface-soft); }
.field-next span, .field-next strong { display: block; }
.field-next span { color: var(--erp-text-muted); font-size: 12px; }
.field-next strong { margin-top: 6px; color: var(--erp-navy-900); font-size: 16px; }
.field-next p { margin: 6px 0 0; color: var(--erp-text-muted); font-size: 13px; line-height: 1.55; }
.field-blocker { margin: -6px 0 14px; padding: 11px 12px; border-left: 3px solid var(--erp-danger); border-radius: 5px; background: #fff4f4; color: #8b3333; font-size: 12px; }
.field-task-card .el-button { width: 100%; margin-top: auto; }
.field-actions { position: fixed; right: 0; bottom: 0; left: 0; z-index: 30; display: none; grid-template-columns: repeat(6, 1fr); padding: 8px max(7px, env(safe-area-inset-right)) max(8px, env(safe-area-inset-bottom)); border-top: 1px solid var(--erp-border); background: #fff; box-shadow: 0 -8px 24px rgba(14,31,50,.1); }
.field-actions button { display: grid; place-items: center; gap: 4px; min-width: 0; padding: 4px 2px; border: 0; background: transparent; color: var(--erp-text-muted); }
.field-actions button span { display: grid; place-items: center; width: 30px; height: 30px; border-radius: 9px; background: var(--erp-primary-soft); color: var(--erp-primary-dark); font-size: 12px; font-weight: 800; }
.field-actions strong { overflow: hidden; max-width: 100%; font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
@media (max-width: 1440px) { .field-task-list { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 767px) {
  .field-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .field-task-list { grid-template-columns: 1fr; }
  .field-task-card { padding: 17px; }
  .field-actions { display: grid; }
  .field-page { padding-bottom: 72px; }
}
@media (max-width: 420px) {
  .field-summary { grid-template-columns: 1fr; }
  .field-task-card h2 { font-size: 17px; }
}
</style>
