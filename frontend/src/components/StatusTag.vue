<template><el-tag :type="type" effect="plain" round>{{ label }}</el-tag></template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ value: { type: String, default: '' }, label: { type: String, default: '' } })
const statusTypes = {
  draft: 'info', pending: 'warning', pending_doc: 'warning', pending_approval: 'warning',
  pending_payment: 'warning', pending_vehicle: 'warning', pending_unload: 'warning',
  pending_weighing: 'warning', pending_quality: 'warning', pending_settlement: 'warning',
  approved: 'success', paid: 'success', arrived: 'success', completed: 'success',
  settled: 'success', archived: 'info', rejected: 'danger', cancelled: 'danger',
  exception: 'danger', in_transit: '', loading: '', unloading: '',
}
const type = computed(() => statusTypes[props.value] || 'info')
</script>
