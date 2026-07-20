<template>
  <div class="page-container">
    <div class="page-header"><h2>质检管理</h2></div>

    <el-tabs v-model="activeTab" class="quality-tabs" @tab-change="loadTab">
      <!-- 送检申请 -->
      <el-tab-pane label="送检申请" name="request">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/request')">+ 新建送检</el-button>
        </div>
        <el-table :data="requestRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="request_no" label="送检单号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="request_type" label="送检类型" width="100" />
          <el-table-column prop="sample_count" label="样本数量" width="90" align="center" />
          <el-table-column prop="applicant" label="送检人" width="100" />
          <el-table-column prop="submitted_at" label="送检时间" width="160" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/request?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 检验结果 -->
      <el-tab-pane label="检验结果" name="result">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/result')">+ 录入结果</el-button>
        </div>
        <el-table :data="resultRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="result_no" label="结果编号" width="160" />
          <el-table-column prop="sample_no" label="样品编号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="tester" label="检验员" width="100" />
          <el-table-column prop="tested_at" label="检验时间" width="160" />
          <el-table-column prop="is_passed" label="检测结果" width="100">
            <template #default="{row}">
              <el-tag size="small" :type="row.is_passed===true?'success':row.is_passed===false?'danger':'warning'">
                {{ row.is_passed===true?'合格':row.is_passed===false?'不合格':'待判定' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="indicator_name" label="检测指标" width="140" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/result?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 样本登记 -->
      <el-tab-pane label="样本登记" name="sample">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/sample')">+ 登记样本</el-button>
        </div>
        <el-table :data="sampleRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="registration_no" label="登记单号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="sample_name" label="样品名称" width="120" />
          <el-table-column prop="sample_quantity" label="数量" width="80" align="center" />
          <el-table-column prop="sampling_time" label="采样时间" width="160" />
          <el-table-column prop="testing_lab" label="检测实验室" width="140" />
          <el-table-column prop="sample_status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.sample_status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/sample?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 报告上传 -->
      <el-tab-pane label="检验报告" name="report">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/report')">+ 上传报告</el-button>
        </div>
        <el-table :data="reportRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="report_no" label="报告编号" width="160" />
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="report_type" label="报告类型" width="110" />
          <el-table-column prop="report_date" label="报告日期" width="110" />
          <el-table-column prop="uploader" label="上传人" width="100" />
          <el-table-column prop="file_name" label="文件名" min-width="150" show-overflow-tooltip />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/report?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 指标分析 -->
      <el-tab-pane label="指标分析" name="indicator">
        <div class="tab-toolbar">
          <el-button size="small" @click="router.push('/quality/analysis')">查看分析</el-button>
        </div>
        <el-table :data="indicatorRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="project_no" label="批次" width="130" />
          <el-table-column prop="indicator_name" label="指标名称" width="120" />
          <el-table-column prop="standard_value" label="标准值" width="100" align="right" />
          <el-table-column prop="indicator_value" label="实测值" width="100" align="right" />
          <el-table-column prop="is_passed" label="是否合格" width="100" align="center">
            <template #default="{row}">{{ row.is_passed == null ? '待判定' : row.is_passed ? '合格' : '不合格' }}</template>
          </el-table-column>
          <el-table-column prop="tester" label="检测员" width="100" />
          <el-table-column prop="tested_at" label="检测时间" width="160" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'
import { ElMessage } from 'element-plus'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const router = useRouter()
const loading = ref(false)
const activeTab = ref('request')

const requestRecords = ref([])
const resultRecords = ref([])
const sampleRecords = ref([])
const reportRecords = ref([])
const indicatorRecords = ref([])

const loadRequest = async () => {
  loading.value = true
  try {
    requestRecords.value = await fetchAllPages(api, 'quality/requests/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '送检申请加载失败。'))
  } finally { loading.value = false }
}

const loadResult = async () => {
  loading.value = true
  try {
    resultRecords.value = await fetchAllPages(api, 'quality/results/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '检验结果加载失败。'))
  } finally { loading.value = false }
}

const loadSample = async () => {
  loading.value = true
  try {
    sampleRecords.value = await fetchAllPages(api, 'quality/samples/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '样本登记加载失败。'))
  } finally { loading.value = false }
}

const loadReport = async () => {
  loading.value = true
  try {
    reportRecords.value = await fetchAllPages(api, 'quality/reports/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '检验报告加载失败。'))
  } finally { loading.value = false }
}

const loadIndicator = async () => {
  loading.value = true
  try {
    indicatorRecords.value = await fetchAllPages(api, 'quality/results/', { params: { page_size: 100 } })
  } catch (error) {
    ElMessage.error(apiErrorMessage(error, '指标分析数据加载失败。'))
  } finally { loading.value = false }
}

const loadTab = (tab) => {
  if (tab === 'request') loadRequest()
  else if (tab === 'result') loadResult()
  else if (tab === 'sample') loadSample()
  else if (tab === 'report') loadReport()
  else if (tab === 'indicator') loadIndicator()
}

onMounted(() => loadRequest())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.quality-tabs { background:#fff; padding:12px; border-radius:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
</style>
