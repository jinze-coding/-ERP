<template>
  <div class="partner-page">
    <div class="page-header">
      <h2>合作伙伴管理</h2>
      <div class="header-actions">
        <el-button type="primary" @click="openPartnerDialog()">+ 新建客商</el-button>
        <el-button @click="exportPartners">导出</el-button>
        <el-button @click="batchToggleStatus(true)" :disabled="!selectedRows.length">批量启用</el-button>
        <el-button @click="batchToggleStatus(false)" :disabled="!selectedRows.length">批量停用</el-button>
      </div>
    </div>

    <el-tabs v-model="activeTab">
      <!-- ========== 合作伙伴 ========== -->
      <el-tab-pane label="合作伙伴" name="partner">
        <!-- 筛选栏 -->
        <div class="filter-bar">
          <el-input v-model="filters.code" placeholder="客商编号" size="small" style="width:140px" clearable @change="loadPartners" />
          <el-input v-model="filters.name" placeholder="客商名称/简称" size="small" style="width:150px" clearable @change="loadPartners" />
          <el-select v-model="filters.partner_type" placeholder="客商类型" size="small" style="width:130px" clearable @change="loadPartners">
            <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
          </el-select>
          <el-input v-model="filters.contact" placeholder="联系人" size="small" style="width:120px" clearable @change="loadPartners" />
          <el-input v-model="filters.phone" placeholder="电话" size="small" style="width:120px" clearable @change="loadPartners" />
          <el-input v-model="filters.region" placeholder="所属地区" size="small" style="width:120px" clearable @change="loadPartners" />
          <el-select v-model="filters.is_active" placeholder="状态" size="small" style="width:100px" clearable @change="loadPartners">
            <el-option label="启用" :value="true" />
            <el-option label="停用" :value="false" />
          </el-select>
          <el-button size="small" @click="clearFilters">清空</el-button>
        </div>

        <!-- 表格 -->
        <el-table
          :data="partners"
          stripe border
          style="margin-top:10px"
          row-key="id"
          @selection-change="onSelectionChange"
          :loading="loading"
        >
          <el-table-column type="selection" width="40" />
          <el-table-column prop="code" label="客商编号" width="120" sortable />
          <el-table-column prop="name" label="客商名称" min-width="180" show-overflow-tooltip sortable />
          <el-table-column prop="short_name" label="简称" width="100" show-overflow-tooltip />
          <el-table-column prop="partner_type" label="类型" width="110">
            <template #default="{row}">
              <el-tag size="small" :type="typeTag[row.partner_type]">{{ typeMap[row.partner_type] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="contact_person" label="联系人" width="100" />
          <el-table-column prop="phone" label="联系电话" width="130" />
          <el-table-column prop="tax_no" label="税号" width="150" show-overflow-tooltip />
          <el-table-column prop="bank_name" label="开户银行" width="130" show-overflow-tooltip />
          <el-table-column prop="region" label="地区" width="100" show-overflow-tooltip />
          <el-table-column prop="qualification_status" label="资质" width="80">
            <template #default="{row}">
              <el-tag size="small" :type="qualStatusTag[row.qualification_status]">{{ qualStatusMap[row.qualification_status] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="settlement_method" label="结算方式" width="110" show-overflow-tooltip />
          <el-table-column prop="credit_limit" label="信用额度" width="120" align="right">
            <template #default="{row}">{{ Number(row.credit_limit||0).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column prop="is_active" label="状态" width="75">
            <template #default="{row}">
              <el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="160" />
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openPartnerDialog(row, true)">查看</el-button>
              <el-button size="small" @click="openPartnerDialog(row)">编辑</el-button>
              <el-button size="small" :type="row.is_active?'warning':'success'" @click="toggleActive(row)">
                {{ row.is_active?'停用':'启用' }}
              </el-button>
              <el-button size="small" type="danger" @click="delPartner(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-pagination
          v-if="total > pageSize"
          style="margin-top:12px;justify-content:center"
          :page-size="pageSize" :total="total" :current-page="page"
          layout="prev,pager,next"
          @current-change="loadPartners"
        />
      </el-tab-pane>

      <!-- ========== 车辆 ========== -->
      <el-tab-pane label="车辆" name="vehicle">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="openVehicleDialog()">+ 新增车辆</el-button>
          <el-input v-model="vehicleKeyword" placeholder="车牌号" size="small" style="width:160px" clearable @change="loadVehicles" />
        </div>
        <el-table :data="vehicles" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="plate_no" label="车牌号" width="140" sortable />
          <el-table-column prop="vehicle_type" label="车型" width="100" />
          <el-table-column prop="capacity" label="载重(吨)" width="100" align="right" />
          <el-table-column prop="driver.name" label="主驾司机" width="110">
            <template #default="{row}">{{ row.driver?.name || '-' }}</template>
          </el-table-column>
          <el-table-column prop="region" label="所属地区" width="110" />
          <el-table-column prop="is_active" label="状态" width="75">
            <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openVehicleDialog(row)">编辑</el-button>
              <el-button size="small" :type="row.is_active?'warning':'success'" @click="toggleVehicle(row)">{{ row.is_active?'停用':'启用' }}</el-button>
              <el-button size="small" type="danger" @click="delVehicle(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ========== 司机 ========== -->
      <el-tab-pane label="司机" name="driver">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="openDriverDialog()">+ 新增司机</el-button>
          <el-input v-model="driverKeyword" placeholder="姓名/电话" size="small" style="width:160px" clearable @change="loadDrivers" />
        </div>
        <el-table :data="drivers" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="name" label="姓名" width="120" />
          <el-table-column prop="id_card_no" label="身份证号" width="180" show-overflow-tooltip />
          <el-table-column prop="phone" label="电话" width="140" />
          <el-table-column prop="license_no" label="驾驶证号" width="180" show-overflow-tooltip />
          <el-table-column prop="is_active" label="状态" width="75">
            <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openDriverDialog(row)">编辑</el-button>
              <el-button size="small" :type="row.is_active?'warning':'success'" @click="toggleDriver(row)">{{ row.is_active?'停用':'启用' }}</el-button>
              <el-button size="small" type="danger" @click="delDriver(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ========== 物流站点 ========== -->
      <el-tab-pane label="物流站点" name="site">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="openSiteDialog()">+ 新增站点</el-button>
          <el-input v-model="siteKeyword" placeholder="站点名称" size="small" style="width:160px" clearable @change="loadSites" />
        </div>
        <el-table :data="sites" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="name" label="站点名称" width="180" />
          <el-table-column prop="site_type" label="类型" width="100">
            <template #default="{row}"><el-tag size="small">{{ siteTypeMap[row.site_type] }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="address" label="地址" min-width="220" show-overflow-tooltip />
          <el-table-column prop="contact" label="联系人" width="110" />
          <el-table-column prop="phone" label="电话" width="140" />
          <el-table-column label="操作" width="160" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openSiteDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" @click="delSite(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ========== 押运员 ========== -->
      <el-tab-pane label="押运员" name="escort">
        <div class="tab-toolbar">
          <el-button type="primary" size="small" @click="openEscortDialog()">+ 新增押运员</el-button>
        </div>
        <el-table :data="escorts" stripe border style="margin-top:10px" row-key="id" :loading="loading">
          <el-table-column prop="name" label="姓名" width="120" />
          <el-table-column prop="id_card_no" label="身份证号" width="180" show-overflow-tooltip />
          <el-table-column prop="phone" label="电话" width="140" />
          <el-table-column prop="is_active" label="状态" width="75">
            <template #default="{row}"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{row}">
              <el-button size="small" @click="openEscortDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" @click="delEscort(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- ========== 客商新增/编辑/查看弹窗 ========== -->
    <el-dialog
      v-model="partnerDialogVisible"
      :title="readonly ? '客商详情' : (editingPartner.id ? '编辑客商' : '新建客商')"
      width="820px"
      :destroy-on-close="true"
    >
      <!-- 基本信息 -->
      <div class="form-section">
        <div class="section-title">基本信息</div>
        <el-form :model="editingPartner" label-width="110px" :disabled="readonly">
          <el-row :gutter="12">
            <el-col :span="8"><el-form-item label="客商编号"><el-input v-model="editingPartner.code" placeholder="系统自动生成" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="客商名称"><el-input v-model="editingPartner.name" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="简称"><el-input v-model="editingPartner.short_name" /></el-form-item></el-col>
          </el-row>
          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item label="客商类型">
                <el-select v-model="editingPartner.partner_type" style="width:100%">
                  <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8"><el-form-item label="联系人"><el-input v-model="editingPartner.contact_person" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="联系电话"><el-input v-model="editingPartner.phone" /></el-form-item></el-col>
          </el-row>
          <el-row :gutter="12">
            <el-col :span="8"><el-form-item label="所属地区"><el-input v-model="editingPartner.region" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="启用"><el-switch v-model="editingPartner.is_active" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="地址"><el-input v-model="editingPartner.address" type="textarea" :rows="2" /></el-form-item>
        </el-form>
      </div>

      <el-divider />

      <!-- 财务信息 -->
      <div class="form-section">
        <div class="section-title">财务信息</div>
        <el-form :model="editingPartner" label-width="110px" :disabled="readonly">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="税号"><el-input v-model="editingPartner.tax_no" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="营业执照号"><el-input v-model="editingPartner.business_license_no" /></el-form-item></el-col>
          </el-row>
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="开户银行"><el-input v-model="editingPartner.bank_name" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="银行账号"><el-input v-model="editingPartner.bank_account" /></el-form-item></el-col>
          </el-row>
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="结算方式">
                <el-select v-model="editingPartner.settlement_method" style="width:100%" clearable placeholder="请选择">
                  <el-option label="款到发货" value="款到发货" />
                  <el-option label="货到付款" value="货到付款" />
                  <el-option label="月结30天" value="月结30天" />
                  <el-option label="月结60天" value="月结60天" />
                  <el-option label="季结" value="季结" />
                  <el-option label="赊销" value="赊销" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="信用额度(元)"><el-input-number v-model="editingPartner.credit_limit" :min="0" :precision="2" style="width:100%" placeholder="0" /></el-form-item></el-col>
          </el-row>
        </el-form>
      </div>

      <el-divider />

      <!-- 资质信息 -->
      <div class="form-section">
        <div class="section-title">资质信息</div>
        <el-form :model="editingPartner" label-width="110px" :disabled="readonly">
          <el-row :gutter="12">
            <el-col :span="24">
              <el-form-item label="资质状态">
                <el-radio-group v-model="editingPartner.qualification_status">
                  <el-radio label="valid">有效</el-radio>
                  <el-radio label="expired">已过期</el-radio>
                  <el-radio label="missing">缺失</el-radio>
                  <el-radio label="none">未录入</el-radio>
                </el-radio-group>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="editingPartner.remark" type="textarea" :rows="3" placeholder="其他补充说明..." /></el-form-item>
        </el-form>
      </div>

      <template #footer v-if="!readonly">
        <el-button @click="partnerDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="savePartner">保存</el-button>
      </template>
    </el-dialog>

    <!-- ========== 车辆弹窗 ========== -->
    <el-dialog v-model="vehicleDialogVisible" :title="editingVehicle.id?'编辑车辆':'新增车辆'" width="520px">
      <el-form :model="editingVehicle" label-width="100px">
        <el-form-item label="车牌号"><el-input v-model="editingVehicle.plate_no" /></el-form-item>
        <el-form-item label="车型"><el-input v-model="editingVehicle.vehicle_type" /></el-form-item>
        <el-form-item label="载重(吨)"><el-input-number v-model="editingVehicle.capacity" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="主驾司机">
          <el-select v-model="editingVehicle.driver" value-key="id" placeholder="请选择" style="width:100%" clearable filterable>
            <el-option v-for="d in drivers" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属地区"><el-input v-model="editingVehicle.region" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editingVehicle.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="vehicleDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveVehicle">保存</el-button>
      </template>
    </el-dialog>

    <!-- ========== 司机弹窗 ========== -->
    <el-dialog v-model="driverDialogVisible" :title="editingDriver.id?'编辑司机':'新增司机'" width="520px">
      <el-form :model="editingDriver" label-width="100px">
        <el-form-item label="姓名"><el-input v-model="editingDriver.name" /></el-form-item>
        <el-form-item label="身份证号"><el-input v-model="editingDriver.id_card_no" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editingDriver.phone" /></el-form-item>
        <el-form-item label="驾驶证号"><el-input v-model="editingDriver.license_no" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editingDriver.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="driverDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveDriver">保存</el-button>
      </template>
    </el-dialog>

    <!-- ========== 站点弹窗 ========== -->
    <el-dialog v-model="siteDialogVisible" :title="editingSite.id?'编辑站点':'新增站点'" width="520px">
      <el-form :model="editingSite" label-width="100px">
        <el-form-item label="站点名称"><el-input v-model="editingSite.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editingSite.site_type" style="width:100%">
            <el-option v-for="(v,k) in siteTypeMap" :key="k" :label="v" :value="k" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址"><el-input v-model="editingSite.address" type="textarea" /></el-form-item>
        <el-form-item label="联系人"><el-input v-model="editingSite.contact" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editingSite.phone" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="editingSite.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="siteDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveSite">保存</el-button>
      </template>
    </el-dialog>

    <!-- ========== 押运员弹窗 ========== -->
    <el-dialog v-model="escortDialogVisible" :title="editingEscort.id?'编辑押运员':'新增押运员'" width="480px">
      <el-form :model="editingEscort" label-width="100px">
        <el-form-item label="姓名"><el-input v-model="editingEscort.name" /></el-form-item>
        <el-form-item label="身份证号"><el-input v-model="editingEscort.id_card_no" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="editingEscort.phone" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editingEscort.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="escortDialogVisible=false">取消</el-button>
        <el-button type="primary" @click="saveEscort">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const activeTab = ref('partner')
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const selectedRows = ref([])

// Partners
const partners = ref([])
const filters = ref({ code:'', name:'', partner_type:'', contact:'', phone:'', region:'', is_active:'' })

// Vehicles / Drivers / Sites / Escorts
const vehicles = ref([]), drivers = ref([]), sites = ref([]), escorts = ref([])
const vehicleKeyword = ref(''), driverKeyword = ref(''), siteKeyword = ref('')

// Dialogs
const partnerDialogVisible = ref(false)
const vehicleDialogVisible = ref(false)
const driverDialogVisible = ref(false)
const siteDialogVisible = ref(false)
const escortDialogVisible = ref(false)

// Editing state
const editingPartner = ref({})
const editingVehicle = ref({})
const editingDriver = ref({})
const editingSite = ref({})
const editingEscort = ref({})
const readonly = ref(false)

// Maps
const typeMap = { supplier:'供应商', first_buyer:'第一买家', second_buyer:'第二买家', logistics:'物流商', receiving_unit:'收货单位', both:'供应商/客户' }
const typeTag = { supplier:'', first_buyer:'primary', second_buyer:'success', logistics:'warning', receiving_unit:'danger', both:'info' }
const siteTypeMap = { origin:'发货地', transit:'中转站', destination:'目的地', warehouse:'仓库' }
const qualStatusMap = { valid:'有效', expired:'已过期', missing:'缺失', none:'未录入' }
const qualStatusTag = { valid:'success', expired:'danger', missing:'warning', none:'info' }

// ---- Partners ----
const loadPartners = async (p = 1) => {
  loading.value = true
  page.value = p
  try {
    let url = `partner/partners/?page=${p}&page_size=${pageSize.value}`
    const { data } = await api.get(url)
    let list = data.results || data
    // Client-side filter (if backend filter not available)
    if (filters.value.code) list = list.filter(r => (r.code||'').toLowerCase().includes(filters.value.code.toLowerCase()))
    if (filters.value.name) { const kw = filters.value.name.toLowerCase(); list = list.filter(r => (r.name||'').toLowerCase().includes(kw) || (r.short_name||'').toLowerCase().includes(kw)) }
    if (filters.value.partner_type) list = list.filter(r => r.partner_type === filters.value.partner_type)
    if (filters.value.contact) list = list.filter(r => (r.contact_person||'').includes(filters.value.contact))
    if (filters.value.phone) list = list.filter(r => (r.phone||'').includes(filters.value.phone))
    if (filters.value.region) list = list.filter(r => (r.region||'').includes(filters.value.region))
    if (filters.value.is_active !== '') list = list.filter(r => r.is_active === filters.value.is_active)
    partners.value = list
    total.value = data.count || list.length
  } finally { loading.value = false }
}

const clearFilters = () => {
  filters.value = { code:'', name:'', partner_type:'', contact:'', phone:'', region:'', is_active:'' }
  loadPartners()
}

const openPartnerDialog = (row, viewOnly = false) => {
  readonly.value = viewOnly
  editingPartner.value = row ? { ...row } : blankPartner()
  partnerDialogVisible.value = true
}

const blankPartner = () => ({
  code:'', name:'', short_name:'', partner_type:'supplier',
  contact_person:'', phone:'', address:'', region:'',
  tax_no:'', business_license_no:'', bank_name:'', bank_account:'',
  settlement_method:'', credit_limit:0, qualification_status:'none',
  remark:'', is_active:true,
})

const savePartner = async () => {
  const id = editingPartner.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `partner/partners/${id}/` : 'partner/partners/'
  await api[method](url, editingPartner.value)
  partnerDialogVisible.value = false
  ElMessage.success('保存成功')
  loadPartners()
}

const toggleActive = async (row) => {
  await api.patch(`partner/partners/${row.id}/`, { is_active: !row.is_active })
  ElMessage.success(row.is_active ? '已停用' : '已启用')
  loadPartners(page.value)
}

const delPartner = (id) => ElMessageBox.confirm('确认删除该客商？', '提示', { type:'warning' })
  .then(() => api.delete(`partner/partners/${id}/`).then(() => { ElMessage.success('已删除'); loadPartners() }))

const onSelectionChange = (rows) => { selectedRows.value = rows }

const batchToggleStatus = async (active) => {
  const ids = selectedRows.value.map(r => r.id)
  if (!ids.length) return
  await Promise.all(ids.map(id => api.patch(`partner/partners/${id}/`, { is_active: active })))
  ElMessage.success(active ? `已启用 ${ids.length} 个` : `已停用 ${ids.length} 个`)
  selectedRows.value = []
  loadPartners(page.value)
}

const exportPartners = () => {
  const cols = ['code','name','short_name','partner_type','contact_person','phone','tax_no','bank_name','region','is_active']
  const header = '客商编号,名称,简称,类型,联系人,电话,税号,开户行,地区,状态'
  const rows = partners.value.map(p => cols.map(c => {
    let v = p[c] ?? ''
    if (c === 'partner_type') v = typeMap[v] || v
    if (c === 'is_active') v = v ? '启用' : '停用'
    return `"${v}"`
  }).join(','))
  const csv = [header, ...rows].join('\n')
  const blob = new Blob(['\uFEFF'+csv], { type:'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href = url; a.download = '客商列表.csv'; a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

// ---- Vehicles ----
const loadVehicles = async () => {
  loading.value = true
  try {
    const { data } = await api.get('partner/vehicles/')
    let list = data.results || data
    if (vehicleKeyword.value) { const kw = vehicleKeyword.value.toLowerCase(); list = list.filter(r => (r.plate_no||'').toLowerCase().includes(kw)) }
    vehicles.value = list
  } finally { loading.value = false }
}
const openVehicleDialog = (row) => { editingVehicle.value = row ? { ...row, driver: row.driver?.id || null } : { plate_no:'', vehicle_type:'', capacity:0, driver:null, region:'', is_active:true }; vehicleDialogVisible.value = true }
const saveVehicle = async () => {
  const id = editingVehicle.value.id
  const payload = { ...editingVehicle.value }
  if (payload.driver === null) payload.driver = ''
  const method = id ? 'put' : 'post'
  const url = id ? `partner/vehicles/${id}/` : 'partner/vehicles/'
  await api[method](url, payload)
  vehicleDialogVisible.value = false; ElMessage.success('保存成功'); loadVehicles()
}
const toggleVehicle = async (row) => { await api.patch(`partner/vehicles/${row.id}/`, { is_active: !row.is_active }); ElMessage.success(row.is_active?'已停用':'已启用'); loadVehicles() }
const delVehicle = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(()=>api.delete(`partner/vehicles/${id}/`).then(()=>{ElMessage.success('已删除');loadVehicles()}))

// ---- Drivers ----
const loadDrivers = async () => {
  const { data } = await api.get('partner/drivers/')
  let list = data.results || data
  if (driverKeyword.value) { const kw = driverKeyword.value.toLowerCase(); list = list.filter(r => (r.name||'').toLowerCase().includes(kw) || (r.phone||'').includes(kw)) }
  drivers.value = list
}
const openDriverDialog = (row) => { editingDriver.value = row ? { ...row } : { name:'', id_card_no:'', phone:'', license_no:'', is_active:true }; driverDialogVisible.value = true }
const saveDriver = async () => {
  const id = editingDriver.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `partner/drivers/${id}/` : 'partner/drivers/'
  await api[method](url, editingDriver.value)
  driverDialogVisible.value = false; ElMessage.success('保存成功'); loadDrivers()
}
const toggleDriver = async (row) => { await api.patch(`partner/drivers/${row.id}/`, { is_active: !row.is_active }); ElMessage.success(row.is_active?'已停用':'已启用'); loadDrivers() }
const delDriver = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(()=>api.delete(`partner/drivers/${id}/`).then(()=>{ElMessage.success('已删除');loadDrivers()}))

// ---- Sites ----
const loadSites = async () => {
  const { data } = await api.get('partner/sites/')
  let list = data.results || data
  if (siteKeyword.value) { const kw = siteKeyword.value.toLowerCase(); list = list.filter(r => (r.name||'').toLowerCase().includes(kw)) }
  sites.value = list
}
const openSiteDialog = (row) => { editingSite.value = row ? { ...row } : { name:'', site_type:'origin', address:'', contact:'', phone:'', remark:'' }; siteDialogVisible.value = true }
const saveSite = async () => {
  const id = editingSite.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `partner/sites/${id}/` : 'partner/sites/'
  await api[method](url, editingSite.value)
  siteDialogVisible.value = false; ElMessage.success('保存成功'); loadSites()
}
const delSite = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(()=>api.delete(`partner/sites/${id}/`).then(()=>{ElMessage.success('已删除');loadSites()}))

// ---- Escorts ----
const loadEscorts = async () => {
  const { data } = await api.get('partner/escorts/')
  escorts.value = data.results || data
}
const openEscortDialog = (row) => { editingEscort.value = row ? { ...row } : { name:'', id_card_no:'', phone:'', is_active:true }; escortDialogVisible.value = true }
const saveEscort = async () => {
  const id = editingEscort.value.id
  const method = id ? 'put' : 'post'
  const url = id ? `partner/escorts/${id}/` : 'partner/escorts/'
  await api[method](url, editingEscort.value)
  escortDialogVisible.value = false; ElMessage.success('保存成功'); loadEscorts()
}
const delEscort = (id) => ElMessageBox.confirm('确认删除？','提示',{type:'warning'}).then(()=>api.delete(`partner/escorts/${id}/`).then(()=>{ElMessage.success('已删除');loadEscorts()}))

onMounted(() => { loadPartners(); loadVehicles(); loadDrivers(); loadSites(); loadEscorts() })
</script>

<style scoped>
.partner-page { padding: 0 8px; }
.page-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; padding: 0 4px }
.page-header h2 { margin:0 }
.header-actions { display:flex; gap:8px }
.filter-bar { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-bottom:4px }
.tab-toolbar { display:flex; gap:10px; align-items:center; margin-bottom:8px }
.form-section { padding: 0 4px }
.section-title { font-size:14px; font-weight:600; color:#303133; margin-bottom:12px; padding-left:8px; border-left:3px solid #409EFF }
</style>
