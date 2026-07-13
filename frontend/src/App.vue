<template>
  <div id="app" class="erp-app">
    <template v-if="usesApplicationShell">
      <aside class="erp-sidebar" aria-label="主导航">
        <BrandBlock />
        <AppNavigation :items="navigation" :active-path="activePath" />
        <div class="sidebar-footnote">
          <span class="status-pulse" />
          <div>
            <strong>业务原型环境</strong>
            <small>关键操作以后端权限为准</small>
          </div>
        </div>
      </aside>

      <el-drawer v-model="mobileMenuOpen" direction="ltr" size="292px" :with-header="false" class="mobile-nav-drawer">
        <BrandBlock />
        <AppNavigation :items="navigation" :active-path="activePath" @navigate="mobileMenuOpen = false" />
      </el-drawer>

      <section class="erp-workspace">
        <header class="erp-topbar">
          <button class="mobile-menu-button" type="button" aria-label="打开主导航" @click="mobileMenuOpen = true">
            <span /><span /><span />
          </button>
          <div class="topbar-context">
            <span>STONE ERP</span>
            <strong>{{ pageTitle }}</strong>
          </div>
          <div class="topbar-user">
            <div class="topbar-user__identity">
              <span>{{ session.username || '加载中' }}</span>
              <small>{{ roleLabel }}</small>
            </div>
            <span class="user-avatar" aria-hidden="true">{{ userInitial }}</span>
            <el-button plain class="logout-button" @click="logout">退出</el-button>
          </div>
        </header>

        <main class="erp-main">
          <router-view v-slot="{ Component, route: currentRoute }">
            <transition name="page-fade" mode="out-in">
              <component :is="Component" :key="currentRoute.fullPath" class="route-screen" />
            </transition>
          </router-view>
        </main>
      </section>
    </template>

    <router-view v-else v-slot="{ Component, route: currentRoute }">
      <component :is="Component" :key="currentRoute.fullPath" />
    </router-view>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppNavigation from '@/components/AppNavigation.vue'
import { visibleNavigation } from '@/config/navigation'
import { useSessionStore } from '@/stores/session'

const BrandBlock = defineComponent({
  name: 'BrandBlock',
  setup: () => () => h('div', { class: 'brand-block' }, [
    h('span', { class: 'brand-mark', 'aria-hidden': 'true' }, 'S'),
    h('div', [h('strong', 'STONE ERP'), h('small', '铁矿石进口贸易')]),
  ]),
})

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const mobileMenuOpen = ref(false)

const usesApplicationShell = computed(() => route.path !== '/login' && Boolean(localStorage.getItem('access_token')))
const navigation = computed(() => visibleNavigation(session))
const activePath = computed(() => {
  if (route.path.startsWith('/project/') && route.path !== '/project/exception') return '/project'
  return route.path
})
const pageTitle = computed(() => route.meta.title || '业务工作台')
const userInitial = computed(() => (session.username || 'U').slice(0, 1).toUpperCase())
const roleNames = {
  system_admin: '系统管理员', sales_clerk: '业务员', document_clerk: '单证员',
  logistics_auditor: '物流审核员', dispatcher: '调度员', field_operator: '现场作业',
  weighbridge_operator: '磅房人员', quality_inspector: '质检人员', finance_staff: '财务人员',
  warehouse_keeper: '仓库管理员', management: '管理层',
}
const roleLabel = computed(() => session.roles.map((role) => roleNames[role] || role).join(' / ') || '已登录用户')

const ensureSession = async () => {
  if (!usesApplicationShell.value || session.loaded) return
  const ok = await session.load()
  if (!ok) router.replace('/login')
}

const logout = () => {
  session.logout()
  router.replace('/login')
}

watch(() => route.fullPath, () => {
  mobileMenuOpen.value = false
  ensureSession()
})
onMounted(ensureSession)
</script>

<style scoped>
.erp-app { min-height: 100vh; }
.erp-sidebar {
  position: fixed; inset: 0 auto 0 0; z-index: 20; width: var(--erp-sidebar-width);
  display: flex; flex-direction: column; background: var(--erp-surface); color: var(--erp-text);
  border-right: 1px solid var(--erp-border); box-shadow: 8px 0 28px rgba(34, 55, 89, .035);
}
.brand-block { height: 76px; display: flex; align-items: center; gap: 12px; padding: 0 22px; border-bottom: 1px solid var(--erp-border); background: linear-gradient(135deg, #fff 35%, #f3f7ff); }
.brand-mark { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px; background: linear-gradient(145deg, var(--erp-primary), #4f7fe2); color: #fff; font-weight: 800; box-shadow: 0 7px 18px rgba(47,100,214,.2); }
.brand-block strong, .brand-block small { display: block; }
.brand-block strong { color: var(--erp-navy-900); letter-spacing: .06em; font-size: 15px; }
.brand-block small { margin-top: 4px; color: var(--erp-text-muted); font-size: 12px; }
.sidebar-footnote { margin: auto 16px 18px; display: flex; gap: 10px; align-items: flex-start; padding: 13px; border: 1px solid #dbe7fb; border-radius: 9px; background: #f5f8fe; }
.sidebar-footnote strong, .sidebar-footnote small { display: block; }
.sidebar-footnote strong { color: var(--erp-navy-800); font-size: 12px; }
.sidebar-footnote small { color: var(--erp-text-muted); font-size: 11px; margin-top: 4px; line-height: 1.45; }
.status-pulse { width: 8px; height: 8px; border-radius: 50%; margin-top: 4px; background: var(--erp-warning); box-shadow: 0 0 0 4px rgba(245,158,11,.14); }
.erp-workspace { min-height: 100vh; margin-left: var(--erp-sidebar-width); background: var(--erp-bg); }
.erp-topbar { position: sticky; top: 0; z-index: 15; height: 76px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(20px, 2vw, 34px); background: rgba(255,255,255,.98); border-bottom: 1px solid var(--erp-border); box-shadow: 0 3px 14px rgba(31,49,79,.025); }
.topbar-context span, .topbar-context strong { display: block; }
.topbar-context span { color: var(--erp-text-muted); font-size: 11px; font-weight: 700; letter-spacing: .16em; }
.topbar-context strong { margin-top: 4px; color: var(--erp-navy-900); font-size: 19px; }
.topbar-user { display: flex; align-items: center; gap: 10px; }
.topbar-user__identity { text-align: right; }
.topbar-user__identity span, .topbar-user__identity small { display: block; }
.topbar-user__identity span { color: var(--erp-navy-900); font-size: 14px; font-weight: 700; }
.topbar-user__identity small { margin-top: 3px; color: var(--erp-text-muted); font-size: 12px; }
.user-avatar { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: var(--erp-primary-soft); color: var(--erp-primary-dark); border: 1px solid #d9e5fb; font-size: 13px; font-weight: 800; }
.logout-button { margin-left: 4px; }
.erp-main { width: 100%; padding: 24px 24px 48px; }
.mobile-menu-button { display: none; width: 38px; height: 38px; padding: 9px; border: 1px solid var(--erp-border); border-radius: 7px; background: #fff; }
.mobile-menu-button span { display: block; height: 2px; margin: 4px 0; background: var(--erp-navy-800); }
.page-fade-enter-active, .page-fade-leave-active { transition: opacity .16s ease; }
.page-fade-enter-from, .page-fade-leave-to { opacity: 0; }
@media (max-width: 960px) {
  .erp-sidebar { display: none; }
  .erp-workspace { margin-left: 0; }
  .mobile-menu-button { display: block; }
  .topbar-context { margin-right: auto; margin-left: 12px; }
}
@media (max-width: 640px) {
  .erp-topbar { height: 64px; padding: 0 14px; }
  .erp-main { padding: 16px 12px 90px; }
  .topbar-context span, .topbar-user__identity, .logout-button { display: none; }
  .topbar-context strong { margin: 0; font-size: 16px; }
}
</style>
