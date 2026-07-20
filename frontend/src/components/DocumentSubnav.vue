<template>
  <section class="document-navigation erp-panel" aria-label="单证中心子导航">
    <nav class="document-navigation__tabs">
      <router-link
        v-for="item in visibleItems"
        :key="item.path"
        :to="linkTo(item.path)"
        class="document-navigation__tab"
        :class="{ 'is-active': route.path === item.path }"
      >
        <span>{{ item.label }}</span>
        <small>{{ item.hint }}</small>
      </router-link>
    </nav>
    <div class="document-navigation__flow" aria-label="单证流程">
      <span>建立资料项</span><i>→</i><span>上传提交</span><i>→</i><span>审核/驳回补件</span><i>→</i><span>归档</span><i>→</i><span>返回批次及下游</span>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useSessionStore } from '@/stores/session'

const route = useRoute()
const session = useSessionStore()

const items = [
  { path: '/document/upload', label: '资料台账', hint: '上传与提交', permission: 'certificate.view_certificaterecord' },
  { path: '/document/review', label: '审核与补件', hint: '待审与驳回', permission: 'certificate.view_certificaterecord' },
  { path: '/document/missing', label: '缺档检查', hint: '当前模板口径', permission: 'certificate.view_certificaterecord' },
  { path: '/document/archive', label: '归档收尾', hint: '效期与归档', permission: 'certificate.view_certificaterecord' },
  { path: '/document/config', label: '清单规则', hint: '全局模板', permission: 'certificate.view_certificatetemplate' },
]

const visibleItems = computed(() => items.filter((item) => session.hasPerm(item.permission)))
const linkTo = (path) => ({
  path,
  query: route.query.project ? { project: route.query.project, page_size: '20' } : { page_size: '20' },
})
</script>

<style scoped>
.document-navigation{padding:0;overflow:hidden;margin-bottom:14px}.document-navigation__tabs{display:flex;min-width:max-content;overflow-x:auto;border-bottom:1px solid var(--erp-border)}.document-navigation__tab{display:flex;flex-direction:column;gap:2px;padding:12px 18px;color:var(--erp-steel-700);text-decoration:none;border-bottom:3px solid transparent}.document-navigation__tab span{font-weight:700}.document-navigation__tab small{font-size:11px;color:var(--erp-text-muted)}.document-navigation__tab:hover,.document-navigation__tab.is-active{color:var(--erp-primary)}.document-navigation__tab.is-active{background:var(--erp-primary-soft);border-bottom-color:var(--erp-primary)}.document-navigation__flow{display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:10px 16px;font-size:12px;color:var(--erp-steel-700);background:var(--erp-surface-soft)}.document-navigation__flow i{font-style:normal;color:var(--erp-text-muted)}
</style>
