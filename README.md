# 矿石大宗贸易 ERP 系统（Stone ERP）

> 文档快照：2026-07-13  
> 当前阶段：七类导航、批次工作台和核心表单样板已落地；遗留表单全量迁移、MySQL 数据验收和完整业务 E2E 仍在进行。

Stone ERP 是面向铁矿石进口和大宗贸易业务的进销存、物流、质检、结算与库存管理系统。系统以合同和批次为主线，覆盖单证、收付款、运输调度、到站装卸、过磅、质检、结算、库存、报表和预警。

## 技术栈

- 后端：Python、Django 4.2.30、Django REST Framework 3.17.1
- 认证：SimpleJWT，同时启用 DRF SessionAuthentication
- 前端：Vue 3、Vue Router 4、Element Plus、Axios、ECharts、Vite 5
- 默认数据库配置：本机 MySQL 8.4，数据库名 `stone_erp`，驱动 `mysqlclient`
- 回滚数据库：`backend/db.sqlite3` 及项目外迁移快照；只用于迁移校验和应急回滚
- 本地地址：前端 `http://127.0.0.1:3001`，后端 `http://127.0.0.1:8000`

## 快速启动

首次启动前，将 `backend/.env.example` 复制为未跟踪的 `backend/.env`，填写本机 MySQL 的 `stone_erp_app` 密码。不要把真实密码提交到仓库。

推荐从项目根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\start_local_dev.ps1
```

也可以分别启动：

```powershell
powershell -ExecutionPolicy Bypass -File .\start_backend.ps1
powershell -ExecutionPolicy Bypass -File .\start_frontend.ps1
```

后端脚本会使用 `backend\.venv\Scripts\python.exe`、执行迁移并启动 Django。前端 Vite 将 `/api` 代理到 `http://127.0.0.1:8000`。更完整的说明见 [本地启动说明.md](./本地启动说明.md)。

`docker-compose.yml` 保留为可选部署/开发方案，数据库服务同样使用 MySQL 8.4；Compose 密码必须通过环境变量提供。

## 目录

```text
stone_erp/
├── backend/
│   ├── apps/                 # 17 个 Django 本地 app
│   ├── stone_erp/            # settings.py、urls.py、WSGI
│   ├── core_rules.py         # 被多个模型调用的核心业务规则
│   ├── db.sqlite3            # 迁移源/应急回滚数据库，不是默认运行库
│   └── manage.py
├── frontend/
│   └── src/
│       ├── api/axios.js      # API 基础地址、JWT 附加与刷新
│       ├── components/       # 标准表单、上传、状态和流程组件
│       ├── config/navigation.js # 七类菜单与前端权限配置
│       ├── stores/session.js # 当前用户、角色和权限缓存
│       ├── styles/global.css # 工业物流设计令牌与响应式规范
│       ├── views/            # Vue 页面
│       ├── App.vue           # 响应式主框架
│       └── router.js         # 前端路由和分区守卫
├── docs/                     # 当前项目开发文档
├── AGENTS.md                 # AI/Codex 工作规则
└── README.md
```

## 开发文档

开始开发前至少阅读前三项，再按任务类型补读其余文档：

1. [AGENTS.md](./AGENTS.md)：AI 编程助手必须遵守的规则。
2. [新对话交接](./docs/新对话交接.md)：当前上下文、风险和启动指令。
3. [开发进度](./docs/开发进度.md)：已完成、开发中、问题和下一步。
4. [界面重设计](./docs/界面重设计.md)：七类导航、设计组件、表单规范和逐页迁移状态。
5. [项目总览](./docs/项目总览.md)：系统定位、角色和业务主线。
6. [业务蓝图第一版](./docs/业务蓝图第一版.md)：目标业务对象、状态流、结算规则和分期计划。
7. [功能模块清单](./docs/功能模块清单.md)：页面、接口和数据库表的对应关系。
8. [数据库结构说明](./docs/数据库结构说明.md)：实际表、关键字段和关系。
9. [接口规则](./docs/接口规则.md)：认证、接口清单、请求/响应和已知不匹配。
10. [权限规则](./docs/权限规则.md)：角色、权限矩阵和当前缺口。
11. [数据库迁移计划](./docs/数据库迁移计划.md)：SQLite 全量迁移到 MySQL 的验收和回滚记录。
12. [开发指导](./docs/开发指导.md)：系统架构和渐进式开发建议。

## 当前必须注意

- 当前代码存在 `common.Product`、`base_info.Product`、`warehouse.Product` 等重名模型，不得按名称判断它们是同一张表。
- 前端隐藏菜单不是安全控制；后端必须独立进行认证和授权。
- 操作人、申请人、审批人、审核人、处理人等当前用户身份必须来自后端 `request.user`，不得信任前端提交的用户名。
- 新版主入口是 `/workbench`；批次详情入口是 `/project/<id>/workbench`，手机现场入口是 `/field/tasks`。
- 当前并非 82 个表单都已完成抽屉化和校验改造；精确状态以 `docs/界面重设计.md` 为准。
- 部分页面请求尚无对应后端 URL，不能仅根据页面存在就认定功能已完成。
- `ERP系统开发.md` 与 `backend/核心字段字典.md` 是历史资料，其中包含旧端口、旧模型名或过时状态；发生冲突时以当前代码、迁移和本目录 `docs/` 为准。

## 只读健康检查

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations --plan
```

2026-07-13 扫描时，Django 系统检查通过，现有迁移均已应用。该结论是当前工作区快照，不代表所有业务流程均已完成端到端测试。
