<template>
  <section class="transport-navigation erp-panel" aria-label="运输与现场子导航">
    <nav class="transport-navigation__tabs">
      <RouterLink
        v-for="item in visibleItems"
        :key="item.key"
        :to="linkTo(item.path)"
        class="transport-navigation__tab"
        :class="{ 'is-active': item.key === active }"
      >
        <span class="transport-navigation__index">{{ item.index }}</span>
        <span><strong>{{ item.label }}</strong><small>{{ item.hint }}</small></span>
      </RouterLink>
    </nav>
    <nav class="transport-navigation__flow" aria-label="运输现场闭环">
      <template v-for="(item, index) in flowItems" :key="item.key">
        <RouterLink v-if="item.enabled" :to="item.to" class="transport-navigation__flow-link">{{ item.label }}</RouterLink>
        <span v-else class="transport-navigation__flow-link is-disabled" :title="`${item.label}：当前账号无查看权限`">{{ item.label }}</span>
        <i v-if="index < flowItems.length - 1">→</i>
      </template>
    </nav>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { buildTransportDownstreamLocation } from '@/config/transport'
import { useSessionStore } from '@/stores/session'

defineProps({ active: { type: String, required: true } })

const route = useRoute()
const session = useSessionStore()
const items = [
  {
    key: 'dispatch', index: '01', label: '运输调度中心', hint: '铁路、请车、任务与异常', path: '/transport/dispatch',
    roles: ['dispatcher', 'logistics_auditor'],
    permissions: [
      'logistics.view_railwayplan', 'logistics.view_arrivalplan', 'logistics.view_vehiclerequest',
      'logistics.view_transporttask', 'logistics.view_transportexception',
    ],
  },
  {
    key: 'field', index: '02', label: '现场作业中心', hint: '任务采集、复核与交接', path: '/transport/field',
    roles: ['dispatcher', 'logistics_auditor', 'field_operator', 'weighbridge_operator'],
    permissions: [
      'logistics.view_transporttask', 'handling.view_arrivalnotice', 'handling.view_loadingplan',
      'handling.view_unloadingplan', 'handling.view_goodsreceipt', 'weighing.view_weighingtrip',
      'weighing.view_weighingrecord',
    ],
  },
]

const visibleItems = computed(() => items.filter((item) => session.isSystemAdmin
  || session.hasAnyRole(item.roles)
  || session.hasAnyPerm(item.permissions)))

const has = (permission) => session.isSystemAdmin || session.hasPerm(permission)
const firstValue = (value) => Array.isArray(value) ? value[0] : value
const sharedQuery = () => Object.fromEntries([
  ['project', firstValue(route.query.project)],
  ['train_group', firstValue(route.query.train_group)],
  ['page_size', firstValue(route.query.page_size) || '20'],
].filter(([, value]) => value !== undefined && value !== ''))
const dispatchStage = (tab) => ({ path: '/transport/dispatch', query: { ...sharedQuery(), tab } })
const flowItems = computed(() => {
  const project = firstValue(route.query.project)
  const downstream = buildTransportDownstreamLocation({
    quality: has('quality.view_inspectionrequest'),
    qualityPending: has('warehouse.view_qualitypendinginventory'),
  }, sharedQuery())
  return [
    { key: 'upstream', label: '批次 / 合同 / 单证', enabled: has('project.view_project'), to: project ? `/project/${project}/workbench` : '/project' },
    { key: 'railway', label: '铁路计划', enabled: has('logistics.view_railwayplan'), to: dispatchStage('railway') },
    { key: 'arrivals', label: '到站计划', enabled: has('logistics.view_arrivalplan'), to: dispatchStage('arrivals') },
    { key: 'requests', label: '汽车请车', enabled: has('logistics.view_vehiclerequest'), to: dispatchStage('requests') },
    { key: 'tasks', label: '运输任务', enabled: has('logistics.view_transporttask'), to: dispatchStage('tasks') },
    { key: 'field', label: '现场作业', enabled: visibleItems.value.some((item) => item.key === 'field'), to: { path: '/transport/field', query: sharedQuery() } },
    {
      key: 'downstream', label: '质检 / 库存',
      enabled: Boolean(downstream),
      to: downstream || { path: '/transport/field', query: sharedQuery() },
    },
  ]
})

const linkTo = (path) => ({
  path,
  query: Object.fromEntries([
    ['project', route.query.project],
    ['train_group', route.query.train_group],
    ['page_size', route.query.page_size || '20'],
  ].filter(([, value]) => value !== undefined && value !== '')),
})
</script>

<style scoped>
.transport-navigation { margin-bottom: 16px; padding: 0; overflow: hidden; }
.transport-navigation__tabs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.transport-navigation__tab { display: flex; gap: 13px; align-items: center; min-width: 0; padding: 16px 19px; border-right: 1px solid var(--erp-border); border-bottom: 3px solid transparent; color: var(--erp-text); text-decoration: none; }
.transport-navigation__tab:last-child { border-right: 0; }
.transport-navigation__tab > span:last-child { display: grid; min-width: 0; }
.transport-navigation__tab strong { color: var(--erp-navy-900); font-size: 14px; }
.transport-navigation__tab small { margin-top: 3px; overflow: hidden; color: var(--erp-text-muted); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.transport-navigation__index { color: var(--erp-text-muted); font-size: 12px; font-weight: 900; }
.transport-navigation__tab.is-active { border-bottom-color: var(--erp-orange); background: var(--erp-surface-soft); }
.transport-navigation__tab.is-active strong, .transport-navigation__tab.is-active .transport-navigation__index { color: var(--erp-orange); }
.transport-navigation__flow { display: flex; align-items: center; gap: 8px; overflow-x: auto; padding: 10px 17px; border-top: 1px solid var(--erp-border); background: var(--erp-surface-soft); color: var(--erp-steel-700); font-size: 12px; white-space: nowrap; }
.transport-navigation__flow i { color: var(--erp-text-muted); font-style: normal; }
.transport-navigation__flow-link { padding: 3px 5px; border-radius: 4px; color: var(--erp-steel-700); font-weight: 700; text-decoration: none; }
.transport-navigation__flow-link:hover { background: white; color: var(--erp-orange); }
.transport-navigation__flow-link.is-disabled { color: var(--erp-text-muted); cursor: not-allowed; font-weight: 500; opacity: .7; }
@media (max-width: 1000px) {
  .transport-navigation__tabs { grid-template-columns: 1fr; }
  .transport-navigation__tab { border-right: 0; border-bottom: 1px solid var(--erp-border); }
  .transport-navigation__tab.is-active { box-shadow: inset 3px 0 0 var(--erp-orange); }
}
</style>
