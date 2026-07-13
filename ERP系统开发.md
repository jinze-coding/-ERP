# ERP系统开发 - 对话记忆

> 最后更新：2026-04-17
> 项目路径：D:\Desktop\ERPdemo\stone_erp\

---

## 一、项目概况

### 技术栈
- **后端**：Django 5 + Django REST Framework + SQLite
- **前端**：Vue 3 + Element Plus + Vite
- **端口**：后端 8000，前端 5174
- **登录账号**：由本地管理员自行创建；仓库不提供固定账号或密码
- **认证方式**：SimpleJWT（JWT），登录 endpoint：`/api/auth/login/`
- **PRD 文档**：`D:\Desktop\ERPdemo\铁矿石进口贸易 ERP 进销存系统.md`

### 项目结构
```
D:\Desktop\ERPdemo\stone_erp\
├── backend/
│   ├── apps/
│   │   ├── partner/      # 客商管理
│   │   ├── common/       # 货品/分类/单位（Product→api/common/products/）
│   │   ├── base_info/    # Warehouse/Product(另一套)
│   │   ├── contract/     # 合同管理
│   │   ├── project/      # 批次管理
│   │   ├── logistics/    # 物流运输
│   │   ├── handling/      # 装卸管理
│   │   ├── quality/      # 质检管理
│   │   ├── payment/      # 付款管理
│   │   ├── settlement/   # 结算管理
│   │   ├── warehouse/    # 库存管理
│   │   ├── weighing/     # 称重管理
│   │   ├── certificate/  # 单证管理
│   │   ├── report/       # 报表管理
│   │   ├── alert/        # 预警管理
│   │   ├── templates/    # 模板管理
│   │   └── system/       # 系统管理/角色/用户
│   └── stone_erp/urls.py
└── frontend/src/
    ├── views/            # 所有 Vue 页面
    ├── router.js
    └── App.vue
```

---

## 二、重要 Bug 记录

### 1. permissions.py - ViewSet 无 app_label（2026-04-14）
**问题**：所有 API 返回 500，错误 `AttributeError: 'XxxViewSet' object has no attribute 'app_label'`

**根因**：`RolePermission.has_permission` 中使用 `view.app_label`，但 DRF ViewSet 没有此属性。

**修复**：改用 `view.model._meta.app_label` 或 `view.queryset.model._meta.app_label`

**文件**：`D:\Desktop\ERPdemo\stone_erp\backend\apps\common\permissions.py`

```python
def _get_model_meta(view):
    if hasattr(view, 'model') and view.model is not None:
        return view.model._meta
    if hasattr(view, 'queryset') and view.queryset is not None:
        return view.queryset.model._meta
    return None
```

### 2. 货品 seed 写错模型（2026-04-16）
**问题**：seed_products.py 写到了 `apps.base_info.models.Product`，但前端 API 读取的是 `apps.common.models.Product`

**症状**：API `/api/common/products/` 返回 count=0，但数据库实际有15条

**修复**：新建 `seed_common_products.py` 写入 `apps.common.models.Product`

### 3. 两个不同的 Product 模型
- `apps.base_info.models.Product`：字段有 `specification`，无外键（另一套）
- `apps.common.models.Product`：字段有 `spec/unit/color/origin`，有 `category`/`unit` 外键
- **前端用的是 common.Product**

### 4. ProductCategory 无 code 字段
`apps.common.models.ProductCategory` 只有 `name/parent/remark` 字段，没有 `code` 字段

### 5. Site 模型无 is_active 字段
车辆/司机/押运员有 `is_active`，站点（Site）没有

---

## 三、测试数据

### 客商（seed_partners.py）
文件：`D:\Desktop\ERPdemo\stone_erp\backend\apps\partner\management\commands\seed_partners.py`

14个客商 + 8车辆 + 8司机 + 3押运员 + 8站点

| code | name | type |
|------|------|------|
| SUP001 | 力拓矿业（澳大利亚）有限公司 | supplier |
| SUP002 | 淡水河谷（巴西）矿业公司 | supplier |
| SUP003 | FMG集团（澳大利亚）有限公司 | supplier |
| SUP004 | 必和必拓矿业（澳大利亚）有限公司 | supplier |
| BUY001 | 中国矿产有限公司 | first_buyer |
| BUY002 | 五矿发展股份有限公司 | first_buyer |
| BUY003 | 河北钢铁集团国际贸易有限公司 | second_buyer |
| BUY004 | 山东钢铁集团国际贸易有限公司 | second_buyer |
| REC001 | 河北钢铁股份有限公司 | receiving_unit |
| REC002 | 日照钢铁控股集团有限公司 | receiving_unit |
| LOG001 | 中铁集装箱运输有限责任公司 | logistics |
| LOG002 | 中国远洋海运集团有限公司 | logistics |
| LOG003 | 华荣物流有限公司 | logistics |
| BOTH001 | 宝武钢铁集团原料有限公司 | both |

### 货品（seed_common_products.py）
文件：`D:\Desktop\ERPdemo\stone_erp\backend\apps\common\management\commands\seed_common_products.py`

17个货品（铁矿石/球团矿/烧结矿/块矿）+ 4个单位 + 4个分类

### 单位（seed_common_products.py 内）
湿吨(WET_T) / 干吨(DRY_T) / 吨(T) / 立方米(M3)

---

## 四、RBAC 权限体系

### 权限格式
`app.action_model`，如 `contract.view_contract`

### 超级用户
- Django `is_superuser = True` 直接过所有权限
- `role.code = 'system_admin'` 也直接过所有权限

### 角色权限种子
`D:\Desktop\ERPdemo\stone_erp\backend\apps\system\management\commands\seed_roles.py`

11个业务角色：system_admin / sales_clerk / document_clerk / logistics_auditor / dispatcher / field_operator / weighbridge_operator / quality_inspector / finance_staff / warehouse_keeper / management

---

## 五、PartnerView.vue 表格列
code / name / short_name / partner_type / contact_person / phone / tax_no / bank_name / region / qualification_status / settlement_method / credit_limit / is_active / created_at

---

## 六、待完成工作

- [ ] 用户姓名未知，待确认
- [ ] 约40个页面补搜索功能
- [ ] 约25个页面补筛选功能
- [ ] 批次时间轴接入真实 status_history API
- [ ] 称重管理 6 页面完善

---

## 七、关键文件路径

| 用途 | 路径 |
|------|------|
| 后端入口 | D:\Desktop\ERPdemo\stone_erp\backend\manage.py |
| 前端入口 | D:\Desktop\ERPdemo\stone_erp\frontend\ |
| 权限逻辑 | D:\Desktop\ERPdemo\stone_erp\backend\apps\common\permissions.py |
| 路由配置 | D:\Desktop\ERPdemo\stone_erp\backend\stone_erp\urls.py |
| 前端路由 | D:\Desktop\ERPdemo\stone_erp\frontend\src\router.js |
| 前端菜单 | D:\Desktop\ERPdemo\stone_erp\frontend\src\App.vue |
| 角色种子 | D:\Desktop\ERPdemo\stone_erp\backend\apps\system\management\commands\seed_roles.py |
| 客商种子 | D:\Desktop\ERPdemo\stone_erp\backend\apps\partner\management\commands\seed_partners.py |
| 货品种子 | D:\Desktop\ERPdemo\stone_erp\backend\apps\common\management\commands\seed_common_products.py |
| 数据库 | D:\Desktop\ERPdemo\stone_erp\backend\db.sqlite3 |
| 本次对话记录 | C:\Users\14629\.openclaw\workspace\ERP系统开发.md |
