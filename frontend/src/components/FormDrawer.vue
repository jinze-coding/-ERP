<template>
  <el-drawer
    :model-value="modelValue"
    :title="title"
    :size="drawerSize"
    class="form-drawer"
    :before-close="handleBeforeClose"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="form-drawer__content"><slot /></div>
    <template #footer>
      <div class="form-actions">
        <el-button @click="close">取消</el-button>
        <el-button v-if="showDraft" :disabled="loading" @click="$emit('save-draft')">保存草稿</el-button>
        <el-button v-if="showContinue" :disabled="loading" @click="$emit('save-continue')">保存并继续</el-button>
        <el-button type="primary" :loading="loading" :disabled="submitDisabled" @click="$emit('submit')">{{ submitText }}</el-button>
      </div>
    </template>
  </el-drawer>
</template>

<script setup>
import { computed } from 'vue'
import { ElMessageBox } from 'element-plus'

const props = defineProps({
  modelValue: Boolean,
  title: { type: String, required: true },
  dirty: Boolean,
  loading: Boolean,
  size: { type: String, default: '640px' },
  submitText: { type: String, default: '提交' },
  showDraft: { type: Boolean, default: true },
  showContinue: Boolean,
  submitDisabled: Boolean,
})
const emit = defineEmits(['update:modelValue', 'cancel', 'save-draft', 'save-continue', 'submit'])
const drawerSize = computed(() => window.matchMedia('(max-width: 767px)').matches ? '100%' : props.size)

const close = () => handleBeforeClose(() => {
  emit('update:modelValue', false)
  emit('cancel')
})

const handleBeforeClose = async (done) => {
  if (!props.dirty) {
    done()
    return
  }
  try {
    await ElMessageBox.confirm('当前内容尚未保存，确定离开吗？', '未保存提醒', {
      confirmButtonText: '确定离开', cancelButtonText: '继续填写', type: 'warning',
    })
    done()
  } catch {
    // 用户选择继续填写。
  }
}
</script>
