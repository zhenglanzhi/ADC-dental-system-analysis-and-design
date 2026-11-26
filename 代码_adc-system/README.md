# ADC 牙科连锁综合管理系统

系统分析与设计课程作业 · 信管 T2401 · 郑兰芝 · 8102240318

以 Ivey 案例《安德鲁牙科连锁店（ADC）》为背景，按 UMLChina 用例驱动方法完成
「业务建模 → 需求 → 分析 → 设计 → 实现」全链路，本仓库是**设计文档的代码落地**。

---

## 1. 技术栈

| 层 | 选型 |
|---|---|
| 数据库 | MySQL 8.0（InnoDB / utf8mb4），22 张表 |
| 后端 | Python 3.13 + FastAPI + SQLAlchemy 2.0 + PyMySQL |
| 认证 | JWT（PyJWT）+ PBKDF2 口令哈希 + 菜单级 RBAC |
| 前端 | Vue 3 + Vite + Element Plus（`frontend/`，8 个页面） |
| 部署 | 本地开发 → 腾讯云 CloudBase（云托管容器 + 云 MySQL + 静态托管） |

## 2. 目录结构

```
adc-system/
├── sql/
│   ├── 01_schema.sql        # 22 张表 DDL（外键 / UNIQUE / CHECK 互斥 / 索引）
│   └── 02_seed.sql          # 演示数据（15 诊所 / 330 预约 / 218 结算单 …）
├── backend/
│   ├── app/
│   │   ├── core/            # 配置、数据库会话、JWT 与权限
│   │   ├── models/          # 22 个 ORM 模型
│   │   ├── routers/         # 9 组业务路由（见第 5 节）
│   │   └── main.py          # FastAPI 入口
│   ├── .env.example         # 配置模板
│   └── requirements.txt
└── frontend/                # Vue 3 前端（Vite + Element Plus）
    ├── src/api.js           # axios 封装（JWT 自动附带，与后端 49 接口一一对应）
    ├── src/store.js         # 登录态：token + 角色 + 菜单权限码（UC12）
    ├── src/router.js        # 路由守卫按菜单权限码放行
    ├── src/layout/          # 侧边栏布局（菜单按角色动态显示）
└── miniprogram/             # 患者端微信小程序（原生开发）
    ├── app.js / app.json    # 入口与页面注册（tabBar：预约 / 就诊 / 我的）
    ├── utils/api.js         # wx.request 封装（携带患者 token）
    └── pages/
        ├── login/           # 手机号 + 出生日期登录（UC2 建档信息）
        ├── index/           # 我的预约：列表 / 取消（原因必填，UC3）
        ├── book/            # 自助预约：牙医 → 7 天日期 → 排班时段（UC1 规则 4）
        ├── visits/          # 就诊记录与结算单（UC4 / UC5 患者视角）
        └── me/              # 我的档案与过敏史
```

## 3. 启动

```bash
# ① 数据库（本项目使用独立实例，端口 3307，与本机原有 3306 互不影响）
#    D:\adc-system\1-启动数据库.bat

# ② 建库 + 灌数据（首次或需要重置时）
mysql -h127.0.0.1 -P3307 -uroot --default-character-set=utf8mb4 < sql/01_schema.sql
mysql -h127.0.0.1 -P3307 -uroot --default-character-set=utf8mb4 < sql/02_seed.sql

# ③ 后端
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# ④ 前端
cd frontend
npm install
npm run dev        # 开发：http://localhost:5173（/api 已代理到 8000）
npm run build      # 生产构建 → dist/（部署时静态托管）
```

打开 <http://localhost:5173> 即为系统登录页；<http://127.0.0.1:8000/docs> 在线调接口。

## 4. 演示账号

统一口令 `adc123456`（演示环境；生产环境应改为独立账号表 + 真实口令策略）。

| 工号 | 姓名 | 岗位 | 角色 | 可见菜单 |
|---|---|---|---|---|
| E001 | Andrew Chen | CEO | CEO | dashboard / report / clinic |
| E002 | 周敏 | 系统管理员 | 系统管理员 | 全部 12 个菜单 |
| E003 | 黄丽华 | 财务 | 财务 | dashboard / report / cost / invoice |
| E005 | 许静 | 前台客服 | 前台客服 | dashboard / patient / appointment / visit / invoice |
| E008 | 张明远 | 牙医 | 牙医 | dashboard / patient / visit / invoice / report |

> 作用：同一套接口，不同角色登录后菜单与写权限不同 —— 对应 UC12「角色 → 菜单」的 RBAC 落地。

## 5. 接口清单（49 个业务接口）

### 5.1 认证与权限（UC12）
| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/login` | 登录，返回 JWT + 角色 + 菜单权限码 |
| GET | `/api/auth/me` | 当前用户与可用菜单 |

### 5.2 基础字典
`GET /api/dicts/{clinics|allergies|qualifications|treatments|roles|menus|cost-types}`

### 5.3 患者（UC2）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/patients` | 分页检索（姓名 / 手机 / 编号），带过敏计数 |
| POST | `/api/patients` | 建档（手机号查重） |
| GET | `/api/patients/{pid}` | 详情 + 过敏史 + 最近 10 次预约 |
| PUT | `/api/patients/{pid}` | 修改信息 |
| PUT | `/api/patients/{pid}/allergies` | 覆盖式设置过敏史 |

### 5.4 员工与角色（UC12）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/employees` | 员工列表（含角色名、资质、排班数） |
| GET | `/api/employees/dentists` | 牙医下拉（含所属诊所） |
| POST/PUT | `/api/employees[/{eid}]` | 新增 / 修改 |
| PUT | `/api/employees/{eid}/roles` | 覆盖式分配角色 |
| PUT | `/api/employees/{eid}/qualifications` | 覆盖式设置资质 |

### 5.5 排班（UC1 规则 4 的结构基础）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/schedules` | 按员工 / 诊所 / 日期查询 |
| POST | `/api/schedules` | 单条新增（**重叠校验**） |
| POST | `/api/schedules/generate` | 批量生成（周几 + 时段，自动跳过重叠） |
| DELETE | `/api/schedules/{sid}` | 删除（已有预约则拒绝） |
| GET | `/api/schedules/usage` | **占用率分析**（人力利用率） |

### 5.6 预约与到诊（UC1 / UC3）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/appointments` | 按日期 / 诊所 / 牙医 / 状态筛选 |
| GET | `/api/appointments/slots` | 某牙医某日可约时段（依据排班 + 占用） |
| POST | `/api/appointments` | 新建预约，**三重校验**（见下） |
| POST | `/api/appointments/{aid}/arrive` | 到诊，自动生成就诊记录 |
| POST | `/api/appointments/{aid}/no-show` | 登记爽约 |
| POST | `/api/appointments/{aid}/cancel` | 取消（原因必填，与爽约互斥） |

新建预约的校验链（对应 UC1 业务规则 4）：
1. 患者存在（否则提示先走 UC2 建档）
2. 接诊人岗位必须是「牙医」
3. **预约时间必须落在该牙医当日排班时段内**，且诊所一致
4. 同一牙医同一时段不可重复占用（未取消即占用）
5. 同一患者同一时段不可重复预约

### 5.7 就诊与结算（UC4 / UC5）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/visits` | 就诊列表（含明细数、金额、是否已开票） |
| GET | `/api/visits/{vid}` | 详情 + 明细 + 结算单 + 合计 |
| POST | `/api/visits/{vid}/details` | 加治疗明细（目录取价，覆盖价标 `is_custom`） |
| DELETE | `/api/visits/{vid}/details/{did}` | 删除明细（已开票则拒绝） |
| POST | `/api/visits/{vid}/invoice` | 开票（就诊 ↔ 结算单 1:1，金额 = 明细合计） |
| GET | `/api/visits/{vid}/invoice` | 查看结算单并校验合计一致 |

### 5.8 成本与激励（UC14 / UC10）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST/DELETE | `/api/costs` | 成本录入（员工留空 = 诊所公共费用） |
| GET/POST | `/api/incentives` | 激励发放（分期累计不得超过应发） |

### 5.9 报表（UC9 + 愿景度量）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/reports/cancellation-rate` | **取消率**：整体 + 分诊所 + 分月趋势 |
| GET | `/api/reports/performance` | 季度业绩列表 |
| POST | `/api/reports/performance/generate` | 按发票与成本**重算**业绩（公共成本按收入占比分摊） |
| GET | `/api/reports/dashboard` | 工作台 KPI |

### 5.10 患者端小程序（UC15 患者自助预约；UC1 / UC3 患者视角）
患者登录态与员工隔离（JWT `scope=patient`），复用同一套业务规则。

小程序页面：首页（患者卡 + 功能宫格 + 诊所信息）→ 预约挂号（诊所 → 拟就诊项目 → 牙医 → 日期 → 排班时段）→ 我的预约（可取消）→ 就诊记录 → 我的（档案/过敏史）。

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/portal/login` | 手机号 + 出生日期登录（须与 UC2 建档一致） |
| GET | `/api/portal/me` | 我的档案（含过敏史） |
| GET | `/api/portal/clinics` | 诊所列表（地址 / 店长 / 电话） |
| GET | `/api/portal/treatments` | 治疗项目目录（UC13，患者选拟就诊项目） |
| GET | `/api/portal/dentists` | 牙医列表（含资质） |
| GET | `/api/portal/slots` | 某牙医某日可约时段（依据排班） |
| POST | `/api/portal/appointments` | 自助预约（同一套排班 + 冲突校验） |
| GET | `/api/portal/appointments` | 我的预约列表 |
| POST | `/api/portal/appointments/{aid}/cancel` | 取消（原因必填，UC3） |
| GET | `/api/portal/visits` | 我的就诊记录与结算单 |

## 6. 与设计文档的对应

| 文档章节 | 落地位置 |
|---|---|
| 第九章 22 张表 | `sql/01_schema.sql`、`backend/app/models/` |
| UC1 规则 4 排班校验 | `appointments.create_appointment` |
| UC3 取消与爽约互斥 | 表 CHECK + `no_show` / `cancel` 接口 |
| UC5 金额口径 | `visits.create_invoice` |
| UC9 公共成本分摊 | `reports.generate_performance` |
| UC10 分期发放上限 | `costs.create_incentive` |
| UC12 角色 → 菜单 | `core/security.require_menu` |
| 愿景图取消率指标 | `reports.cancellation_rate`（同一公式） |

## 8. 前端页面与用例对应

| 页面 | 路由 | 覆盖用例 | 权限码 |
|---|---|---|---|
| 登录 | `/login` | UC12（角色 → 菜单下发） | - |
| 工作台 | `/dashboard` | KPI + 今日预约 | dashboard |
| 患者管理 | `/patients` | UC2 建档 / 过敏史维护 | patient |
| 预约管理 | `/appointments` | UC1 新建预约（按时段选）+ UC3 到诊 / 爽约 / 取消 | appointment |
| 就诊与结算 | `/visits` | UC4 治疗明细 + UC5 开票（1:1 与金额校验） | visit / invoice |
| 报表中心 | `/reports` | UC9 业绩重算 + 愿景取消率度量 + 排班占用率 | report |
| 成本与激励 | `/costs` | UC14 成本录入 + UC10 激励发放 | cost |
| 系统管理 | `/admin` | UC12 员工 / 角色 / 资质 + 排班 + UC13 治疗目录 + 诊所 | employee 等 |

菜单显示逻辑与后端 `t_menu` 权限码一致：登录返回什么菜单，侧边栏就显示什么。

## 9. 演示数据说明

预约数据刻意做出**上线前后对比**：2026 年 7–8 月取消率约 35%，9 月系统上线后降至 10% 左右，
可直接用于印证愿景目标「取消率降低 30% 以上」。
