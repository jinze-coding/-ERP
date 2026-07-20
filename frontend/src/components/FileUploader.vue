<template>
  <el-upload
    drag
    :multiple="multiple"
    :limit="multiple ? undefined : 1"
    :show-file-list="false"
    :http-request="upload"
    :disabled="uploading"
    class="erp-uploader"
  >
    <div class="erp-uploader__title">{{ uploading ? '正在上传…' : '点击或拖拽上传资料' }}</div>
    <div class="erp-uploader__hint">支持 PDF、图片、Office、CSV 和 TXT，单个文件不超过20MB</div>
  </el-upload>
  <div v-if="modelValue.length" class="uploaded-files">
    <div v-for="(file, index) in modelValue" :key="file.path || file.url" class="uploaded-file">
      <a :href="file.url" target="_blank" rel="noreferrer">{{ file.name }}</a>
      <span>{{ formatSize(file.size) }}</span>
      <el-button link type="danger" @click="remove(index)">移除</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/axios'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  multiple: { type: Boolean, default: true },
})
const emit = defineEmits(['update:modelValue', 'uploaded', 'removed'])
const uploading = ref(false)

const upload = async ({ file }) => {
  const form = new FormData()
  form.append('file', file)
  uploading.value = true
  try {
    const { data } = await api.post('/files/', form, { headers: { 'Content-Type': 'multipart/form-data' } })
    emit('update:modelValue', props.multiple ? [...props.modelValue, data] : [data])
    emit('uploaded', data)
    ElMessage.success('文件上传成功')
  } catch (error) {
    ElMessage.error(error.response?.data?.file?.[0] || '文件上传失败')
  } finally {
    uploading.value = false
  }
}
const remove = (index) => {
  const removed = props.modelValue[index]
  emit('update:modelValue', props.modelValue.filter((_, i) => i !== index))
  emit('removed', removed)
}
const formatSize = (bytes = 0) => bytes > 1024 * 1024
  ? `${(bytes / 1024 / 1024).toFixed(1)} MB`
  : `${Math.max(1, Math.round(bytes / 1024))} KB`
</script>
