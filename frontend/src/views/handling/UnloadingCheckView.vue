<template>
  <div class="page-container">
    <div class="page-header">
      <h2>卸货条件检查</h2>
      <el-button type="primary" @click="openDialog">+ 新建检查项</el-button>
    </div>

    <div class="filter-row">
      <el-select v-model="filterNotice" placeholder="到站通知" clearable size="small" style="width:220px" @change="loadData">
        <el-option v-for="n in notices" :key="n.id" :label="n.notice_no" :value="n.id" />
      </el-select>
    </div>

    <el-table :data="records" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="notice_no" label="到站通知" width="150" />
      <el-table-column prop="check_item" label="检查项目" min-width="150" />
      <el-table-column prop="check_result" label="结果" width="100">
        <template #default="{ row }">
          <el-tag :type="resultTag[row.check_result]">{{ resultMap[row.check_result] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="check_value" label="检查值" width="150" />
      <el-table-column prop="standard" label="标准要求" min-width="150" show-overflow-tooltip />
      <el-table-column prop="checker" label="检查人" width="100" />
      <el-table-column prop="checked_at" label="检查时间" width="160" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="编辑检查项" width="520px">
      <el-form :model="editing" label-width="110px">
        <el-form-item label="到站通知">
          <el-select v-model="editing.notice" value-key="id" style="width:100%" :disabled="Boolean(editing.id)">
            <el-option v-for="n in notices" :key="n.id" :label="n.notice_no" :value="n.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="检查项目"><el-input v-model="editing.check_item" /></el-form-item>
        <el-form-item label="检查结果">
          <el-select v-model="editing.check_result" style="width:100%">
            <el-option v-for="(v,k) in resultMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="检查值"><el-input v-model="editing.check_value" /></el-form-item>
        <el-form-item label="标准要求"><el-input v-model="editing.standard" /></el-form-item>
        <el-alert title="检查人和检查时间将由服务器按当前登录用户记录。" type="info" :closable="false" />
        <el-form-item label="备注"><el-input v-model="editing.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { transportContextParams } from '@/utils/transportContext'

const route = useRoute()
const records = ref([]), notices = ref([])
const dialogVisible = ref(false), editing = ref({})
const filterNotice = ref('')
const resultMap = { pending:'待检查', pass:'通过', fail:'不通过' }
const resultTag = { pending:'info', pass:'success', fail:'danger' }

const loadData = async () => {
  const { data } = await api.get('handling/unloading-conditions/', {
    params: {
      ...transportContextParams(route.query),
      notice: filterNotice.value || undefined,
      page_size: 200,
    },
  })
  records.value = data.results || data
}
const loadNotices = async () => {
  const { data } = await api.get('handling/arrival-notices/', {
    params: { ...transportContextParams(route.query), page_size: 200 },
  })
  notices.value = data.results || data
}
const openDialog = () => { editing.value = { check_result: 'pending' }; dialogVisible.value = true }
const openEdit = (row) => { editing.value = { ...row, notice: row.notice?.id || row.notice }; dialogVisible.value = true }
const submit = async () => {
  const id = editing.value.id
  const method = id ? 'patch' : 'post'
  const url = id ? `handling/unloading-conditions/${id}/` : 'handling/unloading-conditions/'
  const payload = {
    check_item: editing.value.check_item,
    check_value: editing.value.check_value || '',
    standard: editing.value.standard || '',
    remark: editing.value.remark || '',
  }
  if (!id) payload.notice = editing.value.notice
  const { data } = await api[method](url, payload)
  const conditionId = id || data.id
  if (editing.value.check_result && editing.value.check_result !== 'pending') {
    await api.post(`handling/unloading-conditions/${conditionId}/check/`, {
      check_result: editing.value.check_result,
      check_value: editing.value.check_value || '',
      remark: editing.value.remark || '',
    })
  }
  dialogVisible.value = false
  ElMessage.success('保存成功')
  loadData()
}

onMounted(() => { loadData(); loadNotices() })
watch(
  () => [route.query.task, route.query.project, route.query.train_group],
  () => { filterNotice.value = ''; loadData(); loadNotices() },
)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
