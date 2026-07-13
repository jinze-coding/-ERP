<template>
  <div class="page-container">
    <div class="page-header">
      <h2>报表中心</h2>
    </div>

    <!-- 报表分类卡片 -->
    <el-row :gutter="16" class="report-grid">
      <el-col :span="6" v-for="cat in categories" :key="cat.key">
        <el-card shadow="hover" class="report-card" @click="router.push(cat.path)">
          <div class="report-icon" :style="{background: cat.color}">
            <el-icon :size="28"><component :is="cat.icon" /></el-icon>
          </div>
          <div class="report-title">{{ cat.name }}</div>
          <div class="report-desc">{{ cat.desc }}</div>
          <div class="report-count">{{ cat.count }} 份报表</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 最近报表 -->
    <el-card shadow="never" class="recent-card">
      <template #header><span class="card-title">最近生成</span></template>
      <el-table :data="recentReports" stripe border style="margin-top:0" row-key="id" :loading="loading">
        <el-table-column prop="report_no" label="报表编号" width="160" />
        <el-table-column prop="report_type" label="报表类型" width="140">
          <template #default="{row}"><el-tag size="small">{{ row.report_type }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="period" label="统计周期" width="160" />
        <el-table-column prop="generated_by" label="生成人" width="100" />
        <el-table-column prop="generated_at" label="生成时间" width="160" />
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{row}"><el-tag size="small" :type="row.status==='ready'?'success':'info'">{{ row.status==='ready'?'已完成':'生成中' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{row}">
            <el-button size="small" type="primary">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Document, DataLine, TrendCharts, Wallet, Van, Box, List } from '@element-plus/icons-vue'
import api from '@/api/axios'

const router = useRouter()
const loading = ref(false)
const recentReports = ref([])

const categories = ref([
  { key:'contract', name:'合同报表', desc:'合同执行进度、付款情况', path:'/report/contract', icon:Document, color:'#409EFF', count:2 },
  { key:'project', name:'批次报表', desc:'批次进度、物流跟踪', path:'/report/batch-progress', icon:TrendCharts, color:'#67C23A', count:2 },
  { key:'settlement', name:'结算报表', desc:'采购/销售结算、奖惩', path:'/settlement', icon:Wallet, color:'#E6A23C', count:2 },
  { key:'finance', name:'财务报表', desc:'应收应付、利润分析', path:'/report/profit', icon:DataLine, color:'#F56C6C', count:2 },
  { key:'quality', name:'质检报表', desc:'质检合格率、指标分析', path:'/report/quality', icon:List, color:'#909399', count:2 },
  { key:'logistics', name:'运输报表', desc:'车辆运输、超载预警', path:'/report/vehicle-transport', icon:Van, color:'#8E44AD', count:2 },
  { key:'inventory', name:'库存报表', desc:'库存状态、台账', path:'/report/inventory-status', icon:Box, color:'#00ACC1', count:2 },
  { key:'document', name:'单证报表', desc:'单证齐全率、缺失统计', path:'/report/document-rate', icon:Document, color:'#FF8F00', count:2 },
])

const loadRecent = async () => {
  loading.value = true
  try {
    // 尝试从合同报表接口取最近记录
    const { data } = await api.get('report/contract-execution/?page_size=10')
    recentReports.value = (data.results || data).slice(0, 8).map(r => ({
      id: r.id,
      report_no: r.contract_no || r.id,
      report_type: '合同执行报表',
      period: r.sign_date || '-',
      generated_by: r.creator || '系统',
      generated_at: r.created_at || '-',
      status: 'ready',
    }))
  } catch(e) {
    recentReports.value = []
  } finally { loading.value = false }
}

onMounted(() => loadRecent())
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:20px }
.page-header h2 { margin:0 }
.report-grid { margin-bottom: 20px; }
.report-card { cursor:pointer; text-align:center; padding:20px 16px; transition: all 0.2s; border-radius:8px }
.report-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.1) }
.report-icon { width:56px; height:56px; border-radius:50%; display:flex; align-items:center; justify-content:center; margin:0 auto 12px; color:#fff }
.report-title { font-size:16px; font-weight:bold; color:#303133; margin-bottom:6px }
.report-desc { font-size:12px; color:#909399; margin-bottom:8px }
.report-count { font-size:12px; color:#409EFF; font-weight:500 }
.recent-card { border-radius:8px }
.card-title { font-weight:bold; font-size:15px }
</style>
