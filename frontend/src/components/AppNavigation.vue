<template>
  <el-menu :default-active="activePath" router class="erp-nav" @select="$emit('navigate')">
    <template v-for="group in items" :key="group.key">
      <el-menu-item v-if="group.path" :index="group.path">
        <span class="nav-dot" />
        <span>{{ group.label }}</span>
      </el-menu-item>
      <el-sub-menu v-else :index="group.key">
        <template #title>
          <span class="nav-dot" />
          <span>{{ group.label }}</span>
        </template>
        <el-menu-item v-for="item in group.children" :key="item.path" :index="item.path">
          {{ item.label }}
        </el-menu-item>
      </el-sub-menu>
    </template>
  </el-menu>
</template>

<script setup>
defineProps({
  items: { type: Array, default: () => [] },
  activePath: { type: String, default: '' },
})
defineEmits(['navigate'])
</script>
