# 矿石大宗贸易 ERP 系统（Stone ERP）

> 文档快照：2026-07-20
> 当前阶段：可运行的业务原型。核心权限、动作接口、审计、主要前后端接口和本机 MySQL 运行切换已完成一轮收口；真实业务确认、对象级数据范围和生产化仍未完成。

Stone ERP 面向铁矿石进口和大宗贸易履约，以交易链、合同和批次为主线，覆盖单证、收付款、铁路与汽车运输、到站装卸、称重、质检、结算、库存、报表、预警和系统管理。

## 当前实现边界

- 系统管理资源已限制为有效 `system_admin` 或 Django 超级用户；角色权限码只能从 Django 权限清单选择，普通角色中的单独或混合 `*` 会被运行时过滤并由数据迁移清理。
- 合同、批次、付款、运输、装卸、称重、质检、结算和库存的核心状态、金额、重量、业务归属及审计字段已改为只读或通过语义动作接口修改；关键动作使用数据库事务和行锁，进入流程的财务、称重和质检事实禁止通用删除。
- 所有 `/api/` 写请求由中间件追加操作日志；密码、Token、银行账号、身份证号等敏感字段会脱敏，日志 API 仅管理员只读。
- 活动中的派车、报表、台账、库存和预警页面已与后端路由对齐；标准列表分页支持受控 `page_size`，上限为 200。
- 已新增交易链、交易链合同关系、批次合同关系、付款申请合同/付款阶段、铁路计划/送检列车关联和分合同最终结算结构；旧采购/销售合同外键及旧批次尾款模型继续保留，供渐进迁移。
- 9000 吨、三份合同、三列火车案例目前只通过模拟数据验证结构隔离。D01–D15 全部仍待业务负责人用真实或脱敏合同、资料清单、检验报告和结算样例确认，不得据此启用未确认的自动计算或强制阻断。

## 技术栈

- 后端：Python 3.11、Django 4.2、Django REST Framework、SimpleJWT。
- 前端：Vue 3、Pinia、Vue Router、Element Plus、Axios 1.18、ECharts 6.1、Vite 8；前端测试使用 Vitest 4。
- 当前正式数据库：Mac 本机 MySQL 8.4.9，`127.0.0.1:3306/stone_erp`，应用账号 `stone_erp_app`，驱动 `mysqlclient`。
- 直接回滚源：已停止但保留容器和 volume 的 Docker MySQL；`backend/db.sqlite3` 只作受保护历史迁移源/应急副本，不得覆盖或直接改表。
- 本地地址：前端 `http://127.0.0.1:3001`，后端 `http://127.0.0.1:8000`。

## 本地快速启动

需要 Python 3.11、MySQL 8.4，以及 Node.js `^20.19.0` 或 `>=22.12.0`（CI 使用 Node 22）。本地应用账号为 `stone_erp_app`；MySQL 管理员账号只用于建库和授权。

macOS / Linux：

```bash
# macOS（Homebrew）：brew install mysql@8.4 pkg-config
# Debian/Ubuntu：sudo apt-get install build-essential pkg-config default-libmysqlclient-dev
cp backend/.env.example backend/.env
python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -r backend/requirements.txt
(cd frontend && npm ci)
./start_local_dev.sh
```

Windows PowerShell：

```powershell
Copy-Item .\backend\.env.example .\backend\.env
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
Push-Location .\frontend; npm ci; Pop-Location
powershell -ExecutionPolicy Bypass -File .\start_local_dev.ps1
```

启动前必须在 `backend/.env` 填写非空 `SECRET_KEY` 和 `DB_PASSWORD`。脚本从自身位置计算项目目录，可分别运行 `start_backend.*` 与 `start_frontend.*`。前端 Vite 默认把 `/api` 代理到 `http://127.0.0.1:8000`。

## Docker 回滚环境

2026-07-15 切换后，原 Docker MySQL 容器默认保持停止，原 `stone-erp_mysql-data` volume 只作本次切换的直接回滚源。日常开发不得对该卷执行 `docker compose up`、`docker compose up --build`、`docker compose down` 或任何 migration/写入操作，以免回滚源与切换时快照分叉。

仅在受控回切或健康检查时，按 [数据库迁移计划](./docs/数据库迁移计划.md) 单独启停 `db` 服务：

```bash
docker compose start db
docker compose stop -t 60 db
```

如需 Docker 隔离开发环境，必须使用新的 Compose project/volume 和从备份生成的副本，不得复用回滚卷。当前尚未配置这个隔离副本；严禁执行 `docker compose down -v`。

完整环境说明见 [本地启动说明.md](./本地启动说明.md)。不要提交根目录 `.env`、`backend/.env`、密码、Token 或真实业务敏感信息。

## 数据库快照

[`database/`](./database/) 包含可审查的 MySQL 结构和参考数据快照。快照保留 88 张表的完整结构、迁移历史、Django 权限和 11 个预置角色；不包含管理员密码哈希、操作日志 IP、`.env` 或 Token。恢复命令和 SHA-256 见 [数据库快照说明](./database/README.md)。

## 目录

```text
stone_erp/
├── backend/
│   ├── apps/                 # Django 业务 app
│   ├── stone_erp/            # settings.py、urls.py、WSGI
│   ├── core_rules.py         # 核心业务校验与计算
│   ├── db.sqlite3            # 历史迁移源/应急保护副本
│   └── manage.py
├── frontend/
│   └── src/
│       ├── api/axios.js      # JWT 与 API 客户端
│       ├── components/       # 共用表单、状态、上传和流程组件
│       ├── config/navigation.js
│       ├── stores/session.js
│       ├── styles/global.css
│       ├── views/
│       └── router.js
├── docs/
├── database/                # 脱敏 MySQL 结构与参考数据快照
├── AGENTS.md
└── README.md
```

## 开发文档

1. [AGENTS.md](./AGENTS.md)：AI/Codex 工作、安全和数据规则。
2. [新对话交接](./docs/新对话交接.md)：当前上下文、验证结果、风险和下一步。
3. [开发进度](./docs/开发进度.md)：已完成、开发中和遗留项。
4. [项目总览](./docs/项目总览.md)：系统定位、当前流程和实现边界。
5. [业务蓝图第一版](./docs/业务蓝图第一版.md)：目标业务设计，不等于当前实现。
6. [D01–D15 业务确认记录](./docs/D01-D15业务确认记录.md)：全部待业务确认的材料和结论模板。
7. [功能模块清单](./docs/功能模块清单.md)：活动页面、接口和状态。
8. [接口规则](./docs/接口规则.md)：认证、分页、资源和动作接口。
9. [权限规则](./docs/权限规则.md)：RBAC、安全边界和遗留数据范围问题。
10. [数据库结构说明](./docs/数据库结构说明.md)：模型、迁移和兼容结构。
11. [数据库迁移计划](./docs/数据库迁移计划.md)：Docker 到本机 MySQL 的执行记录、外部备份和回滚；同时保留 SQLite 历史记录。
12. [界面重设计](./docs/界面重设计.md)：七类导航、设计系统和遗留表单迁移边界。
13. [数据库快照](./database/README.md)：公开仓库可安全恢复的 MySQL 结构、参考数据和凭据排除说明。

## 开发健康检查

macOS / Linux：

```bash
DB_ENGINE=django.db.backends.sqlite3 DB_NAME=/tmp/stone_erp_check.sqlite3 \
  ./.venv/bin/python backend/manage.py check
DB_ENGINE=django.db.backends.sqlite3 DB_NAME=/tmp/stone_erp_check.sqlite3 \
  ./.venv/bin/python backend/manage.py makemigrations --check --dry-run
(cd backend && \
  DB_ENGINE=django.db.backends.sqlite3 \
  DB_NAME=/tmp/stone_erp_test.sqlite3 \
  SECRET_KEY=test-secret DEBUG=False \
  ../.venv/bin/python manage.py test --verbosity 1)
(cd frontend && npm run build)
(cd frontend && npm test)
(cd frontend && npm audit --audit-level=moderate)
docker compose config
```

CI 配置位于 `.github/workflows/ci.yml`：Python 3.11 在临时 SQLite 上运行 Django check、无漂移迁移检查和 129 项后端测试；Node 22 运行 `npm ci`、8 项 Vitest、生产构建及中高等级依赖审计。当前依赖审计为 0 个已知漏洞。SQLite 环境仅用于隔离自动化，不能覆盖 `backend/db.sqlite3`。任何检查通过都不代表 D01–D15 已确认、本机数据库已达到生产标准或 9000 吨业务已完成真实端到端验收。

## 当前必须注意

- 前端菜单和路由守卫不是安全边界；后端权限与对象范围必须独立校验。
- 操作人、申请人、审批人、审核人、处理人只信任后端 `request.user`。
- `common`、`base_info`、`warehouse` 中存在重名但不同表的 Product、Unit、Warehouse，不得机械合并。
- 核心状态、金额、重量和库存只能经已定义动作接口改变；新增流程也必须遵守这一约束。
- 当前仍是业务原型：对象级本人/部门/仓库/关联批次范围、审批职责分离、遗留表单、真实业务数据和完整 E2E 仍需完成。本机 MySQL 切换完成不等于生产数据库验收。
