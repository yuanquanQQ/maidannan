# 毕业典礼 QR Code 签到及舞台管理系统

面向单场毕业典礼的签到与舞台流程 Demo：管理员维护参与者并生成二维码，工作人员用手机完成入口签到，舞台工作人员管理队列、呼叫下一位，舞台大屏通过 SSE 自动更新。

> 当前版本按 **纯 IP + HTTP + 单容器** 部署：FastAPI 同时托管前端静态文件和 API，SQLite 持久化。HTTP 下手机摄像头会被浏览器禁用，入口/舞台默认使用**手动输入编号**；摄像头代码保留，HTTPS 下自动可用。

## 功能

- 管理员登录，参与者新增、编辑、搜索、状态筛选、分页。
- 每位参与者生成唯一编号和高熵二维码 Token。
- 入口签到：手动输入编号（HTTP 主流程）/ 摄像头扫码（HTTPS）。
- 签到记录服务端时间与操作人，数据库唯一约束防重复签到。
- 舞台队列：仅已签到可入队，按入队顺序 FIFO，防重复入队。
- 呼叫下一位、确认完成；同一时刻只允许一人在台上。
- 舞台显示页全屏展示当前姓名/编号，SSE 自动更新，断线重连 + 轮询兜底。
- Dashboard：总数、已签到、未签到、等候、正在上台、已完成。
- SQLite 单文件持久化，Docker 命名卷保存，支持备份/恢复。
- 并发安全：并发签到/入队/呼叫都有 pytest 用例覆盖。

## 截图

| 登录 | 管理后台 |
|---|---|
| ![登录](docs/screenshots/01-login.png) | ![数据总览](docs/screenshots/02-admin-dashboard.png) |

| 参与者管理 | 手机入口签到 |
|---|---|
| ![参与者](docs/screenshots/03-admin-participants.png) | ![入口](docs/screenshots/04-entry-scan.png) |

| 舞台工作台 | 舞台显示 |
|---|---|
| ![舞台](docs/screenshots/07-stage.png) | ![显示](docs/screenshots/08-display.png) |

## 技术栈

- 后端：Python 3.12 / FastAPI / Pydantic v2 / SQLAlchemy 2 async / Alembic
- 数据库：SQLite（WAL、`busy_timeout`、唯一约束、部分唯一索引）
- 前端：Vue 3 / TypeScript / Vite / Pinia / Vue Router / Element Plus
- 扫码：html5-qrcode（仅安全上下文）
- 实时：SSE（进程内 Broker，单 worker）
- 部署：Docker Compose，单容器；SQLite 命名卷
- 测试：pytest + httpx + 真实 SQLite 文件；Playwright 手工验证脚本

## 架构

```
Browser (admin / staff / display)
        │  HTTP :8000
        ▼
FastAPI / Uvicorn （单 worker）
  ├── /api/v1/*        业务 API + SSE
  ├── /assets/*        前端构建产物
  ├── /*               SPA fallback
  └── /data/graduation.db
        │
        ▼
Docker named volume: sqlite_data
```

单容器是为了 Demo 简单：没有反向代理、没有数据库容器、没有跨域。生产部署再加 Nginx，API 路径不变，前端代码不需要改。

## 快速开始（Docker）

前置：Docker Engine / Docker Desktop，已启动。

```bash
cp .env.example .env
# 编辑 .env：至少修改 JWT_SECRET、ADMIN_PASSWORD、STAFF_PASSWORD
# 纯 HTTP 下保持 COOKIE_SECURE=false
docker compose up -d --build
```

访问：

```
http://服务器IP:8000
```

如果服务器 8000 已被其他服务占用，在 `.env` 里改：

```dotenv
APP_PORT=8010
```

然后访问 `http://服务器IP:8010`，并放行对应端口：

```bash
sudo ufw allow 8010/tcp
```

首次启动会执行 Alembic 迁移并写入种子数据。之后建议把 `.env` 的 `SEED_ON_START` 改为 `false`，避免每次重启重复执行种子脚本（种子本身是幂等的）。

查看状态：

```bash
docker compose ps
docker compose logs -f app
curl http://127.0.0.1:8000/api/v1/health/ready
```

## 演示账号

| 角色 | 账号 | 默认密码 |
|---|---|---|
| 管理员 | `admin` | `Admin@12345` |
| 入口工作人员 | `entry01` | `Staff@12345` |
| 舞台工作人员 | `stage01` | `Staff@12345` |

密码来自 `.env` 的 `ADMIN_PASSWORD` / `STAFF_PASSWORD`。**真实使用前必须修改**；种子脚本不会覆盖已存在账号的密码。

## 使用流程

1. 管理员登录后台，新增参与者，打开“二维码”生成/打印。
2. 入口工作人员登录，进入“入口签到”，输入参与者编号（或 HTTPS 下扫码）。
3. 确认签到；再次查询同一人显示“已签到”和原操作人/时间。
4. 舞台工作人员输入同一编号加入队列；未签到会被拒绝。
5. 点击“呼叫下一位”，舞台显示页自动出现当前姓名/编号。
6. 点击“确认完成上台”，显示页回到等待；Dashboard 数字同步。
7. 刷新页面、重启容器后数据仍在。

## 二维码与舞台大屏

### 学生二维码在哪里

- 管理员/工作人员登录后进入“参与者管理”。
- 每行右侧点击“二维码”，弹窗显示该参与者的独立二维码。
- 可“下载 PNG”或“打印”；一张二维码对应一位参与者。
- 学生入场时，由工作人员打开 `/scan` 扫描该二维码；HTTP 下请直接输入编号。
- 二维码内容是 `GCK1:<token>`，不是参与者编号，不要手工伪造。

![二维码弹窗](docs/screenshots/12-qr-dialog.png)

### 舞台大屏在哪里

- 地址：`/display`，例如 `http://localhost:8000/display` 或 `http://172.16.1.48:8000/display`。
- 需要工作人员账号登录一次；登录后可直接访问 `/display`，或在顶部导航点“舞台显示”。
- 工作人员在 `/stage` 点击“呼叫下一位”或“确认完成上台”，大屏通过 SSE 自动更新，无需刷新。
- 大屏只显示当前上台者姓名/编号，不显示队列中其他人的姓名。

![舞台大屏](docs/screenshots/08-display.png)

## 本机单进程运行（当前部署方式）

不依赖 Docker：FastAPI 直接托管已构建的前端静态文件 + API，SQLite 保存在 `backend/data/graduation.db`。

```bash
# 1. 构建前端
cd frontend
pnpm install
pnpm build

# 2. 后端配置（backend/.env）
# STATIC_DIR=../frontend/dist
# SQLITE_PATH=./data/graduation.db
# COOKIE_SECURE=false

# 3. 启动
cd ../backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

访问：

- 本机：`http://localhost:8000`
- 同一局域网手机/电脑：`http://<本机局域网IP>:8000`

当前机器实测局域网地址为 `http://172.16.1.48:8000`（IP 可能随网络变化，以 `ipconfig` 为准）。

如果手机访问被 Windows 防火墙拦截，用**管理员 PowerShell** 仅放行本地子网：

```powershell
New-NetFirewallRule -DisplayName "Graduation Check-in Demo 8000" `
  -Direction Inbound -Protocol TCP -LocalPort 8000 `
  -Action Allow -Profile Private,Public -RemoteAddress LocalSubnet
```

手机通过 HTTP 访问时摄像头不可用，入口/舞台使用手动输入编号；HTTPS 下才会显示摄像头入口。

## 本地开发

### 后端

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# 本地开发把 COOKIE_SECURE 改为 false
# SQLITE_PATH=./data/graduation.db
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

### 前端

```bash
cd frontend
pnpm install
pnpm dev
```

访问 `http://localhost:5173`。Vite 将 `/api` 代理到 `http://127.0.0.1:8000`。

> `http://localhost` 是安全上下文，本地摄像头可用；手机访问 `http://服务器IP` 不是安全上下文，摄像头不可用，使用手动输入。

## API 文档

启动后访问：

- Swagger UI：`http://服务器IP:8000/api/docs`
- OpenAPI：`http://服务器IP:8000/api/openapi.json`

主要接口：

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/auth/login` | 登录，设置 HttpOnly Cookie |
| GET | `/api/v1/participants` | 参与者列表（admin） |
| POST | `/api/v1/participants` | 新增（admin） |
| PATCH | `/api/v1/participants/{id}` | 编辑（admin） |
| GET | `/api/v1/participants/{id}/qr.png` | 二维码 |
| POST | `/api/v1/participants/lookup` | 扫码/编号查询 |
| POST | `/api/v1/checkins` | 确认签到 |
| POST | `/api/v1/stage/queue` | 加入舞台队列 |
| POST | `/api/v1/stage/call-next` | 呼叫下一位 |
| POST | `/api/v1/stage/entries/{id}/complete` | 确认完成 |
| GET | `/api/v1/stage/state` | 舞台快照 |
| GET | `/api/v1/stats/dashboard` | 统计 |
| GET | `/api/v1/events/stream` | SSE |

## 测试

```bash
cd backend
.venv\Scripts\python.exe -m pytest -q
```

当前覆盖：

- 登录 / 未登录 / staff 越权
- 参与者创建、重复编号、搜索、筛选
- 签到、重复签到、10 并发签到只有一个成功
- 未签到入队、重复入队、10 并发入队只有一个成功
- FIFO 呼叫、当前有人时 409、完成后呼叫下一位
- 5 并发 call-next 只有一个成功，数据库只有一条 `on_stage`
- 重复完成幂等
- SQLite 唯一约束/部分唯一索引生效

前端构建：

```bash
cd frontend
pnpm build
```

## 数据与备份

SQLite 文件位于容器 `/data/graduation.db`，由 `sqlite_data` 命名卷持久化。

**备份（推荐）**：

```bash
docker compose exec -T -u app app python - <<'PY'
import sqlite3
src = sqlite3.connect('/data/graduation.db')
dst = sqlite3.connect('/data/backup.db')
src.backup(dst)
dst.close()
src.close()
print('backup done')
PY

docker compose cp app:/data/backup.db ./backup_$(date +%F_%H%M).db
```

**恢复**：

```bash
docker compose stop app
docker compose cp ./backup_2026-11-27_1200.db app:/data/graduation.db
docker compose exec -u app app sh -c 'rm -f /data/graduation.db-wal /data/graduation.db-shm'
docker compose start app
```

不要直接 `cp` 正在使用的 `.db`（WAL 可能未合并）；不要用 `docker compose down -v` 做“重启”，它会删除数据卷。

## 摄像头与 HTTPS（重要）

`getUserMedia` 只在安全上下文可用：

- `https://`：可用
- `http://localhost`：可用
- `http://服务器IP`：**不可用**

当前 Demo 使用纯 HTTP，所以入口/舞台以手动输入编号为主。以后给 Nginx 加域名和 HTTPS，前端检测到 `isSecureContext` 后会自动显示摄像头入口，代码不需要改。

## 以后加 Nginx

当前单容器直接暴露 8000。真实部署可以在前面加 Nginx：

- 静态文件由 Nginx 提供；
- `/api/` 反代到 `app:8000`；
- SSE 关闭缓冲：`proxy_buffering off; proxy_cache off; proxy_read_timeout 3600s;`；
- HTTPS 后把 `.env` 的 `COOKIE_SECURE` 改为 `true`；
- Uvicorn 增加 `--proxy-headers --forwarded-allow-ips=<Nginx IP>`。

完整配置见 [`docs/技术设计文档-v1.0.md`](docs/技术设计文档-v1.0.md) 第 10.10 节。

## 目录结构

```
.
├── backend/
│   ├── app/
│   │   ├── api/            # auth / participants / checkins / stage / stats / events
│   │   ├── services/       # 业务事务
│   │   ├── models.py       # SQLite 模型与约束
│   │   ├── schemas.py      # Pydantic
│   │   ├── main.py         # 应用、静态托管、异常处理
│   │   └── seed.py         # 种子数据
│   ├── alembic/            # 迁移
│   ├── tests/              # pytest + 并发用例
│   └── entrypoint.sh
├── frontend/
│   ├── src/
│   │   ├── views/          # 登录 / 后台 / 入口 / 舞台 / 显示
│   │   ├── components/     # QrScanner / StaffHeader / ConnectionDot
│   │   └── composables/    # useStageStream
│   └── public/
├── docs/
│   ├── 技术设计文档-v1.0.md
│   ├── 技术设计文档.md      # PostgreSQL 备选方案
│   └── screenshots/
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## 已知限制

- 单场活动、单舞台；无多租户。
- 每人只能有一条舞台记录，完成后不能重新入队；取消/重置为 P1。
- SQLite 单写者，固定单 Uvicorn worker；多 API 实例需迁移 PostgreSQL。
- 纯 HTTP 下摄像头不可用，手输为主。
- 没有用户管理 UI；工作人员账号由种子脚本创建。
- 没有批量二维码打印页、CSV 导入、审计查询 UI。
- 前端打包体积较大（Element Plus 全量引入），Demo 可接受。

## 安全说明

- 密码 Argon2id；JWT 放 HttpOnly Cookie；`SameSite=Lax` + Origin 校验。
- 后端 RBAC；staff 不能管理参与者。
- 数据库唯一约束/部分唯一索引兜底并发。
- SQLite 文件不暴露公网；`.env`、`*.db` 已被 `.gitignore` 忽略。
- 真实部署请修改默认密码、`JWT_SECRET`，并尽快加 HTTPS。
- 仓库中不要提交服务器 SSH 密码；部署建议使用 SSH Key。

## 设计文档

- [技术设计文档 v1.0（SQLite / 纯 IP HTTP）](docs/技术设计文档-v1.0.md)
- [PostgreSQL 备选方案](docs/技术设计文档.md)

## 仓库

- GitHub：https://github.com/yuanquanQQ/maidannan
- 本地分支：`main`
- 提交按“文档/部署 → 后端 → 测试 → 前端 → 容器”拆分，便于查看开发过程。