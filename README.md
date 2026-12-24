# 毕设港

面向专科/本科毕设与课设交付的本机运营台（通常最多两人用）：把开题、任务书等材料加工成可答辩的 Web 管理系统（演示级；不接硕博课题与真实业务全流程）。

**运营端原型（在线预览版，手机可直接打开）：** [https://ta321487.github.io/Gate/](https://ta321487.github.io/Gate/)

## 第一次用 · 拉仓开工

1. 本机备好：Python 3.11+、Node 18+、JDK 17、Maven、MySQL 8（学生库必用）。
2. 拉仓后在仓库根运行 `scripts\launcher.bat`。缺什么按菜单 **N（环境检查）**；齐了按 **1** 开前后端。
3. 浏览器打开 http://127.0.0.1:5300 → 帮助「第一次怎么出单」：生成测试开题 → 上传 → 匹配确认 → 一键生成 → 下载 ZIP。
4. 卡住时：能清洗文案 / 重试 / 重打包就先做；同一失败反复出现再改生成逻辑（见失败分析）。

更细的键位与编码约定见 [`scripts/README.md`](./scripts/README.md)。手动起服步骤见下方「快速启动」。

**主路径**：上传材料 → 匹配确认 → 生成 → 质量检查 → ZIP 交付。生成以确定性骨架 + 领域配置为主；大模型只填业务配置白名单，不写业务 Java/Vue。门禁未通过禁止下载 ZIP。

**产品定位**：Single-operator——本机单人/双人使用；不承诺多路预览与多租户。推荐最多 **3 路**学生包预览同时运行（`GF_PREVIEW_MAX_RUNNING`，超限拒绝并说明）。

成熟度与用语：[`docs/product-form-maturity.md`](./docs/product-form-maturity.md) · [`docs/glossary.md`](./docs/glossary.md) · [`docs/release-checklist.md`](./docs/release-checklist.md)。域、皮、能力、功能怎么分：[`docs/concept-map.md`](./docs/concept-map.md)。

### 对外能力目录（三态 · 摘要）

| 态 | 含义 |
|----|------|
| **已交付** | 材料匹配到 `DOM-*` + 能力岛后，bake 可出可答辩 ZIP（门禁通过才可下载） |
| **扫词后可交付** | 开题正文命中扫词才挂的能力（见开题功能地图）；未命中则不进包 |
| **不支持** | 硕博课题、真实业务全流程、硬件/GPS/人脸、AI 主产品（B 类）、未落地技术轴（如 SSR）等——不冒充交付 |

功能地图里的「待补」只进工程待办，**不**写入上表「已交付」。题名映射库（[`cohort-opening-title-map.md`](./docs/cohort-opening-title-map.md)）目前是**文档辅助**，**≠** 产品已自动按题名匹配。

## 技术栈

| 端 | 技术 |
|---|---|
| 运营后端 | FastAPI + SQLAlchemy；不配库时 SQLite，`.env.example` 指向 MySQL |
| 运营前端 | Vue 3 + Naive UI + Vite |
| 学生产出 | Spring Boot 3.2（Java 17）+ Vue 3 + Element Plus（`zh-cn`）+ MySQL。默认 `jdbc`；开题写了且能 bake 时跟 `mybatis` / `jpa` / Spring Security |

## 环境要求

- Python 3.11+
- Node.js 18+
- JDK 17、Maven（学生项目构建 / 运营端预览）
- MySQL 8（学生库必用；工厂元库可用本机 MySQL 或 SQLite）

## 快速启动

Windows 日常用控制台菜单（前后端同窗标签页）：

```bat
scripts\launcher.bat
```

键位、编码约定、AOCI 面板见 [`scripts/README.md`](./scripts/README.md)。下面是手动步骤。

### 1. MySQL

学生项目库必开。工厂元库二选一：本机已有的 MySQL，或：

```bash
docker compose up -d
```

提供：

- 工厂库用户 `gf` / `gf123456`，库名 `graduate_factory`
- root `root123`（默认给学生项目用）

### 2. 运营后端（`:8000`）

```bash
cd backend
copy .env.example .env
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

也可用 `scripts\start-backend.bat`（需已建好 `.venv`）。

说明：

- 不配 `GF_DATABASE_URL` 时，代码默认 `data/factory.db`（SQLite）
- 复制 `.env.example` 后默认指向 Docker 里的 `gf` / `graduate_factory`。本机已有 MySQL 时，改成自己的 root 或用户，不必先起 Docker
- 学生库与工厂元库分开：`GF_STUDENT_MYSQL_*`。示例默认 `root` / `root123`，请改成本机密码
- DeepSeek Key 仅环境变量：`DEEPSEEK_API_KEY`（可写 `.env`，界面只读掩码；无 Key 也可 bake，业务岛走确定性填充）
- 可选 Gemini：`GEMINI_API_KEY`；与 DeepSeek 可分别启用或双开（优先一家，失败自动换另一家）
- 默认仅开 DeepSeek（`LLM_PROVIDER` / 运营台开关）
- 上传匹配：阶段「匹配推荐」用系统已配大模型推荐骨架×领域（失败回落关键词）；仍可解锁手改
- 健康检查：`GET http://127.0.0.1:8000/api/health`
- 工厂 API 文档（调试用，非学生端）：http://127.0.0.1:8000/docs · http://127.0.0.1:8000/redoc

### 3. 运营前端（`:5300`）

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 http://127.0.0.1:5300（`/api` 代理到后端 `:8000`）。学生包本地 Vite 仍用 `:5173`，两边可同时开。

也可用 `scripts\start-frontend.bat`。

## 产品流程

1. **上传材料**（开题 / 任务书 / 功能清单等，PDF / Word / TXT，可多选）→ 自动建项并推荐骨架 × 领域  
2. **匹配确认**（默认可锁定推荐；解锁后可改选）。场景身份跟开题（`scene_scan`）；技术栈拟选与实包不一致时双显，不能交则标不支持  
3. **生成 Job**（六步）  
   - `parse_merge`：解析 / 合并 Spec  
   - `copy_bake`：复制 `skeletons/baseline` + 领域 SQL / schema  
   - `island_fill`：白名单业务岛（有 Key 可走 LLM，否则确定性）  
   - `build_verify`：构建校验，可选 Fix Agent  
   - `gate_e2e`：门禁；不过则不打包  
   - `pack`：打 ZIP（排除 `node_modules` / `target` 等）  
4. **运营端预览**：在端口池内起停学生前后端（后端 `9100–9120`，前端 `9200–9220`）  
5. **下载 ZIP**：仅 `zip_ready` 且门禁整体通过时开放。人工履约标记 `delivery_mark` 与机器质检分开  
6. **答辩 PPT**（可选，独立 Job）：bake 通过之后另跑，`.pptx` 不打进学生 ZIP  

按需能力（开了必须在实包里真有）：Spring Security、AI 助手岛（业务壳上的问答；RAG / 多 Agent 主产品不接）。工厂 Key 不进学生 ZIP。

运营端页面：项目、任务队列、帮助文档、大模型、Unsplash、运行环境。运营端本身无登录鉴权。

## 能力与领域

薄领域 = catalog + schema + SQL + 皮肤；共用能力运行时。具名 **A～F** + 真交叉 **G** + 兜底 **H**（GENERIC）均可 bake；Path B 三条真交叉可 full。

| 查什么 | 文档 |
|---|---|
| 领域组 A–H、交叉白名单 | [`docs/domains.md`](./docs/domains.md) |
| 能力 cap 矩阵 | [`docs/capabilities.md`](./docs/capabilities.md) |
| 技术栈 / 持久层 / Security | [`docs/tech-stack-delivery.md`](./docs/tech-stack-delivery.md) |
| AI 助手岛 | [`docs/ai-assistant-delivery.md`](./docs/ai-assistant-delivery.md) |
| 答辩 PPT | [`docs/defense-ppt-module.md`](./docs/defense-ppt-module.md) |
| 怎么审交付 | [`docs/delivery-audit-rules.md`](./docs/delivery-audit-rules.md) |
| L0–L3 / 接题边界细则 | [`docs/difficulty-tiers.md`](./docs/difficulty-tiers.md) |
| 库表预算 / 角色不变式 | [`docs/invariants.md`](./docs/invariants.md) |
| 换皮 ID 册 | [`docs/domain-skin-gap-analysis.md`](./docs/domain-skin-gap-analysis.md) |
| 专题全索引 | [`docs/README.md`](./docs/README.md) |
| **系统架构图**（分层 / 六步流水线 / 前端与预览） | [`ARCHITECTURE.md`](./ARCHITECTURE.md) · 网页版 [`architecture.html`](./architecture.html) |
| 新对话交接 | [`HANDOFF.md`](./HANDOFF.md) |

接题边界：专科/本科·课设演示级；硕博 / 真实全流程 / 未就绪交叉 → reject。  
刻意不接：人脸、协同过滤、物联网、真支付、小程序/原生 App、大数据作业等。

## 样例开题

`data/samples/`：

| 路径 | 用途 |
|---|---|
| `*.txt`（根下） | 单题快速试传（借阅、报修、交叉等） |
| `域开题样例近五年/` | 按 `DOM-*` 编号的近五年风格开题 |
| `深皮开题/` | 泳道 B · S-* 深皮样例 |
| `申请预设开题/` · `学工预设开题/` · `长尾预设开题/` | 泳道 C/D · P-* 预设 |
| `交叉预设开题/` | 泳道 F · X-01～X-03 真交叉 |
| `考试预设开题/` 等 `*预设开题/` | 泳道 E · C-* 能力样例 |
| `开题报告/` | 偏长文开题报告样例（匹配以全文为准） |
| `upload_cluster_demo/` | 多材料分堆演示 |

宿舍类 bake 后样板账号（其它领域同类约定）：

| 角色 | 账号 | 密码 |
|---|---|---|
| 总管 | `admin` | `admin123` |
| 子管 | `subadmin` | `sub123` |
| 学生 | `student` | `student123` |

## 主要配置

| 变量 | 说明 |
|---|---|
| `GF_DATABASE_URL` | 工厂元库；默认 SQLite，示例见 `.env.example` |
| `GF_DATA_DIR` / `GF_SKELETONS_DIR` | 数据目录 / 骨架目录 |
| `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL` | DeepSeek LLM；Key 不入库 |
| `GEMINI_API_KEY` / `GEMINI_BASE_URL` / `GEMINI_MODEL` | 可选 Gemini（OpenAI 兼容）；与 DeepSeek 并存 |
| `LLM_PROVIDER` | 初始偏好（迁移用）；日常在运营台用双开关控制 |
| `GF_*_PORT_START/END` | 学生预览端口池（限制**同时运行**数，不限制选题库存；停预览后还池） |
| `GF_HOST` / `GF_PORT` | 工厂 API 监听（服务器用 `0.0.0.0`） |
| `GF_PUBLIC_HOST` | 预览/复制地址用的对外 IP 或域名；非本机时学生进程自动绑 `0.0.0.0` |
| `GF_BIND_HOST` | 可选；强制学生前后端监听地址 |
| `GF_STUDENT_MYSQL_*` | 学生库连接（与工厂元库分离；示例 `root` / `root123` @ `3306`，改成你的本机密码） |
| `UNSPLASH_ACCESS_KEY` | 可选；登录氛围图与门户轮播。外网失败时按 `themes.css` 色板本地生成 |

完整示例：`backend/.env.example`。

## 目录结构

```
backend/                 运营 API（bake / gates / llm / jobs）
  app/bake/              工厂核心
    domains.py           原型词桶 / 能力表；具名域目录见 domains_catalog/
    domains_catalog/     具名域条目（薄壳分组：borrow / ticket / apply / trade / reserve / content / fallback；≠功能稀薄）
    proposal_packs.py    选题包加载器；正文 proposal_packs_data/*.json
    engine*.py           bake 入口 + sql / bake / resources / islands 分册
    scene_scan.py        开题场景 / 资料页身份（唯一真源）
    schema/              shells / builders_* / followup_presets / er_* …
    sql/templates/       具名域 DOM-*.sql；compose 拼 GENERIC
  app/llm/agents*.py     窄 Agent（match / island / labels / fix / qa / sample）
  app/services/defense_ppt/  答辩 PPT Job（不改 project.status / zip_ready）
  app/api/system*.py     DeepSeek / Gemini / 用量 / 运行环境 / 样例开题
  tests/                 单测；helpers/；tools/
frontend/                运营端 UI
skeletons/baseline/      学生骨架（jdbc 默认；styles/themes/*.css 按域配色）
skeletons/overlays/      mybatis / jpa / Security 等已落地叠加层
data/
  samples/               样例开题（见上）
  uploads/ · workspace/  上传落盘 · 每题工作区与 ZIP
scripts/                 Windows 启停；说明见 scripts/README.md
prototype/               运营端原型（见 prototype/README.md）
architecture.html        系统架构图（网页版，浏览器直接打开）
docker-compose.yml       可选 MySQL（无本机库时用）
HANDOFF.md               新对话交接（主线 / 边界摘要 / 开场白）
ARCHITECTURE.md          系统架构图（源文档：分层 / 流程 / 前端 / 预览 / 数据）
docs/                    专题文档（一文一事；见 docs/README.md）
```

## 设计原则

- **工厂交付，不是通用 AI 写码**：可靠性来自固定运行时 + 模板，LLM 只填缺口  
- **开题材料为准**：壳文案与资料页身份跟场景走（`scene_scan`），禁止改开题迁就模板  
- **门禁即发货闸**：功能点清单 + 主路径未通过，ZIP 不放行  
- **薄领域优先**：新题优先加 schema / SQL / 皮肤，不新开厚代码包  

专题与交接入口：[`docs/README.md`](./docs/README.md) · [`HANDOFF.md`](./HANDOFF.md)。
