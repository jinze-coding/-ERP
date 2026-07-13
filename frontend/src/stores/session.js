import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import api from '@/api/axios'

export const useSessionStore = defineStore('session', () => {
  const loaded = ref(false)
  const username = ref('')
  const roles = ref([])
  const permissions = ref([])

  const isLoggedIn = computed(() => Boolean(localStorage.getItem('access_token')) && loaded.value)
  const isSystemAdmin = computed(() => roles.value.includes('system_admin') || permissions.value.includes('*'))

  const hasRole = (role) => roles.value.includes(role)
  const hasAnyRole = (items = []) => items.length === 0 || items.some(hasRole)
  const hasPerm = (permission) => permissions.value.includes('*') || permissions.value.includes(permission)
  const hasAnyPerm = (items = []) => items.length === 0 || items.some(hasPerm)

  const load = async () => {
    if (!localStorage.getItem('access_token')) {
      reset()
      return false
    }
    try {
      const { data } = await api.get('/auth/me/')
      username.value = data.username || ''
      roles.value = data.roles || []
      permissions.value = data.permissions || []
      loaded.value = true
      return true
    } catch {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      reset()
      return false
    }
  }

  const reset = () => {
    loaded.value = false
    username.value = ''
    roles.value = []
    permissions.value = []
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    reset()
  }

  return {
    loaded, username, roles, permissions, isLoggedIn, isSystemAdmin,
    hasRole, hasAnyRole, hasPerm, hasAnyPerm, load, logout,
  }
})
