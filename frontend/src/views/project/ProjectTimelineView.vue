<template>
  <div class="page-container">
    <div class="page-header">
      <h2>批次时间轴 — {{ project?.project_no }}</h2>
      <el-button size="small" @click="$router.back()">返回</el-button>
    </div>

    <el-card v-if="project" shadow="never" style="margin-bottom:16px">
      <el-descriptions :column="3" size="small">
        <el-descriptions-item label="项目名称">{{ project.project_name }}</el-descriptions-item>
        <el-descriptions-item label="批次状态">
          <el-tag :type="statusTag[project.status]">{{ statusMap[project.status] }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="关联合同">{{ project.contract?.contract_no || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 真实状态历史时间轴 -->
    <el-card shadow="never">
      <div slot="header" style="font-weight:bold;font-size:14px">📋 生命周期事件</div>
      <el-timeline v-if="history.length">
        <el-timeline-item
          v-for="(h, idx) in history"
          :key="h.id"
          :color="eventColor[h.event_type]"
          :timestamp="h.event_time"
          placement="top"
        >
          <el-card shadow="never" class="event-card">
            <div class="event-type">
              <el-tag size="small" :type="eventTag[h.event_type]">{{ eventLabel[h.event_type] }}</el-tag>
            </div>
            <div class="event-remark">{{ h.remark }}</div>
            <div class="event-meta" v-if="h.from_status || h.to_status">
              <span v-if="h.from_status">{{ statusMap[h.from_status] || h.from_status }}</span>
              <span v-if="h.from_status && h.to_status"> → </span>
              <span v-if="h.to_status">{{ statusMap[h.to_status] || h.to_status }}</span>
            </div>
            <div class="event-operator">操作人：{{ h.operator || '系统' }}</div>
          </el-card>
        </el-timeline-item>
      </el-timeline>
      <el-empty v-else description="暂无历史记录" />
    </el-card>

    <!-- 其他关联事件 -->
    <el-card shadow="never" style="margin-top:16px">
      <div slot="header" style="font-weight:bold;font-size:14px">⚠️ 异常记录</div>
      <el-table v-if="exceptions.length" :data="exceptions" stripe size="small">
        <el-table-column prop="exception_no" label="异常编号" width="140" />
        <el-table-column prop="exception_type" label="类型" width="110">
          <template #default="{ row }">{{ typeMap[row.exception_type] }}</template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" />
        <el-table-column prop="severity" label="严重程度" width="90">
          <template #default="{ row }">
            <el-tag :type="severityTag[row.severity]" size="small">{{ severityMap[row.severity] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="exceptionStatusTag[row.status]" size="small">{{ exceptionStatusMap[row.status] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="上报时间" width="160" />
      </el-table>
      <el-empty v-else description="无异常记录" />
    </el-card>

    <!-- 关联过磅记录 -->
    <el-card shadow="never" style="margin-top:16px">
      <div slot="header" style="font-weight:bold;font-size:14px">⚖️ 过磅记录</div>
      <el-table v-if="weighings.length" :data="weighings" stripe size="small">
        <el-table-column prop="weighing_no" label="过磅单号" width="150" />
        <el-table-column prop="weighing_type" label="类型" width="130">
          <template #default="{ row }"><el-tag size="small" :type="weighingTag[row.weighing_type]">{{ weighingMap[row.weighing_type] }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="weight" label="重量(吨)" width="100"><template #default="{ row }"><b>{{ row.weight }}</b></template></el-table-column>
        <el-table-column prop="weighing_time" label="过磅时间" width="160" />
        <el-table-column prop="remark" label="备注" />
      </el-table>
      <el-empty v-else description="无过磅记录" />
    </el-card>

    <!-- 关联付款记录 -->
    <el-card shadow="never" style="margin-top:16px">
      <div slot="header" style="font-weight:bold;font-size:14px">💰 关联合同付款阶段</div>
      <el-table v-if="paymentStages.length" :data="paymentStages" stripe size="small">
        <el-table-column prop="stage_name" label="阶段名称" />
        <el-table-column prop="stage_ratio" label="比例" width="80"><template #default="{row}">{{row.stage_ratio}}%</template></el-table-column>
        <el-table-column prop="stage_amount" label="金额" width="120"><template #default="{row}">¥{{ Number(row.stage_amount||0).toLocaleString() }}</template></el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{row}"><el-tag size="small" :type="row.status==='paid'?'success':'warning'">{{ row.status==='paid'?'已付款':'待付款' }}</el-tag></template>
        </el-table-column>
      </el-table>
      <el-empty v-else description="无关联付款阶段" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/axios'

const route = useRoute()
const project = ref(null)
const history = ref([])
const exceptions = ref([])
const weighings = ref([])
const paymentStages = ref([])

const statusMap = {
  draft:'草稿', pending_doc:'待上传资料', pending_approval:'待审核', approved:'审核通过',
  pending_payment:'待付款', paid:'已付款', pending_vehicle:'待请车', vehicle_assigned:'已派车',
  loading:'装车中', departed:'已发运', in_transit:'在途', arrived:'已到站',
  pending_unload:'待卸货', unloading:'卸货中', unloaded:'已卸货',
  pending_weighing:'待过磅确认', pending_quality:'待质检', pending_settlement:'待结算',
  settled:'已结算', archived:'已归档', exception:'异常处理中',
}
const statusTag = {
  draft:'info', pending_doc:'info', pending_approval:'warning', approved:'success',
  pending_payment:'warning', paid:'success', pending_vehicle:'info', vehicle_assigned:'primary',
  loading:'primary', departed:'primary', in_transit:'primary', arrived:'success',
  pending_unload:'warning', unloading:'primary', unloaded:'success',
  pending_weighing:'info', pending_quality:'info', pending_settlement:'warning',
  settled:'success', archived:'info', exception:'danger',
}

const eventLabel = { created:'创建', status_change:'状态变更', contract_linked:'关联合同', weighing_recorded:'过磅记录', exception_reported:'异常上报', exception_resolved:'异常解决', document_attached:'单证附件', payment_recorded:'付款记录', transport_started:'运输开始', transport_arrived:'运输到达', completed:'完成' }
const eventColor = { created:'#409EFF', status_change:'#E6A23C', contract_linked:'#67C23A', weighing_recorded:'#909399', exception_reported:'#F56C6C', exception_resolved:'#67C23A', document_attached:'#909399', payment_recorded:'#E6A23C', transport_started:'#409EFF', transport_arrived:'#67C23A', completed:'#67C23A' }
const eventTag = { created:'', status_change:'warning', contract_linked:'success', weighing_recorded:'info', exception_reported:'danger', exception_resolved:'success', document_attached:'info', payment_recorded:'warning', transport_started:'primary', transport_arrived:'success', completed:'success' }

const typeMap = { quality:'质量问题', transport:'运输异常', weighing:'过磅异常', document:'单证异常', damage:'货损异常', delay:'延迟异常', other:'其他' }
const severityMap = { low:'轻微', medium:'中等', high:'严重' }
const severityTag = { low:'info', medium:'warning', high:'danger' }
const exceptionStatusMap = { reported:'已上报', handling:'处理中', resolved:'已解决', closed:'已关闭' }
const exceptionStatusTag = { reported:'warning', handling:'', resolved:'success', closed:'info' }

const weighingMap = { tare:'皮重（空车）', gross_loaded:'毛重（装货后）', gross_arrived:'毛重（到货后）' }
const weighingTag = { tare:'info', gross_loaded:'warning', gross_arrived:'success' }

const loadTimeline = async () => {
  // 加载项目详情（含历史、异常）
  const { data } = await api.get(`project/projects/${route.params.id}/`)
  project.value = data
  history.value = (data.status_history || []).sort((a, b) => ((a.event_time||'').localeCompare(b.event_time||'')))
  exceptions.value = data.exceptions || []
  // 加载关联的过磅记录
  if (data.contract?.id) {
    const { data: wData } = await api.get(`weighing/records/?project=${data.id}`)
    weighings.value = wData.results || wData
    // 加载付款阶段
    const { data: pData } = await api.get(`contract/payment-stages/?contract=${data.contract.id}`)
    paymentStages.value = pData.results || pData
  }
}

onMounted(loadTimeline)
</script>

<style scoped>
.page-container { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0; font-size:16px }
.event-card { padding: 2px 0 }
.event-type { margin-bottom:6px }
.event-remark { color:#333; font-size:13px; margin-bottom:4px }
.event-meta { color:#409EFF; font-size:12px; margin-bottom:4px }
.event-operator { color:#aaa; font-size:12px }
</style>
