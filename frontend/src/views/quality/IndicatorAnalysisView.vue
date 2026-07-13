<template>
  <div class="page-container">
    <div class="page-header">
      <h2>指标对比分析</h2>
    </div>

    <el-alert type="info" :closable="false" style="margin-bottom:16px">
      对比各批次的同一指标，标注超出标准范围的异常值。
    </el-alert>

    <!-- 指标选择 -->
    <div class="filter-row" style="margin-bottom:16px">
      <el-select v-model="selectedIndicator" placeholder="选择指标" size="small" style="width:200px" @change="buildTable">
        <el-option v-for="ind in indicators" :key="ind" :label="ind" :value="ind" />
      </el-select>
      <el-switch v-model="showAbnormalOnly" active-text="仅显示异常" />
    </div>

    <!-- 指标统计 -->
    <el-row :gutter="12" style="margin-bottom:16px" v-if="selectedIndicator">
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.count }}</div><div class="stat-label">检测次数</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.avg }}</div><div class="stat-label">平均值</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.min }}</div><div class="stat-label">最小值</div></div></el-col>
      <el-col :span="4"><div class="stat-card"><div class="stat-num">{{ stats.max }}</div><div class="stat-label">最大值</div></div></el-col>
      <el-col :span="4"><div class="stat-card danger"><div class="stat-num">{{ stats.abnormalCount }}</div><div class="stat-label">异常次数</div></div></el-col>
    </el-row>

    <!-- 对比表格 -->
    <el-table v-if="tableData.length" :data="tableData" stripe border style="margin-top:12px" row-key="id">
      <el-table-column prop="project_no" label="批次编号" width="130" />
      <el-table-column prop="project_name" label="项目名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="sample_name" label="样品名称" width="130" />
      <el-table-column prop="indicator_value" label="检测值" width="100" align="right">
        <template #default="{ row }">
          <b :style="{ color: row.is_abnormal ? '#F56C6C' : '#67C23A' }">{{ row.indicator_value }}</b>
        </template>
      </el-table-column>
      <el-table-column prop="indicator_unit" label="单位" width="70" />
      <el-table-column prop="standard_range" label="标准范围" width="130" />
      <el-table-column prop="standard_value" label="标准值" width="100" />
      <el-table-column label="偏差" width="100" align="right">
        <template #default="{ row }">
          <span v-if="row.diff_from_std !== null" :style="{ color: row.is_abnormal ? '#F56C6C' : '#67C23A' }">
            {{ row.diff_from_std > 0 ? '+' : '' }}{{ row.diff_from_std }}%
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag v-if="row.is_abnormal" type="danger" size="small">异常</el-tag>
          <el-tag v-else type="success" size="small">正常</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="tested_at" label="检测时间" width="160" />
    </el-table>

    <el-empty v-else-if="selectedIndicator" description="暂无该指标数据" />
    <el-empty v-else description="请选择指标查看对比分析" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/axios'

const allResults = ref([])
const selectedIndicator = ref('')
const showAbnormalOnly = ref(false)
const indicators = ref([])

const tableData = computed(() => {
  let list = allResults.value.filter(r => r.indicator_name === selectedIndicator.value)
  if (showAbnormalOnly.value) list = list.filter(r => r.is_abnormal)
  return list.sort((a, b) => ((a.tested_at||'').localeCompare(b.tested_at||'')))
})

const stats = computed(() => {
  const vals = tableData.value.map(r => Number(r.indicator_value)).filter(v => !isNaN(v))
  const abnormalCount = tableData.value.filter(r => r.is_abnormal).length
  return {
    count: vals.length,
    avg: vals.length ? (vals.reduce((s, v) => s + v, 0) / vals.length).toFixed(4) : '-',
    min: vals.length ? Math.min(...vals).toFixed(4) : '-',
    max: vals.length ? Math.max(...vals).toFixed(4) : '-',
    abnormalCount,
  }
})

const buildTable = async () => {
  // Already filtered by selectedIndicator in computed
}

const loadAll = async () => {
  const { data } = await api.get('quality/results/')
  const list = data.results || data
  // Extract unique indicator names
  const names = [...new Set(list.map(r => r.indicator_name).filter(Boolean))]
  indicators.value = names

  // Compute abnormal flag
  allResults.value = list.map(r => {
    const val = Number(r.indicator_value)
    const min = Number(r.standard_range_min)
    const max = Number(r.standard_range_max)
    const stdVal = Number(r.standard_value)
    const is_abnormal = (!isNaN(val) && !isNaN(min) && !isNaN(max) && (val < min || val > max))
    const diff_from_std = (!isNaN(val) && !isNaN(stdVal) && stdVal) ? ((val - stdVal) / stdVal * 100).toFixed(2) : null
    const standard_range = (!isNaN(min) && !isNaN(max)) ? `${min} ~ ${max}` : (r.standard_value || '-')
    return {
      ...r,
      is_abnormal,
      diff_from_std,
      standard_range,
    }
  })
}

onMounted(loadAll)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px }
.page-header h2 { margin:0 }
.filter-row { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.stat-card { background:#f8f9fb; border-radius:8px; padding:14px 10px; text-align:center }
.stat-card.danger { background:#fef0f0; }
.stat-num { font-size:24px; font-weight:bold } .stat-label { font-size:12px; color:#888; margin-top:4px }
</style>
