# Stone ERP 数据库快照

> 生成日期：2026-07-20  
> 源数据库：MySQL 8.4，`stone_erp`

## 文件

- `stone_erp_schema.sql`：88 张表的完整结构、索引、外键和触发器定义。
- `stone_erp_reference_data.sql`：迁移历史、Django content types、模型权限和 11 个预置角色。

## 安全边界

快照生成时，数据库共 88 张表，只有以下 6 张表非空：

- `django_migrations`：84 条。
- `django_content_type`：83 条。
- `auth_permission`：332 条。
- `system_role`：11 条。
- `auth_user`：1 条。
- `system_operationlog`：24 条。

本仓库是公开仓库，因此不导出 `auth_user` 中的有效密码哈希，也不导出包含 IP 和请求摘要的 `system_operationlog`。快照中不含 `.env`、Token、数据库密码或可直接登录的用户凭据。生成快照时没有合同、批次、客商、物流、质检、结算或库存业务数据。

## 恢复

1. 创建空的 MySQL 8.4 数据库，并确保字符集为 `utf8mb4`。
2. 先导入结构，再导入参考数据：

```bash
mysql -h 127.0.0.1 -P 3306 -u stone_erp_app -p stone_erp < database/stone_erp_schema.sql
mysql -h 127.0.0.1 -P 3306 -u stone_erp_app -p stone_erp < database/stone_erp_reference_data.sql
```

3. 配置未跟踪的 `backend/.env`。
4. 创建本地管理员：

```bash
./.venv/bin/python backend/manage.py createsuperuser
```

5. 执行检查和迁移状态确认：

```bash
./.venv/bin/python backend/manage.py check
./.venv/bin/python backend/manage.py migrate
```

## SHA-256

```text
stone_erp_schema.sql          05d6e1ad62e677e4cf53ca558bcd0f3824f7350b4ba7f6e33d0d1397822f2c9b
stone_erp_reference_data.sql  543a96f96aebda70491fe54092b02379428b2938bc87114ef0f66d009dcc1cf4
```
