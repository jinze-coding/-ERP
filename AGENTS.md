# Stone ERP AI / Codex 工作规则

> 文档快照：2026-07-14  
> 适用范围：本文件所在目录 `stone_erp/` 及其全部子目录。若子目录以后出现更具体的 `AGENTS.md`，以更具体文件为补充；不得违反本文件的安全和数据规则。

## 1. 项目简介

Stone ERP 是铁矿石进口和大宗贸易进销存系统，以合同和批次为核心业务对象，覆盖单证、资金、运输、装卸、称重、质检、结算、库存、报表、预警和系统管理。

当前项目是可运行的业务原型，不是已完成的生产系统。前后端大部分模块已有页面、模型和 CRUD 接口，但仍存在接口不匹配、RBAC 覆盖不足、前端传入操作人身份、重复模型和遗留页面等问题。开发时必须区分“已有代码”“已验证能力”和“规划需求”。

## 2. 技术栈与运行方式

- 后端：Python + Django 4.2 + Django REST Framework + SimpleJWT。
- 前端：Vue 3 + Vue Router + Element Plus + Axios + ECharts + Vite。
- 默认数据库：本机 MySQL 8.4，数据库名 `stone_erp`，驱动 `mysqlclient`。
- SQLite：`backend/db.sqlite3` 和项目外快照仅作为迁移源/应急回滚数据，不是正常运行默认库。
- 本地端口：后端 `127.0.0.1:8000`；前端 `127.0.0.1:3001`。
- API 前缀：`/api/`；前端通过 Vite 代理访问后端。

不得根据旧文档把项目写成 Django 5、前端未初始化或前端端口 5174。

## 3. 目录结构与权威来源

| 路径 | 作用 |
|---|---|
| `backend/stone_erp/settings.py` | app、数据库、认证、JWT、分页、CORS 配置 |
| `backend/stone_erp/urls.py` | 后端总路由和登录相关接口 |
| `backend/apps/<app>/models.py` | 当前业务模型和部分状态机/业务规则 |
| `backend/apps/<app>/views.py` | DRF Serializer、ViewSet、权限和自定义 action |
| `backend/apps/<app>/urls.py` | app 资源路由 |
| `backend/core_rules.py` | 多个业务模型动态导入的核心校验规则 |
| `backend/apps/*/migrations/` | 数据库结构变更历史 |
| `frontend/src/config/navigation.js` | 七类一级导航、角色/权限菜单配置 |
| `frontend/src/router.js` | 当前页面路由和前端分区守卫 |
| `frontend/src/App.vue` | 工业物流风主框架与响应式外壳 |
| `frontend/src/components/` | 标准表单、状态、上传、指标和流程组件 |
| `frontend/src/styles/global.css` | 设计令牌和全局响应式规范 |
| `frontend/src/api/axios.js` | API baseURL、Bearer Token、刷新逻辑 |
| `frontend/src/views/` | 页面及实际调用的接口 |
| `docs/` | 当前开发文档和跨对话交接资料 |

发生信息冲突时按以下顺序判断：

1. 当前代码、Django 模型、迁移和实际数据库结构。
2. 当前后端 URL、ViewSet、前端路由及页面 API 调用。
3. `docs/` 中标记为当前快照的文档。
4. 父目录产品/设计文档，用于理解业务意图。
5. `ERP系统开发.md`、`backend/核心字段字典.md` 等历史资料，仅作线索。

不确定的信息必须写“待确认”，不得把设计稿中的建议直接描述为当前已实现行为。

## 4. 每次开发前必须阅读

所有任务必须先阅读：

1. `AGENTS.md`
2. `docs/新对话交接.md`
3. `docs/开发进度.md`
4. `docs/界面重设计.md`
5. `docs/项目总览.md`
6. `docs/业务蓝图第一版.md`
7. `docs/功能模块清单.md`
8. 涉及数据库、启动或环境时读取 `docs/数据库迁移计划.md`

再按任务补读：

- API、后端或联调：`docs/接口规则.md`、`docs/权限规则.md`。
- 模型、迁移、查询或数据修复：`docs/数据库结构说明.md`、对应 `models.py` 和全部相关迁移。
- 权限、用户、菜单：`docs/权限规则.md`、`frontend/src/App.vue`、`frontend/src/router.js`、`backend/apps/common/permissions.py`、角色种子。
- 具体业务规则：先读 `docs/业务蓝图第一版.md`，再读对应模型、`backend/core_rules.py` 和父目录相关设计文档；蓝图中的目标设计不得描述为当前已实现行为。

开始修改前还要检查：当前文件内容、相关调用方、现有数据库字段、是否有重名模型、是否存在未提交/他人修改。当前目录没有可用 Git 仓库元数据时，不得假定工作区干净。

## 5. 开发规范

- 先定位真实入口、数据流、状态流和权限链，再改代码。
- 只修改完成任务所需的最小范围；不顺手重构无关模块。
- 新增接口必须同时考虑模型校验、Serializer、ViewSet、URL、后端权限、前端调用和文档。
- 状态变更优先复用模型已有状态机或业务方法，不允许仅靠前端 PATCH 任意状态值绕过规则。
- 金额使用 `DecimalField`/十进制定点运算，不使用浮点数承载财务结果。
- 时间字段使用 Django 时区能力；系统配置为 `Asia/Shanghai` 且 `USE_TZ=True`。
- 外键删除策略必须理解业务影响；合同、批次、结算等关键关系当前大量使用 `PROTECT`，不得随意改为级联删除。
- 文件上传、审批、库存调整、结算变更等关键动作必须保留审计信息。
- 改动后至少运行针对性检查；不要用吞异常、返回空数组或前端 `.catch(() => [])` 掩盖后端缺失。
- 简单新增/编辑表单复用 `FormDrawer`，复杂合同/批次/结算使用全页分步表单，审批/确认使用小弹窗；禁止把长表单继续塞进窄弹窗。
- 新 Web 页面必须使用 `global.css` 设计令牌和 `frontend/src/components/` 共用组件，并检查 1366、1920、2048 桌面分辨率。当前 Web 端只面向电脑；手机 Web 不作为验收目标，小程序端须另行设计，不能直接把 Web 页面当作小程序方案。
- 遗留表单按模块逐页迁移，保留旧路由回退能力；未逐页完成校验和移动端检查时不得宣称“全量表单完成”。

## 6. 命名规范

- Python：模块/函数/变量使用 `snake_case`，类使用 `PascalCase`，常量使用 `UPPER_SNAKE_CASE`。
- Django 模型：单数 `PascalCase`；字段使用业务含义明确的 `snake_case`。
- API：沿用当前小写复数、连字符资源名，例如 `payment-stages`、`quality-pending`。
- Vue 页面：组件文件使用 `PascalCase.vue`；组合式 API 变量使用 `camelCase`。
- 权限码：固定为 `app_label.action_model`，action 为 `view/add/change/delete`，model 使用 Django `_meta.model_name`。
- 业务编号：沿用模型现有 `*_no` 字段；新增编码规则前先检查 `system.SerialNumberRule` 和已有唯一约束。
- 不得仅凭同名类推断数据源。必须写完整模型名，例如 `apps.common.models.Product`。

## 7. 接口规范

- 所有业务 API 位于 `/api/` 下；资源接口优先使用 DRF Router 和 ModelViewSet 的一致结构。
- 标准列表返回分页对象：`count`、`next`、`previous`、`results`；明确关闭分页的接口必须单独记录。
- POST 创建、PUT 全量更新、PATCH 局部更新、DELETE 删除；状态动作优先用语义明确的自定义 action。
- 成功和错误状态码使用 HTTP 语义；验证错误返回字段级信息，不用 HTTP 200 包装失败。
- Serializer 必须声明真正可写、只读和后端赋值字段。不要长期依赖 `fields = '__all__'` 暴露身份或审计字段。
- 列表筛选只有后端实际实现后才能在文档中宣称支持。当前不少页面发送 `status`、`keyword`、`page_size`，但全局未配置过滤后端，需逐接口核实。
- 任何接口变更必须同步更新 `docs/接口规则.md`、`docs/功能模块清单.md` 和 `docs/开发进度.md`。

## 8. 登录态和当前用户规则（最高优先级）

- 当前认证支持 JWT 和 SessionAuthentication；前端 JWT 存在 `localStorage` 的 `access_token`、`refresh_token`。
- 后端处理当前用户相关数据时，必须使用 `request.user`，必要时使用 `request.user.profile` 和其有效角色。
- 前端传入的 `user_id`、`username`、`applicant`、`operator`、`creator`、`approver`、`reviewer`、`handler`、`notifier` 等不得作为“谁执行了本次操作”的可信身份。
- 如果这些字段表示业务上的其他责任人，必须另行校验其可选范围和操作权限；否则由后端覆盖为当前登录用户。
- 审批人、审核人、操作日志用户名和状态历史操作人必须在服务端记录。
- 前端菜单隐藏和路由跳转只改善体验，不构成安全边界。

## 9. 权限规则

- 全局默认权限目前为 `IsAuthenticated`。
- 细粒度 RBAC 使用 `RolePermission`；系统角色管理使用 `IsSystemAdmin`。
- `RolePermission` 根据请求方法映射到 `view/add/change/delete` 权限，并允许 Django 超级用户或有效 `system_admin` 角色全权通过；非 `system_admin` 角色中的历史非法 `*`（单独或混合）必须过滤并迁移清理。
- 新增或修改 ViewSet 时必须显式确认 `permission_classes`，不能因为同文件第一个 ViewSet 已配置就认为后续类会继承。
- 数据范围权限（仅本人、仅本部门、仅关联批次）当前没有统一实现。涉及这类需求必须设计 queryset 过滤与对象级校验，并标记“待确认”业务范围。
- 角色和权限变更必须同步 `docs/权限规则.md` 与角色种子；不能只改前端菜单。

## 10. 数据库操作注意事项

- 当前默认运行数据库为本机 MySQL `stone_erp`；操作前必须确认 `DB_ENGINE`、`DB_HOST` 和 `DB_NAME`，不得误操作同一 MySQL 服务中的其他数据库。
- `backend/db.sqlite3` 及项目外备份是迁移/回滚保护数据，禁止覆盖、删除或直接改表。模型变化必须创建、审查并应用 Django migration。
- MySQL 管理员账号只用于建库、授权、时区和恢复操作；应用使用专用 `stone_erp_app`，密码只保存在未跟踪的 `backend/.env`。
- migration 前备份数据；涉及拆表、合表、重命名、类型变化时必须设计数据迁移与回滚方案。
- 不得随意删除、改名或重定义编号、状态、金额、外键、审批、审计和时间字段。
- 当前存在三套 Product、两套 Unit、两套 Warehouse 命名空间。未经影响分析、数据映射、迁移和调用方改造，禁止合并或删除。
- `system_userprofile_roles` 是 UserProfile 与 Role 的多对多中间表，也属于权限数据。
- 生产/真实数据修复不得使用随意编写的一次性脚本；脚本必须可审查、可重复或明确一次性约束，并先在副本验证。
- 数据库变更必须同步 `docs/数据库结构说明.md`、`docs/接口规则.md`、`docs/功能模块清单.md`、`docs/开发进度.md` 和交接文档。

## 11. 禁止事项

- 禁止把历史聊天、旧字段字典或设计稿当作唯一事实来源。
- 禁止扫描或修改 `node_modules`、`dist`、`build`、`.next`、`coverage`、日志、损坏虚拟环境等无关内容。
- 禁止删除现有功能、批量重构或修改数据库结构，除非任务明确授权并给出迁移方案。
- 禁止绕过后端权限、仅做前端 `v-if` 权限控制。
- 禁止信任前端身份字段或在前端硬编码 `admin` 作为审批/审核人。
- 禁止静默吞掉接口 404/500 并把空数据展示为“功能正常”。
- 禁止提交默认密钥、真实密码、Token、银行账号、身份证号或其他敏感数据。
- 禁止在不确认模型完整路径时修改重名 Product、Unit、Warehouse。
- 禁止修改已应用 migration 文件；应新增 migration。

## 12. 修改后的文档同步矩阵

每次业务修改后至少更新 `docs/开发进度.md` 的“最近修改”和状态；再按改动类型同步：

| 改动类型 | 必须更新 |
|---|---|
| 新增/删除页面、菜单或模块 | `docs/功能模块清单.md`、`docs/开发进度.md` |
| 设计令牌、表单容器、响应式或表单迁移状态 | `docs/界面重设计.md`、`docs/功能模块清单.md`、`docs/开发进度.md` |
| API 路径、方法、参数、响应、认证变化 | `docs/接口规则.md`、`docs/功能模块清单.md`、`docs/开发进度.md` |
| 模型、字段、约束、迁移变化 | `docs/数据库结构说明.md`、`docs/接口规则.md`、`docs/功能模块清单.md`、`docs/开发进度.md` |
| 角色、权限码、权限校验变化 | `docs/权限规则.md`、`docs/接口规则.md`、`docs/开发进度.md` |
| 核心流程或业务规则变化 | `docs/项目总览.md`、相关专项文档、`docs/新对话交接.md` |
| 启动、端口、依赖或环境变化 | `README.md`、`本地启动说明.md`、`docs/新对话交接.md` |
| 影响后续对话的关键结论 | `docs/新对话交接.md` |

文档中必须写清“当前实现”“目标规则”“已知缺口”，不能混写。

## 13. 完成任务前检查

- 运行相关后端检查和前端验证，确认没有修改无关文件。
- 核对数据库 migration 状态；未授权时不得产生或应用迁移。
- 验证未登录、无权限、正常权限和异常参数场景。
- 确认当前用户身份由后端写入。
- 更新对应文档和交接信息。
- 向用户列出实际修改、验证结果、遗留风险和下一步建议。
