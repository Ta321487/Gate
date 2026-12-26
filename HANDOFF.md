# 毕设港 · 交接

工作区：`d:\graduate_factory_v3`  
**禁止**参考 / 迁移 `d:\graduate_factory`、`d:\graduate_factory_v2`。

> **本文只负责**：新对话交接（主线、硬边界摘要、开场白）。  
> **产品总览 / 启动**：[README.md](./README.md) · **专题索引**：[docs/README.md](./docs/README.md)

---

## 当前主线

### 本会话（2026-12-26）· 本机氛围图相册

- **站队**：修工厂。Unsplash 页按相册管本机缓存：先封面（一域一册，封面是最新一张），点进相册再看图。选择后可删单张或整册；只删缓存 jpg，出包未命中会再拉。
- **接口**：`GET /api/unsplash/vault/{auth|portal}`、`.../{name}`、`DELETE /api/unsplash/vault/{kind}`。
- **测**：`test_vault_album_groups_by_domain`。未提交。
- **加载**：弹层短等用 `ContentLoading` 骨架，不再写「读取中…」。实体动作词页首屏补了 `PageSkeleton`。出包微调版本行在载入完成前不再另写「加载中…」。

### 本会话（2026-12-26）· 活动图判断句

- **站队**：修工厂。写库前的菱形只写动作：更新是「判断是否更新成功」。不再把「查看用户管理」整段菜单名拼进去。加入购物车后保存仍是「判断是否添加成功」。
- **缓存**：`diagram_cache._CACHE_VER` 64。判断句和成功回执都只留动作（添加/更新/修改/删除/保存）。重启后端后再开活动图。
- **测**：`test_write_decision_uses_verb_not_menu_name`、`test_brief_login_and_write_follow_teacher_sample`。未提交。

### 本会话（2026-12-26）· 功能模块图「身份 0，图 1」

- **站队**：修工厂。规则闸误把「没有身份时的一张总图」当成少分页。`audit_modules_rubric` 与 `module_figures` 对齐：没有身份子节点且只有一张总图，不报红；有身份却张数对不上仍报红。
- **跳转**：`modules.figures` 不再让人在手调里检索「figures」。
- **测**：`test_identity_modules_without_roles_keeps_single_overview`、`test_identity_modules_page_count_must_match_roles`、对账导航那条。未提交。
- **你这边**：热重载后端后再跑论文图对账。

### 本会话（2026-12-26）· 辽东缺图只留卡位

- **站队**：修工厂。论文材料卡和出包微调名单都留「未出」：系统设计有参与者类、对象图、包图、通信图、状态机图、组件图、部署图；需求分析有参与者图、用例文档。
- **画法**：按 `D:\Java相关\Liaodong University\信息学院+B2106+王蒙晓+0914421053.docx` 的图面记在 `frontend/src/views/projectDetail/liaodongDiagramStyle.js`。未出的六张说明就是画法。用例、类、顺序、活动、实体属性、E-R 的画法也记在同文件，还没改现有出图。
- **不做**：不出图、不按校切换。显隐与表头仍等口令 `做校规包`；逐张出图仍等 `做 UML-C 部署`。
- **你这边**：刷新工厂前端。这六张应是「未出」，按钮点不开，说明是这篇论文的画法。

### 本会话（2026-12-26）· 类图手拖按住折线

- **站队**：修工厂。对齐 draw.io 挪顶点：只动这一格，折点留在原坐标，线头贴边重算。
- **类图**：拖框时相连线按直角贴边重画，不穿类框。斜线或穿框的已存折线在出图时只重画那一条。
- **此页面**：类图和 E-R 诊断对齐 draw.io，再加线与线交叉。框重叠、连线穿框、线交叉都算；贴边向外走不算穿框。拖动时按当前画面重算。
- **E-R**：拖实体不再把菱形拽到两端中点，松手不再重排其它联系。重排只在「整理连线」。
- **不拖框的图**：功能模块、架构、序列、活动、用例只平移视口，位置在出图时定。
- **还没有**：拖折点、拉框宽高。
- **测**：`test_saved_route_is_drawn_as_is` 通过。未提交。
- **你这边**：刷新工厂前端后再拖类图和 E-R。

### 本会话（2026-12-26）· 论文材料按域探针

- **站队**：修工厂。脚本只读，不改出图。
- **接口**：论文材料 HTTP 按已有项目读，没有 68 域目录。`backend/scripts/probe_thesis_materials.py` 调这些接口背后的同一套 `load_*`，每域临时 `domain.schema.json` + SQL 模板。
- **不读**：系统实现截图、SVG。用域默认题名，不扫题名分叉皮。
- **跑**：`cd backend; .\.venv\Scripts\python.exe scripts\probe_thesis_materials.py`（可 `--domain` / `--canary`）。报告 `data/thesis_material_probe.json`。error 或缺失则退出码 1；warn 记入报告仍算该域 ok。
- **抽查**：`DOM-SHOP` 约 1 秒，无 error。序列图两条缺词 warn，E-R 英文残留 3 处 warn。

### 本会话（2026-12-26）· 八个长尾主路径引用资产台

- **站队**：修工厂。不新开单据字段。办理类型、党员阶段、演示步骤、状态动作进资产台种子，页面和出包只引用。
- **改**：八域须知改成现有主路径（车牌备案、带看反馈、申购比价、年审名册、立项中期结题、审查批件、发展阶段、合同金额归档）。`followChannelOptions` / 党员阶段下拉先读 `schema.dicts`。
- **测**：`test_tail_p`、`test_dict_values`、`test_demo_scripts`、`test_status_copy` 共 38 通过。
- **你这边**：资产台若已迁入库，种子不会覆盖旧行，要在字典台 / 演示剧本 / 状态话术里看这八域是否已是新句；新环境按种子迁入即可。
- **余**：未提交。未给这八域加新列。

### 本会话（2026-12-26）· 三单论文图内容收口

- **站队**：修工厂。交叉、截图不动。演出审核没有页面，仍保持一条「管理演出审核」。
- **改**：序列图空句收成真实动作（查看购物车→加入购物车，不再画提交变更 / 更新状态 / 删除购物车）。功能图模块对不上菜单时挂已有页面，不再画空壳。潮汐用户–场次是「主办」，订单–座位是「出票」。测试用例按功能图身份写执行人，管理功能不再写成买家。
- **测**：`test_schema_sequence`、`test_er_rel_verbs` 绿。活动图两条旧断言仍红（登录段没有库查询，单据库句是「报名」），与这次句子收口无关。
- **你这边**：图缓存 `_CACHE_VER=57`。重启工厂后端再打开潮汐 / 超新 / 方木的序列图、活动图、E-R、测试用例。
- **续**：发货/出票从「待发货 / 待取票」起。场次先查询再填写并保存。框名写了发货或回复评价，叶子就是这个动作。活动图补上「用户是否存在」，写库前是「判断是否…成功」；选择、填写留在用户泳道。Redis 不实现。档案、轮播、分类、公告的叶子展开成查看、添加、修改、删除；订单、售后、评价回复、演出审核不按增删改查画。活动图写库失败回到刚做的那一步，不退回进入或查询；登录失败仍回到登录。图缓存 `_CACHE_VER=62`，重启后再开这三单。
- **余**：系统实现截图仍缺。未提交。

### 本会话（2026-12-26）· 豆包四条收口

- **站队**：修工厂。
- **核域**：只有命中里写了「已改用通用壳」才免勾「已人工核域」。关键词曾经对上某个域、最后落到通用壳，仍要人勾。
- **AI 词**：样例开题改走 `scan_ai_assistant`。裸「馆员」不再当 AI。
- **终稿试一下**：关键词模拟，写在吸收记录上，不建项目。以前建过的真项目还在列表里，本页不再打开，也不会自动删。
- **Binder 瘦身**：无初值字段仍能删。不再把删掉的名字换成 `false`/`0`，也不按别的文件里的 `.某某` 决定留字段。

### 本会话（2026-12-25）· 第三四章文案（不动画布）

- **站队**：修工厂。文案在出图路径上改。不改画布宽、边距、类图拆分、E-R 视口、泳道条数。
- **改**：短名和长名同一条（查看购物车→加入购物车，查看支付→进行支付）。岗位和总管同名同叶子时，岗位换成自己的动作（发货 / 审核售后 / 回复评价 / 提交活动；演艺核销不写发货）。三张序列图不连取同一个模块名。序列消息「新增或编辑场次」写成「填写场次」。用例说明「维护场馆类型管理」去掉叠上的管理。开了 `ai_assistant` 的架构图在 Spring Boot 和 MySQL 之间加「智能助手」。用户占座的联系是「占座」。
- **测**：架构层、联系动词、序列选题、说明标题、`test_expand_manage_operation_golden` 共 13 通过。
- **你这边**：图缓存 `_CACHE_VER=56`。商家写在管理员前面时，订单/售后/评价/活动也会换成岗位自己的动作。序列图不再出现「打开＋本页名」。同菜单不再出现两条购物车。重启工厂后端再开图。
- **余**：未提交。类图仍是程序里的英文类名，超新仍是一张 15 个类。泳道仍是三条。

### 本会话（2026-12-24）· 耗时任务不再拖死整站

- **站队**：修工厂。
- **病**：论文图、生成、抽取、布局闸等纯 Python 重活跑在 API 进程里。事件循环被堵住，线程也抢 GIL，其它页面一起卡。
- **改**：这些重活改走 `cpu_offload.run_cpu`（独立进程，默认 2 个）。接口先结束读事务再算。Maven 编译仍在线程里等子进程。`GF_CPU_OFFLOAD=thread` 可退回旧路径。
- **测**：`test_cpu_offload`、`test_factory_perf_ledger`。
- **你这边**：重启工厂后端后再开图、生成或抽取。算的时候列表和别的项目应还能点开。
- **余**：未提交。验收扫盘 `verify_round` 仍在线程里改 ORM。

### 本会话（2026-12-24）· 用例图光杆管理对流程台再拆

- **站队**：修工厂。
- **改**：材料已写成「管理某某」时，功能图仍按菜单对流程台拆叶子；没页面的（演出审核）保持一条；管理评价不拆。
- **测**：`test_bare_manage_splits_when_menu_has_flow`、`test_cinema_admin_bare_manage_splits_from_flow` 绿。图缓存 `_CACHE_VER=49`。
- **你这边**：打开潮汐功能图/用例图看演艺类别、主办方、场馆座位。
- **余**：未提交。

### 本会话（2026-12-24）· 域/皮/能力阅读入口

- **做了什么**：新增 [`docs/concept-map.md`](docs/concept-map.md)，并补上第四套字母（挂载档 A 壳底 / B 扫词 / C 加深）。`invariants.md` 的论文图从 3NF 长条拆成小节。话术层文首改为「批已落地，现网在 `ticket_copy_text`」。
- **你这边**：看不懂划分时先开概念地图。论文图画法查 `invariants.md` 的「论文图」节。

### 本会话（2026-12-24）· 开题功能清单加厚

- **站队**：修工厂。加强 `summarize_proposal`，不上 RAG。
- **病**：开题摘要只认独占一行的「××模块」、满 3 条就丢掉功能段、硬切 20 行；散文「实现了 A、B、C」收成一条长句。匹配仍看全文，图/摘要偏瘦。
- **改**：划分清单走功能图已有 `parse_identity_modules`（开题摘要关冒号句，避免「开题年份：」灌行）；行内「××模块」收到 `proposal.extract_inline_modules`（吸收共用）；散文顿号枚举拆短项；上限 32。编号功能条里的顿号细节不拆。
- **测**：`test_summarize_proposal`、corpus `test_proposal_diff` 相关绿。
- **你这边**：新上传开题才会用新摘要；已建项要重读材料或再保存。
- **余**：已按主题提交。`test_all_anchor_packs_ok` / 吸收页 `filterMode` 字面 / `AI_ASSISTANT_HINTS` 与本片无关。

### 本会话（2026-12-24）· 用例图光杆管理对流程台再拆

- **站队**：修工厂。
- **改**：材料已写成「管理某某」时，功能图仍按菜单对流程台拆叶子；没页面的（演出审核）保持一条；管理评价不拆。
- **测**：`test_bare_manage_splits_when_menu_has_flow`、`test_cinema_admin_bare_manage_splits_from_flow` 绿。图缓存 `_CACHE_VER=49`。
- **你这边**：打开潮汐功能图/用例图看演艺类别、主办方、场馆座位。
- **余**：未提交。

### 本会话（2026-12-24）· 交易 Binder 重写后注记回潮

- **站队**：修工厂。不是新闸。
- **病**：`scrub_pack_surfaces` 先抹注记，`lean_policy_surface` 再整文件重写 `DomainRuntimeBinder`，注释「空串表示未启用」被写回去，ZIP 最终确认 `p3lean` 红在 `java:config/DomainRuntimeBinder.java`。
- **改**：生成注释改成学生句。`scrub_pack_surfaces` 与 `close_student_pack_before_gates` 的最后一次写盘都是 `scrub_pack_hygiene`。`appDelivered.js` 文件头不再写「课题交付配置」。
- **测**：`test_trade_binder_rewrite_is_not_a_factory_note`、`test_generated_policy_comments_are_not_factory_notes` 绿。AppPolicy / TicketPolicy / Binder 生成稿本身不得再含注记。
- **你这边**：再出一次包。已失败的那次 ZIP 仍是旧注释。失败页头按检查名（出包收口 / 布局 / 控件 / 库表 / 构建），不再一律「生成失败」。当前这题走全部已有检查，不用请假题代替。
- **余**：已按主题提交。

### 本会话（2026-12-23）· 演艺选座一张订单态

- **站队**：修工厂。不改张香柠当面包。要在学生机上看见，须重出 `DOM-CINEMA` 包。
- **改**：演艺/影院同一套座位壳。占座沿用第一次 `hold_until`；多主办方确认购票仍是他人已选，付款成功才已售并写出取票码。详情不再叠库存/分类，标题下不重复简介。封面走同一 `coverUrl`。主办方手填取票号核销。退票原因下拉（行程有变、选错场次、重复购票、其他）；未付款只可取消，待取票/已出票只可退票，已观演不可退。前/中/后区票价可改，有高低时演艺货架才显示「起」。
- **测**：`test_trade_thicken_features` 40 passed；`test_layout_contract` 绿；`test_order_extras`、`test_cinema_c15` 一并绿。
- **你这边**：工厂改动已擦进 `perf-ticket-seat-app`（jdbc，`mvn -DskipTests compile` 绿）。库 `perf_ticket_seat.cinema_show` 已加 `price_front/mid/back`。20 场 `cover_url` 都有值，海报文件在 `backend/uploads/demo/show-*.jpg`。重启学生后端并刷新页面后再看。单店影院没有待付款，确认购票仍直接出码。
- **材料**：潮汐 `gf-20261207-111145` 已保存 schema 改成演艺口径（退票原因、观演须知、前中后区票价、余座）。图缓存 `_CACHE_VER=48`，重启工厂后端再打开材料图。
- **余**：已按主题提交。

### 本会话（2026-12-23）· 论文图按老师批注收口

- **站队**：修工厂。没有新模块。潮汐 / 超新 / 方木都看工厂图，不改学生 Word，不重关方木。
- **改**：用例叶子走已有 `expand_manage_operation`（打开删掉，管理+动词去掉管理，光杆管理只拆流程台里真有的操作，管理评价不动）。类图方法用已有英文签名。用户→购物车基数 1、联系名「拥有」，商品加入购物车仍是「加入」。功能图按材料留模块；没有页面的只不进系统实现插图。用例说明四席里每端先留一席。
- **测**：`test_er_rel_verbs`、`test_schema_classes`、`test_schema_usecases`、`test_schema_sequence`、`test_schema_usecase_descriptions`、`test_schema_modules`、`test_thesis_impl_shots` 绿。
- **你这边**：重启后端再打开三单的图。缓存 `_CACHE_VER=47`。序列图激活条仍按登录段 / 业务段断开，生命线仍是一根虚线。括号里的举例（含材质、阻力、承重等参数）不再进叶子；商品详情走档案流程（浏览列表 / 查看详情）。潮汐手调 E-R 只留实体框位，打开时按当前模型重画：用户–购物车「拥有」1 对 1，场次–购物车「加入」1 对 n。折线会按框位重算。公告叶子是「新建公告 / 发布公告」。用例图跟功能图同一处补已开的 AI 岛：超新管理端有「AI知识库」，用户端有「AI助手」。
- **余**：未提交。

### 本会话（2026-12-22）· pack_prune 产品化分家

- **站队**：修工厂（搬家不改行为；旧 `from pack_prune import …` 仍通）。
- **DAG**：`workspace` → `islands` / `source_rewrite` / `health` → `notes`·`schema`·`lean` → `pack_prune` 编排；分册**不**回指 prune。
- **行数**：prune ≈1300；原 ≈4540。
- **测**：`test_pack_prune` **43 passed**。
- **余**：AOCI 新文件待 scope 过审后再 Maintain。

### 本会话（2026-12-22）· P10 详情/论文材料进页加速

- **站队**：修工厂（控制台进页墙钟，不擦学生包）。
- **根因**：`GET /projects/{id}` 每次 `evaluate_domain_gates` + `_detail` 读树哈希；FE 串 await；论文材料面还预取 PPT deck 404。
- **改**：详情 `checklist=False`、无端口不 `probe_http`；`live_hash=False` + `verify_stale=False`；FE `Promise.all`；仅 PPT 面 `loadDeck`；ComparePane 禁顶层预拉；`canDownload` 不再双打 `defense-ppt`；schema/modules `to_thread` + 对照缓存跳过 LLM。账本 **P10**。
- **测**：`test_p10_*` 绿。
- **你这边**：硬刷前端；后端终端可看 `timing route=schema/modules`；勿开两个 uvicorn。
- **余**：下载/验圈仍现场核验；`defense-ppt` 单条偶发偏慢可再剖。

### 本会话（2026-12-22）· 工厂 Ops 对比度 / 主题色对齐产品标准

- **站队**：修工厂（只改 `frontend/` Ops 控制台，不进学生 ZIP）。
- **改**：`styles.css` 浅/深中性色按 Primer/Linear 级 AA 重校准；侧栏次要字改 token（禁硬编灰）；`theme.js` 抽 `OPS_NEUTRALS` + `onAccentColor`（亮主色按钮自动深墨字）；Naive overrides 跟同一套；交付审/日志/阶段轨等硬编色收进变量。
- **侧栏**：220px；一行导航；去圆点/脚注。工作台·运行常显。资产台段标静置（同主航线），下挂 4 条同款分组行，手风琴展开叶子。
- **测**：本地对比度脚本全组 ≥4.5；`:5300` 开工台日/夜 token 已生效。
- **你这边**：硬刷新控制台看一眼；要提交再说。
- **余**：逐页 Playwright 肉眼全扫待一句；论文图「白纸」画布保持印刷底，未改。

出图（潮汐 / 超新 / 方木，未提交）：用例图一级与功能结构图同一份；序列图默认避开首页、个人中心、登录，优先购物车/订单；业务序列图登录只留「登录 / 登录成功」。题名含网站写「本网站」，含平台写「本平台」。功能图竖框宽 46。方木开题和任务书用词不同，打开功能图或用例图时走已有 `ensure_function_list_align` 收一次，不要再让老板对框。手勾 `hand_picked` 仍优先。图缓存 `_CACHE_VER=42`（售后/商家分域宿主），要重启后端。功能图已拆成 `module_materials` / `module_figure` / `module_svg`。用例图（`usecase_build` / `usecase_from_list` / `usecase_draw`）、序列图、活动图、用例描述、库表正文、E-R 也按「决定 / 画出」拆开，旧文件名只转发。功能图出框再拆成 `module_figure_match` / `module_figure_tree` / `module_figure_api`，`module_figure.py` 只转发。**系统实现**独立材料卡；静默采图默认只采缺图 + 进度条；无菜单 path→「无页面」不挡齐；须工厂「运行」预览（captcha-plain）。有功能清单时，用例描述默认四席和测试用例按功能图模块，不再按菜单挑。活动图不再把登录成功改写成「进入首页」。序列图同一句成功不写两遍。题名含网站/平台时，序列图和活动图总标题跟题名。类图排版已拆：`class_layout_geom` / `class_layout_place` / `class_layout_route`，`class_layout.py` 只转发（parked **x** 已齐）。功能图/用例图旧入口同为合法转发壳。

### 本会话（2026-12-21）· 售后/商家管理分域宿主绑定

- **站队**：修工厂。
- **改**：`module_figure_match`——交易售后/退票→`orders`；单据「售后工单」→`ticket_*`；`shopMarketplace` 商家/主办方管理→`/admin/users?scope=merchants`；第5章宿主口吻。`UsersAdmin` 页签跟岗位皮 + query 深链。缓存 **42**。
- **测**：`test_thesis_impl_shots` **25 绿**（含 SHOP/CINEMA/单据 canary）。
- **你这边**：重启后端 → 强制刷新系统实现 → 再采缺图。
- **余**：三单实机采齐；订单售后态演示若缺再补 bake。

### 本会话（2026-12-21）· 系统实现采图强化 + 三角色 / 无页面

- **站队**：修工厂。
- **改**：只采缺图+进度；无 path 不挡齐；等稳；captcha-plain。**纠**：身份汉字真源收进 `module_figure_match` 顶部 `_IDENTITY_*`；`menu_key` 保留；三角色 staff 采图。缓存曾 **39**→现 **42**。
- **测**：impl 相关已滚入上节。
- **余**：三单实机采齐；后台任务队列后排。

### 本会话（2026-12-20）· 答辩 PPT 内容口径入册（王丹丹样例）

- **站队**：修工厂（只写文档，未改填页代码）。
- **学**：`5.其他/1.答辩PPT.pptx` 叙事——背景业务话、技术点名、角色用例/功能图、E-R、实现多屏分镜、测例表、优缺点；**不学皮**与一实体一表页膨胀。
- **落**：`docs/defense-ppt-module.md` **§4.3**（+ §10 一行）；`defense-ppt-backend.md` 指向 §4.3。
- **下一步**：改 `planner`/`job_fill`/演示分镜时按 §4.3.4 映射；演示截图复用 `thesis_impl_shots`。

### 本会话（2026-12-20）· 系统实现卡 + 静默采图（三单范围）

- **站队**：修工厂。口径：人点预览、截图静默；先保方木/超新/潮汐。
- **改**：`impl_figures` 与 chapter5 图号同源；`thesis_impl_shots` 落盘；材料卡 + Playwright 真采（后续强化见上节）。
- **余**：三单实机采齐验收；多域 canary 后排。

### 本会话（2026-12-20）· 农产三病 + 裁平台总管客服（对齐开题）

- **站队**：修工厂（探针李锐莹 agri；禁只擦 ZIP）。
- **波1**：`Register.vue` 商家注册有激活闸时先回显码并进 `/activate`。
- **波2**：三骨架按行拆单退款 + `MyOrders` 勾选明细。
- **波3（纠）**：开题/任务书＝买家↔商家客服，平台总管只留言板。`dmShopCs` 时 `admin.dm` 标 `clerkOnly`；FE `AdminLayout`/`staffPosts`/`domainSchema` 裁总管客服。
- **材料**：`_admin_menu_items`（对偶 `_staff_menu_items`）一处裁 `clerkOnly`；功能图/用例侧栏共用。执行者靠岗包，不另兜 clerkOnly。`Dm.vue` 撕掉「总管选双方」。
- **规范**：`docs/student-pack-hotfix-land.md`（UTF-8 无 BOM、禁整文件盖、stage+rename）。
- **测**：`test_dm` **18 绿**（含材料双轨断言）。
- **下一步**：该题重出材料/重 bake；勿改论文 0.1 手稿。验：总管无客服菜单；商家有客服；功能图/用例图总管枝无「客服」。

### 本会话（2026-12-20）· 用例描述跟大连样例

- **站队**：修工厂。对照 `D:\2027届…\论文参考样例`：第3章动词句 + 多步流；第4章叶子不必同字。
- **改**：图席打 `menu_key`→按键选题；用例名/流保留流程台；删描述侧猜词表；`_menu_keys_for_module_text` 泛化同名/词干；禁空壳、禁叶子硬顶名。
- **测**：`test_schema_usecase_descriptions` + `test_schema_modules` 全绿。

### 本会话（2026-12-20）· 用例描述禁功能图空壳（已由样例口径收口）

- 前一刀曾用猜词绑席；已改为样例模式（见上）。

### 本会话（2026-12-20）· E-R 整理连线 + 初局再压

- **站队**：修工厂。parked **m** 两刀：**做整理连线（先 E-R）** + **开几何债-E-R**；**仍不关单**。
- **波1 整理连线**：`render_er_svg(fixed_entity_pos=…)` 框心冻结只重折线；`er_view.reroute_er_from_svg`；`PUT er-view` `reroute=true`；弹窗「整理连线」。
- **波2 初局**：枢纽/栅格底距再加宽；缩放候选更疏；通道四分位；折线复检 14 轮；`_CACHE_VER=36`（旧缓存自动失效）。
- **测**：`test_schema_er_layout` + `test_diagram_pack_cache` **16 绿**。
- **余**：`做整理钮`（近齐+去叠+绕框，禁 ELK）未开；类图整理连线未开；不关 parked **m**。

### 本会话（2026-12-20）· 论文图几何续波（疏排 + 健康条 + 文案）

- **站队**：修工厂。多波推进 parked **m**，**仍不关单** / 不宣称 D1 齐。
- **已齐本会话**：E-R 疏排；序列/活动底距；活动「是/否」贴菱形测对齐现网；序列禁「选择预约」容器套话；模块框底距；E-R `geom_health` + 弹窗顶栏一眼知；当时 `_CACHE_VER=35`（现已 36）。
- **测**：ER layout/geom · 活动 LabelGeometry · 序列 container 套话 · modules 相关 **29 绿**（本轮筛选集）。
- **余（当时）**：整理连线 / 整理钮；**整理连线 E-R 本会话已齐**。

### 本会话（2026-12-20）· 论文图初局疏排（parked m 首波）

- **站队**：修工厂。按波次开几何债，**不关** parked **m** / 不宣称 D1 齐。
- **本波**：总 E-R 同交叉偏疏缩放 + 栅格/枢纽底距加宽；序列列距/行距、活动行距加宽；三单缓存已清。

### 本会话（2026-12-20）· 三单门禁清零（方木/超新/潮汐）

- **站队**：修工厂。
- **方木** `gf-20261207-030223`：旧包未瘦，`p3lean` 红（AppPolicy/Binder 异域常量）→ `scrub_pack_surfaces` 同源瘦身 + 重打包；门禁/ZIP 已绿。
- **超新** `gf-20261207-023948`：admin/staff 误挂买家 `ai_assistant` → `attach_ai_assistant_menus` 强制清掉并钉测；工作区菜单已同步 + 重打包。
- **潮汐** `gf-20261207-111145`：门禁本来就绿；演艺样例体检仍绿。
- **测**：`test_attach_strips_ai_assistant_from_admin_and_staff` · `test_cinema_thesis_sample_audit` 绿。
- **非本单**：parked **s** Redis、**t** 演艺分区票价仍结单后再做。

### 本会话（2026-12-19）· 演艺订单去物流列 + 论文中文

- **站队**：修工厂。
- **改**：订单去物流；用户壳列样例图藏；中文钉死；座位编码/售出时间；场次说明皮覆盖；`test_cinema_thesis_sample_audit`。
- **测**：演艺样例体检绿（英文/壳列/物流/糊标签）。
- **你这边**：重启后端重开图即可看壳列藏掉；物流列进包才要 bake。

### 前会话（2026-12-19）· Agent 硬停点 + 拆 class_layout

- **站队**：修工厂。
- **改**：`agent-hard-stops` 等规则；`class_layout` 一波拆成 geom/place/route，宿主只转发。
- **测**：`test_schema_classes` 31 绿；`test_islands_preserve` 同跑。

> **进行中 · 新人入职上手（波次 10）**（真源 [`docs/product-form-maturity.md`](./docs/product-form-maturity.md) §5.1.1）。  
> 对标：**最多两人用的正经产品**——拉仓起服、第一单、自然文案；不作坊腔、不装大厂工单腔。  
> 学生包大线与产品化 0～9 **已收口**；**D1 论文图**仍并行开（parked **m**），不与本波混关。

### 产品化执行波次（摘要）

| 波次 | 状态 |
|------|------|
| **0～4、6～9** | **已关**（见册 §5.1） |
| **5** 材料闭环 | **E 齐；D1 仍开**（parked m） |
| **7** 多操作者 | **默认不做** |
| **10** 上手 | **本会话实现关**（CX/ON0/S0～S3）；验收 [`docs/acceptance/newhire-onboarding-2026-11-09.md`](./docs/acceptance/newhire-onboarding-2026-11-09.md) |

**下一棒（单结续维护 · 按优先级）**：

| 优先 | 项 | 口令 / 入口 | 现状 |
|------|----|-------------|------|
| 1 | **词表待补消缺** | `做词表建议稿` | **已齐**（建议字段+一键填+草稿；`test_zh_lexicon` 14） |
| 2 | **资产台落地** | parked **q**；真源 [`docs/factory-asset-catalogs.md`](./docs/factory-asset-catalogs.md) | A～D+#14 已齐；**波次 F·68 域加厚已齐**；余 #13；口令 `做功能名台` |
| 3 | **D1 论文图几何** | parked **m** | 2026-12-20：疏排 + 健康条 + E-R 整理连线 + 初局再压；**未关单**。余：`做整理钮` / 类图整理连线 |
| 4 | **旧题 canary** | `test_audit_group_canaries` ACTIVITY/CLUB | **已修**（2026-11-19）：题名裸「社团」不再改 CLUB |
| 5 | **AOCI 收尾** | 本批新路径（含 `status_copy` / `dict_values` / 侧栏页 / 词表建议等）→ scope acknowledge → `aoci_maintain` | 推送后做；MCP 挂则停手重启 |

**本批提交主题**（2026-11-16 拆推）：文案口径 → 资产台册 → 词表+Stripe+主题色 → 论文图材料 → 等待态 I2 → 手调/对账 UX → 本交接。轨迹以 `git log` 为准。  
**本批已拆推**（2026-12-11）：出包水位 → 皮登记/`cinemaSkin` → 登录失败提示 → 论文 E-R 动词与库表概念/物理稿 → 流程台圈名 → 商城点餐轮播 → AI 业务上下文 → 裁剪 lean 与工作台改名 → 控制台生成中/取消/冒烟分组 → 本交接。下文各会话里写的「未提交」以 `git log` 为准，代码已进这批。  
**勿提交**：根目录学生 `.docx`、`er-*.drawio` 草稿、`backend/` 下短随机名临时文件、本机 `.cursor/permissions.json`、`agri` 笔记、`backend/ArchiveBrowse.*` 与 `cardVoice.css` 草稿。

### 本会话（2026-12-14）· 功能清单按册出图 ✅

- **站队**：修工厂。真源 [`docs/material-function-diagram.md`](./docs/material-function-diagram.md)。
- **改**：`parse_identity_modules` 收「划分为」「患者：」，以及方木开题这种「用户端功能涵盖 / 商家端功能包含 / 超级管理员端功能涉及」。可行性、指导教师意见、审查结果不再进身份框。两份清单取并集，开题顺序和用字在前；固定词干对得上的收成一个框。对不上的换说法问一次模型，答案存在 `islands/function_list_align.json`，同一份材料不再问。一句话两件事却只对上一个框的，整句仍留下。「不是同一个」拆开；「收进这个页面」把漏掉的收进开题已有框。投诉不收进留言。没模型时并集照旧。抽不到不拿菜单顶上。序列图 / 活动图从功能图从左到右取 3 张。第 4 章句子在 `chapter_sentences`，没有写进 Word。
- **三份材料**：超新两份清单词干能收齐。方木开题在前，「个人中心」和「个人信息维护」这类换说法交给模型。潮汐开题在前，选座、购物车、电子票、主办方商家接在后面。
- **删**：功能图「开题差账」牌子和黄条已去掉。出包 `opening_align`（开题写了留言/收藏、包里没挂则挡薄包）还在。
- **测**：`test_schema_modules` 52 绿。`test_schema_activity::test_ticket_uses_ticket_entity_not_archive` 在改之前的 `main` 上已红，不是这批。
- **未改**：图题网站/系统、线头、竖框、三线表。用例图仍按菜单对齐。已有工作区不会自动重出图。
- **界面**：功能模块图按身份时，窗口上方有身份按钮（用户 / 商家 / 管理员），点哪张看哪张。以前只画第一张。
- **样式**：对齐王丹丹样例。身份和模块横框，操作竖框且同高，模块排成一行。对不上菜单的模块（支付、售后）仍留一个竖框，动词跟用例图同一套。
- **收进**：人手把「与」字复合说法收进一个开题框后，出图按这个框收，不再被模型那条「必须两个框」挡回。旁边已有同名一半时，复合框改画另一半的操作（订单与售后退票不再抄查看订单列表）。重新打开模块图才进已有工作区。

### 本会话（2026-12-10）· 演艺公告圈名与留言买家腔 ✅

- **站队**：**修工厂**（潮汐仅探针）。完成态「已观影」仍靠 `status_copy` 演艺皮回写（工作区已有，重匹配才进这张单）。
- **改**：用例一级「公告」不再收成「活动」；影院/演艺多主办方留言导语用观众/观影者与主办方，商城仍用买家。
- **测**：`test_schema_usecases`、`test_cinema_marketplace`、`test_status_copy` 绿。`test_shop_marketplace::test_student_pack_exposes_shop_name_and_pay` 仍红（骨架是 `待{{ userLabel }}付款`，旧债）。
- **潮汐单** `gf-20261207-111145`：代码不会改已入库 schema。原单「恢复推荐」再确认，然后生成。

### 本会话（2026-12-11）· AI 图文同选：软品类 + 多轮上文 ✅

**表态：修工厂** + 李锐莹 agri 当班落地。

| 项 | 说明 |
|----|------|
| 根因 | 分类+图片时硬锁品类盖过文字；LLM 补答未显式要求承接上文；Float 有字仍覆盖下拉 |
| 改 | `ask(..., softCategory)`；`askDomainOpen`/`润色` 带【参考品类】+「必须承接上文」；`ask-image` 有字→`askCat=""`+`softCat`；Float 有字不改分类并提示「结合上文」 |
| 面 | 基线+mybatis+jpa Store；Controller；Float；agri 包同口径 |
| 测 | `test_ai_reply_polish_default_off_decoupled_from_key` 绿（钉 softCat/参考品类/结合上文） |
| 包 | **重启 agri 后端**再验：先问 A，再图+追问「那个呢」应接上文 |

### 本会话（2026-12-11）· AI 未命中可补答 + 润色提示中性化 ✅

**表态：修工厂** + 李锐莹包当班落地。

| 项 | 说明 |
|----|------|
| 根因 | 未命中不调 DeepSeek；回落「在售商品」；命中润色 system 仍商城腔 |
| 改 | `askDomainOpen`；中性回落；润色提示去商品/购物车/货架；三套 Store + agri 包 |
| 包 | 重启后端再验 |
| 测 | `admin_knowledge` / `reply_polish_default` |

### 本会话（2026-12-10）· 登录凭证失败静默（注册半截去登录）✅

**表态：修工厂**（探针 agri-mall；禁只擦 ZIP）。

| 项 | 说明 |
|----|------|
| 根因 | 密码错/未注册抛 `40100`；`http.js` 无 token 对 40100 **静默**（游客足迹防踢）→ 登录页 ElMessage 全无 |
| 改 | `AuthController` 凭证失败改 `BAD_REQUEST`；未注册文案「账号不存在，请先完成注册」；Login 草稿提示 + Register「返回登录」警告；测 `test_auth_login_credential_feedback` |
| 当面包 | 已按老板路径落到 `…\李锐莹\agri-mall-app`（AuthController+Login+Register）；**重启后端**后验 |

### 本会话（2026-12-08）· 圈名和测试步骤改读流程台 ✅

- **改**：`usecase_flows.json` 每行加 `beats`（两个短圈名）和 `read`（库上的查询/返回）。用例图 `_semantic_l2_pair`、序列图读箭头、测试用例步骤都只填这两列和原来的长 `flow`。代码里的圈名分支和 `_BLUEPRINTS` 已去掉。
- **测**：用例图 / 序列图 / 测试用例相关用例绿。全域圈名都能对上动词前缀。
- **仍在代码里**：登录失败这类测试用例（不是菜单文案）；两个圈撞名时的补句。

### 本会话（2026-12-08）· 全量探测按 Controller 分组 ✅

- **做法**：冒烟结果按 Controller 拆开，抬头写条数和失败数。有失败的组排前并展开，通过的组默认收起。主流程仍单独一表。
- **测**：`test_logout_probe_skipped_keeps_flow_logged_in` 绿（跳过行带上 controller）。
- **你这边**：刷新工厂页面后再跑一次全量冒烟。

### 本会话（2026-12-08）· 库表论文稿补概念设计 ✅

- **做法**：样例论文 4.6.1 是「点名实体 → 逐条自身属性 → 联系」。工厂在原逻辑/物理稿前加概念设计，实体与逻辑设计同一批，属性去掉外键，基数和外键列来自 E-R 模型。不编图号。`order_review` 中文定为「订单评价」。为防撞名加的「提交某实体」不写进联系句。
- **测**：`test_schema_thesis_export` 13 绿。
- **你这边**：重启后端后，库表论文稿里多一页「概念设计」；全文下载含 4.6.1。

### 本会话（2026-12-08）· 无开题也出了描述和测试用例 ✅

- **做法**：68 个域加零售皮、影院/演艺，每个菜单的用例描述和测试用例都按目录题名生成，不靠成品开题。
- **结果**：主列表冒烟、提交变更、串皮名词、没收拢的花括号，0 处。实体字段里只有图书的 ISBN。
- **圈名**：单菜单仍用「浏览列表 / 查看详情」。流程台对应句是「转至某界面」，不能直接当圈名。

### 本会话（2026-12-08）· 每个菜单的序列图都扫过 ✅

- **做法**：不用成品开题。68 个域用目录题名出图，每个菜单一张序列图，外加 11 张零售皮和影院/演艺两张皮。
- **病**：菜单是「职位浏览 / 资料浏览 / 周边浏览」时，库箭头跟着页面名走，写成「查询职位浏览 / 返回职位浏览列表」。
- **改**：`_visible_noun` 遇到浏览、检索、查阅、大厅、目录、说明，库箭头改回实体名（岗位、交友资料）。已选菜品这种别名仍跟菜单。
- **测**：`test_browse_menu_db_uses_entity_not_page_verb` 绿。再扫一遍，这类列表名 0 处。
- **仍这样**：档案用例的「浏览列表 / 查看详情」是单菜单桶的固定说法。开题模块和菜单对不上时，图只保留两边都有的，再把交付了但开题没写的菜单补上。

### 本会话（2026-12-08）· 皮名词不要串到别的皮 ✅

- **病**：商品模块一律写成「管理农产品」；演艺完成态被状态台盖成「已观影」；票务壳挂「收货地址」；购物车被铸成「查看详情」，没写支付也挂「进行支付」。方木、潮汐只是先看见的两题。
- **改**：用例一级跟档案名（`entities.archive.label`）。`cinemaSkin` 已写好的订单状态，状态台不再覆盖。选座订单壳不挂收货地址。购物车二级是「查看购物车 / 结算下单」；「进行支付」只在开题写了支付，或订单模块上。
- **测**：`test_skin_noun_not_farm_or_cinema_on_other_faces`、`test_fitness_shop_usecase_uses_archive_noun_not_farm`、`test_performance_usecase_has_no_shipping_address`、`test_performance_completed_state_not_overwritten` 绿。
- **你这边**：重启后端后重新出用例图和序列图。

### 本会话（2026-12-08）· 序列图无动作词不补套话 ✅

- **病**：购物车、商品管理、挂号、医生管理、已选菜品、菜品管理后半段是「查看详情 / 提交变更 / 更新状态 / 操作成功」。已选菜品的库箭头还写成购物车。
- **改**：`phases_are_placeholder` 认出这套骨架后，没有页面或控制器上的真动作就不画写路径，停在查询和展示。材料里有动作但没有落点状态时，库箭头用该动作，不再写「更新…状态」。菜单名和实体名互不包含、且菜单不是「浏览/检索」这类页面动作时，图上跟菜单名（已选菜品）。有状态的单（确认收货、通过、受理）照旧。
- **测**：`test_placeholder_write_not_drawn`、`test_schema_sequence` 25 绿；`test_diagram_verbs` 含在同轮 19 绿里。
- **你这边**：重启后端后重新出序列图。已生成的图不会自己变。

### 本会话（2026-12-08）· 用例图 AI 助手勿写成档案 ✅

- **病**：一级「查看AI助手」，include「浏览AI助手列表 / 查看AI助手详情」。老师会说这是在管一条档案，不是在问答。
- **改**：圈名、序列/活动相位、测例步骤都读用例流程台 `usecase_flows.diagram_phrases`（种子 `usecase_flows.json`）。用户端圈名仍是「使用AI助手问答 / 输入问题并发送 / 检索知识条目并生成答复」。序列图把这一句拆开：控制器→库「检索知识条目」，库→控制器「返回知识条目」，控制器→页面「返回答复」。管理端「维护AI知识库 / 新增或编辑… / 保存知识条目」。E-R 表名进词表种子：`sys_ai_knowledge` 知识条目、`sys_ai_message` 问答、`sys_ai_feedback` 满意度。
- **你这边**：重启后端后重新出用例图。已生成的图不会自己变。

### 本会话（2026-12-08）· 商城轮播勿用办事兜底句 ✅

- **站队**：**修工厂**（农产品商城首页第 2–5 帧是「完结单据 / 少跑腿」）。
- **真因**：`DOM-SHOP` 未写 `portalBanners`，凑满 5 帧时用了办事口径 `_DEFAULT_CAPTIONS`。
- **修**：`shop_portal_banners` 按货皮出导语；`_shop_schema` 挂上；收口 `restamp_shop_gov_portal_captions` 把已写出的四句换成商城句。
- **测**：`test_kind_and_eyebrow`、`test_restamp_replaces_gov_carousel_leads` 绿。已对 `gf-20261207-023948` 落盘。
- **全域**：开了轮播的 57 个域里，只有点餐和商城会落到办事四句；其余域本来就有自己的 5 帧。点餐已挂 `food_portal_banners`。凑帧不再把办事句贴到别的域。收口 `restamp_gov_portal_captions` 按本域导语替换，不限商城。
- **你这边**：重启后端后再跑质量摘要；这四句不应再被当成政务串台。

### 本会话（2026-12-08）· 重新验收把已通过清单打回 ✅

- **站队**：**修工厂**（商城探针 `gf-20261207-023948`：清单回退 12 条 + 主路径红 + Java 断 Store）。
- **真因**：验收收口把无单据工作台改名为 `AdminDashboard`，门禁仍找 `TicketDashboard`，`files_ok` 一假，无独立探针的清单项（含「仅退款与退货退款分流」）整批从已通过变未通过。同一轮 lean 重写 binder 仍引用已裁的 `BrowseHistoryStore`。
- **修**：`_has_files` 认改名后的工作台；未挂 `browse_history` 的交易 binder 不再写该 Store；`close_student_pack_before_gates` 在 reseal 后再抹断 Store。
- **测**：`test_gate_files_accept_renamed_workbench`、`test_trade_binder_render_has_no_ticket_or_foreign_yml`、`test_close_reseals_after_prune`、`test_shop_prunes_blind_box_and_exam` 绿。
- **你这边**：再点一次验收（不要为这批回退结束复审重生成）；通过后重打包，ZIP 才与工程同步。

### 本会话（2026-12-07）· 出包水位：禁止薄域（≈90/10）✅

- **口径**（写入 `boss-intent` / `00-factory-core`）：工厂**不能出薄域**；每个可匹配 `DOM-*` 出包约九成给老师初看，约一成学生改；长尾 `tail_*` 同标，薄则加厚或勿挂。
- **parked**：**w**（[`docs/parked-work.md`](docs/parked-work.md)）；口令 `做禁薄域` / `做长尾加厚`。
- **未做**：未本轮清点/加厚 `tail_meta` 各域——立口径，干活另开。

### 本会话（2026-12-07）· `cinemaFace` → `cinemaSkin`（键名对齐「皮」）✅

- **站队**：**修工厂**（老板未起包，直接改键；**不**留旧键读兼容）。
- **意图**：同域双皮 id 叫 Skin，勿与账户「脸」(`accountFace`) 混称。
- **修**：出包/读侧只认 `cinemaSkin`；基线 Seat/门户/档案 + prune 跟读；`zh_lexicon` / `order_extras` / `trade_thicken` / 用例描述跟读。旧 `cinemaFace` 全仓删光。
- **测**：`test_cinema_marketplace` 全绿。
- **未提交**：要提交再说。

### 本会话（2026-12-07）· 皮只走登记表（全域 builder 收口）✅

- **站队**：**修工厂**（方木/超新/潮汐仅回归探针，不另开旁路）。
- **意图**：同壳换皮只加 `kind_label_packs` 族表；禁止 `builders_*` 再写 `kind ==`。
- **修**：医院就诊字段、LIBRARY/EQUIP/ACTIVITY/EVENT、PROPERTY/IT ticket kwargs、MEDIA/BLOG/FORUM 文案键收进 [`kind_label_packs.py`](backend/app/bake/schema/kind_label_packs.py)；四建造器改查表；源码闸 `test_builders_no_product_kind_branches`；扩 `test_kind_label_packs`。
- **测**：闸+皮包测绿；方木/超新/潮汐相关（`test_detail_attr_when` / `test_shop_farm_skin` / `test_demo_covers` / `test_schema_sequence` 潮汐 / `test_domain_skin_leak` / `test_confusion_pairs`）**121 绿**。`test_shop_marketplace::test_student_pack_exposes_shop_name_and_pay` 仍红（骨架已是 `待{{ userLabel }}付款`，字面「待买家付款」旧债，**非本轮引入**）。
- **未提交**：要提交再说。

### 本会话（2026-12-07）· 活动图「这是 AI？」只剩登录 ✅

- **站队**：**修工厂**（材料序列/活动默认席 + 图面清洗；探针农产 `gf-20261102-235812`）。
- **意图**：开了 AI 岛后，论文活动/序列须出「AI 助手问答」主路径，不能拿买家/管理员登录图糊弄。
- **真因**：① `_leaks_code_ident` 把文案里的 `AI` 当英文标识整段抹空 → 活动图业务步全丢，只剩登录序幕；② AI 菜单曾落 `open` 难进默认三席；③ 旧 overrides 可钉纯登录；④ 工作区曾被删。
- **修**：放行图面 `AI`/`FAQ` 等产品短词；`ai_assistant`/`ai_knowledge` 专 kind + 默认席抬分 + usecase_flows；含登录的序列/活动勾选作废回落默认；重建 `data/workspace/gf-20261102-235812` 材料真源。
- **测**：`test_default_selection_includes_ai_assistant_when_on`、`test_sequence_activity_login_selection_falls_back` 绿。
- **你这边**：硬刷新 → 重新打开系统活动图（勿沿用旧三席勾选）；第一张应含「开/进入 AI助手」「提问匹配」等，不是停在「进入首页」。

### 本会话（2026-12-05）· 裁剪收口单一入口（拷完再瘦）✅

- **站队**：**修工厂**（老板：一料一包你不用跟裁剪；「heal 后必 scrub」收口）。
- **工厂**：`close_student_pack_before_gates` = prune + `reseal`（layout heal → import heal → `scrub_pack_surfaces`）；`engine_bake` / `jobs` / `delivery_review` / `student_copy` 改走此入口，禁止宿主自拼 layout+scrub。
- **测**：`test_host_call_sites_use_close_not_raw_layout_scrub` · `test_close_reseals_after_prune` · 账户脸 reseal · `PackPruneFactorySelfGateTests` · `test_student_facing_copy` **绿**。
- **顺带**：基线 `MyFavorites` / `PortalHome.setup` 注释含「开题」触发注记自检 → 改成业务口吻。
- **未提交**：要提交再说。

### 本会话（2026-12-06）· 封面少/重复/不对种子 → 检索+bake_salt ✅

- **站队**：**修工厂**（老板：穷举 Unsplash id 不是路；同题多次 bake 须不同脸）。
- **修**：封面主路径 = 标题检索句 + `bake_salt`（库名）换页；id 池缩回薄兜底；登录图/轮播缓存键也带 salt。
- **测**：`test_demo_covers`（含检索句分化 + salt 换页）绿。
- **操作**：配置 Unsplash Key 后重出包；无 Key 仍走薄兜底/氛围图。

### 本会话（2026-12-06）· 多店商家留言买家导语挡包 ✅

- **站队**：**修工厂**（失败步骤重试过不了：根因在 schema 缺商家留言键 + LLM 错要「买家留言处理」）。
- **根因**：`merchant_ops` 挂 `guestbook`，labels 只有买家键；LLM warn 还要求「买家留言处理」（错产品：商家是向平台反馈）。
- **修**：拆 `guestbookStaff*` / `guestbookAdmin*`；QA 读盘+scrub 内存补键；「买家留言处理」一律噪声；过滤后空 findings 改写 summary。
- **测**：`test_marketplace_guestbook_*`（含原句 warn + 缺键仍滤买家留言处理）**绿**。
- **操作**：**重启工厂后端**后再跑门禁/验收；旧 Python 进程仍会吃旧逻辑。

### 本会话（2026-12-05）· 挡包门禁「查看全文」仍截断 ✅

- **站队**：**修工厂**（运营台复审弹层 · 产品化）。
- **根因**：`desc` 曾 `sample[:8]+…`，弹层只渲 `desc` → 点全文仍截断；纠偏时一度把全路径塞进 `desc`（作坊清单腔，违背产品化）。
- **修**：`desc` **只报件数**；完整路径只在 `detail`；`blocking_gates` 透传 `detail`；弹层按桶列路径。
- **测**：`test_blocking_gates_passes_detail_for_full_text_modal` · `test_lean_gate_summary_counts_full_lists_in_detail` **绿**。
- **注意**：已缓存的 delivery_review 需再跑一轮验收才会带上完整 detail。

### 本会话（2026-12-05）· 生成中绿条文案拧 ✅

- **站队**：**修工厂**（运营台就绪条）。
- **根因**：`generating` 仍带上轮门禁 blocker，且 primary=`generate` 同阶段提示写成「请在下方一键生成」。
- **工厂**：生成中只留等待句 + `progress`；同阶段提示「查看进度与日志」；`p3lean` 门面改「交付包洁净检查」。
- **测**：`test_delivery_readiness_contract` 绿。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· 多维商城门户点分类不进查询 ✅

- **站队**：**修工厂**（方木探针；市面：点侧栏分类 → 列表带该分类筛）。
- **根因**：开 `multi_category` 后浏览 `load()` 只发 `categoryIds`，门户 `?categoryId=` 只写入单值 ref → 请求空筛。首页侧栏扁列表看不出多维属正常。
- **续**：① 清空筛条后回落 `categoryId` →「清空再搜」仍旧筛；② 多选对每个 id `AND EXISTS` → 同维多勾必空。改为只认 `categoryIds`、清时抹 URL；BE 同维 OR / 跨维 AND（三套 Store）。
- **续·演示种子**：健身皮 SKU 14 条（标题带增肌/减脂/塑形/康复+器材词）；多店订单/评价/留言加厚；轴种子 `product` 表兼扫 `seller_note`。
- **续·封面串皮底线**：`item-NN.jpg` 固定路径幂等会沿用他皮图；`demo/.gf-cover-skin` 戳变则强制重刷封面槽（农产→健身必换）。
- **工厂**：`ArchiveBrowse.setup.js`；`appendMultiCategoryFilter`；`shop_retail_niches` fitness；`multi_category_axis_seed_sql`；`demo_covers.materialize_demo_uploads`。
- **测**：`test_multi_category_product_tags` · fitness catalog/workbench · `test_demo_covers`（含换皮重刷）绿。
- **本包**：分类查询 FE/Java 已同步；**新种子+新封面须重出包** 才进当面方木库。
- **坑**：勿整文件回拷基线 setup 盖已 prune 包；测钉 prune 后宿主无 `MaterialChecklistFields`。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· P8 连刷接口堵死其它页 ✅

- **站队**：**修工厂**（运营台控制台：`/runtime` 连刷 + 成片 `slow_sql ~620ms`，MySQL 池被钉）。
- **根因**：`Depends(get_db)` 挂在 SSE / `/runtime` 探活全程 → 连接不还池；监视轮询还带 HTTP probe；lite 轮询拉全表 `/jobs`。
- **工厂**：SSE 短会话后流；`/runtime?probe=` + 监视 `probe=false`；`listJobsPoll(projectId)`；验圈 `verify_round` `to_thread`；账本 P8。
- **测**：`test_factory_perf_ledger` 11 绿。
- **你这边**：热重载/重启后端 + 硬刷运营台后再启停预览，看控制台是否还成片 slow_sql。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· api_style + 工作台 import 顺序 ✅

- **站队**：**修工厂**（农产 POST not supported 探针）。
- **无新逻辑**：只调已有调用顺序——`ensure_workbench_keep` 先于 `heal_missing_frontend_imports`；`api_style` heal 落在原 `api_style.py`，非旁路。
- **根因**：足迹/收藏 FE↔BE 拧；workbench 回补在 import heal 后 → utils 断引用误红。
- **测**：`test_archive_item_detail_pruned_by_face` · `test_api_style` 绿。
- **本包**：BrowseHistory 已 body 化；重启农产 Java 后验足迹 POST。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· 账户脸/无座详情收工厂 + 农产包再缓解 ✅

- **站队**：**修工厂** + **缓解本包**。
- **根因**：`layout_heal` 回拷完整 `accountFace.css` 后，jobs/delivery_review 只跑注记卫生、**不再剪表面**；订单无 `seat_select` 时详情仍留 `seatOn`/`.aid-perf`。
- **工厂**：新 `account_face_prune.py`（CSS+`portalShellNav` 表只留本脸）；`archive_detail_prune` 无座剃选座死分支；`scrub_pack_surfaces` 收口详情/账户脸/注记/依赖/主题；bake/jobs/delivery_review 在 layout heal **之后**必再跑；`p3lean` 增 `account_face` 维。
- **续修**：① `_fe_norm_import_path` 不再把 `echarts/core` 误报成 `fe:components/echarts`；② `accountFaceFromDelivered` **连异域键剃**（无 showcard/reader 映射）；③ 农产盘已 scrub pom/tinycolor + 脸键。
- **测**：详情脸（含无座）· 账户脸经 layout_heal · echarts npm 子路径 绿。
- **本包**：表面三维空；断引用/死依赖已清。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· 用户端观感跟市面（收藏 / 地址）✅

- **站队**：**修工厂**（基线 `MyFavorites` / `Addresses` / `Cart` 结算地址）。
- **收藏**：商城不摆刷新·导出·复制；有 `favShareHint`/`listingCompareHint` 才露清单工具；卡片价、可进详情、时间缩到月日、取消弱化。
- **地址**：结算卡片单选 + 新增弹层；地址簿页卡片管理（去刷新表格腔）。
- **测**：layout contract/inventory · form-controls · sequence 导出字面 · shop favorites shopLabel。
- **未提交**：要提交再说。

### 本会话（2026-12-05）· 农产包只缓解 + 出包加严 ✅

- **站队**：老板令 **只缓解本包**；工厂洞只记账（当班应收共享，未改工厂行为）。
- **本包已擦**：`themes/*` 只留 `shop.css`；详情脸剪 order + 购票须知 Tab/兜底改购买向；AI 可见「DeepSeek/Key」改口语；异域注释（router/AppPolicy 等）。
- **坑（已修）**：手擦把常驻工作台 `TicketDashboard` 当「无 cap」删掉 → Vite 断引用；又用**未裁**基线 Controller 回补 → 缺 `TicketStore` 起不来 → `No static resource api/admin/dashboard`。正确：工作台常驻 + 回补后按盘上已有 Store **剥离**。
- **工厂**：`ensure_workbench_keep_from_baseline` + `_strip_absent_store_refs`；测 `test_prune_restores_missing_workbench_keep`。
- **为何工厂「做了」盘上仍脏**：① 长活工作区被定点回拷基线后**没再跑** `prune`/`scrub_pack_themes`/`p3lean`；② `themes.css` 已瘦但 67 肤文件曾残留；③ 多脸 CSS/死分支仍债。
- **未提交**：要提交再说。

### 本会话（2026-12-01）· 票务详情可维护（简介/须知）✅

- **站队**：**修工厂**（答辩追问：红框 Tab 不可改 → 收可维护）。
- **场次**：`sellerNote`（项目简介）进 cinema `archive_fields`；封面原可传。
- **须知**：`购票须知`/`观演须知`/`观影须知` 种子进 `sys_notice`；`GET /api/notices/by-title`；详情与选座页拉取，labels 兜底；出包 prune glue 已对齐。
- **测**：`CinemaFaceTests` · 演艺种子含须知标题 · `test_archive_item_detail_pruned_by_face` 绿。
- **答辩口径**：简介→场次管理；须知→公告管理；评价→观众评/商家回。
- **已提交**（2026-12-02 拆主题推送）。

### 本会话（2026-12-01）· 收工厂：演艺加厚 + 一场一图进 bake ✅

- **站队**：**修工厂**（潮汐当面急救 → ZIP 同源）。
- **种子**：`_CINEMA_PERF`/`_CINEMA_PERF_MP` → 20 场 + `seller_note` + `/uploads/demo/show-NN.jpg` + 12 单；`ensure_cinema_thicken_sql` 注入 `seller_note` 列。
- **封面**：空封面改 `item-NN`（按 id）；`collect`/`materialize` 落 `item-/show-` 1–32；亲缘闸防农产/办公串票务；游客 teaser 票务域 48。
- **骨架**：`SeatStore.mapShow` 透出 `sellerNote`（baseline + jpa）。
- **测**：`test_demo_covers` 12 · `test_cinema_performance_marketplace_has_shows_orders_seats` 绿（show≥16）。
- **下 ZIP**：重 bake；当面 workspace 补丁不进包。
- **已提交**（2026-12-02 拆主题推送）。

### 本会话（2026-12-01）· 演艺场次页统一海报格 + 封面实图 ✅

- **站队**：**修工厂**（潮汐 `/seats/shows` 探针）。
- **布局**：`SeatShows` 演艺皮去掉 feat+rail 空列；统一 `perf-poster-grid` / `perf-pcard`；分类内已展完则不显示「查看全部」。
- **封面**：`demo_covers` 优先本机图库/Unsplash，失败再氛围图；`force_covers` 可重刷；`DOM-CINEMA` 进 auth/portal 图池。
- **本机预览**：已同步基线到 `gf-20261117-000909` 并重刷 `uploads/demo/cover-NN.jpg`（实拍 JPEG）。
- **测**：`test_demo_covers` · `CinemaFaceTests.test_baseline_seat_pages_wire_face` · `test_layout_contract` 绿。
- **已提交**（2026-12-02 拆主题推送）。

### 本会话（2026-11-30）· 三包演示种子加厚 + 业务图默认 ✅

- **站队**：**修工厂**（方木/超新/潮汐仅探针）。
- **种子**：`_cinema_ticket_demo_sql`（场次 6 + 多态订单/取票码/已售座）；健身皮 SKU 5→10、多店演示单加厚；开场时间改相对 `CURDATE`。
- **业务图**：序列默认按菜单抬 `seat_shows`/`archive` 等主入口，禁登录壳占席；潮汐型 canary 钉含选座。
- **图片**：商品/场次封面本有 `cover-NN`；缺的是首页轮播——`DOM-SHOP`/`FOOD` 开 `portal_banners`；有真图帧时关空图欢迎条；三包库已灌 5 帧 `/portal-banners/*.jpg`。
- **壳色悬停**：主题灌池 note 改「仓储橄榄」主色 等人话，禁 `theme:id:brand`；`test_shell_color_swatches` 钉绿。硬刷新控制台即可。
- **测**：工作台种子 · 序列业务图 · 轮播 · 壳色池相关绿。
- **本机库已灌**：fitgear 10 品/6 单；agri 10/8；tide 6 场/6 单/6 座 + 三包轮播。ZIP 仍须 **重 bake**。
- **已提交**（2026-12-02 拆主题推送）。

### 本会话（2026-12-02）· 商城用例去促销审批假宣称 ✅

- **站队**：**修工厂**（方木商家用例图冒「促销提报/审批」）。
- **修**：`honest_shop_promo_material_text` 收成活动价窗口/活动内容；开题模板与模块图共用；钉 `test_shop_promo_approval_not_on_usecase`。
- **类图**：人工坐标路径禁 `snap_layout_to_slots`，松手坐标钉死只重算折线。
- **已提交**（本批拆主题推送）。

### 本会话（2026-11-27）· 工厂性能账本 P1–P7 一次勾销 ✅

- **站队**：**修工厂**。单机卡 = 请求路径重活，不加机器。
- **真源**：[docs/factory-perf-ledger.md](./docs/factory-perf-ledger.md)
- **已齐**：P1 `/poll` 轻量轮询 · P2 启停 `to_thread` · P3 Jobs 去 N+1 · P4 列表 defer gates · P5 overlaps `load_only` · P6 对账默认 8s/每轮 1 扫 · P7 图 viewer debounce。
- **测**：`test_factory_perf_ledger` + `test_reconcile_scan_budget`。
- **未提交**：要提交再说。

### 本会话（2026-11-27）· 终稿吸收少人工 + 批量重抽 ✅

- **站队**：**修工厂**。目标：换题仍少人手擦三栏/覆盖；**不开**新 DOM/皮。
- **已齐**（extractor **v56** + `ta-drafts-v11`）：
  - 实体/功能壳闸、覆盖主候选、摘录/题名清洗、搜无空态（见前）。
  - **批量重抽**：`POST /api/system/thesis-absorb/reextract-batch`（`mode=outdated|all`）；列表勾选 +「重抽已选」；抽取串行 `_EXTRACT_CONCURRENCY=1`。
  - **覆盖口径**：已齐须域+皮+**可交技术栈形态**都齐；皮盖不住→差皮；栈不支持/未落地（复用 `stack_scan`）→差能力，机器禁假 `covered`。
  - **现厂速查**：打分吃实体线索；主路径原型（交易/单据/预约/进销存）或非内容域正分时剥内容环境音；同分非环境音优先；商品在时压掉资产域「库存管理」旁路；MEDIA/CINEMA 补菜单腔同义（视频/选座/场次）。
  - **状态落点**：LLM 抽厚后 `review→stored`；模型失败保留同步清单（禁清空假待核对）；词干重合在现行规则下不再假亮需重抽。
- **测**：覆盖/技术栈闸相关绿；UI/契约含 batch 钉绿。
- **用法**：默认只抽规则落后；勾选后「重抽已选」；进度看上传条/刷新。
- **已提交拆推**（2026-11-28）：域词表同义 → 吸收机审/批量重抽 → 控制台 UI → 本交接。

### 本会话（2026-11-26）· 力大砖飞收口（终稿 OCR / 开工台 / Swagger / 资产台缓存） ✅

- **站队**：**修工厂**。
- **已齐**：
  - 终稿：OCR 90s 预算早退；同步超时降级纯文字；轮询 light + 单条续跑/墙钟超时；禁止抽取中误标要点偏少。
  - 开工台：布局/控件闸改 `loadGates` 不挡首屏。
  - Swagger：tags 挂在各 `APIRouter`（项目子模块 + 资产台），去掉 OpenAPI 事后改写。
  - 资产台：`asset_desk_cache`（缓存/筛/域下拉）；`error_copy`/`cap_cards` 已迁；字典/状态话术 API 用共享筛。
- **余**：其余资产台服务仍可迁 `_cache`；`*_thicken` `_hit`、双端 `zh_copy` 仍勿混本单。
- **测**：openapi tags / asset_desk_cache / ops_home / thesis async 契约绿。
- **未提交**：要提交再说。

### 本会话（2026-11-26）· 控制台全文案去教人腔 + 终稿后台抽取 ✅

- **站队**：**修工厂**（两人用 · 自然产品句；全 `frontend/src` 可见句扫一遍）。
- **已齐**：等待/就绪条/匹配/生成/质检/终稿/帮助/空态等去掉「你可以先 / 可离开本页 / 勿重复点 / 不会当成…」教人腔；门禁改短述（待匹配确认 / 待生成工程）。终稿落盘后台抽取 + 轮询恢复。契约扩禁词。
- **测**：wait / newhire / delivery_readiness / thesis UI / product_form 相关绿。
- **未提交**：要提交再说。

### 本会话（2026-11-26）· fragments 委托收口（vote 死正文清掉）✅

- **站队**：**修工厂**（capability-home：`sql/fragments` 只转发，正文在 `features/*`）。
- **已齐**：46 个与 features 重叠的 `ensure_*` 改薄委托；清掉委托后死 DDL/列（含 `_VOTE_*` / `VOTE_*_COLUMNS` 等 66 块）；`fragments` ~3956→1821 行；`test_grade_scores` 改从 `features.exam` 读种子；契约钉「fragments 无 vote 死正文 + I-10 列注入」。
- **测**：`test_logic_dedupe_contract` + soft_fail/grade/order_extras/er_labels/loyalty **48 绿**。
- **仍勿合**：资产台 CRUD 薄基类；`system_*` 同构；`*_thicken` 的 `_hit`；双端 `zh_copy`。共享列/`TICKET_*`/`ensure_shared_*` 仍住 fragments（未搬家）。
- **未提交**：与本批去重一并；要提交再说。

### 本会话（2026-11-26）· 工厂控制台去重（多套收一处） ✅

- **站队**：**修工厂**（控制台 FE 共用；不揉资产台同构服务、不动双端 `thesis_table_html`/`zh_copy`）。
- **已齐**：`diagramExport.js` ← 7 个 `*DiagramViewer`；`toastApiError`/`apiErrorMessage` 消接口双弹；`UploadJobPanel` + `uploadJobUi.js`；终稿 `copyMaterialText`。
- **测**：`test_console_product_form_contract` 11 绿（含 diagram/upload/toast 契约）。
- **未做**：资产台 CRUD 薄基类；未提交。

### 本会话（2026-11-26）· 后端论文图小工具去重 ✅

- **站队**：**修工厂**（bake schema；资产台 API/服务同构仍不揉）。
- **已齐**：`diagram_svg_util.py`（`svg_esc`/`fmt1`/`read_json_dict`/`text_w_cjk`）← sequence/architecture/activity/class/modules/er/usecases/测例/用例描述；`er_svg` 去掉重复 `_svg_wrap`。
- **测**：`test_diagram_svg_util` + sequence/architecture/modules/usecases 对口绿。
- **仍勿合**：资产台 `system_*`/`services/*` 同构；`features/*_thicken` 的 `_hit`；双端 `zh_copy`。

### 本会话（2026-11-26）· 用例端名跟材料 ✅

- **站队**：**修工厂**（材料写了用户/主办方商家/平台管理员就别皮盖成观众/商家）。
- **已齐**：`apply_material_identity_role_labels`（身份段盖 roles）；`shop_merchant` 别名优先「主办方商家」；用例描述 `_cinema_role_polish` 不再把「用户→观众」。
- **测**：`test_cinema_marketplace` + `test_schema_usecase_descriptions` 对口绿（70 含邻测）。
- **用法**：该题重匹配 / 重 bake 后用例图三端应跟开题身份段；未提交。

### 本会话（2026-11-26）· 论文表校模板三线+轻网格 ✅

- **站队**：**修工厂**（论文材料导出默认样式，不碰学生包业务 UI）。
- **已齐**：共用 `thesis_table_html.py` / `thesisTableHtml.js`；物理设计 HTML、用例描述/测例复制 Word、工厂预览均顶/表头下/底粗线 + 行间·竖向细线；禁 `border="1"`。
- **测**：`test_thesis_table_html` + `test_schema_thesis_export` 对口绿。
- **用法**：刷新前后端 → 各表材料「复制」贴 Word 看线型。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· Redis 软双显（防假宣称） ✅

- **站队**：**修工厂**（未做 Session bake；只防老师抓「材料写了 Redis、包里没有」）。
- **已齐**：`UNDELIVERED_STACK_HINTS` 点名 Redis → 匹配黄条；`SOFT_OVERREACH` → 「本期不做」；匹配提示禁 README/论文假宣称。ASCII 软超壳另扫正文承诺域（技术路线也能命中）。
- **测**：`test_stack_scan` + `test_form_first_residual` 对口绿。
- **parked s**：软双显已齐；全量 `addons.redis` 仍见 [`docs/redis-delivery.md`](./docs/redis-delivery.md)。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 可贴材料换行 + 数字字母贴边（全域） ✅

- **站队**：**修工厂**。
- **已齐**：`<p>` 换行（禁软回车）；`zh_copy.squeeze_*` 收口——库表论文稿 / 用例描述 / 测例 / 用例说明段 / 图题 / 序列工作流程；前端 `writeMaterialClipboard` 覆盖复制 Word 出口。
- **测**：`test_zh_copy` + `test_schema_usecase_descriptions` 对口绿。
- **用法**：刷新前后端 → 各材料「复制/下载」再贴。
- **未提交**：与本批一并；要提交再说。

### 本会话（2026-11-26）· 波次 F3 字典/菜单具名 ✅

- **站队**：**修工厂**（资产台加厚，**不烤 68 包**）。
- **已齐**：单据域 `ticket_priority` 具名；`DOM-CARRENT`/`DOM-HOTEL` `refund_type`；菜单 always_on×68 具名；`_domain_rows` 具名盖 `*`（不再整表替换）；两侧栏「扫 68 域」。
- **测**：`test_dict_values` + `test_menu_matrix` **19 绿**。
- **用法**：重启后端 → 字典台/菜单矩阵「导入」→「扫 68 域」应零待补。
- **余**：#13 功能名台另令；波次 F 已齐。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 波次 F2 状态话术具名 ✅

- **站队**：**修工厂**（资产台加厚，**不烤 68 包**）。
- **已齐**：有 order/ticket/reservation 的域全具名（专名口吻 + 缺码从 `*` 抄齐）；`status_copy.catalog_domain_gaps`；侧栏「扫 68 域」。无状态机内容域不记缺口。
- **测**：`test_status_copy` **11 绿**。
- **用法**：重启后端 → 状态话术「导入初始话术」→「扫 68 域」应零待补。
- **余**：F3 字典/菜单矩阵；#13 另令。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 波次 F·68 域加厚首刀 ✅

- **站队**：**修工厂**（资产台加厚，**不烤 68 包**）。
- **已齐**：测试账号种子 68×三端具名（昵称跟域角色）+ `catalog_domain_gaps` + 侧栏「扫 68 域」；动作词补 `DOM-SHOP` order；`diagram_verbs.catalog_domain_gaps`。
- **测**：`test_demo_accounts` / `test_diagram_verbs` 对口绿。
- **用法**：重启后端 → 测试账号「导入种子」→「扫 68 域」应零待补。
- **余**：F2 状态话术具名再厚、F3 字典/菜单矩阵；#13 另令。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 资产台 UX 统一（待补 `-` / 顶栏）✅

- **站队**：**修工厂**（全台共享，不单擦用例流程页）。
- **已齐**：`gapStatDisplay`——未检查显示 `-`，检查后才 `0/n`；词表进门不再预扫出 416；`AssetDeskActions` 统一检查/导入/登记；用例流程文案与占位符去演艺专域腔。
- **未提交**：与 #14 同批；要提交再说。

### 本会话（2026-11-26）· #14 用例描述流程台五段齐 ✅

- **站队**：**修工厂**（清双真源；68 域菜单全收）。
- **已齐**：`factory_usecase_flow` + 种子 + 启动迁入；`_flow_spec` 只读台；侧栏「用例流程」；域专菜单 8 kind 不再落 `open`；`catalog_domain_gaps` 扫 68 域。
- **测**：`test_usecase_flows` + `test_schema_usecase_descriptions` **17 绿**。
- **用法**：重启后端后侧栏导入种子；点「扫 68 域」应零待补。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 用例描述演艺/影院分叉 + 潮汐勾选 ✅

- **站队**：**修工厂**（潮汐探针）+ 本包 Overrides 锁 4 条。
- **为何没分叉**：`seat_shows` 落成 `open`（优先级 20）被购物车挤掉；`cart`/`orders` 模板写死「商品/发货」，**不读 `cinemaSkin`**。壳/词表已分 performance≠cinema，用例描述表未接。
- **已齐**：`usecase_descriptions` 认 `seat_shows`；按 `cinemaSkin` 分叉选座/购物车/订单/评价文案与角色皮；潮汐 Overrides 勾选登录+选座+场次+订单核销。
- **测**：`test_schema_usecase_descriptions` **10 绿**。
- **用法**：重启后端后打开用例描述表；应见观众选座 / 主办方场次·核销，无「确认、发货」。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 模块图开题差账弱提醒（施工清单）✅

- **站队**：**修工厂**（开题已定死只能补交付；图仍不画假功能）。
- **已齐**：`modules.py` 对齐时收集 `delivery_gap.dropped` / `padded`；图弹层 + 材料卡 `banner warn` +  pill「开题差账」；**不挡导出**。
- **测**：`test_schema_modules` 含 `test_delivery_gap_lists_dropped_opening_modules`（全文件绿）。
- **用法**：打开功能模块图（必要时「重新加载」刷缓存）看未进图清单 → 补匹配/能力 → 重 bake。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· 用例图材料路径重名 + 潮汐 Overrides ✅

- **站队**：**修工厂**（潮汐仅探针）+ 本包 Overrides 角色短签缓解。
- **红因**：材料路径早退未 `_dedupe_level1`；支付一级并名「管理购物车/订单」却画两圈；裸「用户模块」收成「查看用户」。
- **已齐**：材料路径补 dedupe；用户侧裸用户→个人资料；一级重名 + 用户侧禁「查看用户」闸；潮汐 Overrides 角色短签（观众/平台管理员/主办方）并 force 刷缓存。
- **测**：`test_schema_usecases` **15 绿**（含潮汐型开题回归）。
- **用法**：刷新用例图页；后端若未热重载，重启后再重拉以免旧进程写坏缓存。
- **追加**：微调 Tab「参与者」只拉 `actor=user` → 只显示 1 个；`OverridesTab.loadUsecaseRows` 已改按 `actors` 全量拉。刷新微调页应见 3 行参与者。
- **追加**：论文图拖条默认被 `.diagram-chrome{flex:1}` 撑出大空白；改为按内容增高 + `useDiagramFrameResize` ResizeObserver/延时贴条。刷新用例图弹层，拖条应在「复制描述」下方一点。
- **未提交**：本批；要提交再说。

### 本会话（2026-11-26）· features 近义去重 + #13 立项 ✅

- **站队**：**修工厂**（潮汐清单双条仅探针）。
- **已齐**：`feature_names.py` 折叠 5 组近义；order_extras / trade_thicken / message_template / follow_thicken 接线；`test_feature_names` 绿。
- **立项**：资产台 **#13 功能名台**（波次 E）；口令 `做功能名台` / `做资产台 #13`——有空再做五段台，今天不迁库。
- **未提交**：本批 + 工作区其它债；要提交拆主题。

### 本会话（2026-11-25）· 论文图动词接线收口（豆包未完）✅

- **站队**：**修工厂**（补启动迁入 + 传参/空缓存回退；不改几何大算法）。
- **已齐**：`main.py` 挂 `diagram_verbs.migrate_seed_if_empty` / bootstrap；`_rows_or_seed` 空缓存回退种子（对齐 titles）；`material_phases`/`flow_gap` 正确吃 `menu_key`+`menu_label`；序列拼句与 gaps 扫描对齐；关键路径吞异常改 warning 日志。
- **测**：`test_diagram_verbs` + `test_schema_sequence` + `test_schema_activity` **57 绿**。
- **未提交**：豆包整包图几何/verbs 仍在工作区；`backend/` 下大量临时目录**禁止**进库。提交时拆主题。
- **余**：用例描述 `_flow_spec` → **#14 已齐**；ER「关联」兜底待定；要提交再说。

### 本会话（2026-11-23）· 潮汐质检红 + 诊断编排 D0 ✅

- **站队**：**修工厂**（潮汐仅探针）+ 诊断编排**只立文档**。
- **红因**：`p3q` 管理员场次导语串主办方；`p3lean` 详情 `contentOn`/`aid-content` + `theme_missing:cinema-teal`；外加工程已变更。
- **已齐**：演艺皮角色导语分键 + 详情裁剪 + cinema-teal 测；诊断编排 **D0+D1**（第 6 步短卡 `deliveryDiagnosis.js` / `DeliveryReviewPane`；深浅色吃 `--banner-*`/`--surface`/`--teal`；样稿可切深色）。
- **测**：`test_delivery_diagnosis_contract` + workbench/cinema/pack_prune/qa 相关绿。
- **用法**：潮汐重 bake 或验收 heal → 验收重打包；控制台第 6 步看新诊断卡。
- **余**：`做诊断编排 D2`（生成页轻条 + A 档）。

### 本会话（2026-11-24）· 编号合同 D1～D3 开工收口 ✅

- **站队**：**修工厂**（全做，非只文档）。
- **D2 吸收**：`factory_thesis_absorb.public_id`=`gf-ta-…`；列表/详情 `#N`；API 路由兼吃 int/`gf-ta-…`；旧行列表补发。
- **D1 签发家**：`BizCodeIssuer.java`；TicketApprove / Order / Slot / DigitalGoods 三栈接线；禁 nanoTime/Random 散落。
- **D3**：`test_biz_code_issuer_contract` + `test_id_scheme_ta_public_id`（9 绿）；`test_thesis_absorb*` 回归绿。
- **用法**：重启后端走 ALTER；刷新终稿吸收页。
- **口令**：`做编号合同`（维护）。

### 本会话（2026-11-24）· 编号合同重排 + 产品差口 ✅

- 文档差口表与 `#N`/`gf-ta` 裁定；已并入上条开工。

### 本会话（2026-11-21）· 架构文档刷新 ✅

- **站队**：**修工厂**（文档对齐现状，无代码行为变更）。
- **已齐**：[`ARCHITECTURE.md`](./ARCHITECTURE.md) + [`architecture.html`](./architecture.html) 同步开工台/资产台侧栏、`system_*` 聚合、`factory_*`、类图 model/layout/svg、layout/form_controls 工作区闸、`Job.gate_report`。
- **§6 再修**：补 `project_overrides` / `error_code`；ZIP 改为 `<id>-<slug>.zip`；overlays 真目录名；`samples/` + cache 分桶；ER 图补齐全部 `factory_*` 资产台表（键列）。
- **未动**：六步 Job / 门禁键列表本身仍准，未改 bake。

### 本会话（2026-11-23）· 词表皮维贯通 COMMENT/出图 ✅

- **站队**：**修工厂**（一列多名进 `factory_zh_lexicon` domain×skin；学生只见汉字）。
- **已齐**：种子 `DOM-CINEMA`×`performance`（`hall_note`/`owner_username`）；`lexicon_skin_for_bake` + `column_zh_map`；bake COMMENT 带 skin；E-R 出图跟词表；侧栏下拉露出 performance；labels 名词仅皮行未迁入时兜底。
- **测**：`test_zh_lexicon` + er/sequence/modules 相关绿。
- **用法**：重启后端走 `migrate_seed_if_empty` 追加皮行；重 bake / 强刷论文图。

### 本会话（2026-11-23）· 论文图内容校准（共享机制，潮汐仅探针）✅

- **站队**：**修工厂**（多图内容漂移；禁止只擦包/绑题名）。
- **已齐**：身份枚举勿吞「××后台」；概念图按菜单无 addresses 藏地址；序列按 `userHomePath` primary；E-R 列中文已并入上条词表皮维。
- **用法**：强刷 diagram_cache；架构仍诚实无 Redis（parked s）。

### 本会话（2026-11-23）· 资产台 #11 论文图题 ✅

- **站队**：**修工厂**（`diagram_kind × domain` → 图题；几何仍 **m**）。
- **已齐**：`factory_diagram_title` + 种子（含 modules）+ API/侧栏「论文图题」+ bake `diagramTitleTemplates`；类图/序列/活动/架构/模块出图读模板；`test_diagram_titles`。
- **台账**：parked **q** 波次 D 收口。
- **用法**：侧栏导入种子 → 可改具名域模板 → 重 bake 看图题。

### 本会话（2026-11-23）· 终稿吸收切块按行号 + 裸题注 v45 ✅

- **站队**：**修工厂**（力固：下一题注按表号序指回更早行 → 评论表空切；`所\s*示` 折行丢表号；裸 `4.n` 缺「表」）。
- **口径**：引导词不对不挡；**下文仍像字段表**才收裸题注。
- **已齐**：`EXTRACTOR_VERSION=45`；`_next_caption_line_index`；裸题注 + `_field_table_ahead`；力固 PDF **18/18**、`discussnongchanpin` 进 SQL。
- **测**：`test_thesis_absorb*` **77 绿**。
- **用法**：重启升版重抽力固/小羽。

### 本会话（2026-11-23）· 终稿吸收 goods/good 假漏挖 v44 ✅

- **站队**：**修工厂**（同 PDF 同写法：枚举 `goods`、正式题注截成 `good` → 双题注空块假黄；不是图）。
- **已齐**：`EXTRACTOR_VERSION=44`；同表号/同中文 + 英文近形并一张，留更长名；小羽 PDF 回归无「座位表未切列」。
- **测**：`test_thesis_absorb*` **75 绿**。
- **用法**：重启升版重抽小羽。

### 本会话（2026-11-23）· 终稿吸收库表↔模块对账 v43 ✅

- **站队**：**修工厂**（挖 SQL 不孤岛：表/实体/模块确定性挂名；禁止 LLM 猜对应、禁止对不上就删）。
- **已齐**：`EXTRACTOR_VERSION=43`；`table_module_cross_warnings` / `apply_table_module_cross_check`；同步抽取 + schema `table_labels` + LLM 定稿后重算；告警「表有模块无 / 模块有表无」。
- **测**：`test_thesis_absorb` + `test_thesis_absorb_schema` **74 绿**。
- **用法**：重启升版重抽；黄条只提示对不上，不改三栏/不改 DDL。

### 本会话（2026-11-23）· 终稿吸收库表形态加固 v42 ✅

- **站队**：**修工厂**（换材料别完犊子：表头/中文类型/制表符/括号题注/行首变体；**PDF 一格一行**；枚举题注粘连/如表折行）。
- **已齐**：`EXTRACTOR_VERSION=42`；属性名·字段名称；整型/字符型/varchar2/number；TSV；`表（en）`；无序号行；PRI/Y/N/NOT NULL；续表并块；`_mine_cell_stream`；枚举 `\s*` + `如\s*表`。
- **三篇探针（L1 正文）**：力固 CREATE=15；冠清=12；小羽=16；同源闸绿（各余 0～1 条漏挖告警）。
- **用法**：重启升版重抽；仍不覆盖「纯图字段表/无英文表名」。

### 本会话（2026-11-23）· 终稿吸收库表 L1 正文主矿 v41 ✅

- **站队**：**修工厂**（字段一直在正文里，先前押 plumber=没找到；不改 bake）。
- **已齐**：`EXTRACTOR_VERSION=41`；并入 v42。
- **用法**：见上条。

### 本会话（2026-11-23）· 终稿吸收库表章→schema.sql 落库 v40 ✅

- **站队**：**修工厂**（成品论文吃干抹净：物理/逻辑库表收成可核对 DDL；不改 bake 出包）。
- **已齐**：`EXTRACTOR_VERSION=40`；落库列 + 详情预览；并入 v41。
- **用法**：见上条。

### 本会话（2026-11-23）· 终稿吸收禁岗名剥壳 / 假首页管理 v39 ✅

- **站队**：**修工厂**（冠清「仓库管理」、力固「首页管理」= 假菜单；禁止只擦当面 ZIP）。
- **已齐**：`EXTRACTOR_VERSION=39`；`管理(?!员)` 采矿；交叉禁「××管理←××管理员」；空壳加「首页管理」；提示词 `ta-drafts-v6`；`test_thesis_absorb` 钉死。
- **用法**：重启后端 → 升版重抽三题；力固「关于我们管理/系统简介管理」若仅在 P3 出现、P1 未点名，按册仍不主矿反写（非本刀假阳性）。

### 本会话（2026-11-22）· 终稿吸收无模型也有角色 v38 ✅

- **站队**：**修工厂**（角色可空却实体有管理员/用户 = 假空；UI「无模型」常驻文案误导）。
- **已齐**：`EXTRACTOR_VERSION=38`；`contract_roles_from_proposal` 无模型/LLM 空角色时回填端名；详情露出 `absorb_used_llm` / skip；文案按是否用上模型切换。
- **用法**：运行环境确认 Key +「终稿吸收三栏」开 → 重启 → 升版重抽。

### 本会话（2026-11-22）· 终稿吸收跟合同不跟措辞 v37 ✅

- **站队**：**修工厂**（LLM 主读写法，正则只形态钳子）。
- **已齐**：并入 v38。
- **用法**：见上条。

### 本会话（2026-11-22）· 终稿吸收写法多变 v36 ✅

- **站队**：**修工厂**（形态闸：××管理；拒 UML/口语残片）。
- **已齐**：并入 v37。
- **用法**：见上条。

### 本会话（2026-11-22）· 终稿吸收忠于原文 v35 ✅

- **站队**：**修工厂**（提到 + 交叉验证有实义才进栏）。
- **已齐**：并入 v36。
- **用法**：见上条。

### 本会话（2026-11-22）· 终稿吸收抽取钳子 v34 ✅

- **站队**：**修工厂**（题注实体漏并、角色假红）。
- **已齐**：并入 v35；「系统管理」一律掐。
- **用法**：见上条。

### 本会话（2026-11-22）· 终稿吸收 LLM 主抽三栏+覆盖 ✅

- **站队**：**修工厂**（正则主抽证伪；章节温度裁证据 + LLM 封装；人改兜底）。
- **已齐**：`EXTRACTOR_VERSION=30`；`agents_thesis_absorb`；阶段 `thesis_absorb_drafts`（Llm 页可关）；无 Key/关阶段 → 实体仅表题注、角色功能空、覆盖待判断；覆盖模型预选可改；`test_thesis_absorb` **48** 绿。
- **用法**：配 Key、开「终稿吸收三栏」→ 重启后端 → 打开旧条升版重抽。

### 本会话（2026-11-22）· 库表实体与角色可同名 ✅

- **站队**：**修工厂**（用户表/厂商表既是角色也是实体，禁止互剔）。
- **已齐**：v29 并存；见上条 v30 起三栏改 LLM。
- **用法**：见上条。

### 本会话（2026-11-22）· 实体跟数据库章采全 ✅

- **站队**：**修工厂**（实体=库表，要采全，不是掐功能名）。
- **已齐**：v27 采矿 + v29 角色并存；旧功能词干草稿让位 `entity_hints`；上限 24。
- **用法**：见上条 v29。

### 本会话（2026-11-22）· 实体栏禁掐管理词干 ✅

- **站队**：**修工厂**（§3.2：库表优先，禁止掐「××管理」充数）。
- **已齐**：后续见上条 v27；勿再掐功能词干充实体。

### 本会话（2026-11-22）· 测试步骤误进「不做」✅

- **站队**：**修工厂**（P3 测试是验货，不是「不做」）。
- **根因**：开题 `summarize_proposal` 的 `out_scope` 泄进终稿吸收；测试桶 `_lines_to_features` 收步骤句再标范围外。
- **已齐**：`EXTRACTOR_VERSION=22`；测试只抽能力名交叉告警；`out_scope` 仅绪论明确否定；册 §3.0a/§3.0b 已对齐。
- **用法**：重启后端后打开旧记录会因升版自动整抽；也可点「重新抽取」。

### 本会话（2026-11-22）· 终稿吸收接口加速 ✅

- **站队**：**修工厂**（`/system/thesis-absorb*` 变慢，不擦当面包）。
- **根因**：`figure_libs_ready` / `ocr_libs_ready` 真 import RapidOCR（冷启动约 1～2s）；列表逐行重测；PDF 抽图开多次；抽表无门控；整抽堵事件循环。
- **已齐**：`find_spec` + 就绪缓存；OCR 引擎单例；PyMuPDF 一次打开；无表题注跳过 pdfplumber；抽取 `asyncio.to_thread`；`test_thesis_absorb` **41** 绿（随后升至 42）。

### 本会话（2026-11-22）· 论文吸收 §3 抽取重写 ✅

- **站队**：**修工厂**（按 [`docs/thesis-absorb.md`](./docs/thesis-absorb.md) §3 重写，禁止再叠旧启发式）。
- **版本**：`EXTRACTOR_VERSION=21`；P1 设计主矿 / P2 需求定角色 / P3 仅佐证；各端「其中包含」全量按形态收（不写死业务名）。
- **图侧交叉**：`thesis_absorb_figures` 对「功能结构/用例图」题注页跑 RapidOCR；标签与文字清单 §3.0b 对账（只告警不脑补进主清单）；`rapidocr-onnxruntime` 已入 requirements。
- **已齐**：分桶重写；API `figure_extract_ready`；`test_thesis_absorb` **41** 绿（含就绪检查不加载 OCR）。
- **冠清探针**：角色四人；功能约 17 条四端并集；OCR 可读结构图模块标签并出交叉告警。
- **坑**：PDF 词中换行须 `_collapse_ws`；勿写死题名；结构图是嵌图必须 OCR；树叶「增加/删除」要滤。

### 本会话（2026-11-21）· 论文吸收产品落地 ✅

- **站队**：**修工厂**（§8.7 P1～P11 文字路径一次交齐，非 MVP）。
- **真源**：[`docs/thesis-absorb.md`](./docs/thesis-absorb.md)；parked **u** → 产品已齐。
- **已齐**：表 `factory_thesis_absorb`；API `/system/thesis-absorb*`；侧栏「终稿吸收」；喂助手稿/覆盖/两刀/重叠；Help。
- **纪律**：不出包、上传不硬匹配；迭代可回退；`EXTRACTOR_VERSION` bump 才允许同哈希结果变。
- **续**：§3 抽取与图侧见上条（2026-11-22）。

### 本会话（2026-11-21）· 资产台 #9 测试账号 ✅

- **站队**：**修工厂**（演示账号卡收口）。
- **已有**：`factory_demo_account` + 种子 + `apply_demo_accounts_to_schema`。
- **补齐**：API/侧栏「测试账号」、lifespan、bake、`test_demo_accounts`、surface、帮助。
- **口径**：跨域三端默认；具名域可盖；与 #3 剧本角色对齐；演示密码非运营密钥。
- **台账**：parked **q** → A+B+C+#4+#5+#7+#8+#9；下一口令 `做资产台 #11`。

### 本会话（2026-11-21）· 资产台 #8 表关系叙事 ✅

- **站队**：**修工厂**（表边人话收口）。
- **已有**：`factory_er_edge_copy` + 种子 + `apply_er_edge_copy_to_schema`。
- **补齐**：API/侧栏「表关系叙事」、lifespan、bake、`test_er_edge_copy`、surface、帮助。
- **口径**：服务论文库设旁注；≠ 结构对账 / 几何排版（parked **m**）。
- **台账**：parked **q** → A+B+C+#4+#5+#7+#8；下一口令曾为 `做资产台 #9`（已收）。

### 本会话（2026-11-21）· 资产台 #7 规则参数 ✅

- **站队**：**修工厂**（业务规则参数收口）。
- **已有**：`factory_rule_param` + 种子 + `apply_rule_params_to_schema`。
- **补齐**：API/侧栏「规则参数」、lifespan、bake（建 schema + 收束）、`test_rule_params`、surface、帮助。
- **口径**：具名域盖 `*`；落点键仅补缺不覆盖扫词/加厚。
- **台账**：parked **q** → A+B+C+#4+#5+#7；下一口令曾为 `做资产台 #8`（已收）。

### 本会话（2026-11-21）· 资产台 #5 菜单矩阵 ✅

- **站队**：**修工厂**（岗位×菜单矩阵收口）。
- **已有**：`factory_menu_matrix` + 种子 + `apply_menu_matrix_to_schema`。
- **补齐**：API/侧栏「菜单矩阵」、lifespan 迁入、bake 收束 `apply_menu_matrix_to_spec`、`test_menu_matrix`、surface、帮助。
- **口径**：常驻或绑能力；只补缺不删已有；不另起 RBAC（≠ X-ORG）。
- **台账**：parked **q** → A+B+C+#4+#5；下一口令曾为 `做资产台 #7`（已收）。

### 本会话（2026-11-21）· 控件语义 ZIP 投影 ✅

- **站队**：**修工厂**（工厂台不变 → bake 投影学生腔）。
- **落点**：`fieldWidgetRules.js`（`labelHasAny` / `labelIsAny`）；删 `widgetHints.json`；`schema.fieldWidgetRules`。
- **闸**：`test_widget_hints` 钉台匹配 ↔ 投影等价；出包仍写投影。
- **错误码**：`error-messages.json` 已是学生腔，仅擦 Java「bake」注释。

### 本会话（2026-11-21）· 资产台 #4 控件语义 ✅

- **站队**：**修工厂**（控件语义台收口）。
- **已有**：`factory_widget_hint` + bake 投影 `fieldWidgetRules.js` + JS/Python 同轴。
- **补齐**：侧栏路由/API 接线、`test_widget_hints`、surface、帮助「控件语义」。
- **台账**：parked **q** → A+B+C+#4；下一口令曾为 `做资产台 #5`（已收）。

### 本会话（2026-11-21）· 资产台 #6 错误码中文 ✅（波次 C 收口）

- **站队**：**修工厂**（错误码中文台收口）。
- **已有**：`factory_error_copy` + 侧栏 + bake `error-messages.json` / `schema.errorCopy` + Java `ErrorMessages`。
- **补齐**：`test_error_copy`（含骨架 FALLBACK↔种子对账）+ surface 合同 + 帮助「错误码中文」。
- **台账**：波次 **A+B+C 已齐**。

### 本会话（2026-11-21）· 资产台 #12 能力说明 ✅

- **站队**：**修工厂**（能力说明卡）。
- **五段**：`factory_cap_card` → 种子 JSON 只追加 → `addons` README bits 改读台 → 侧栏「能力说明」→ `test_cap_cards`。
- **口径**：开则注入 FAQ；关则宣称针不得残留；菜单入口字段对账。

### 本会话（2026-11-21）· 资产台 #10 开关建议 ✅

- **站队**：**修工厂**（开关建议台收口）。
- **已有**：`factory_addon_suggest` + `stack_scan`/`匹配确认`建议卡 + API/种子。
- **补齐**：侧栏页 `AddonSuggest.vue`（此前路由悬空）+ `test_addon_suggest` + surface 合同 + 帮助「开关建议」。
- **口径**：扫词命中可预填推荐，须人工确认；不改开题、不默认瞎开。

### 本会话（2026-11-20）· 资产台 #3 演示剧本 ✅

- **站队**：**修工厂**（演示剧本台）。
- **五段**：`factory_demo_script` → 种子 JSON 只追加迁入 → bake `schema.demoScript` → 侧栏「演示剧本」Stripe 页 → `test_demo_scripts` + surface 合同。
- **种子**：68 域 default 剧本外置 `asset_seeds/demo_scripts.json`；服务无硬编码 `put("DOM-…")`。
- **迁入**：#1/#2/#3 migrate 统一 `source=migrated`、按 DB 已有键只追加。
- **台账**：parked **q** → 波次 A+B 已齐。

### 本会话（2026-11-19）· 资产台 #1/#2 全族种子补全 ✅

- **站队**：**修工厂**（状态话术 / 字典台）。
- **#1**：68 域扫缺口后种子扩全——`*` ticket/reservation 众数 + 各 DOM 分歧覆盖；order 具名（SHOP 履约口径 + FOOD/CINEMA/HOTEL/CARRENT）；`test_all_domains_zero_status_gaps` 绿。软皮不另开状态机。
- **#2**：`refund_type` 扩到交易三域；`ticket_priority` 仍 `*`。分类软皮仍在 `shop_retail_niches`。

### 本会话（2026-11-19）· 词表建议稿 + 资产台波次 A（#1+#2）✅

- **站队**：**修工厂**。
- **片1**：待补确定性建议（stem 组合 + 同表类推）→ gaps 带 `suggested_zh`；一键填；`suggest-drafts`（`source=draft` 不进 bake COMMENT）。测 `test_zh_lexicon` 14 绿。
- **片2a**：`factory_status_copy` + 侧栏「状态话术」+ bake `schema.statusCopy` 盖 `entities.*.states`。测 `test_status_copy` 绿。
- **片2b**：`factory_dict_values` + 侧栏「字典台」+ bake `schema.dicts`。测 `test_dict_values` 绿。
- **台账**：parked **q** → 波次 A 已齐；下一口令 `做资产台 #3`。

### 本会话（2026-11-19）· 三单审计口径 + park s/t 结单后再做

- **站队**：只报告；假支付不记红；Redis/分区 **结单后再做**（parked **s/t**）。
- **三包**：方木/超新/潮汐主路径齐；超新活动=content 脸已有；表数三包同档警告。
- **修工厂（顺手）**：`catalog.py` ACTIVITY←社团题误改 CLUB 已收窄；canary 绿。
- **park**：**s** Redis、**t** 演艺分区 → **结单后再做**（本期材料勿假宣称；刀不开）。

### 本会话（2026-11-18）· 选座取消回弹 + 倒计时未释放 ✅

- **站队**：**修工厂**（`SeatMap.vue`）。
- **真因**：①旧占座回包在取消后写回 `picked`；②`applyMap` 仅在有 `mine` 时同步，超时后本地勾选不消；③超时只 `load()` 未强制空占座。
- **修**：`holdSeq` 丢弃过期回包；`picked` 始终跟服务端 `mine`；到点 `expireHoldLocal` 清空并 `hold seats:[]`。

### 本会话（2026-11-19）· 座位属性刷子 + 卖品删除 ✅

- **站队**：**修工厂**。
- **A**：座位属性改为先选类型再刷座位（同类型再点擦回普通）。
- **C**：`DELETE /api/seats/snacks/{id}` + 管理端删除钮（确认后删）。
- **测**：`test_seat_attr_brush_and_snack_delete` 绿；包 `gf-20261117-000909` 已同步。

### 本会话（2026-11-19）· 影院/演艺屏蔽商城物流钮 ✅

- **站队**：**修工厂**。
- **修**：管理端多主办方也不出「运输中/已签收」；改地址/物流节点/收货核销/骑手对影院关闭；后端 `transit`/`sign`/`addShipNode` 在 `SeatStore` 开启时拒绝。
- **测**：`CinemaMarketplaceUiTests::test_orders_admin_cinema_skips_marketplace_logistics` 绿。
- **包**：`gf-20261117-000909` 已同步（OrderStore 从 ZIP 恢复后打补丁，勿整文件覆盖包名）。

### 本会话（2026-11-19）· 影院订单：付款文案 / 小票门槛 / 手续费仅管理端 ✅

- **站队**：**修工厂**。
- **修**：多主办方 `pending=待付款`、`confirmed=待取票`；用户端小票非 pending；退票手续费登记仅 admin；选座成功提示区分需付款。
- **包**：`gf-20261117-000909` 已同步（含 `appDelivered` 态名）。

### 本会话（2026-11-19）· 选座取消回弹 / 超时未释放 ✅

- **站队**：**修工厂**。
- **真因**：`holdNow` 在 `applyingMap` 时直接丢弃同步，取消后的空 hold 发不出，旧 `mine` 又写回；超时 `applyMap` 仍按 mine 勾选。
- **修**：占座冲突改重试；过期/强制清用 `forceClear`；后端过期占座不当 `mine`。

### 本会话（2026-11-18）· 登录返回首页进场次（游客）✅

- **站队**：**修工厂**。
- **真因**：`userHomePath=/seats/shows` 不在游客白名单，且 `/api/seats/shows` 强制登录 → 登录页「返回首页」踢回登录。
- **修**：`isPortalPublicPath` 收场次列表/档案详情；`portalBrandHomePath` 跟 `userHomePath`；场次列表 API 免登录（选座仍登录）。

### 定稿记住 · DOM-CINEMA 演艺皮（`cinemaSkin=performance`）

对标大麦结构，**不要**再发明「热卖色块头图 / 猜分类图标 / 货架腔」：

| 面 | 定稿 |
|---|---|
| 头图 | 布局 `PortalCarousel` = 管理端广告位为真源；bake 预置写入 `sys_banner`；库空才垫 `portalBanners` |
| 分类 | `/api/categories` 管理端定；纯文字条；含「全部」>8 单行横滑 |
| 场次 | 按分类分栏；栏内按 `soldCount` 排；切换叫「场次 / 周视图」 |
| 导航 | 场次列表→详情→选座（影院皮仍可列表直达座位图） |
| 详情 | 事实行不重复；Tab：项目详情 / 购票须知 / 观演须知 |
| 选座 | 舞台 + 排×列；选中/CTA 跟 `--portal-brand` |
| 壳色 | 工厂不写死浅蓝；本题浅蓝只擦包 |

探针包：`gf-20261117-000909`。测：`test_cinema_marketplace`。

### 本会话（2026-11-18）· 演艺皮对标大麦收口 + 轻抛光 ✅

- **站队**：**修工厂** + 擦 `gf-20261117-000909` 同构。
- **结构**：见上「定稿记住」。
- **测**：`test_cinema_marketplace` 绿。
- **续**：演示前配广告位/封面、充余额、走选座出票。

### 本会话（2026-11-17）· 演艺皮大麦货架+详情（工厂结构 / 包色浅蓝）✅

- **站队**：**修工厂**（结构）+ **只擦包**色（`gf-20261117-000909` `shellColors` + 包内 `cinema.css`）；工厂主题色不动。
- **已做**：`SeatShows` 演艺皮 = 分类 + 分栏；详情三 Tab；影院皮仍列表直达座位图。
- **测**：`test_cinema_marketplace` + `test_cinema_c15` 绿。

### 本会话（2026-11-17）· 选座勿套商城详情（擦包+工厂）✅

- **站队**：**修工厂** + 擦 `gf-20261117-000909`。
- **真因**：`order_lines` 让 `ArchiveItemDetail` / 门户进商城加购页（数量+加入购物车+库存）。
- **修**：`seat_select` 优先 → 详情 CTA「选座」进座位图；余座文案；门户/列表点场次直达座位图；不进商城详情。
- **测**：`test_cinema_c15`。

### 本会话（2026-11-17）· 选座答辩单入口（擦包+工厂）✅

- **站队**：**修工厂** + 擦 `gf-20261117-000909`。
- **口径**：用户端只挂「场次选座」；摘掉并挂的 archive「浏览场次/场次目录」；管理端场次管理保留。点名购物车仍可留，导语改主路径优先。
- **测**：`test_cinema_c15` / `test_cinema_marketplace`。

### 本会话（2026-11-17）· SeatShows 海报叠字（擦包+工厂同构）✅

- **站队**：**修工厂** + 擦 `gf-20261117-000909`。
- **真因**：海报 `width`+`padding` 无 `border-box`，溢出压住场次文案（mock 有全局 border-box，基线没有）。
- **修**：`show-poster` + `box-sizing:border-box` + `minmax(0,1fr)`；包内 `SeatShows`/`SeatMap` 已同构。

### 本会话（2026-11-17）· CINEMA 卖品 QA 假阳性挡包 ✅

- **站队**：**修工厂**（`agents_qa`；非擦包）。
- **真因**：包内 `tradeThicken.cinemaSnack=true` + seed 含 `cinema_snack`，LLM 却只看 island `capabilities`/entity/menu → warn 挡包。
- **修**：QA 载荷补 `tradeThicken`/`tradeThickenOn`/`seedHasCinemaSnack`；落点齐时滤「卖品假功能/无实体菜单」类 finding。
- **测**：`test_qa_factory_drift` 卖品滤噪段。
- **续**：重 bake 探针题即可。

### 本会话（2026-11-17）· 演艺/影院双皮接线（按 mock）✅

- **站队**：**修工厂**（`DOM-CINEMA` 同域双皮；扫词开演艺皮，默认影院皮）。
- **已做**：`cinema_product_kind` → `cinemaSkin`（schema + labels）；`_cinema_schema` 双皮文案/角色/档案字段；演艺种子（单场馆/多主办方）；基线 `SeatShows`/`SeatMap` 按 mock（海报卡 + 舞台/银幕 + 底部确认条）；mock 标已接线。
- **测**：`pytest tests/test_cinema_marketplace.py` **19 passed**（含 CinemaFace）。
- **口径**：演艺平台 ≠ 电影院；共用选座壳。
- **未做**：真 bake 探针出包（等人起包）；parked **r** 全域产品脸仍立账未开工。

### 本会话（2026-11-17）· 演艺/影院双皮 mock + park r

- **站队**：**修工厂方向**（示意 mock；接线见上条）。
- **已做**：mock 演艺皮默认 + 影院皮切换；parked **r**「全域学先进产品脸」。

### 本会话（2026-11-17）· 影院禁物流叙事（多店订单态）

- **站队**：**修工厂**（`MyOrders`/`Cart`/`OrdersAdmin` 共享壳；影院不套商城发货/收货/退货物流）。
- **已做**：多店影院订单态跟 schema；关确认收货/改地址/退货物流/质保；空态去选座；评价占位观演体验；购物车禁配送窗/拼团。
- **测**：`test_cinema_marketplace` 源码合同。

### 本会话（2026-11-17）· 多店登录/注册去「买家商家」硬编码

- **站队**：**修工厂**（基线跟 `roleLabel`；影院多店不再穿帮商城腔）。
- **已做**：`Login.vue` / `Register.vue` 多店副文案与账号类型用 user/subadmin 角色名；门户收藏导语跟档案名/`seat_select`。
- **测**：`test_cinema_marketplace`（含 login_register）+ shop marketplace **绿**。

### 本会话（2026-11-17）· CINEMA 演出审核文案 + 电子票对齐

- **站队**：**修工厂**（演出审核复用多店 `pending_review`，不另开 `publishReview`）。
- **已做**：多店影院 labels（`archiveReviewTitle=演出审核` 等）；`ArchiveAdmin` 审核弹窗跟 labels；材料点「电子票」→`pickupCodeLabel=电子票码`；`opening_align` 补演出/商品审核与电子票；地图口径更新。
- **纪律**：Redis 不做。
- **测**：`pytest tests/test_cinema_marketplace.py` + shop marketplace 相关 **绿**。
- **未做**：真 bake 出包（等人起包）。

### 本会话（2026-11-17）· CINEMA 点名购物车（seatSelectKeepCart）

- **站队**：**修工厂**（材料点名「购物车」不得被 seat_select 静默摘掉）。
- **已做**：`scan_cart_named` → 保留 cart 菜单 + `seatSelectKeepCart`；路由不剥 `/cart`；结算自动占空座 + 取票码；Cart 柜台取票无物流地址；`opening_align` 购物车须有菜单；地图口径更新。
- **纪律**：未点名仍摘车；仍不挂地址簿；Redis 不做。
- **测**：`pytest tests/test_cinema_marketplace.py`（含 CartNamed）。

### 本会话（2026-11-17）· CINEMA 多主办方（shopMarketplace）

- **站队**：**修工厂**（复用 SHOP `shopMarketplace`，不平行第二旗）。
- **已做**：扫词（主办方/演出审核等）+ `_cinema_schema` 三端；仅旗开 SQL/双主办方种子；SeatStore 主办方名 + `assertCanManageShow`；SeatShows 展示 `shopName`；资料字段「主办方名称」；地图/domains 改扫词开；多店场次 `softDelete`；MyBatis SeatMapper 场次列改回 `author/isbn`；超时文案待取票口径；`test_cinema_marketplace` **绿**。
- **纪律**：默认单场馆；关旗无多店残留；壳仍 storefront（点名购物车除外）。
- **测**：`pytest tests/test_cinema_marketplace.py`；SHOP 多店扫词/schema 回归未伤。
- **未做**：真 bake 探针题出包（等人起包）。

### 本会话（2026-11-16）· 学生可见文案口径（本域角色 · 修复全域）

- **站队**：**修工厂**（规则口径；非擦包）。
- **修**：`student-copy` 本域本端口吻 + **范围明示全域**（禁只修 SHOP/当面包）；资产台 §1.2 / parked **q** 同钉「口吻按域 ≠ 机制按域」；已 sync Trae。
- **提交**：本批主题 1。

### 本会话（2026-11-16）· 工厂可维护资产台（方向册 + parked q）

- **站队**：**修工厂**（只立册，不改 bake/UI）。
- **写**：[`docs/factory-asset-catalogs.md`](./docs/factory-asset-catalogs.md)——词表同构十二选项；#1～#3 细案；与 m/j/p/e 划界。
- **park**：碎另案 **q**；`docs/README.md` 已挂索引。
- **口令**：`做资产台` / `做资产台 #n`。
- **未改代码** · **提交**：本批主题 2 · **续**：工厂落地见上表优先 2。

### 本会话（2026-11-16）· 工厂词表维护（COMMENT）+ Stripe 结构 + 主题色

- **站队**：**修工厂**（列名英文；中文进 `factory_zh_lexicon` → bake `COMMENT`；全域全皮可维护）。
- **已有**：表/API/迁入 er_zh 一种子；bake `annotate_sql_comments`；图一保存回写 schema.sql COMMENT；侧栏「词表维护」。
- **2026-11-16**：去掉 `zh_lexicon._SHELL_COLUMN_SEED`，履约/售后壳列并入 `er_zh._COMMON_COL_ZH`；迁入补缺走全量种子。
- **本轮**：§3.5 Stripe；`ZhLexicon` R1～R7；顶栏**主题色**色板（港湾/潮汐/晴空/竹青/朱砂/岩灰，`localStorage` + Naive 主色联动）。
- **你这边**：硬刷新 → 顶栏色点切换；「词表维护」看抽屉锁定/中性占位；旧包需重 bake 才带 COMMENT。
- **提交**：本批主题 3 · **未做完**：待补消缺（上表优先 1）；不做 ❓+LLM 悬停。

### 本会话（2026-11-15）· 类图中文与多分类中间表

- **站队**：**修工厂**（共有：`StockNotify` 无中文；`product_category` 拆段撞成「健身用品分类」与 Category 双框）。
- **修**：`er_zh` 补 `stock_notify`/`product_category`；sample 藏 `product_category`（全量仍画「多分类关联」）。
- **测**：`test_schema_classes` **27 绿**。方木类图 cache 已清。
- **提交**：随本批「论文图材料」主题。硬刷新 → 类图 force/重开。

### 本会话（2026-11-15）· 方木交付审计（只报告）

- **对象**：`gf-20261026-233153` · `DOM-SHOP` · 方木健身用品电商。
- **结论**：**部分有**（主交易链齐；支付文案像真支付宝/微信；表 23 张超舒适区；类图项已跟修；`menus.subadmin` 空靠 `staffPackMenus`）。
- **旧题回归**：`test_audit_group_canaries` **1 红**（`DOM-ACTIVITY` 被匹配成 `DOM-CLUB`）——厂级，非本单独有。
- **未做浏览器扫**。

### 本会话（2026-11-15）· 类图模板画法（边不挂列名）

- **站队**：**修工厂**（论文模板只定画法：线上不写 FK 列名；类框 `Pascal (中文)`；结构仍跟 `schema.sql` + Store，不抄模板里的 Coupon/Seller 清单）。
- **修**：`class_box_title` + `_scrub_class_edge_labels`；SVG / Draw.io / Mermaid 同源；`via` 仅留结构对账。
- **测**：`test_schema_classes` **26 绿**（含边 label 全空 + 标题中文括号）。
- **提交**：`203b268d`。农产 `gf-20261102-235812` sample 类图 cache 已清。
- **你这边**：硬刷新 → 系统类图 force/重开再导出；旧 drawio（带 `publisher_username` 的）作废。

### 本会话（2026-11-15）· 失败码漏挂入库

- **站队**：**修工厂**（`BAKE_LAYOUT` / `BAKE_FORM_CONTROLS` 分类已接线、对照表未入库）。
- **修**：补进 `CODES`/`LABELS`/`FIX_LOCUS` + `docs/bake-fail-analysis.md`（顺带补文档缺的 `BAKE_FILE_LOCK`）；测钉「stem/gate 映射 ⊆ CODES」。
- **测**：`test_bake_fail_classify`。
- **未 commit**。

### 本会话（2026-11-15）· 等待态产品化满分（I2）

- **站队**：**修工厂**（验收/启停/论文对账长任务中间态；短加载统一 `ContentLoading`）。
- **修**：`LongOpWait` + `longOpSession`；`DeliveryReviewPane` 阶段提示与刷新可恢复；Runtime / 论文对账挂同件；Help/Projects/Jobs 短加载。
- **测**：`test_console_wait_state_contract`；成熟度册 I2 ✅。
- **提交**：本批主题「等待态 I2」。

### 本会话（2026-11-15）· 对账「去处理」定位到手调行

- **站队**：**修工厂**（跳转不只到图分组，还带 focus_query / focus_index）。
- **根因（查空）**：①「缺槽位「db」」把结构词当检索，表里无此行；②`opts[index]` 用的是标题排序后的下拉，不是 `sequences[N]`；③图题带「序列图」对手调短标题对不上。
- **修**：跳过槽位/结构检索词；图筛按出图顺序；短标题；筛空则回退并提示。
- **测**：`test_parse_finding_focus_and_enrich_nav_locate_field` 绿。
- **提交**：本批主题「手调/对账 UX」。硬刷新后再点「去处理」。

### 本会话（2026-11-15）· 类图禁 User↔Product 塌缩「关联/收藏」

- **站队**：**修工厂**（不盯死「关联」「收藏」字面：E-R M:N 塌缩 + 菱形动词进了类图）。
- **修**：`infer_relations(collapse_links=False)` 专供类图；边 `via` 只留结构、**线上文案空**（模板画法，见上节）；E-R 总图仍塌中间表。
- **测**：`test_class_keeps_favorite_link_table_no_user_product_collapse` + ER collapse；后并入 `203b268d`。
- **你这边**：重开类图 / force 出图即可。

### 本会话（2026-11-15）· 换主题色 theme_missing 误报异域肤

- **现象**：`p3lean`「异域行业肤 1：theme_missing:shop-lime」——改生鲜青绿/壳色后，盘上仍是上一档瘦身 CSS。
- **修工厂**：`scrub_pack_themes` 找不到本题块时从骨架 `themes/*` 回补再裁；闸文案拆成「本题行业肤缺失」vs「异域行业肤」。
- **测**：`test_pack_themes_rehydrate_when_switching_after_scrub`（整组 `pack_themes`）。
- **未 commit**。重 bake / 再跑门禁即可。

### 本会话（2026-11-15）· 手调区检索扩到各材料表

- **站队**：**修工厂**（搜索/筛选不应只挂功能模块图）。
- **修**：`OverridesTab` 各长表统一「搜索位置 / 原词 / 手调」；序列/活动按图、用例按类型、测例按用例、菜单按类型；切换分组清筛选。
- **提交**：本批主题「手调/对账 UX」。硬刷新 → 出包微调各左侧分组可见工具条。

### 本会话（2026-11-15）· 序列图 → 工作流程文案（进组件）

- **站队**：**修工厂**（任意选题：本张序列消息逐步改写为编号流程；不套示例范文、不发明图外步骤）。
- **修**：`sequence_workflow.py`；`sequence_model`/`load_sequence_model` 挂 `diagram.workflow`；控制台 `SequenceDiagramViewer` 当前图下展示 +「复制工作流程」。
- **测**：`test_workflow_*` + `test_exactly_three` **3 绿**（整文件未全跑）。
- **未 commit**。
- **你这边**：硬刷新 → 打开系统序列图，切图看工作流程区；可贴论文。

### 本会话（2026-11-15）· 序列图主链路默认选题 + 确认收货

- **站队**：**修工厂**（跨域：默认三席不再单占纯登录；交易/单据优先；`my_orders` 默认确认收货；去「数据保存成功」套话）。
- **修**：`sequence.default_sequence_selection`；`_KIND_WRITE_PHASES`/`BROWSE`；通用「保存」让位业务相位。农产 `overrides.sequence.selected_ids` 清空以吃默认。
- **测**：`test_schema_sequence` **17 绿**。农产默认：购物车 / 我的订单(确认收货) / 订单管理(发货)。
- **未 commit**。
- **你这边**：硬刷新 → 序列图 force/重开；若仍旧勾选可清空微调里的序列勾选。

### 本会话（2026-11-15）· 类图论文示例再精简

- **站队**：**修工厂**（仍在「论文示例（精简方法）」签：藏壳表、属性截断、方法去 Spring 噪音/按表语义筛）。
- **修**：`class_model.apply_class_display_mode(sample)` 藏 auth/login/banner 等；属性业务优先最多 8；方法最多 4；`order_line` 不挂整单 Store。
- **测**：`test_schema_classes` **25 绿**。农产 sample ≈14 类。
- **未 commit**。核对稿：`gf-20261102-235812-类图-论文示例精简.drawio`。
- **你这边**：类图保持「论文示例」签 → force/重开再导出。

### 本会话（2026-11-15）· 类图跟实包、禁上帝 Store 串台

- **站队**：**修工厂**（论文类图乱：属性被 Loyalty/Archive 行映射盖掉，方法蹭错表；不以参考图加券/店铺）。
- **修**：`class_code` 按 Store 主表归属收口索引 + 亲和度绑方法；**属性以 schema.sql 为准**；跳过跨域噪音方法；sample 方法前缀优先（`addItem`/`placeOrder`）。
- **测**：`test_schema_classes` **24 绿**（含 `test_java_bind_keeps_sql_attrs_and_blocks_god_store`）。农产包抽查：User/Category/Order 属性干净，Category→Controller CRUD，订单/购物车→OrderStore。
- **未 commit**。
- **你这边**：硬刷新后打开系统类图（已清 `gf-20261102-235812` 类图 cache）；若仍旧图可对账 force。

### 本会话（2026-11-15）· 近义匹配、架构文档与控制台原型收尾

- **匹配**：目录支持 `synonyms` 近义簇，同簇命中计 1 锚分；LLM 目录摘要展示锚与近义写法。补「办公用品劳保用品申领」真题写法，避免 S-05 落入 `DOM-GENERIC`。
- **架构文档**：`ARCHITECTURE.md` 与 `architecture.html` 同步论文图 SVG / Mermaid / Draw.io 导出与 `rubric`、壳色色点池、`p3layout` / `p3controls`，并修正放大提示文案。
- **原型**：`prototype/` 对齐现行开工台、项目列表、失败分析与详情阶段轨；失败样本四类筛选组合生效，仍为静态 mock。
- **测**：`test_sample_proposal_match.py`、`test_deep_skin_s.py`、`test_oa_apply_p.py` **48 通过，541 子用例通过**；pytest cache 有 Windows `WinError 5` 权限警告，不影响结果。原型 `node --check`、浏览器筛选 / 阶段门槛验收、`git diff --check` 通过。

### 本会话（2026-11-15）· 真红四处（评审子集）

- **修工厂**：基线抹 `OrdersAdmin`/`ReservationsAdmin` 工厂注记（禁 `bake` 词）；`PortalHome` mall-hero 自限高消 `abs_in_stretch_slot`；博客加厚不再硬塞 `userPublish`（投稿仍扫词）；足迹/收藏/留言 SQL 预算改走 `evaluate_table_budget` + 足迹增量 1 表。  
- **测**：`test_pack_prune` 基线注记、`test_layout_contract`、`test_ux_scan` 足迹预算、`test_user_publish_content`、`test_c08_capability_islands_gated` / `test_c04_blog_skin`、favorites/guestbook SQL **绿**。  
- **未 commit**。

### 本会话（2026-11-15）· 行业肤出包必须剪

- **现象**：李锐莹包 `themes.css` 仍全厂 `@import` + `themes/*` 六十多套（工厂配色库穿帮）。  
- **修工厂**：`pack_themes.scrub_pack_themes` 按 `spec.theme` 只留本题（如 `shop-lime`→`themes/shop.css` 单块）；`p3lean.foreign_themes` 红则禁 ZIP；`engine_bake` 在 layout_heal 后再裁一次。  
- **测**：`test_pack_prune -k pack_themes` 绿。  
- **未 commit**（`pack_themes.py` 仍 `??`）。  
- **你这边**：重启后端后**重 bake** 才吃到；手边旧目录不会自动变瘦。骨架 `skeletons/.../themes.css` 全库是真源，故意不砍。

### 本会话（2026-11-15）· Overrides P0 验收红（手调类图去簇回写）

- **站队**：**修工厂**（代码已推 `47369246`/`b1dc4cbc`，但 P0 验收未绿 → 完工不成立）。  
- **根因**：bake 预热 `load_class_model` 对手调重叠框内存去簇后**回写** `islands/class_layout.json`，盖掉白名单 restore；非重叠坐标本可保留。  
- **已做**：去簇只留内存、仅「首次自动排版」落盘；钉 `test_unclump_does_not_rewrite_hand_layout_on_disk`；台账 [`pack-overrides.md`](./docs/pack-overrides.md) / 本节与下节「未 commit / 测绿」对齐。  
- **测**：`test_unclump_*` 2 绿；`test_rebake_keeps_module_labels_and_class_layout` **1 绿**（约 3min；先前 FileNotFound 为并发脏盘假红）。  
- **未 commit**（等人令）。

### 本会话（2026-11-15）· 壳色色点池 P0～P3

- **修工厂**：按 [`docs/shell-color-swatch-pool.md`](./docs/shell-color-swatch-pool.md) 接线——`shell_color_swatches.py` 静态池（themes 灌入+稳色）；catalog 暴露；微调色块选 theme + 可折叠自配主色/点缀 + 小预览；`shell_face`/`shell_colors_for_pack` 叠自配；换皮/reset **钉死清空自配**；脏主色/对比硬拦，互撞软提示。  
- **示意跟色**：catalog `theme_shell_previews` 与 themes CSS 同源；微调区**只留一处生效线框**（去掉问号线框、自配条第二预览、行业色下拉）。  
- **口径**：行业=底皮；自配=可选盖主色/点缀（不是第三套色）；已自配时色块标「底皮」、示意文案写清覆盖关系。  
- **测**：`test_shell_color_swatches` + `test_shell_face` **19 绿**。  
- **未 commit**。  
- **你这边**：硬刷新控制台；自配紫+米时示意跟自配，海蓝只作底皮锚点。

### 上一段（2026-11-15）· 农产改生鲜青绿 + 侧栏乱码

- **探针**：李锐莹包 **`shop-lime`**；侧栏 UTF-8 已修；marketplace 侧栏已接。  
- **未 commit**。

### 本会话（2026-11-14）· 序列/活动去模板腔

- **修工厂**：`_KIND_WRITE_PHASES` 覆盖主链路常见 kind（cart/review/orders/tickets/archive/content/profile/users/category/lookup/coupons/browse_history/week_calendar/deadline/archive_logs/blind_pools/group_campaigns/delivery_slots/price_spans/permits/line_specs/lost_clues/consigns/open…）；缺表走 `_phases_from_flow_spec`；禁「选择{菜单}」容器套话；活动图同源。  
- **测**：`test_schema_sequence` 15 绿；`test_diagram_rubric` + `test_agents_thesis_diagrams` 17 绿。  
- **未 commit**。  
- **你这边**：重启后端 + 打开序列/活动（或对账 force）吃新文案。  
- **余（非本片）**：私信 usecase 勿与资料页合并（超新 dm+profile）。

### 上一段（2026-11-14）· 论文材料生成纠偏 + 对账不吃旧缓存

- **修工厂**：有 `staff_posts` 时按岗 pack 校验（空 subadmin 不误杀）；评价序列勿吃 OrderController；购物车↔订单拆桶；`product←order_line` 改关联；对账 `pack_*` **force**；评价订单文案规则闸不依赖 menus。  
- **探针**：健身电商 force 后确定性须改 **0**。  
- **测**：`test_agents_thesis_diagrams` + `test_diagram_rubric` 17 绿。  
- **未 commit**。  
- **你这边**：**重启工厂后端**再点对账；材料卡旧图可重开/重 bake。

### 上一段（2026-11-14）· 学生端 API 清单对准实包

- **修工厂**：`api_inventory` 不再按 `api_style` 藏变体；清单 = 工作区 Controller 实有 Mapping；`flow_api` 路径 need 改精确匹配；产物页/帮助文案标明「源码清单，非 Swagger」。  
- **测**：`test_api_inventory` + `test_api_style` 绿（含基线条数对账）。  
- **未 commit**（与论文图等同批未推）。  
- **余**：不改运行时 OpenAPI；真要 Swagger 联调仍走「运行」页后端。

### 上一段（2026-11-14）· 论文图同源导出 + M3 rubric 闸

- **修工厂**：三档导出（Draw.io / Mermaid / SVG）同源；`diagram_rubric.py` 挂 `rubric_gate`，下载红则 400；几何债仍延期（parked **m**）。  
- **测**：`test_diagram_rubric` + `test_diagram_export_*` 22 绿。  
- **未 commit**。  
- **余**：M4 LLM 对账（可选）；厂内几何刀另开。

### 上一段（2026-11-14）· 手调归论文材料

- **修工厂**：出包「手调文字」从轨旁工具迁回论文材料；八张材料卡齐挂并锚 Overrides 分组；工具只留日志。  
- **测**：`test_console_product_form_contract` + `test_delivery_stages_contract` 绿。  
- **未 commit**。

### 上一段（2026-11-14）· 出包门禁按 Job 落库

- **修工厂**：`jobs.gate_report` 存当次质量门禁表（rows/checklist，瘦身无 detail 巨文）；列表只带 `has_gate_report`；`GET /jobs/{id}/gate-report` + 任务队列「门禁」弹层查历史。  
- **测**：`test_gate_report` 5 绿。  
- **未 commit**（与阶段轨等同批未推）。

### 上一段（2026-11-14）· 阶段轨按毕设顺序

- **修工厂**：主轨六步；质检交付压短（删产物墙；失败场景合并阻断卡，门禁全文进弹层不抹错）。  
- **测**：`test_delivery_stages_contract` + product-form / workbench 契约。  
- **未 commit**。

### 上一段（2026-11-12）· 出包身份/死依赖/README 假表（探针 gf-20261102-235812）

- **修工厂**：`pack_deps` 瘦身（关 AI 裁 spring-ai / lombok / validation / tinycolor）+ `p3lean` 扩库名一致、单启动类、README 假表；骨架 README 改为按本包 schema 填 SQL 示例。  
- **取证**：工厂工作区库名/包名一致；学生目录 `agri-mall-app` 双包 `agri_mall`+`agri_produce_mall` 为下载后改名残留，非 bake 产物。  
- **测**：`test_pack_deps` + `test_pack_prune` lean/commission 对口。  
- **未 commit**；旧 ZIP 须 **重 bake** 才干净。

### 上一段（2026-11-09）· 新人入职上手 CX～S3

- **修工厂**：主路径文案（清洗文案 / 你可以先 / 需要改程序）；launcher `N` 环境检查；README 拉仓开工；开工台/项目空态；MatchTab 核对清单；就绪条 `recoveryHint`。  
- **测**：`test_console_newhire_copy_contract` + readiness/workbench 契约。  
- **§3.1**：下载/门禁判定未改；仅呈现与引导。  
- **未 commit**。

### 上一段（2026-11-07）· 同阶段双 primary 收口

- **修工厂**：就绪条在匹配/生成/质检（非下载）同阶段改为「请在下方…」文案，不放同义主钮；下载仍只在质检强调；生成页「去质检」改 secondary。  
- **测**：readiness + product-form。  
- **未 commit**。

### 上一段 · 整厂产品形态验收通过

- W1～W15 + §2.4.1 过；侧栏「连接与用量」。

### 上一段（同日）· 波次 9 全局收（禅道品类）

- 全局扁平面板、密侧栏、条带 stats；Projects/Jobs 工具条+托盘。

### 上一段（同日）· 波次 9 开工（V1+V3）

- 开工台主区 + 详情壳 + Artifacts 去同级 panel 头；`.surface-*` 铺底。

### 上一段（同日）· 波次 9 手册

- 表面册 + 成熟度 §2.5 / 波次 9 落档；UI 待令后已开工。

### 上一段（同日）· 波次 8 整厂产品形态

- **修工厂**：W1～W15 按 §2.4.1 收呈现；详情垫刀保留。  
- **§3.1**：未改下载/门禁/复审判定。  
- **测**：`test_console_product_form_contract` + stages/workbench/readiness。  
- **关闭**：清单已勾；走查仍建议 `整厂产品形态验收`。

**接棒三步**

1. 读本表「当前待做」波次 + 册对应 §4 完成定义（勿通读全仓）；必读册 **§3.1**。  
2. **修工厂** `frontend/src`（波次 2+）或 git 合入（波次 0）；禁止只擦学生 ZIP。  
3. 波次勾选关闭后改本表状态，再等人令 commit；收工按 §3.1 写三条自检。

**实现铁律（极重要 · 全书波次适用）**

1. **只改已有实现**：先搜现成家（`applyDeliveryReviewPanel` / `canDownload` / 复审 API / OpsHome 队列等），能改原路径就改原路径。  
2. **禁止第二套逻辑**：同一职责一条因果链；UI 重组 = 搬接与显隐，不双写状态、不平行判定。  
3. **改前改后业务逻辑不变**：下载/阻断/验收/重打包条件与 API 语义保持原样；只改编排与呈现。  
4. **要改逻辑 → 先问作者再动手**：判定/条件/API 语义/状态机不得不改时，停手提问，取得同意后再写代码；禁止先改再汇报。  

违反任一条 = 本波未完成。细则：[`docs/product-form-maturity.md`](./docs/product-form-maturity.md) **§3.1**。

**禁止插队**：未关 0～2c 前不做视觉换肤 / 多租户 / 新域 thicken。  
**波次 0 代码堆（2026-11-06 已推 main）**

1. `47369246` 出包微调：bake islands + Overrides 元库重放  
2. `979b7a5e` 控制台写后乐观更新与超时  
3. `b1dc4cbc` 控制台 Overrides Tab  
4. `853f50a2` 产品化成熟度 / 执行波次 / §3.1  

校验闭环批 1～4、FAQ 专皮等更早已在主线。余下：作者勾 §7 定位 → 关波次 0 → `做产品化 A`。

### 本会话（2026-11-06）· 全做收尾（O2～O4 / E2 / L1 / M1；D1 未关）

- **A O2**：后端下载/复审 API 文案「验收/重打包」；前端匹配兼容旧词。  
- **B O3/O4**：boss-intent / 00-factory-core 标准名 + `sync-ide-rules`；delivery-audit / maturity 活表文首。  
- **C E2**：地图 §0「版本或放弃」表。  
- **D**：D2/D5 按现有门禁与对齐机制勾部分齐；**D1（parked m）不假关**。  
- **E**：FailAnalysis→Help 码表；发版检查 M1/D1 抽检项。  
- **F C1**：台账格仍在，须人填数字。  
- **测**：readiness / schema_modules / write_after 48 绿。未 commit。

### 本会话（2026-11-06）· 波次 2d / P9 陌生人走查（助手伪装新手）

- **环境**：`http://127.0.0.1:5300/` + API `:8000`。
- **开场 blocker（已热修）**：控制台白屏，`useProjectDetail.js` 误写 `queue Promise` → 改为 `void Promise`；否则无法进任何页。
- **成功路径**：开工台「可下未发」→ `超新农产品` → 顶栏就绪「可下载 / 下载 ZIP」→ 收到 `agri-produce-mall-app.zip`（主路径约 2 次有效点击）。
- **阻断路径**：图书借阅单 → 「暂不可下载 ZIP」+ 门禁未过列表 + 主按钮「去质检交付重打包」→ 落到质检交付工作台（同屏）。
- **残留（不挡 P9 关）**：后端 `download_blocked_reason` 仍含「验圈/合卷」旧词；UI 主按钮已是「重打包」。O2 可再洗 MSG。
- **结论**：**P9 通过**；波次 2d 关。未宣称材料债/O3 已齐。

### 本会话（2026-11-06）· 波次 3～6 关闭（作者口令：3、4、5、6按顺序）

- **波次 3**：MatchTab 高级折叠；OpsHome「门禁失败/可下未发」；Projects 行内收敛 + undelivered；`glossary.md`；DeliveryReviewPane/Help/opsShared 标准名（验收/重打包/未通过清单/审计检查表）。O3/O4 顺延。  
- **波次 4**：C1 人工介入率台账（见下）；C2 [`docs/release-checklist.md`](./docs/release-checklist.md)。  
- **波次 5（诚实）**：README 对外三态；匹配无 SSR；题名映射「文档≠产品」；答辩 PPT 无前端 mock。**未宣称** D1/D2/D5/E2 已齐。  
- **波次 6**：`SystemInfo.preview_*` + 开工台 N/M；README「最多 3 路」；P8 就绪条唯一 primary。  
- **2d(P9)**：按作者点名跳过，待 `产品化走查`。  
- **§3.1**：只改已有路径；无第二套下载/复审判定；逻辑未改。  
- **测**：跑控制台契约 + canary 门禁（本会话收工）。  
- **未 commit**（等人令）。

### 人工介入率台账（C1 · 30 天滚动）

> 填法：每开一次「修工厂」修复会话记 1；同期「可下载出包」数作分母。分类只勾主因。

| 窗口起 | 窗口止 | 修复会话 | 出包数 | 介入率 | 匹配 | bake | 门禁 | 控制台 | 材料 |
|--------|--------|----------|--------|--------|------|------|------|--------|------|
| 2026-10-10 | 2026-11-09 | （待填） | （待填） | — | | | | | |
| （说明） | | 本窗口已开；入职走查后按「修工厂会话 / 可下载出包」实填，勿用体感关 C1 | | | | | | | |

### 本会话（2026-11-06）· 波次 2c 关闭（做产品化 P3）

- **修工厂**：质检交付单页 `DeliveryWorkbench`——清洗/门禁/验收/重打包/下载同屏；对照材料下沉。  
- **改的已有路径**：复用 `DeliveryReviewPane` + `gateRows`/`scrubStudentCopy`/`downloadZip`；`goArtifacts(gates|review)`→滚到工作台。  
- **无第二套**判定；下载/复审条件未改。  
- **逻辑变更**：无。  
- **测**：`test_delivery_workbench_contract` 绿。  
- **当前波**：下一棒曾为 **`产品化走查`**；作者改令先做 3～6（已关）。

### 本会话（2026-11-06）· 波次 2b 关闭（做产品化 P2 · P2/B1/B2）

- **修工厂**：阶段轨 + 一级 Tab 降维（匹配/生成/质检交付/预览 + 工具）；生成成功默认落地质检交付。  
- **改的已有路径**：`defaultTabForStatus`（`opsShared`→`deliveryStages`）、`canEnterDetailTab`、`DeliveryStageRail`、`openTools`；日志/微调并入工具。  
- **无第二套**状态机；下载/门禁条件未改。  
- **逻辑变更**：无判定语义变更；仅导航呈现与默认落地 Tab（generated/running→artifacts）。  
- **测**：`test_delivery_stages_contract` 绿。

### 本会话（2026-11-06）· 波次 2a 关闭（做产品化 P · P1/P7/A5/A6）

- **修工厂**：详情顶栏交付就绪指示 + 主路径错误三件套（呈现层）。  
- **改的已有路径**：`projectIsDownloadable` 同口径 → `deliveryReadiness.js`；`goArtifacts` / `downloadZip` / `scrubStudentCopy` / `retryCurrent`；`ProjectDetail` 页头主下载并入就绪条；`GenerateTab` 失败横幅。  
- **无第二套**下载判定（仍读 `download_blocked_reason` / `blocking_gates`）；阻断 ≤3。  
- **逻辑变更**：无（未动 `canDownload` / 门禁键 / 复审通过条件）；仅主操作视觉唯一与导航搬接。  
- **测**：`test_delivery_readiness_contract` + `test_console_write_after_contract` 绿。

### 本会话（2026-11-06）· 波次 1 关闭（做产品化 A）

- **修工厂**：写后 busy 与权威拉解耦；启停不绑 Maven 长轮询；超时文案；契约测。  
- **改的已有路径**：`DeliveryReviewPane`（`applyFromWrite` / `refreshAfter`）、`scrubStudentCopy` / `applyDeliveryReviewPanel`、`usePdRuntime.rtAction`、`api.js` 超时。  
- **无第二套**就绪/下载判定；下载/合卷/验圈条件未改语义。  
- **逻辑变更**：无（未动 `canDownload` / 门禁键 / 复审通过条件）；启停仅 `rtSettling` 门闩防 busy 提前消后的重复 start（starting 仍可 stop，与改前一致）。  
- **测**：`pytest tests/test_console_write_after_contract.py` → 7 passed。

### 本会话（2026-11-06）· 波次 0 关闭 · 开波次 1

- §7 勾选 **Single-operator**；README 定位句已写；册 §5.1 波次 0 → 已关。  
- 波次 1 已同会话收口（见上）。

### 本会话（2026-11-06）· 拆主题提交并推送

- 上表四笔已 `origin/main`；工作区干净。  
- **当时波**：0 仅余 §7；现已关。

### 本会话（2026-11-06）· §3.1 实现铁律入册

- **写文档**：册 §3.1 + 本文件「实现铁律」——已有路径 / 禁第二套 / 逻辑不变 / **改逻辑先问作者**。  
- 改代码时自检（含是否触及逻辑、是否已问）写回本文件。

### 本会话（2026-11-06）· 产品化执行波次写入交接

- **写文档**：册 §5.1 + 本文件波次表。  
- **当前**：波次 0 代码已推；余 §7 勾选。下一代码口令 **`做产品化 A`** → **`做产品化 P`**。

### 本会话（2026-11-06）· 运营控制台产品级交互入册

- **已做**：册 §2.4 + §4·P；parked **p**。UI 未改。  
- **并入**：上表波次 2a～2d。

### 本会话（2026-11-05）· 产品化成熟度入册

- **已做**：册 A～N；§O 用语（parked **o**）。  
- **并入**：波次 0 / 1 / 3（O）。

### 本会话（2026-11-05）· 合卷/写后 UI 不同步

- **修工厂**：乐观更新 + `refreshDeliveryReviewPanel` 等（见当日 diff）。  
- **未提交**：归波次 0 拆 commit；收口扫漏归波次 1 `做产品化 A`。

### 本会话（2026-11-04）· FAQ 分类同字 + 具名域专皮

- **站队**：**修工厂**（种子跟开题/SQL lookup 同口径；具名域不偏科）。
- **已做**：① 36 具名域 FAQ 专皮；② bake 时 FAQ 分类名对齐 `category`/`ticket_type`；③ 表外分类 → lexicon error 挡 ZIP；`fragments.ensure_ai_assistant_sql` 委托 features。
- **测**：s75 同字 / align / 分叉闸 / 具名域不落 generic 绿。
- **未提交**：与校验闭环批 1～4 一并等人令 commit。

### 本会话（2026-11-04）· 校验闭环 · 批 1～4 收口

- **站队**：**修工厂**（碎另案 **n** · [`docs/validation-loop-hardening.md`](./docs/validation-loop-hardening.md)）。
- **已做**：①假宣称硬闸；②FAQ 种子跨域词；③`thesis.ai-reply-polish` 默认关；④低置信/GENERIC「已人工核域」。
- **未提交**：等人令 commit。
- **续**：上节 FAQ 专皮全补。

### 本会话（2026-11-04）· 模块图「文案红」可诊断

- **站队**：**修工厂**（L0 闸体验；不做可编辑页）。
- **原因**：闸红时卡禁打开；未列 findings；图缓存不跟 `modules.py`，重载像没修。
- **已做**：文案红仍可打开；卡/弹窗工厂提示 + findings；`force` 绕过缓存；红时禁导出。
- **假绿收口**：未拉图不得「可导出」→「待核验」；进论文材料页 `ensureModulesMeta` 预检闸；真红才「文案红」、真绿才「可导出」。
- **Overrides P0～P3**：[`docs/pack-overrides.md`](./docs/pack-overrides.md)——白名单 bake、元库+API、模块短签/hide、序列·活动·用例描述勾选与短签、架构/用例图/测例/菜单/类图、`invariants`+交付审计一句。**已推送** `47369246` / `b1dc4cbc`。P0 验收曾红（预热去簇回写手调坐标）→ 见上节 2026-11-15 修；`test_overrides_payload`（含 hide/class）绿。
- **你这边**：说 **`提交并推送`**（本轮去簇不回写 + 台账）；真机点微调 Tab 验收。

### 本会话（2026-11-03）· 农产下单 NPE · Map.get→doubleValue

- **站队**：**修工厂**（探针：超新农产品商城 `gf-20261102-235812`）。
- **根因**：未挂 `weigh_sale` 时 prune 把 `WeighSaleStore.priceLine(...)` 抹成 `priced = item`；档案行无 `lineYuan`，结算 `((Number) priced.get("lineYuan")).doubleValue()` NPE。
- **已做（已 commit）**：三骨架 `OrderStore.priceLineOf`（称重开则委托，否则件数×单价）；`pack_prune` 去掉「抹成 item」；钉测 `test_order_store_price_line_of_survives_weigh_prune` + strip 用例；当面工作区已补同一计价并重编。
- **测**：pack_prune strip / weigh_sale 相关绿。
- **你这边**：新包重 bake；当面农产预览若后端已起，可再走一遍「确认支付并下单」。

### 本会话（2026-11-02）· 热修 · QA 只报影响程序的问题

- **站队**：**修工厂**。
- **口径**：LLM warn/error 必须命中「影响程序/演示」信号（缺 labels、串台、假宣称、空壳等）；口味/建议类丢掉。
- **已做（已 commit）**：`_SYS` + `_PROGRAM_IMPACT_RE` 过滤；评价双口径误报仍滤；temperature 0.1。
- **测**：program-impact / 润色 / 评价误报 绿。
- **你这边**：工厂吃新代码后重跑交付质量摘要。

### 本会话（2026-11-02）· 角色边界 · fallback 收齐 · **L4 十组完**

- **站队**：**修工厂**（L4 · `fallback`）。
- **已做（已 commit）**：R-FALLBACK-01～02；L4 十组全齐。
- **续**：见上节热修；本片已随主题拆提交推送。

### 本会话（2026-11-02）· 角色边界 · interact / content / apply 等已齐

- 见册 `docs/role-boundary-copy-batch.md` §3～§4；本轮末组见上节。

### 本会话（2026-11-02）· 角色边界 · borrow 组收齐

- **站队**：**修工厂**（L4 · `borrow`）。
- **已做（已 commit）**：R-BORROW-01～02；`borrow` **已齐**。
- **续**：见上节 `ticket`。

### 本会话（2026-11-02）· 角色边界 · reserve 组收齐

- **站队**：**修工厂**（L4 · `reserve`）。
- **已做（已 commit）**：R-RESERVE-01～02；`reserve` **已齐**。
- **已知未挡**：INSTRUMENT 未拆 lead；未知口语；L5。
- **续**：见上节 `borrow`。

### 本会话（2026-11-01）· 角色边界 · trade 组收齐（R-TRADE-02～05）

- **站队**：**修工厂**（L4 按域族收）。
- **已做（已 commit）**：02～05（订单页 lead / FOOD / 多店 notice / CINEMA 回归）；`trade` **已齐**。
- **已知未挡**：未知口语仍依赖 p3q/LLM；L5。
- **续**：见上节 `reserve`。

### 本会话（2026-11-01）· 角色边界文案按域族收（批次册）· R-TRADE-01

> **老板离场口径**：同题再 bake，**不许**再因同一句 `ordersAdminLead`（发货/物流塞进管理员）红掉。其它洞另说，禁止轻飘保证「整包永远绿」。

- **主题**：`p3q`「管理员 lead 写成商家发货」→ **修工厂**；批次册 + 换开题抗性诚实账。
- **已做（已核对并 commit）**：`builders_slot` lead 拆句；`_marketplace_role_copy_findings`；册 §0 + R-TRADE-01。
- **同题再 bake**：本条 error **不应复发**。若仍红必是别条 finding。
- **续**：见上节 trade 02～05 已收；本片已随主题拆提交推送。

### 本会话（2026-11-01）· Unsplash 题槽灌库（消抖）

- **主题**：大陆无魔法时 Unsplash 抖动 → **修工厂**（出包读盘，外网只灌库）。
- **口径**：共用 `unsplash_fetch`（重试 + 可选 `UNSPLASH_HTTP_PROXY` + 本机 auth/portal 缓存）；确认匹配时 `atmosphere_prefetch` 短窗灌库，**失败不挡确认**；结果进 `spec.atmosphere`。
- **运营台**：Unsplash 页显示代理/缓存张数与提示。
- **测试**：`test_unsplash_fetch` + `test_atmosphere_prefetch` **9 passed**。
- **下一步（未做）**：开题关键词合题检索；确认失败硬闸（无代理会卡死，暂不做）；国内图源另案。

### 本会话（2026-10-31）· E-R 几何外页（碎另案 m）

- **主题**：直线咋拖都交叉 → **修工厂**（禁实体全环）。
- **口径**：ELK layered 摆框不变；直线真交叉的联系进**外页弯线**（绕布局包围弧）；内页直线零交叉。
- **已做**：`_partition_geometric_outer`；`render_er_svg` 接回外弧；`test_schema_er_layout` 钉 K5/hub。
- **测试**：`test_schema_er_layout` + `test_schema_er_labels` **17 passed**。
- **用法**：控制台重新生成 E-R 总图（或重 bake 材料）才看见；旧 SVG 不会自动变。

### 本会话（2026-10-28）· 论文图 ELK 初局（碎另案 m · E-R/类图）

- **主题**：E-R/类图换引擎 → **修工厂**（少去 draw.io；控制台拖=正式路径）。
- **口径**：初局 `pyelk` layered（禁全环）；拖拽钉框、**不重跑 ELK**；失败不回退环排。
- **已做**：`layout_elk.py`；E-R / 类图走 ELK；invariants + parked **m**。
- **余债**：模块/序列/活动等图种仍属 **m**；`class_layout` 旧竞赛残留。
- **续**：2026-10-31 已接几何外页（见上节）。

### 本会话（2026-10-28）· 碎另案 i 补漏

- **主题**：工作台空图空表补漏 → **修工厂**。
- **已做**：`DOM-CARRENT` 预约/订单三态+日期；`DOM-SHOP` 基线模板四态；跨域测扩 CARRENT/SHOP 基线。
- **说明**：单据域主体此前已修；内容/档案向域 KPI 靠目录种子，不造假订单。农产封面去 twemoji，走 `/uploads/demo/cover-NN.jpg`。

### 本会话（2026-10-28）· 碎另案 l

- **主题**：开题未扫中勿硬落 SQL 列（全局）→ **修工厂**。
- **已做**：`ensure_shared_sql_columns` 按 `loyalty_caps` 拆列；交易三域售后宽列 / 其它有单域只 `completed_at`；`engine_sql` 传 cap 集合；golden SQL 重生；`test_shared_sql_loyalty_split` + golden + trade thicken **48 passed**。
- **余债**：FOOD/预约 thicken A 壳整包另刀；parked **l** 标已修。

### 本会话（2026-10-27）· 任务日志按次切段

- **主题**：控制台 job.log 按 RUN 切段（多次出包不糊一条河）→ **修工厂**。
- **已做**：`jobLogRuns.js` 分隔符与 `jobs.format_run_*` 同 U+00B7；pytest↔Node parity 用 `encoding=utf-8`（Windows 不再把 `·` 读成 `?` 导致 outcome=RUNNING）。`test_job_log_runs.py` **4 passed**。未提交。

- **主题**：功能模块图短签 + 机器闸（全选题，不靠人盯）→ **修工厂**。
- **原因**：切开粘句后仍啰嗦；「…系统后台登录」因含「登录」进框；人不能每题盯 SVG。
- **已做**：
  - 认证白名单；散文/泄漏双丢；短签去前缀/模块尾；超长·并列换菜单短名；每行≤8 折行。
  - **`label_gate`**：每张图出 `ok/findings`；红则材料卡「文案红」、弹窗警告；SHOP/HOTEL/BLOG/CARRENT + 方木 canary 钉绿；人工补丁后重跑闸。
- **测试**：`test_schema_modules.py` **30 passed**。未提交。
- **下一步**：热重载后重开模块图；闸红改 `modules.py` 清洗，勿只擦单包 SVG。

### 本会话（2026-10-26）· 任务日志按次切段

- **主题**：行业配色与壳强调色打架（健身橙盖海蓝）→ **修工厂**。
- **已做**：壳色优先从 themes CSS 按当前 theme 派生；出包 `shell_colors_for_pack` 重算；货架橙仅无 theme 兜底。`test_shell_face` 绿。须重 bake / 改配色后再生成。未提交。

- **主题**：商城 GATE 红「学号或工号已被绑定」错域残留 → **修工厂**。
- **原因**：`studentNoDupHint` + `UserStore` 写死校园句，无学号档案的商城仍进包。
- **已做**：hint 跟 `profileFields` 有无校园身份键；三骨架异常改中性句；Register 映射；auth 钉测。须重 bake。未提交。

- **主题**：分堆题名「了面向…」+ 任务书标成开题 → **修工厂**（通用，不一种一修）。
- **原因**：文献句「设计并实现了…[6]」串题；研究现状段别人系统名；长文压过文件名「任务书」。
- **已做**：明示/整行/引号优先；弱线索裁掉研究现状；跳过助词与 `[n]` 尾；文件名角色优先；图书/宿舍/方木等多例钉测。未提交。

- **主题**：`upload/plan` WinError 32（move 开题 docx）→ **修工厂**。
- **原因**：python-docx 按路径打开会占锁；随后 `shutil.move` 删源失败。
- **已做**：`_read_docx` 改 BytesIO；迁 plan 目录改 copy2 + 重试 unlink。未提交。

- **主题**：任务书被分堆剔除（看起来像 LLM 误伤）→ **修工厂**。
- **原因**：`_read_docx` 只读段落，方木任务书正文在表格里 → 仅 11 字 → signal=0 → 规则/LLM 都当空材料剔。
- **已做**：docx 抽表（按 `tc` 去重）；`test_read_docx_tables`。不关上传 LLM（多课题分堆仍有用）。未提交。

- **主题**：`GET /api/projects/stats` MissingGreenlet → **修工厂**。
- **原因**：`stats` 误 `defer(delivery_review)`，但 `pending_review`→`is_zip_downloadable`→`get_review_state` 仍要读该列 → async 懒加载炸。
- **已做**：去掉该 defer；`test_stats_must_not_defer_delivery_review` 钉住。未提交。

- **主题**：确认分堆缺「追加材料」→ **修工厂**（复用 `build_upload_plan`，不改分堆/建项语义）。
- **已做**：`POST /upload/plans/{id}/append` + `append_and_rebuild_plan`（同 plan_id）；`Projects.vue` 弹窗按钮；Help / ARCHITECTURE；`test_upload_cluster` 追加 2 例。
- **测试**：`test_upload_cluster.py` **14 passed**。未提交。
- **下一步**：浏览器确认弹窗点「追加材料」验活；后端热重载后即可。

### 本会话（2026-10-25）· 任务日志按次切段

- **主题**：控件闸口径——下拉可筛选、禁造库外值 → **修工厂**。
- **已做**：册/规则/skill/`ArchiveFieldControl` 注释对齐；C1 仍只红 `allow-create`，`filterable` 绿。方木 `p3controls` 扫 0 命中（无 creatable；列表分类 ID / 佣金误挂不归本闸）。未提交。

- **主题**：佣金台账误挂（方木研究现状「分销」）→ **修工厂**。
- **已做**：`ux_crosscut` 禁光杆「分销」，改扫一级/推广/分销佣金等；`CONTRAST` 补研究现状段；钉测。旧包须重 bake 才掉菜单。未提交。

- **主题**：管理端列表双「分类」出 `1,5` + 回收站同列 → **修工厂**。
- **已做**：`listExtraFields` 禁 `multi-select`/分类键；`vue-script-setup-src` 补 `addWatchFile`（改 `.setup.js` 须重编 `.vue`，否则 HMR 假绿）。
- **验活**：方木预览列表/回收站均只 1 列「分类」（名称）；`test_archive_admin_core_fields` + `test_vue_script_setup_src` 绿。未提交。
- **坑**：只改 setup 不碰 `.vue` 时旧 Vite 会吃内联缓存；垫片已钉 watch。

- **主题**：档案字段「不适用」L1～L3 → **修工厂**（方木探针）。
- **L1**：管理端主通道吞 `categoryIds` 等，禁二次手填「9,7」。
- **L2**：承重/阻力等出 `number`；控件兜底。
- **L3**：适用表**不进学生 schema**。软皮 `detail_attr_when` + 基线 `detailAttrWhen.js`（按 `shopCatalogKind`）；出包只带皮 id（如 `retail_fitness`）。`scrub` 会剥 `detailAttrWhen`。
- **测试**：`test_detail_attr_when` 等绿。未提交。
- **坑**：开题含糊且没命中皮 → 整池选填+空不露；正式题重 bake。
- **下一步**：硬刷新：选瑜伽垫无阻力；选弹力带才有。

- **主题（早段）**：货架卡 + 独立详情不像真货架 → **修工厂**。
- **已做**：短签只出值；关货架「另有 N 项」；详情 buybox 钉底、去「单价(元)」。
- **测试**：trade/detail shop 绿。未提交。

- **主题（早段）**：货架卡底（库存/详情/加购）歪 → **修工厂**（`ArchiveBrowse` 卡底拆分 + shelfgrid CSS）。
- **已做**：卡底拆分；`:only-of-type`→`nth-child(2):last-child`；预览曾只同步 CSS。
- **测试**：layout + portal nav 绿。未提交。

- **主题（早段）**：方木「换头像」掉条底 → **修工厂**；闸改**通用规则**（禁一事一断言）。
- **已做**：
  - 基线头像槽自限高。
  - D2 通用 `abs_in_stretch_slot`（stretch + 贴底 absolute → 槽须自限高；全局 `styles/**`；原生 button）；轮播满高台豁免。
  - 视觉通用：每 visit 量「绝对可点 ↔ 同槽文档流」间距；`/profile`×accountFace 仅作回归探针。
- **测试**：contract+smoke 单元绿；`test_pilot_browser_pipe` **1 passed**。未提交。
- **坑**：出包 `p3layout` 仍只 D1+D2。

- **主题（早段）**：布局闸对齐覆盖不全（一包装露 → 全基线同构）→ **修工厂闸**。
- **已做**：`list_card_partition` / `side_rail_align`；CSS `flex-wrap` 别名；消红若干页；册九→十模式续见上段。
- **坑**：曾标 D1～D5 已齐但断言窄；绿 ≠ 盖住。

- **主题（早段）**：市集侧栏 UX + 门户首页 mall 被空 domain 打回 cards → **修工厂**。
- **已做**：
  - `portalShellNav.js`：`RAIL_OUTSIDE_DEFAULT=3`；`RAIL_SHORT_LABEL` + `railShortLabel`（禁双「我的」）。
  - `PortalSideRail.vue`：短签 + 居中对齐。
  - `themes.resolve_portal_home_style`：domain 空串时手选 mall 不再降级；`pdLabels.defaultPortalHomeStyle` + `useProjectDetail` 货架域缺省 mall。
  - 探针 `gf-20260929-235748` 已同步侧栏文件并把 `appDelivered.portalHomeStyle`→`mall`。
- **测试**：`test_portal_shell_nav.py` + `test_portal_home_style.py` **17 passed**。
- **下一步**：浏览器清 `localStorage.gf_shop_side_rail` 后硬刷新 Vite；正式题请重 bake。未提交。
- **坑**：旧本机偏好会把 5 个全钉外侧，看起来「编辑=外侧」；清 key 即可。

- **主题（早段）**：项目详情「日志」Tab 多次出包糊成一条河 → 修工厂控制台。
- **已做**：`jobs.py` 写 `RUN start/end` 锚点；`LogsTab` 默认只看最近一次，可下拉历史/全部；旧日志用 `preview stopped` 兼容切段；`job_log` tail 200→800。
- **测试**：`tests/test_job_log_runs.py` **3 passed**。
- **坑**：未提交；勿只擦学生包日志。切段真源 `frontend/.../jobLogRuns.js`；parity 测 `tests/fixtures/run_job_log_parse.mjs`。

领域与交叉长表 → [`docs/domains.md`](./docs/domains.md)。  
能力 cap 矩阵 → [`docs/capabilities.md`](./docs/capabilities.md)。  
开题密功能 / 待补 → [`docs/opening-feature-delivery-map.md`](./docs/opening-feature-delivery-map.md)。  
挂载/对齐门禁 → [`docs/opening-align-gate.md`](./docs/opening-align-gate.md) · 搁置 [`docs/parked-work.md`](./docs/parked-work.md)。  
UI 观感加厚 → [`docs/ui-look-thicken-batch.md`](./docs/ui-look-thicken-batch.md)。  
Vue 大文件拆分 → [`docs/vue-split-batch.md`](./docs/vue-split-batch.md)。  
起包前布局闸 → [`docs/ui-layout-prebake-gate.md`](./docs/ui-layout-prebake-gate.md)。  
可交互控件 → [`docs/form-controls.md`](./docs/form-controls.md)。  
全域 UI 诊断 → [`docs/ui-domain-diagnosis.md`](./docs/ui-domain-diagnosis.md)。  
域组 UI 选型 → [`docs/domain-group-ui-styles.md`](./docs/domain-group-ui-styles.md)。

---

## 接题边界（硬原则）

本产品定位：**专科 / 本科毕设、课设级别的 Web 管理系统生成**（演示级主路径），不是研究生平台，也不是真实业务交付。

| 接 | 不接 |
|----|------|
| **专科 / 本科** 毕设、**课设**（Web 管理、演示级） | **硕士研究生 / 博士研究生** 课题与开题 |
| 具名域薄壳单路径（密功能见地图 / 各组 thicken）；白名单内且 `defense_ready` 的交叉 | **真实业务全流程** / 生产级全链路 / 企业级端到端 |
| L0～L2 积木内可演示的功能 | L3、HIS/ERP 级发散、未就绪交叉 |

信号：`OUT_OF_SCOPE_SIGNALS`（硕博学位论文、真实业务全流程等）→ `reject`。  
分层细则 → [`docs/difficulty-tiers.md`](./docs/difficulty-tiers.md)。

---

## 开题场景 / 身份文案（硬原则）

**开题与材料为准，工厂跟场景走；禁止改开题迁就模板。**

| 约定 | 含义 |
|------|------|
| **单一真源** | `app/bake/scene_scan.py` → `scene_for(domain, title, proposal)` |
| **同场景同口径** | 壳 eyebrow/roles 与 `profileFields`（注册/资料页）必须读同一 scene |
| **扫词选分支** | 不是逐字复述开题；场景定了不得再写死冲突身份（如企业 CRM ≠ 学号/教职工） |
| **业务角色优先** | 背景里的「学院/校园」不压过正文里的「销售/客户跟进」等企业档 |
| **未写清用域默认** | 默认档在 builder / `PROFILE_FIELDS_BY_DOMAIN`，不是臆造开题 |

须分支域清单见 `SCENE_BRANCH_DOMAINS`。改 hint 只动 `scene_scan`，并补场景测试。

---

## 读什么（专题）

| 要查 | 文档 |
|------|------|
| 能力 cap / 挂载口径 | [`docs/capabilities.md`](./docs/capabilities.md) |
| 领域组 A–H（A～F 具名 → G 真交叉 → H 兜底） | [`docs/domains.md`](./docs/domains.md) |
| L0–L3 / 加价边界 | [`docs/difficulty-tiers.md`](./docs/difficulty-tiers.md) |
| 库表预算 / 角色不变式 | [`docs/invariants.md`](./docs/invariants.md) |
| **参数该落哪（yml ≠ 唯一去处）** | 规则 `.cursor/rules/param-placement.mdc` · `.trae/rules/param-placement.md`（口径同 [`docs/capabilities.md`](./docs/capabilities.md)） |
| 怎么审交付 | [`docs/delivery-audit-rules.md`](./docs/delivery-audit-rules.md) |
| 换皮 ID 册 | [`docs/domain-skin-gap-analysis.md`](./docs/domain-skin-gap-analysis.md) |
| 开题功能对照 | [`docs/opening-feature-delivery-map.md`](./docs/opening-feature-delivery-map.md) |
| §1.1～§1.5 加厚复盘（已收口） | [`docs/group-thicken-archives-1-1-to-1-5.md`](./docs/group-thicken-archives-1-1-to-1-5.md)（明细仍以地图为准；§1.6 起另有独立 batch 册） |
| §1.6 交易加厚批次（已收口） | [`docs/trade-thicken-batch.md`](./docs/trade-thicken-batch.md) |
| §1.7 预约加厚批次（已收口） | [`docs/reserve-thicken-batch.md`](./docs/reserve-thicken-batch.md) |
| §1.8 内容加厚批次（进行中） | [`docs/content-thicken-batch.md`](./docs/content-thicken-batch.md) |
| 域组 UI 表面选型 | [`docs/domain-group-ui-styles.md`](./docs/domain-group-ui-styles.md) |
| 起包前 UI 布局闸（全表） | [`docs/ui-layout-prebake-gate.md`](./docs/ui-layout-prebake-gate.md) |
| 学生包可交互控件（全包·可筛选、禁造库外值） | [`docs/form-controls.md`](./docs/form-controls.md) |
| 全域 UI 诊断表（68 域 L×C） | [`docs/ui-domain-diagnosis.md`](./docs/ui-domain-diagnosis.md) |
| AI 开题对照 | [`docs/ai-opening-delivery-map.md`](./docs/ai-opening-delivery-map.md) |
| 全索引 | [`docs/README.md`](./docs/README.md) |

宿舍样板账号见 [README.md](./README.md)「样例开题」节。

---

## 新对话开场（当前主线）

```
继续 graduate_factory_v3。先读 HANDOFF.md。
大线 #1 UI 诊断已收口（68 双 OK；布局/控件 BASELINE_KNOWN 空）。
下一主题另开；勿回抢已齐闸。#3+#4 全族已齐。
```

## 新对话开场（某个具名域）

```
继续 graduate_factory_v3。先读 HANDOFF.md。
目标：具名域 DOM-___（关键词：___）冒烟、文案/SQL 微调，或对照地图该组待补。
能力组合：___（对照 docs/capabilities.md + docs/domains.md）；密功能以 opening-feature-delivery-map 为准。
禁止内存 Store、禁止排除 DataSource、LLM 只填 schema；禁止新开厚 DOM 包。
```

---

## 专项交接：话术层（Surface Lexicon）修复 · 2026-09-26/27

> **设计稿（先读这份）**：[`docs/surface-lexicon-design.md`](./docs/surface-lexicon-design.md)
> 状态：**批 A ✅ / B1 ✅ / B2 ✅ / C ✅ 已落地**；重生成 goldens 与全量脚本已跑通。
> 未完成（运维步）：**库内 7 条 `gate_e2e` 需重新 bake 对应项目**（改素材/改门禁都不会回溯修旧工作区）。

### 触发与硬性要求

`gate_e2e`「交付质量摘要」连续 fail，两条均为**可见的错域/不一致文案**：

| # | 症状 | 证据 |
|---|---|---|
| 1 | CRM 分类轴：「分类标签」（开题正文）vs「客户分级」（实体 label/labelPlural）vs「按分级浏览客户」（banner）→ 三处口径不一 | `schema/builders_archive.py:449`（分类轴名）、`:457`（banner）、`proposal_packs_data/crm.json:11`（正文） |
| 2 | 事件上报域用户端空状态写「还没有**打卡**记录…」 | `schema/builders_archive.py:483`（`_event_self_report_overrides()`，同函数 `:470-490` 全为「打卡」） |

**需求方硬性要求（设计稿 §0）**：
1. **所有域都得吃到此次变更** → 只准改全域 choke point，禁止逐域补丁；
2. **修复后不可再出现同样问题** → 门禁等级 `error`、数据驱动、全域覆盖；A/B/B2/C **同批交付**；
3. 验收必须**脚本化全量**（74 个域包），不接受抽样。

### 根因一句话

既有零件齐全（`bake/ticket_copy_text.py` 单据文案生成器、`schema/er_zh.py` 表列词表、`proposal_lexicon.py` 扫词、`student_copy.py` 事后清洗、`delivery_review.py` 事后 gate），**缺的是把"页面级话术"（`banners`/`doc`/`auth_lead`/`my_tickets_*`/种子公告）统一串起来的解析层**，且 `proposal_lexicon` 只用于"判能力开不开"、从未用于"决定怎么说"。

### 已完成：批 A（素材口径对齐）

| 文件 | 改动 | 状态 |
|---|---|---|
| `proposal_packs_data/crm.json:11` | 「分类标签」→「**客户分级**」 | ✅ 与实体 golden 同词（`DOM-CRM.json` 命中） |
| `proposal_packs_data/event_report.json:11` | 「分类标签」→「**分类**」 | ⚠️ 依据是 `DOM-EVENT.json` L60/L61 的 `label/labelPlural`（域默认）；**精确串回校未命中，未经机器证实**，批 B 全量断言时一并确认 |

**验证已过**：两 JSON 解析通过；全仓 `分类标签` 零残留（仅设计稿引用原文）；pack 消费方测试 `test_proposal_diff / test_identity_align / test_cap4_delivery / test_form_first_residual / test_attend_scene` → **49 passed / 229 subtests** 与 **32 passed / 229 subtests** 两轮均绿。

**踩坑记录（重要）**：EVENT 的「**事件分类**」只存在于**部分场景皮**（`builders_archive.py:743/769/813/860`），域默认是「分类」。第一版曾误写「事件分类」，已改回。

### 批 B1 / B2 / C 计划表（**已全部执行**，落地与验证见下文「已完成」节）

| 序 | 内容 | 关键落点 |
|---|---|---|
| **B1** 话术层 | 扩展 `bake/ticket_copy_text.py` 为主干（`slot` + `DOMAIN_LEXICON` + `SLOT_PATTERNS` + `lex()/lex_all()`）；`followup_domain_schema()` 写 `schema["lex"]`；②来源 13+ 文件改读 `schema["lex"]`；`_event_self_report_overrides()` **槽位化**（治「打卡」：`还没有{ticket_noun}记录，点击右上角提交。`） | `schema/followup_presets.py`、`schema/builders_archive.py`、`schema/builders_ticket.py`、`schema/form_first_entry.py`、`oa/tail/stuwork/deep_skin/mutual/checkin/bed/carpool/instrument/timebank_*` |
| **B2** 渲染分支 | 通用前端组件补 `allow*` 保护（治 1014 / 12 / 6）：`row.dueAt/dueLabel/row.qty`（借阅/商城字段）、`hold_ready/holdCountdown/取书截止` | `skeletons/baseline/frontend/src/views/user/MyTickets.vue` 等，三栈同步 |
| **C** 门禁 | `bake/domain_vocab.py`（专属名词→归属域，数据驱动、全域）+ `services/delivery_review.py` 新增 **error 级**检查（跨域词 + 口径分叉 + 缺 `allow*`，现 `:340` 已挂「交付质量摘要」项）；补 `tests/test_delivery_review.py` 正反例 | 复核 `docs/delivery-audit-rules.md` 红灯表 |

**B1 解析优先级**：开题抽取（须落在本域允许集内）→ 域词表 → 域默认 override → 通用兜底。
**同义簇**：`category_axis = 分级|等级|评级|星级|档位|标签|类目|分类|类别`；`ticket_noun = 上报|填报|打卡|申报|申请|报修|登记|诉求|预约`。

**验收（缺一不可）**
1. **74 个域包**批量 bake → 断言：对专属名词表零命中、同一 slot 零口径分叉；
2. **反例必红**：EVENT 注入「打卡」→ error；CRM 注入「分类标签」→ error；`dueAt` 未加 `allow*` → error；
3. 现有全部域包产物 → gate 保持**绿**（零回归）；
4. goldens 重生成：`python tests/tools/regen_sql_goldens.py` + `tests/tools/regen_schema_goldens.py`；
5. 三栈 `mvn -o compile`（jdbc / mybatis / jpa）+ 现有 105 项门禁全绿；
6. `gate_e2e` 那 **7 条文案/可见面类**转绿（需**重新 bake** 对应项目，改素材不会回溯修旧工作区）。

**次批**：收紧 `scene_scan.EVENT_SELF_REPORT_HINTS`（配 74 域包"皮命中矩阵 before/after"）；`sql/domain_scene_seed.py`（145 KB）**公共模板同批、域特有分支分批**迁移。

**另立清单（不同源，勿并入本批）**：`shopMarketplace` 缺 `guestbookGuestCta / noticeGuestCta`；上传素材 `'utf-8' codec can't decode … invalid continuation byte`。

### 库内 bake 失败普查（实测，`jobs` 表）

`jobs.bake`：failed **12** / success 15；`projects`：failed 5 / generated 7 / ready 1。原文导出：`C:\Users\17386\AppData\Local\Temp\gf_bake_fail_reasons.txt`。

| 步骤 | 条数 | 判定 |
|---|---|---|
| `gate_e2e` | **7** | **同源家族**＝可见文案/可见面 vs 实体不一致（1010 打卡、1009 口径、1014/12/6 缺 `allow*`、1011/10 宣称 vs 实体）→ 本专项对症 |
| `copy_bake` | **5** | **不同源**：`DOM-SHOP` 16 表配额、`shopMarketplace` 缺 `guestbookCta`、上传素材 UTF-8 |

**「存量 vs 活跃」判据**：`[1001]/[1000]/[2]/[1]` 全属历史项目 `gf-20260911-033005`（9/11，存量）；**9/26–9/27 的 4 条新失败 100% 是 `gate_e2e` 文案类**＝当前活跃阻塞源。

**表配额真相（勿再误判）**：`engine_sql.py:33-39` → `MIN 6` / `TABLE_COUNT_MAX 15`＝**仅警告（注释原话"超过只警告，不拦出包"）** / `TABLE_COUNT_HARD 18`＝打回；开题扫入的必需表（`ESSENTIAL_CAP_TABLES`）**不计入 18**。实测 16/17/18 表均 `ok=True`（仅 warn），≥19 才打回。
→ 库里 `DOM-SHOP 16 表` 那条是**放开之前的旧记录**，那条消息在当前代码里已搜不到，**无需处理**。
→ 配额契约由 `backend/tests/test_table_budget.py:70-71` 钉死（`(15, 18)`），将来再动配额必须同步它。

### 已完成：批 B1 / B2 / C（2026-09-27）

| 批 | 落地 | 文件 |
|---|---|---|
| **B1 话术层** | 槽位解析层（`category_axis`/`ticket_noun` + 同义簇 + `{slot}` 占位符 + 单据壳归一化）；`followup_domain_schema()` 写 `schema["lex"]`，并把解析值写回 `archive_fields` 分类轴与门户轮播（分类菜单随字段自动跟随） | `bake/ticket_copy_text.py`、`schema/followup_presets.py`（全域 choke point） |
| **B1 事件皮** | `_event_self_report_overrides()` 全部改 `{ticket_noun}` 占位符：开题写「打卡/晨午检」才出「打卡」，否则跟本域单据名词（默认「上报」）；`_crm_schema` 三处 + `_event_schema` 已回传 `proposal_text` | `schema/builders_archive.py` |
| **B2 渲染分支** | 通用前端组件域外字段补 `allow*` 分支：`allowQty` / `showDueCols` / `showFineCols`（数量、到期、实发、罚金、领取行） | `skeletons/baseline/frontend/src/views/user/MyTickets.vue`（全仓唯一副本） |
| **C 门禁** | `domain_vocab.py`（专属名词→归属域逆向 forbidden + 三条 error 规则）；接入 `_structural_findings()` → `p3q`「交付质量摘要」挡包（无 LLM 也生效） | `bake/domain_vocab.py`（新）、`llm/agents_qa.py`、`docs/delivery-audit-rules.md`（H24） |

C 的三条规则（全数据驱动、全域覆盖，非逐 case）：

1. **跨域专属名词**：`_NOUN_OWNERS`（借阅/挂号/客房/查寝/寄养…）反向下发 forbidden；豁免本域实体词/槽位值/项目题名/划界否定语境。
2. **同 slot 口径分叉**：`ticket_noun` 只审单据壳（`myTicketsEmpty/PageLead/EmptyArchive` + `my_tickets` 菜单）；`category_axis` 只审分类菜单 + 门户轮播 + `category*` label；已覆盖的簇词（「分级」⊂「客户分级」）与本域自有词（「事件等级」）不算分叉。
3. **域外字段缺 `allow*`**：`dueAt/dueLabel/renewCount/qty/actualQty/holdExpireAt/hold_ready/fineYuan` 出现在 `.vue/.js` 且 ±6 行无 `allow*`/`hasCap` 分支 → error。

### 验证结果（本批实测）

```powershell
cd d:\graduate_factory_v3\backend
python tests/tools/check_surface_lexicon.py         # 74 域包全量：checked 69 packs, failed 0（4 个 DOM-GENERIC 交叉包无 builder，SKIP）
python -m pytest -q tests/test_surface_lexicon.py    # 14 passed（优先级/同义簇/3 条反例必红/baseline 渲染守卫）
python tests/tools/regen_schema_goldens.py           # 98 个 golden 重生成（含 SQL：另有此前存量漂移一并归位）
python tests/tools/regen_sql_goldens.py
mvn -o -q compile                                    # skeletons/baseline/backend → EXIT=0（本批未改一行 Java）
```

- 反例必红（已入单测）：EVENT 自报皮注入「打卡」（槽位为「上报」）→ error；CRM 注入「分类标签」→ error；`dueAt` 无 `allow*` → error；改为 baseline 真实文件后 → 零 finding。
- 相关黄金/文案测试批量复跑：`test_schema_builders_golden / test_domain_sql_golden / test_shells_archive_lead / test_attend_scene / test_checkin_c10 / test_cap4_delivery / test_identity_align / test_form_first_residual / test_proposal_diff / test_copy_h22 / test_student_facing_copy / test_qa_factory_drift / test_semantic_gates / test_oa_apply_p / test_tail_p / test_stuwork_p / test_mutual_c05 / test_domain_skin_leak / test_delivery_review / test_domain_column_forbid / test_table_budget` → **186 passed / 872 subtests**；另 33 个域/场景/皮测试文件 → **247 passed**。
- **存量红收口中（按载体口径，2026-09-27）**：`test_code_qr_e07::test_baseline_fe_and_dep` 原是**自相矛盾的过期断言**（要求 baseline `MyTickets.vue` 含「不对接闸机」，而该句已被 `domain_schema.py:758` 的 `FACTORY_UI_FORBIDDEN` 明令禁止上学生页面）。已按新载体口径修：页面断言改为 `assertNotIn`，新增 `tests/test_copy_carrier_contract.py`（学生可见面禁硬件纠葛词 / 工厂侧必须留划界语 / 同一句多载体逐字一致），并把 `CodeQrBlock.vue` 兜底与 `features/code_qr.py::CODE_QR_HINT_DEFAULT`、`domain_schema._LABEL_FALLBACKS["codeQrHint"]` 对齐为同句。**该族 9 条测试已全绿**（全量 suite 存量红由 16 → 15）。
- **全量 `pytest -q tests` 现状（本批前后一致，均非本批引入）**：`15 failed, 1260 passed, …`。其余失败集中在**已存在的存量漂移**：`test_chrome_theme`(2 主题 token/暗色对比)、`test_delivery_mark`(5：`projects.py:167` 直接读 `project.workspace_path`，测试用 `SimpleNamespace` 无该属性)、`test_upload_cluster`(3 聚类分组)、`test_schema_testcases`(mojibake 断言)、`test_core_cap_scan::test_asset_mounts_loan_deadline`、`test_compose_out_of_mvp`、`test_student_api_smoke::test_gate_fail_detail_uses_data_message`、`test_appoint_from_users::test_scene_blocks_property_media_event_lost`、`test_ai_assistant_bake`。**判据**：失败点都不在本批改动的调用链上（traceback 指向 `projects.py`/themes/testcases/cluster 等未改文件），且本批改的是「更严」的 error 门禁，不会把红转绿。
- **gate_e2e 7 条**：门禁与素材都已换用新口径，但旧工作区是历史产物 → 必须**重新 bake** 那几个项目（`jobs` 步骤 4+）才会转绿；未在本轮执行（会覆盖用户工程）。

### 与设计稿的偏差（如实记录）

1. `category_axis` 采用「**保留域限定前缀、只跟随开题簇词**」（客户分级 + 开题「评级」→ 客户评级），而非整词替换：避免把「费用类别」写成「分类」丢限定词。开题词不在簇内 → 回落域默认。
2. 只有 `_crm_schema` / `_event_schema` 把 `proposal_text` 传进 `followup_domain_schema`；其余 builders 仍走域默认（全域一致性由 C 门禁保证）。要全域跟随开题，需按 builders_archive 的 20+ 调用点逐个补 `proposal_text=`。
3. ④ 种子公告（`sql/domain_scene_seed.py` 145 KB）**未迁移**，按设计稿 §11.3 分批；本轮由 C 门禁兜底。
4. 次批原计划：收紧 `scene_scan.EVENT_SELF_REPORT_HINTS`（现 `_event_self_report_overrides()` 已槽位化，「打卡」不会再串到单据壳，词表收紧改为纯收窄皮判定，优先级下降）。

### 批 C 进展（2026-09-27）

| 子项 | 状态 | 说明 |
|---|---|---|
| **C1 全域跟随开题** | ✅ 完成 | `builders_archive.py` 的 **22 个** `followup_domain_schema()` 调用点补 `proposal_text=proposal_text`（此前只有 `followup_builder` 路径回传）。效果：这批域（ATTEND/FUND/LABSAFE/RECRUIT/PROCURE/DATING/GRADE/BED/INTERN/PARCEL 等）现在也按「开题簇词 → 域默认 → 兜底」解析话术，域默认仍兜底 |
| C2 ④ 种子公告迁移 | ⏳ 待办 | `sql/domain_scene_seed.py`（145 KB）：设计稿 §11.3 已定「公共模板同批、域特有分支分批」；本轮仍由 C 门禁兜底 |
| C3 ⑤ 前端空状态迁移 | ⏳ 待办 | 实测 baseline 前端 `还没有|暂无` 共 **90 行、40+ 个 .vue**（Top: ArchiveBrowse 10、MyTickets 4、SlotBook 4、PortalHome 3…）；需逐个映射到 schema label，属设计稿 §10「体量大、一次改不完」项 |

**C1 验证**：`check_surface_lexicon.py` → `checked 73 packs, failed 0`；goldens 重生成后与 C1 前**逐字节相同**（无新增 churn）；A 批 + C1 相关 **34 个测试文件 316 passed / 1227 subtests**。

**过程记录（踩坑）**：用脚本批量插 kwarg 时，自写的括号扫描没跳过注释里的 `)`，插错位置并一度破坏语法；改用 `tokenize` 精确定位跨度后修复，并补排版还原。**结论：这类批量改写必须用 `tokenize`/AST 定位，不要手写括号计数**（脚手架脚本已删）。


`bake/domain_vocab.py`、`bake/ticket_copy_text.py`、`bake/schema/followup_presets.py`、`llm/agents_qa.py`、`skeletons/baseline/frontend/src/views/user/MyTickets.vue`、`docs/delivery-audit-rules.md`。

### 环境与命令速查

```powershell
cd d:\graduate_factory_v3\backend
python -m pytest -q tests/<某个>.py                  # 单测（.pytest_cache 有权限告警，忽略）
python tests/tools/regen_sql_goldens.py              # SQL golden 重生成
python tests/tools/regen_schema_goldens.py           # schema golden 重生成
python -m app.bake.sample_proposal --list            # 测试开题 74 个域包
AOCI: "C:\Users\17386\tools\aoci\aoci.exe" verify|check --json ; index agent guide --agent cline --json
DB:  mysql+pymysql://root:****@127.0.0.1:3306/graduate_factory（见 backend 配置）
```

**临时脚本**（`C:\Users\17386\AppData\Local\Temp\`）：`gf_bake_fail.py`（探库）、`gf_bake_fail_dump.py`（导出+分桶）、`gf_table_budget.py`（配额实测）、`gf_testproposal.py`（测试开题→匹配→出包核对）。

### 陷阱（本会话踩过）

1. `Get-Content` 在 PS 5.1 对 UTF-8 文件会**误读成 ANSI**，行数/内容会失真（曾误判"文件被截断"）→ 用 `read_files` 或 `[IO.File]::ReadAllText(path,[Text.Encoding]::UTF8)` 复核；
2. `.NET` 相对路径按**进程 CWD**（VS Code 目录）解析，`cd` 无效 → 一律用绝对路径；
3. 递归扫 `backend` 会撞 `.pytest_cache` 权限拒绝 → 限定 `backend\app` / `backend\tests` 并加 `-ErrorAction SilentlyContinue`；
4. `search_codebase` 会被 `.aoci` 基线/草稿刷屏 → 改用 `Select-String` 限定目录；
5. MCP `desktop-commander` 单次调用上限 300s → 7 个包连编/全量 check（约 220s）要拆开跑。

### AOCI 收尾状态（2026-09-30，已收尾 ✅）

- **现状（机器事实，三绿）**：`verify --json` → `governance_aligned=true, result=aligned, next_required_action=none, findings=[]`；`check --json` → `ok=true, exit_code=0, next_action=none`；`index agent guide --agent cline --json` → `mode=complete, stage=aligned, complete=true, next_action=none, executable_targets=0, findings=[]`。code 卷 **1449** entry / database 卷 **4** entry、`managed_scope.index_count=1453`、drift 只剩 `.cursor/rules/aoci-post-delivery.mdc` 的 `line_ending_only`（无 stale / missing / orphan / unbaselined）。
- **本轮怎么收的**：09-29/09-30 的新改动（bake features、`sql/fragments.py`、skeletons、docs、AGENTS.md/HANDOFF.md）曾让基线落后 → `guide` 报 `stage=authoring_required, executable_targets=53`（49 条 `code_stale` + 2 条 `code_missing` 兼 `code_unbaselined`：`backend/app/bake/features/borrow_thicken.py`、`skeletons/baseline/frontend/src/utils/isbn.js`）；先 `aoci.exe scope acknowledge --reviewed-by cline --json` 清零 `observed_pending_review`，再分 3 轮 `maintain → update_entry` 把候选全部 applied，`remaining=0`。
- **为什么曾反复**：09-27 那轮 24 条已 applied 并曾回 `aligned`，但此后每批新改动都会让相关条目重新 stale——这是 AOCI 的正常机理，不是故障。
- **再编辑即失效（仍然成立）**：任何受管文件（含本文件）被改动都会让该条回到 stale，必须重走 `scope acknowledge`（领批前）→ `maintain` → `update_entry` → `verify/check/guide`；`remaining` 归零前不得声称 Whole-Index aligned。**这次收尾后再改本文件，就会重新落回 `authoring_required`**。
- **领批纪律（仍然成立）**：无参 `aoci_maintain` 领批，单批上限 `code_cognition_batch_entries=20`；提交要带 `code_batch_id` + 每项 `candidate_id` / `source_sha256`，且必须是该批次**完整**候选集合（不许截子集、不许字段 patch）；`repair_required` 只修 `retry_scope` 后重提同一批次。
- **一个退出码陷阱**：`scope acknowledge --reviewed-by <agent> --json` 可能以非 0 退出码返回，判定只看输出里的 `status` / `observed_pending_review`，不要看 exit code。
- **成本实测**：`whole_index_tokens`≈79,868 / target 200,000（healthy，每次编辑后小幅浮动），`overview_delivery.chunk_tokens=16000`；`cognition_budget` 只能经 `aoci scope budget set` + Scope Change Apply 修改，手改 `.aoci/config.json` 不会被采纳（AGENTS.md 已同步更正）。
- **本机体积**：`.aoci` 实测 **272.9 MB**，几乎全在 `transactions` / `governance` / `drafts` 等本机运行产物；`.aoci/.gitignore` 用 `*` + 白名单（`baseline.json`、`config.json`、`curation.json`、`database-baseline.json`）把它们挡在 Git 外，可安全清理。

- **两条实测经验**：
  1. **S 字段机器 token 上限比 Meta 表格更严**：C6/C7 对象实测上限 **80 tokens**（≈240 UTF-8 字节，中文≈80 字），超了会 `entry_field_budget_exceeded` → 按 finding 压缩重写整个字段（不许机械截断），然后**重提同一完整批次**。
  2. **每次改动文件后 guide 会回到 `observed_pending`**：作者化前若又编辑了任何文件（含 `tests/tools/*`），需再跑一次 `scope acknowledge --reviewed-by cline` 才能领到候选批次。

- 认知效力（09-27 那轮）：Overview 交付被 Host 中段截断 → `model_attestation=partial`（Challenge 3/10）；按合同不做无保留的「完整系统认知」声明，但 source-bound 工程不受限。想恢复完整认知：`overview_delivery.chunk_tokens` 降到 4000 重跑。

### C2 第一步：种子公告纳入门禁（2026-09-27）

种子公告（`sys_notice`）由 `sql/domain_scene_seed.py` 等**手写**、随 DDL 插进学生包，是可见文案的第四个来源；此前没有任何门禁。

- **判据**：`domain_vocab.notice_slot_findings(sql, schema, domain=)` —— 只在**名词位置**判分叉（`提交X / 我的X / X单 / X记录 / 办理X / X已开放 / X通过后 / 还没有X`，分类轴另用 `按X浏览 / X管理`），避免把「如实登记联系结果」「预约面试」这类**动词用法**误杀；同时查跨域专属名词。
- **上线**：`lexicon_findings(..., seed_sql=)` → `agents_qa._collect_qa_context` 读 `workspace/sql/*.sql` → 进 `p3q`「交付质量摘要」（error 级挡包）。
- **全量实测**：87 条公告，初筛 10 处 → 收敛到 **3 处真分叉**（其余 7 处是动词用法）；已修字面量 2 处（EQUIP 种子「办理领用与归还」→「办理**借用**与归还」，`domain_scene_seed.py:921/1105`）。
- **显式登记（不是静默放过）**：`SEED_NOTICE_KNOWN_PENDING` 记 3 条待 C2 迁移项，迁移时删掉就会被门禁要求一致：
  1. `DOM-FUND`「申报」← 公告「奖助学金申报已开放」由 f-string 拼出；
  2. `DOM-VISITOR`「预约」← 公告「预约通过后出示通行码」同上；
  3. `DOM-EQUIP`「领用」←「开放时间」公告由 `builders_archive.py:256` banner 合成。
- **新测试**：`tests/test_seed_notice_lexicon.py`（74 域零命中 + 2 条反例必红）；新脚本 `tests/tools/check_seed_notice_lexicon.py`、`list_notices.py`、`dump_lex.py`。

**同时自查出并修掉 B1 两个真缺陷**（由这次普查暴露）：

1. 单据壳归一化会造叠词（「点击右上角**归寝归寝签到**」）→ `normalize_slot_words` 增加「前后缀已含解析值首尾」保护；
2. 槽位取错概念：DOM-CHECKIN 的票据标签是「归寝签到」（口令签到），而域自己的话术是「归寝登记」（提交动作）→ `preset_slots` 改为**优先采信域自己单据壳话术里的复合名词**，且材料里的通用簇词不得覆盖它（`copy_authoritative_noun`）。

### C3 结论修正：前端空状态**不需要迁移**（2026-09-27）

原判断（设计稿 §2.1 ⑤「12+ 页写死空状态」）实测**不成立**，两点证据：

1. 学生可见页面（`views/user/**`、门户壳）的空状态**早就走 `labels.*` + schema**，那 90 处「还没有/暂无」绝大多数是**取不到标签时的兜底句**，不是另一套说法；
2. 剩余的写死文案全部落在**能力岛专属页**（`BuybacksAdmin`/`LessonPacksAdmin`/`LossAdmin`/`FrontCare…`/`FundDisburse…`/`CareOptions` 等）：岛不开不挂载，其用语（回收单/课时包/赔付/登记入住/预约队列）是**该岛的功能词**，不构成跨域错词；实测「共享页面里写死域词」命中 **0**。

→ 因此 C3 从「迁移 90 处」降级为「**可选**的进一步收敛」（若要更严，把岛页文案也改走 `schema.labels`）。
→ 真正需要保留的门禁是**兜底句与 schema 默认句同源**（codeQrHint 就是这个坑，已修）；这条由 `test_code_qr_e07::test_code_qr_hint_same_text_on_every_carrier` + 载体口径三测覆盖。

## 专项：存量测试红清零（批 A，2026-09-27）

> 目标：让全量 `pytest` 回到 **0 红**，否则「零回归」无法证明、真红会被噪声淹没。逐条先定性「谁的契约过期」，再改最小一侧。

| # | 症状 | 定性（实测判据） | 修法 | 文件 |
|---|---|---|---|---|
| 1 | `test_delivery_mark` 5 红（`AttributeError: SimpleNamespace has no workspace_path`） | 实现侧过硬：`delivery_block_reason` 直接读 `project.workspace_path`，测试桩用 `SimpleNamespace` | 改防御式读：`getattr(project, "workspace_path", "")` | `app/services/projects.py:167` |
| 2 | `test_schema_testcases::testcase_model` setup ERROR（mojibake 断言） | **pytest 收集事故**：`testcase_model` 被 `from ... import` 进来，名字匹配 `test*` → 当测试函数收集（缺参→fixture 解析失败） | 别名导入 `as build_testcase_model`（顺带放出 5 条被遮蔽用例） | `tests/test_schema_testcases.py` |
| 3 | `test_chrome_theme` 2 红（缺 token / 深色 accent 过浅） | 真缺陷：`doclib.css`/`vote.css` 还在用**旧 token**（`--bg/--accent/…`，全前端已无人消费）→ 这 8 套主题**实际不生效** | 迁到 portal token 套装（`--portal-scheme/mix/bg/ink/…`）；`cinema-night` accent `#d49448`(lum .61) → `#a87b3c`(lum .50) | `skeletons/baseline/frontend/src/styles/themes/{doclib,vote,cinema}.css` |
| 4 | `test_upload_cluster` 3 红（同课题未合并） | 规则过硬：卫星（功能清单）挂靠时被**能力指纹冲突**否决；清单的功能词天然与开题正文不同 | 指纹冲突只用于「题名不像」：`if _fps_conflict(...) and not title_ok: continue` | `app/services/upload_cluster.py` |
| 5 | `test_core_cap_scan::test_asset_mounts_loan_deadline` | 规则过硬：非 LIBRARY/EQUIP 一律「只补 due_at」→ 领用逾期罚款无 `fine_yuan` 落点 | 新增 `_LOAN_SHELL_DOMAINS=(LIBRARY, EQUIP, ASSET)`：领用/借用族开借阅期即完整壳；SLA 型仍只补 due_at | `app/bake/ticket_columns.py` |
| 6 | `test_compose_out_of_mvp::test_attach_accept_writes_composed_out_of_mvp` | 实现退化：docstring 写「该词/**片段**即相关」，代码只剩整词/斜杠片段；题面「人脸**识别**」匹配不到默认项「人脸**考勤**」 | 补 `_default_item_related()`：整项/斜杠片段/词干片段（片段须含 CJK 或 ≥3 位 ASCII，如 GPS/ATS） | `app/bake/capabilities.py` |
| 7 | `test_appoint_from_users::test_scene_blocks_…` | **测试快照过期**：`staff_posts.py:206` 明写「MEDIA 默认双角色，开题写编辑/权限划分才挂 content_ops」 | 断言改为：校园无角色材料 → False；校园+「运营编辑/权限划分」→ True；商业仍 False | `tests/test_appoint_from_users.py` |
| 8 | `test_ai_assistant_bake::test_all_ai_skins_…`（1/50 皮） | **测试快照过期**：书皮问句已由「续借与逾期怎么办」改为「**逾期与催还怎么办**」（与产品 `deadline_label=逾期催还` 同词） | 更新该快照（其余 50 皮逐条比对无差异） | `tests/test_ai_assistant_bake.py` |
| 9 | `test_student_api_smoke::test_gate_fail_detail_uses_data_message` | **测试桩缺契约**：gate 自检只在「单据主链域」跑（`_ticket_flow_keys`），桩只给 `{"domain": …}` → 整步 skip，测不到 detail | 桩补 `gate.flow_api{apply,approve,return}` | `tests/test_student_api_smoke.py` |

**遗留说明**：`PermissionError: Temp\pytest-of-*` / `WinError 145 目录不是空的` 是**并发 pytest 抢临时目录**的环境噪声（单跑即绿）；复跑请用独立 `--basetemp`，别并行开两个 pytest。

### 新对话开场（话术层专项）

```
继续 graduate_factory_v3。先读 HANDOFF.md「专项交接：话术层修复」与 docs/surface-lexicon-design.md（含 §0 硬性要求、§12 库内普查）。
已完成批 A（两条素材口径）；现在按顺序做 B1 话术层 → B2 allow* 渲染分支 → C error 级门禁，同批交付。
硬约束：所有域都吃到（只改 choke point）、修复后不可复发；验收＝74 域包全量脚本 + 反例注入必红 + goldens 重生成 + 三栈编译 + 105 门禁 + gate_e2e 7 条转绿。
```

## 专项交接：persistence 三端骨架（2026-12-25 收口）

**结论**：jdbc / mybatis / jpa 三端 Store 面齐全，且真包矩阵全绿。

- 门禁：`scripts/check-skeletons.ps1`（一命令四项：缺副本 / 缺方法 / JDBC 残留 / 全骨架 `mvn -o compile`）。baseline 需转换 99 个 Store；jdbc、mybatis、jpa 三链均 0 缺 · 编译通过。
- 真包矩阵：`backend/scripts/probe_three_persistence_bake_compile.py --canary`，10 族代表域 × 3 端 = 30 包，`fail=0`。
- 补过的洞：mybatis 11 个 Store 副本 + 4 文件 6 个 public static 方法 + `SeatStore` 3 处 `db()`；jpa 19 个 Store 副本 + 3 文件 17 个方法 + `AiAssistantStore` 从 baseline 重生成。
- 顺带修：`policy_lean._FIELD_DECL` 不识别「有 `@Value`、无初始值」字段（`private int ticketRefundCutoffMinutes;`），无单据域残留 1 个 ticket 死字段 → 整包被洁净检查拒。改成初始值可选，加 `tests/test_policy_lean_binder_fields.py`。HEAD 上同类为 339/351 处，属老洞。

**未收口（未动）**

1. 副本生成仍有两条通道：mybatis 走 `scripts/sync-mybatis-overlay.ps1`，jpa 走 `data/_port_jpa_stores.py`（一次性）。要消掉第二条才算单源。
2. `backend/tests` 8 条红：`test_binder_reads_ticket_policy_not_yml` 已在 HEAD 快照复现，属老红；`test_project_delete` / `test_sample_pack_bake_smoke` 未逐个对照 HEAD。
