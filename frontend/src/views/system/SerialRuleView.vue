<template>
  <div class="page-container">
    <div class="page-header"><h2>编码规则配置</h2><el-button type="primary" @click="openDialog()">+ 新增规则</el-button></div>
    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      规则格式：<b>前缀 + 日期格式 + 序号</b>，如 <b>CT202604120001</b>（CT=合同，20260412=日期，0001=序号）
    </el-alert>
    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="entity" label="业务对象" width="180" />
      <el-table-column prop="prefix" label="前缀" width="100" />
      <el-table-column prop="date_format" label="日期格式" width="120" />
      <el-table-column label="序号宽度" width="100" align="center">
        <template #default="{row}">{{ row.sequence_width }}位</template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}"><el-button size="small" @click="openEdit(row)">编辑</el-button></template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editing.id?'编辑规则':'新增规则'" width="480px">
      <el-form :model="editing" label-width="100px">
        <el-form-item label="业务对象"><el-input v-model="editing.entity" placeholder="如: contract" /></el-form-item>
        <el-form-item label="前缀"><el-input v-model="editing.prefix" placeholder="如: CT" /></el-form-item>
        <el-form-item label="日期格式">
          <el-select v-model="editing.date_format" style="width:100%">
            <el-option label="YYYYMMDD（20260412）" value="%Y%m%d" />
            <el-option label="YYYYMM（202604）" value="%Y%m" />
            <el-option label="YYYY（2026）" value="%Y" />
            <el-option label="无" value="" />
          </el-select>
        </el-form-item>
        <el-form-item label="起始序号"><el-input-number v-model="editing.sequence_start" :min="1" style="width:100%" /></el-form-item>
        <el-form-item label="序号宽度"><el-input-number v-model="editing.sequence_width" :min="1" :max="10" style="width:100%" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="editing.description" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">保存</el-button></template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
const records = ref([]), dialogVisible = ref(false), editing = ref({})
const loadData = async () => { const { data } = await api.get('system/serial-rules/'); records.value = (data.results || data) }
const openDialog = () => { editing.value = { sequence_start: 1, sequence_width: 4 }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row }; dialogVisible.value = true }
const submit = async () => {
  if (editing.value.id) await api.put(`system/serial-rules/${editing.value.id}/`, editing.value)
  else await api.post('system/serial-rules/', editing.value)
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}
onMounted(loadData)
</script>
<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
</style>
