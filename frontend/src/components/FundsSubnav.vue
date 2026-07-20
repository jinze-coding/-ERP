<template>
  <section class="funds-navigation" aria-label="资金中心子菜单">
    <nav class="funds-tabs">
      <RouterLink
        v-for="item in visibleItems"
        :key="item.key"
        :to="item.path"
        class="funds-tab"
        :class="{ 'is-active': item.key === active }"
      >
        <span>{{ item.index }}</span>
        <div><strong>{{ item.label }}</strong><small>{{ item.hint }}</small></div>
      </RouterLink>
    </nav>
    <div class="funds-flow" aria-label="资金业务闭环">
      <span v-for="(stage, index) in stages" :key="stage" :class="{ 'is-active': index === activeStage }">
        <i>{{ index + 1 }}</i>{{ stage }}
      </span>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useSessionStore } from '@/stores/session'

const props = defineProps({ active: { type: String, required: true } })
const session = useSessionStore()
const items = [
  {
    key: 'request', index: '01', label: '申请与审批', hint: '从合同/批次发起', path: '/payment/request',
    permissions: ['payment.view_paymentrequest'],
  },
  {
    key: 'record', index: '02', label: '付款与收款', hint: '只记录实际资金', path: '/payment/record',
    permissions: ['payment.view_paymentrecord', 'payment.view_receivablerecord'],
  },
  {
    key: 'final', index: '03', label: '尾款与台账', hint: '结算与资金汇总', path: '/payment/final',
    permissions: [
      'payment.view_finalsettlement', 'payment.view_contractfinalsettlement',
      'payment.view_paymentrecord',
    ],
  },
]
const stages = ['合同/批次', '单证前置', '申请审批', '实际收付', '尾款汇总']
const activeStage = computed(() => ({ request: 2, record: 3, final: 4 }[props.active] ?? 0))
const visibleItems = computed(() => items.filter((item) => session.hasAnyPerm(item.permissions)))
</script>

<style scoped>
.funds-navigation { margin-bottom: 18px; overflow: hidden; border: 1px solid var(--erp-border); border-radius: var(--erp-radius); background: var(--erp-surface); }
.funds-tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.funds-tab { display: flex; gap: 12px; align-items: center; min-width: 0; padding: 16px 18px; border-right: 1px solid var(--erp-border); color: var(--erp-text); text-decoration: none; }
.funds-tab:last-child { border-right: 0; }
.funds-tab > span { color: var(--erp-text-muted); font-size: 12px; font-weight: 800; }
.funds-tab div { display: grid; min-width: 0; }
.funds-tab strong { font-size: 14px; }
.funds-tab small { margin-top: 3px; color: var(--erp-text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.funds-tab.is-active { box-shadow: inset 0 -3px 0 var(--erp-orange); background: var(--erp-surface-soft); color: var(--erp-orange); }
.funds-flow { display: grid; grid-template-columns: repeat(5, minmax(120px, 1fr)); gap: 0; padding: 10px 18px; overflow-x: auto; border-top: 1px solid var(--erp-border); background: var(--erp-surface-soft); }
.funds-flow span { position: relative; display: flex; gap: 7px; align-items: center; min-width: 120px; color: var(--erp-text-muted); font-size: 12px; white-space: nowrap; }
.funds-flow span::after { content: ''; height: 1px; flex: 1; margin: 0 10px; background: var(--erp-border-strong); }
.funds-flow span:last-child::after { display: none; }
.funds-flow i { display: grid; place-items: center; width: 21px; height: 21px; border: 1px solid var(--erp-border-strong); border-radius: 50%; font-style: normal; font-size: 10px; }
.funds-flow span.is-active { color: var(--erp-orange); font-weight: 800; }
.funds-flow span.is-active i { border-color: var(--erp-orange); background: var(--erp-orange); color: white; }
@media (max-width: 1100px) { .funds-tabs { grid-template-columns: 1fr; } .funds-tab { border-right: 0; border-bottom: 1px solid var(--erp-border); } }
</style>
