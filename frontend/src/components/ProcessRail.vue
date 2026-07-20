<template>
  <div class="process-rail" role="list" :aria-label="ariaLabel" :style="{ '--process-stage-count': Math.max(stages.length, 1) }">
    <div v-for="(stage, index) in stages" :key="stage.key" class="process-stage" :class="stageClass(stage, index)" role="listitem">
      <span class="process-stage__marker">{{ ['complete', 'not_applicable'].includes(stage.state) || stage.complete ? '✓' : index + 1 }}</span>
      <span class="process-stage__label">{{ stage.label }}</span>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  stages: { type: Array, default: () => [] },
  activeKey: { type: String, default: '' },
  ariaLabel: { type: String, default: '业务阶段' },
})
const stageClass = (stage) => ({
  'is-complete': ['complete', 'not_applicable'].includes(stage.state) || stage.complete,
  'is-active': stage.key === props.activeKey,
  'is-manual': stage.state === 'manual_confirm',
  'is-blocked': stage.state === 'blocked',
})
</script>
