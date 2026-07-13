<template>
  <div class="page-container">
    <div class="page-header"><h2>质检管理</h2></div>

    <el-tabs v-model="activeTab" class="quality-tabs" @tab-change="loadTab">
      <!-- 送检申请 -->
      <el-tab-pane label="送检申请" name="request">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/inspection-request')">+ 新建送检</el-button>
        </div>
        <el-table :data="requestRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="request_no" label="送检单号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="sample_type" label="样本类型" width="100" />
          <el-table-column prop="sample_quantity" label="样本数量" width="90" align="center" />
          <el-table-column prop="inspector" label="送检人" width="100" />
          <el-table-column prop="submit_date" label="送检日期" width="110" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/inspection-request?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 检验结果 -->
      <el-tab-pane label="检验结果" name="result">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/inspection-result')">+ 录入结果</el-button>
        </div>
        <el-table :data="resultRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="result_no" label="结果编号" width="160" />
          <el-table-column prop="request.request_no" label="送检单号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="inspector" label="检验员" width="100" />
          <el-table-column prop="inspect_date" label="检验日期" width="110" />
          <el-table-column prop="overall_result" label="综合结果" width="100">
            <template #default="{row}">
              <el-tag size="small" :type="row.overall_result==='qualified'?'success':'danger'">
                {{ row.overall_result==='qualified'?'合格':'不合格' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="report_no" label="报告编号" width="140" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/inspection-result?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 样本登记 -->
      <el-tab-pane label="样本登记" name="sample">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/sample-registration')">+ 登记样本</el-button>
        </div>
        <el-table :data="sampleRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="sample_no" label="样本编号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="sample_type" label="样本类型" width="100" />
          <el-table-column prop="sample_quantity" label="数量" width="80" align="center" />
          <el-table-column prop="sampling_date" label="采样日期" width="110" />
          <el-table-column prop="sampler" label="采样人" width="100" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/sample-registration?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 报告上传 -->
      <el-tab-pane label="检验报告" name="report">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="router.push('/quality/report-upload')">+ 上传报告</el-button>
        </div>
        <el-table :data="reportRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="report_no" label="报告编号" width="160" />
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="report_type" label="报告类型" width="110" />
          <el-table-column prop="upload_date" label="上传日期" width="110" />
          <el-table-column prop="upload_by" label="上传人" width="100" />
          <el-table-column prop="file_name" label="文件名" min-width="150" show-overflow-tooltip />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{row}"><el-tag size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{row}"><el-button size="small" @click="router.push(`/quality/report-upload?id=${row.id}`)">详情</el-button></template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 指标分析 -->
      <el-tab-pane label="指标分析" name="indicator">
        <div class="tab-toolbar">
          <el-button size="small" @click="router.push('/quality/indicator-analysis')">查看分析</el-button>
        </div>
        <el-table :data="indicatorRecords" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="project.project_no" label="批次" width="130" />
          <el-table-column prop="indicator_name" label="指标名称" width="120" />
          <el-table-column prop="target_value" label="目标值" width="90" align="right" />
          <el-table-column prop="actual_value" label="实际值" width="90" align="right" />
          <el-table-column prop="deviation" label="偏差" width="90" align="right">
            <template #default="{row}">
              <span :style="{color: Math.abs(row.deviation) < 5 ? '#67C23A' : '#F56C6C'}">{{ row.deviation }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="inspector" label="检测员" width="100" />
          <el-table-column prop="inspect_date" label="检测日期" width="110" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/axios'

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
    const { data } = await api.get('quality/requests/?page_size=200')
    requestRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadResult = async () => {
  loading.value = true
  try {
    const { data } = await api.get('quality/results/?page_size=200')
    resultRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadSample = async () => {
  loading.value = true
  try {
    const { data } = await api.get('quality/samples/?page_size=200')
    sampleRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadReport = async () => {
  loading.value = true
  try {
    const { data } = await api.get('quality/reports/?page_size=200')
    reportRecords.value = data.results || data
  } finally { loading.value = false }
}

const loadIndicator = async () => {
  loading.value = true
  try {
    const { data } = await api.get('quality/results/?page_size=200')
    indicatorRecords.value = data.results || data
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
