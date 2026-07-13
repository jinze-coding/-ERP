<template>
  <div class="kanban-page">
    <div class="page-header">
      <h2>合同执行看板</h2>
      <el-select v-model="filterType" size="small" style="width:130px" @change="load">
        <el-option label="全部合同" value="" />
        <el-option label="采购合同" value="purchase" />
        <el-option label="销售合同" value="sales" />
      </el-select>
    </div>

    <!-- 汇总行 -->
    <el-row :gutter="12" class="summary-row">
      <el-col :span="4">
        <div class="summary-card">
          <div class="sum-num">{{ stats.total }}</div>
          <div class="sum-label">合同总数</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="summary-card warning">
          <div class="sum-num">{{ stats.pending }}</div>
          <div class="sum-label">待审批</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="summary-card primary">
          <div class="sum-num">{{ stats.inProgress }}</div>
          <div class="sum-label">执行中</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="summary-card success">
          <div class="sum-num">{{ stats.completed }}</div>
          <div class="sum-label">已完成</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="summary-card danger">
          <div class="sum-num">¥{{ (stats.totalAmount/10000).toFixed(1) }}万</div>
          <div class="sum-label">合同总金额</div>
        </div>
      </el-col>
    </el-row>

    <!-- 看板列 -->
    <div class="kanban-board">
      <div v-for="col in columns" :key="col.key" class="kanban-col">
        <div class="kanban-col-header" :style="{ background: col.color }">
          {{ col.label }}
          <el-badge :value="contractsByStatus[col.key]?.length || 0" :max="99" />
        </div>
        <div class="kanban-col-body">
          <div
            v-for="c in (contractsByStatus[col.key] || [])"
            :key="c.id"
            class="kanban-card"
            @click="openDetail(c)"
          >
            <div class="card-type">
              <el-tag size="small" :type="c.contract_type==='purchase'?'':'success'">
                {{ c.contract_type==='purchase'?'采购':'销售' }}
              </el-tag>
              <span class="card-no">{{ c.contract_no }}</span>
            </div>
            <div class="card-title">{{ c.title }}</div>
            <div class="card-party">
              {{ c.supplier?.name || c.customer?.name || '-' }}
            </div>
            <div class="card-amount">¥{{ Number(c.total_amount||0).toLocaleString() }}</div>
            <div class="card-footer">
              <span>{{ c.sign_date || '-' }}</span>
              <el-tag size="small" :type="approvalTag[c.approval_status]">
                {{ approvalMap[c.approval_status] }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 详情抽屉 -->
    <el-drawer v-model="drawerVisible" title="合同详情" size="500px">
      <template v-if="selected">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="合同号">{{ selected.contract_no }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ selected.contract_type==='purchase'?'采购合同':'销售合同' }}</el-descriptions-item>
          <el-descriptions-item label="供应商">{{ selected.supplier?.name }}</el-descriptions-item>
          <el-descriptions-item label="客户">{{ selected.customer?.name }}</el-descriptions-item>
          <el-descriptions-item label="总金额" :span="2">
            <b style="color:#E6A23C">¥{{ Number(selected.total_amount||0).toLocaleString() }}</b>
          </el-descriptions-item>
          <el-descriptions-item label="审批状态">
            <el-tag :type="approvalTag[selected.approval_status]">{{ approvalMap[selected.approval_status] }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="执行状态">
            <el-tag :type="statusTag[selected.status]">{{ statusMap[selected.status] }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="签约日期">{{ selected.sign_date }}</el-descriptions-item>
          <el-descriptions-item label="开始日期">{{ selected.start_date }}</el-descriptions-item>
          <el-descriptions-item label="结束日期">{{ selected.end_date }}</el-descriptions-item>
          <el-descriptions-item label="审批人" :span="2">{{ selected.approver || '-' }}</el-descriptions-item>
          <el-descriptions-item label="审批备注" :span="2">{{ selected.approval_remark || '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-divider>合同明细</el-divider>
        <el-table :data="selected.items" stripe size="small">
          <el-table-column prop="product.name" label="产品" />
          <el-table-column prop="quantity" label="数量" />
          <el-table-column prop="unit_price" label="单价" />
          <el-table-column prop="amount" label="金额">
            <template #default="{ row }">¥{{ Number(row.amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="delivered_quantity" label="已交货" />
        </el-table>

        <el-divider>付款阶段</el-divider>
        <el-table :data="selected.payment_stages" stripe size="small">
          <el-table-column prop="stage_name" label="阶段" />
          <el-table-column prop="stage_ratio" label="比例">{{ (row) => `${row.stage_ratio}%` }}</el-table-column>
          <el-table-column prop="stage_amount" label="金额">
            <template #default="{ row }">¥{{ Number(row.stage_amount||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="status" label="状态">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status==='paid'?'success':'warning'">
                {{ row.status==='paid'?'已付款':'待付款' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import api from '@/api/axios'

const allContracts = ref([])
const filterType = ref('')
const drawerVisible = ref(false)
const selected = ref(null)

const approvalMap = { pending:'待审批', approved:'已审批', rejected:'已驳回' }
const approvalTag = { pending:'warning', approved:'success', rejected:'danger' }
const statusMap = { draft:'草稿', pending:'待审核', approved:'审核通过', in_progress:'执行中', completed:'已完成', cancelled:'已取消' }
const statusTag = { draft:'info', pending:'warning', approved:'success', in_progress:'primary', completed:'success', cancelled:'danger' }

const columns = [
  { key: 'pending_approval', label: '待审批', color: '#E6A23C' },
  { key: 'approved', label: '已审批', color: '#409EFF' },
  { key: 'pending', label: '待审核', color: '#E6A23C' },
  { key: 'approved', label: '审核通过', color: '#67C23A' },
  { key: 'in_progress', label: '执行中', color: '#409EFF' },
  { key: 'completed', label: '已完成', color: '#67C23A' },
]

const contractsByStatus = computed(() => {
  const map = {}
  const list = filterType.value
    ? allContracts.value.filter(c => c.contract_type === filterType.value)
    : allContracts.value
  for (const col of columns) {
    map[col.key] = list.filter(c => c.status === col.key)
  }
  return map
})

const stats = computed(() => {
  const list = filterType.value
    ? allContracts.value.filter(c => c.contract_type === filterType.value)
    : allContracts.value
  return {
    total: list.length,
    pending: list.filter(c => c.approval_status === 'pending').length,
    inProgress: list.filter(c => c.status === 'in_progress').length,
    completed: list.filter(c => c.status === 'completed').length,
    totalAmount: list.reduce((s, c) => s + Number(c.total_amount || 0), 0),
  }
})

const load = async () => {
  const { data } = await api.get('contract/contracts/')
  allContracts.value = data.results || data
}

const openDetail = async (c) => {
  const { data } = await api.get(`contract/contracts/${c.id}/`)
  selected.value = data
  drawerVisible.value = true
}

onMounted(load)
</script>

<style scoped>
.kanban-page { padding: 16px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.page-header h2 { margin:0 }
.summary-row { margin-bottom:16px }
.summary-card { background:#f8f9fb; border-radius:8px; padding:14px; text-align:center }
.summary-card.warning { background:#fdf6ec }
.summary-card.primary { background:#ecf5ff }
.summary-card.success { background:#f0f9eb }
.summary-card.danger { background:#fef0f0 }
.sum-num { font-size:28px; font-weight:bold; line-height:1.2 }
.sum-label { font-size:12px; color:#888; margin-top:4px }

.kanban-board { display:flex; gap:10px; overflow-x:auto; padding-bottom:16px }
.kanban-col { flex:1; min-width:180px; max-width:none }
.kanban-col-header { border-radius:8px 8px 0 0; padding:10px 12px; color:#fff; font-weight:bold; font-size:13px; display:flex; align-items:center; justify-content:space-between }
.kanban-col-body { background:#F5F7FA; border-radius:0 0 8px 8px; padding:8px; min-height:200px }
.kanban-card { background:#fff; border-radius:6px; padding:10px; margin-bottom:8px; cursor:pointer; box-shadow:0 1px 4px rgba(0,0,0,0.08); transition:box-shadow 0.2s }
.kanban-card:hover { box-shadow:0 4px 12px rgba(0,0,0,0.15) }
.card-type { display:flex; align-items:center; gap:6px; margin-bottom:6px }
.card-no { font-size:11px; color:#888 }
.card-title { font-size:13px; font-weight:bold; color:#333; margin-bottom:4px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap }
.card-party { font-size:12px; color:#666; margin-bottom:4px }
.card-amount { font-size:14px; font-weight:bold; color:#E6A23C; margin-bottom:6px }
.card-footer { display:flex; justify-content:space-between; align-items:center; font-size:11px; color:#aaa }
</style>
