<template>
  <div class="process-rail" role="list" aria-label="批次业务阶段">
    <div v-for="(stage, index) in stages" :key="stage.key" class="process-stage" :class="stageClass(stage, index)" role="listitem">
      <span class="process-stage__marker">{{ stage.complete ? '✓' : index + 1 }}</span>
      <span class="process-stage__label">{{ stage.label }}</span>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  stages: { type: Array, default: () => [] },
  activeKey: { type: String, default: '' },
})
const stageClass = (stage) => ({
  'is-complete': stage.complete,
  'is-active': stage.key === props.activeKey,
})
</script>
