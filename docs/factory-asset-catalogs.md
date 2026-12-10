# 工厂可维护资产台（词表同构能力）

> **本文只负责**：描述一类**新功能方向**——工厂内维护结构化资产，bake / 门禁 / 控制台消费，少改学生 ZIP。  
> **不负责**：论文图几何（parked **m**）、题名库接线（**j**）、运营台产品化 UI（**p**）、Surface Lexicon 运维尾债（**e**）。那些是别的单。  
> **范本**：`factory_zh_lexicon` → bake `COMMENT` + 侧栏「词表维护」（2026-11-16）。  
> **状态**：方向册 · **波次 A+B+C+D+#14 已齐**；**波次 F·68 域加厚已齐**；**仅余 #13 功能名台**待令（资产台可维护，不烤 68 包）· 见 [`parked-work.md`](./parked-work.md) 碎另案 **q**。  
> **口令**：`做资产台` / `做资产台 #n` / **`做功能名台`**（=#13）；`做 68 域加厚`（F 已关，返工再用）。  
> **索引**：[README.md](./README.md)

---

## 0. 为什么要单独立册

省人工有两条路：

| 路 | 例子 | 本文？ |
|----|------|--------|
| **把未做完的债做完** | D1 图可读、canary 错域、题名库落地 | 否（parked 已有号） |
| **新长一类「工厂资产」** | 列英文、中文进词表、出包自动 COMMENT | **是** |

本册只谈第二条：像词表那样，每做一个，工厂多一张可扫缺口、可迁入、可测钉的表；学生包只读注入结果。

---

## 1. 范本解剖（词表 → COMMENT）

### 1.1 五段合同（新资产必须对齐）

| 段 | 词表怎么做的 | 新资产也要有 |
|----|--------------|--------------|
| **真源** | 库表 `factory_zh_lexicon`（kind/key/zh） | 工厂库或版本化 JSON，**不是**骨架里散落字符串 |
| **迁入** | 从 `er_zh` 首迁（一种子） | 从现有硬编码扫一遍进台，禁止双真源长期并存 |
| **注入** | bake `annotate_sql_comments`；图保存可回写 | bake 写 SQL / schema JSON / 菜单 / README 片段 |
| **维护面** | 控制台侧栏：列表 / 迁入 / 扫缺口 / 增改删 | 同级工具条能力；缺口可扫 |
| **闸** | 单测 + 可选出包对账 | 开了宣称 → 包内必须有；关了或未挂 → 不得残留 |

### 1.2 硬边界（学词表时一起学）

1. **改工厂，不改当面 ZIP** 消红。  
2. **所有修复针对全域全皮**：机制一套、各域填自己的键值；首刀可以先挂 1～2 域**验证合同**，收工前合同与闸必须能罩全族，禁止「只给 SHOP 开一张旁路表」或单域永久特例。  
3. **学生可见文案**走**本域业务角色**口吻（谁在用哪个端，就说谁会说的话）；工厂腔（开题、bake、DOM-*）不进包。口径真源：`.cursor/rules/student-copy.mdc`（「店员/买家」仅为交易域举例；**规则范围仍是全域**）。  
4. **LLM 可建议稿，不可当唯一真源**；可复现规则收进台 + 测。  
5. **未立项注入路径，不许开对外开关**（与 tech-stack / capability 纪律一致）。  
6. **真源是工厂库表**（`factory_zh_lexicon` / `factory_status_copy` / `factory_dict_values`），起服 `create_all` + lifespan **只追加**缺主键种子；已有行（含 `manual` / `scan` / `migrated`）**禁止**被种子 UPDATE。控制台「导入初始」同口径。进程缓存只作库快照，不得用种子缓存冒充库。

> **口吻按域 ≠ 修复按域切开。** 租用域说「租用者」，交易域说「买家」——那是键值内容；表结构、bake、侧栏、闸是全厂一份。

### 1.3 判定「算不算同构」

同时满足才算本册范围的选项：

- 人工今天仍在**按包或按页**改同一类内容；  
- 内容能抽成 **(作用域, 键) → 值**；  
- bake 有明确落点（文件/列/JSON 键）；  
- 能写「扫缺口」：键在包里出现、台里没有 → 红。

不满足的（例如「把模块图拖好看」）不进本册主表，最多在 §6 一笔带过「别和本册混开」。

---

## 2. 选项总表（14）

优先级：影响「每单都碰」的可见面 / 演示链 > 材料旁注 > 答辩装饰。

| # | 资产名 | 键空间（示意） | bake 落点 | 省什么人工 | 建议波次 |
|---|--------|----------------|-----------|------------|----------|
| 1 | **状态机话术表** | `domain × status_code` → 名/按钮/空态 | 列表徽章、操作钮、`schema.labels`、README 状态段 | 少逐页改状态文案、少答辩点了没事 | **P0 首刀** |
| 2 | **字典 / 枚举值台** | `domain × dict_key × value` | lookup 种子 + 下拉 options 同源 | 少页面写死选项、少造库外值 | **P0** |
| 3 | **演示剧本种子** | `domain × skin? × step` | 种子 SQL + 「演示自检」API | 少手编演示数据、少空工作台 | **P0** |
| 4 | **字段控件语义台** | `field_key` → widget | `archiveFieldWidget` + 手写页对账 | 少逐页挑日期/数字控件 | P1 |
| 5 | **岗位 × 菜单矩阵台** | `domain × role × menu_id` | 三套 menus / Store | 少漏挂菜单 | P1 |
| 6 | **API / 错误码中文台** | `error_code` → 一句 | Java 消息、toast、论文摘录 | 少英文进界面、少论文另写 | P1 |
| 7 | **业务规则参数台** | `domain × rule_id` → 数/单位 | SQL 默认、配置页、宣称闸 | 少规则硬编码分叉 | P1 |
| 8 | **表关系叙事句** | `table_a–table_b` → 一句中文 | E-R/类图旁注、论文库设草稿 | 少手写「订单与明细」 | P2 |
| 9 | **测试账号卡** | `domain × role` → 账号三步 | README + 登录提示 + 用户种子 | 少每包改说明书账号 | P2 |
| 10 | **开题 → 开关建议卡** | 扫词证据 → 建议 addons | 匹配页勾选落确认；未确认不默认瞎开 | 少对照开题拨开关 | P1（与匹配确认叠） |
| 11 | **论文图题 / 图注模板** | `diagram_kind × domain` | 出图标题；Overrides 只改展示 | 少图题串台 | P2 |
| 12 | **能力岛说明卡** | `cap_id` → README 段 + 入口 | 开则必有说明；关则必无 | 少 README≠实包 | P1 |
| 13 | **功能名 / 近义折叠台** | `feature_id` → 规范 zh + aliases | `spec.features[].name`；模块图/匹配卡同源 | 少同能力双名、少清单不像产品 | **波次 E · 已立项** |
| 14 | **用例描述流程台** | `kind × face?` → name/summary/flow 句 | 论文用例描述表；与序列动词同族 | 少 `.py` 里堆事件流中文、少演艺/影院再写死 | **波次 E · 已齐** |

下文 §3～§5 把 **#1～#3** 写细到可开工；其余 §6 保持「够排期、不够开工」深度，避免册比代码还厚却零提交。

---

## 3. 选项 #1 · 状态机话术表（细案）

### 3.1 问题

同一状态码在列表、详情按钮、用户端进度、README 里各写各的；换域（租用/借阅/报修/订单）更容易串词或英文码露脸。

### 3.2 真源形状

```text
factory_status_copy
  domain_id   | 如 DOM-SHOP / * 表示跨域壳
  machine_id  | 如 order / ticket / borrow
  status_code | pending / paid / …
  label_zh    | 列表徽章
  action_zh   | 主按钮（可空）
  empty_zh    | 该态下列空时一句（可空）
  for_roles   | admin,staff,user 子集
  source      | migrated | scan | manual
```

### 3.3 迁入

- 从基线 Vue / `schema.labels` / 各域 soft 文案扫 `status` 字面量。  
- 与现有 `ticket_copy_text` / Surface Lexicon **分工**：本台管**状态码↔话术**；Surface 管分类轴、公告槽等页面 slot。禁止两处各维护「待支付」。

### 3.4 注入

- bake 写 `schema.statusCopy`（或并入现有 labels 树，但键合同固定）。  
- 基线组件只读 schema；禁止再写死中文状态名（闸扫）。

### 3.5 维护面

侧栏「状态话术」：按域筛选、扫缺口（包内出现的 status 无行）、批量迁入。

### 3.6 验收钉

- 单测：已知域至少 N 个 status 有中文；禁学生包硬编码表（抽若干路径）。  
- 出包可选：`p3` 类对账「menus/API 状态 ⊆ 台账」。

### 3.7 不做

- 不改状态机迁移边（谁能点谁）——那是能力/权限，另册。  
- 不靠 LLM 每包现场编状态名。

---

## 4. 选项 #2 · 字典 / 枚举值台（细案）

### 4.1 问题

分类、工单类型、优先级等：种子 SQL 一份、前端 `options` 一份、筛选又一份；控件闸禁止 `allow-create` 后，缺统一选项真源更痛。

### 4.2 真源形状

```text
factory_dict_values
  domain_id | skin_id? | dict_key | value_code | label_zh | sort | enabled
```

`dict_key` 例：`product_category`、`ticket_priority`、`refund_type`。

### 4.3 与控件闸关系

- 下拉 / 筛选 **只**消费本台（或本台 bake 出的 lookup）。  
- `filterable` 仍允许；`allow-create` 仍禁止。  
- `form-controls` 契约可增：基线里业务枚举必须来自 `dict:` 引用或 schema 注入块。

### 4.4 注入

- SQL：`INSERT` lookup / category 种子。  
- 前端：`schema.dicts[dict_key]`。  
- 管理端「分类维护」若已有页面：读同一 API 形状，避免第三真源。

### 4.5 扫缺口

- 开题或皮要求的分类名不在台 → 缺口。  
- 包内出现的 `value_code` 不在台 → 缺口。

### 4.6 首刀范围

先交易组 + 报修组各 1～2 个 `dict_key` 跑通，再全族扩。禁止一上来 68 域灌满空壳。

---

## 5. 选项 #3 · 演示剧本种子（细案）

### 5.1 问题

程序链通了，答辩仍空：仪表盘无单、用户端无可办事项、管理端无待办。种子散落在巨型 `domain_scene_seed.py`，人难维护「五分钟剧本」。

### 5.2 真源形状

```text
factory_demo_script
  domain_id | skin_id?
  script_id | 默认 default
  step_no   | 1..k
  role      | user/staff/admin
  title_zh  | 这一步叫什么（学生可见可进 README）
  need_rows | JSON：表 → 最少行数 / 关键状态
  seed_fragment_id | 指向可拼 SQL 片段或 cap ensure
```

另可有控制台只读「自检结果」不进 ZIP。

### 5.3 注入与自检

- bake：按 script 拼/点名已有 seed 片段，保证最少行。  
- 工厂预览或质检：「演示自检」跑 need_rows（可对预览库或对 SQL 静态断言）。  
- README：自动生成「建议演示顺序」小节（文案无工厂腔）。

### 5.4 与工作台种子债关系

历史上「工作台空图」类问题（parked **i** 已修）证明：**种子充分度是功能，不是单包补丁**。本选项把「充分度」升成可维护剧本，而不是再堆 `_SEEDS` 魔法字符串。

### 5.5 不做

- 不替代 Playwright 全站点点点（那是验收自动化，可另立）；本台保证**数据前提**。  
- 不发明开题没要求的营销链路。

---

## 6. 其余选项（排期级）

### 6.1 #4 字段控件语义台

把 `archiveFieldWidget` 的映射升到可维护台 + 扫「日期列仍用 el-input」。与 [`form-controls.md`](./form-controls.md) 同一语义表；本台是维护面，细则册仍是口径真源。

### 6.2 #5 岗位 × 菜单矩阵台

可视化勾选 `role × menu`，bake 生成 menus；扫「能力开了菜单无入口」。注意与 X-ORG 岗位菜单能力对齐，勿第二套 RBAC。

### 6.3 #6 API / 错误码中文台

`FACTORY_UI_FORBIDDEN` 管工厂腔；本台管**业务错误码**学生句。Java `MessageSource` 或统一 JSON 注入。

### 6.4 #7 业务规则参数台

超时天数、预约提前量、积分倍率等：开题扫词命中则台里要有默认值且写入包；宣称「支持超时」则门禁查数列/配置。

### 6.5 #8 表关系叙事句

补在 `er_zh` 旁：边不只几何，还有一句人话。服务论文「数据库设计」，不替代结构对账。

**菱形联系动词**（2026-12-09 收台）：与旁注分家。真源 `factory_er_rel_verb` + 种子 `asset_seeds/er_rel_verbs.json` + 侧栏「E-R联系动词」；`er_labels._rel_zh_from_via` 只读台，禁止再堆硬编码词典。键形：via / 子表 right / 父表 left + 后缀/词干；具体规则分 ≥50 优先于开题 `verbs.apply`。

**可见才写名 / 联系类型手改**（2026-12-09）：sample 裁切后 `scrub(..., refresh_weak=True)` 按画面实体重算弱默认；产物页联系名/基数仅当两端实体在模型中；基数推断为推荐，手改写入 `er_labels.json` → `relation_cards`（仅 1/n/m）。

### 6.6 #9 测试账号卡

每域固定演示账号与三步；与 #3 剧本角色列对齐。

### 6.7 #10 开题 → 开关建议卡

匹配确认页：证据列表 + 建议 addons；人工勾选落确认。低置信仍走「已人工核域」。**不是**自动改开题。

### 6.8 #11 论文图题模板 ✅ 2026-11-23

`diagram_kind × domain` → `title_tpl`（`{name}`）；`factory_diagram_title` + 侧栏「论文图题」+ bake `schema.diagramTitleTemplates`；类图/序列/活动/架构/模块出图读模板。几何仍归 parked **m**。

### 6.9 #12 能力岛说明卡

每个 `cap` 一段学生 README + 菜单入口 id；`addons.X=true` ⇒ 说明与入口必在；`false` ⇒ 必不在。对假宣称闸是正向补全。

### 6.10 #13 功能名 / 近义折叠台（立项 · 2026-11-26）

**问题**：`order_extras` / `*_thicken` 各挂近义中文名 → 匹配卡 `features` 像开了俩功能（行为只有一套）。

**过渡钉**（已落地、勿拆）：[`backend/app/bake/features/feature_names.py`](../backend/app/bake/features/feature_names.py) — `FEATURE_ALIAS_GROUPS` + `collapse_feature_aliases` / `ensure_feature`；测 `test_feature_names`。

**正式台（未开）五段**：

| 段 | 目标 |
|----|------|
| 真源 | `factory_feature_name`（`feature_id` / `zh` / `aliases_json` / source） |
| 迁入 | 从 `FEATURE_ALIAS_GROUPS` + 扫 `_add_feature("` 字面量首迁；只追加 |
| 注入 | bake/`attach_accept` 挂名只走 id→zh；产物 `features[].name` = 台内规范名 |
| 维护面 | 侧栏「功能名」：列表 / 迁入 / 扫缺口（代码字面量 ∉ 台 → 红） |
| 闸 | 近义双挂禁进产物；`test_feature_names` 改读台 |

**口令**：`做功能名台` / `做资产台 #13`。  
**不做**：本刀不迁 `schema.labels` / Surface Lexicon；不借机全厂扫几百条 `_add_feature` 进台（首刀只迁别名组 + 合同）。

### 6.11 #14 用例描述流程台（已齐 · 2026-11-26）

**问题**：论文用例描述表事件流曾整段堆在 `usecase_descriptions._flow_spec`；演艺≠影院只能改代码。

**五段**：

| 段 | 落点 |
|----|------|
| 真源 | `factory_usecase_flow`；种子 `asset_seeds/usecase_flows.json`（kind × face=`*`/`performance`/`cinema`） |
| 迁入 | 首迁原 `_flow_spec` + 票务皮分叉；另收 68 域专菜单（`my_archive`/`peer_tickets`/资金公示拨付/成绩/成交等），禁再落 `open` 冒烟 |
| 注入 | `_flow_spec` → `usecase_flows.resolve_flow_spec`；渲染器无业务事件流整句 |
| 维护面 | 侧栏「用例流程」；导入种子 / 检查种子 / **扫 68 域** |
| 闸 | `test_usecase_flows`（含 `catalog_domain_gaps` 零缺口）+ `test_schema_usecase_descriptions` |

**不做**：用例图几何；`_KIND_PRIORITY` 数字不迁台；不重做序列图动词合同。

---

## 7. 建议落地顺序

```text
波次 A（先证明同构可复制）✅ 2026-11-19
  #1 状态机话术表  →  ticket(*) + order(DOM-SHOP) 五段合同
  #2 字典台        →  refund_type(SHOP) + ticket_priority(*)；基线读 schema.dicts

波次 B（直接降跟单）✅ 2026-11-20
  #3 演示剧本种子  →  68 域 default 剧本 + 侧栏「演示剧本」+ bake `schema.demoScript`

波次 C（匹配 / 诚实交付）✅ 2026-11-21
  #10 开关建议卡  →  factory_addon_suggest + 侧栏「开关建议」+ 匹配页建议卡
  #12 能力说明卡  →  factory_cap_card + 侧栏「能力说明」+ README 注入 / 宣称针
  #6 错误码中文   →  factory_error_copy + 侧栏「错误码中文」+ error-messages.json

波次 D（材料与控件加固）· #4+#5+#7+#8+#9 ✅ 2026-11-21
  #4 控件语义  →  factory_widget_hint + 侧栏「控件语义」+ 投影 fieldWidgetRules.js / archiveFieldWidget
  #5 菜单矩阵  →  factory_menu_matrix + 侧栏「菜单矩阵」+ bake 补齐 schema.menus
  #7 规则参数  →  factory_rule_param + 侧栏「规则参数」+ schema.ruleParams（落点键仅补缺）
  #8 表关系叙事 →  factory_er_edge_copy + 侧栏「表关系叙事」+ schema.erEdgeCopy
  #9 测试账号  →  factory_demo_account + 侧栏「测试账号」+ schema.demoAccounts
  #11 论文图题 →  factory_diagram_title + 侧栏「论文图题」+ schema.diagramTitleTemplates ✅

波次 E（清单像产品 · 论文材料句）
  #14 用例描述流程 ✅ 2026-11-26 → factory_usecase_flow + 侧栏「用例流程」；68 域菜单零缺口
  #13 功能名台  · 待令 →  factory_feature_name + 侧栏；迁入 feature_names.py；扫缺口闸
  口令：做功能名台 / 做资产台 #13

波次 F（68 域加厚 · 资产台可维护 · 不烤 68 包）
  目标：catalog 每 DOM 在答辩敏感面上有具名台行 + 扫 68 域零缺口；侧栏可改；种子只追加
  F1 测试账号 ✅ 2026-11-26 → 68×三端具名昵称/提示；catalog_domain_gaps；侧栏「扫 68 域」
  F1b 动作词   ✅ 2026-11-26 → 补 DOM-SHOP order 动词；catalog_domain_gaps 扫 68 域 schema
  F2 状态话术 ✅ 2026-11-26 → 有状态机的域全具名（专名+缺码从 * 抄齐）；catalog_domain_gaps；侧栏「扫 68 域」
  F3 字典/菜单 ✅ 2026-11-26 → 单据域 ticket_priority 具名 + 订单域 refund；菜单 always_on×68 具名；具名盖 * 合并；两侧栏「扫 68 域」
  口令：做 68 域加厚（波次 F 已齐）
```

每波次收工标准：五段合同齐 + 对口 pytest 绿 + HANDOFF 记一笔；**禁止**只写文档勾已齐。

---

## 8. 明确不进本册主线的事

| 项 | 原因 |
|----|------|
| 论文图厂内几何（**m** / D1） | 排版债，不是「键→值」资产台 |
| 今年题名库接线（**j**） | 匹配辅助数据，专册已有 |
| Surface Lexicon 运维尾（**e**） | 已有设计与批次，本册不重开 |
| 运营台阶段机 UI（**p**） | 控制台交互，不是 bake 资产 |
| 多操作者 / 行为验证码 / 小票打印 | ROI 或另册；打印可将来挂 #3 剧本一步，但不单独立资产名抢坑 |

---

## 9. 与现有模块的挂接（开工时先搜家）

| 资产 | 先搜再改 |
|------|----------|
| #1 状态话术 | `ticket_copy_text.py`、`schema.labels`、Surface Lexicon |
| #2 字典 | lookup 种子、`form-controls`、`archiveFieldWidget` |
| #3 剧本 | `domain_scene_seed.py`、workbench seed 测、预览自检 API |
| #4 控件 | `docs/form-controls.md`、`archiveFieldWidget.js` |
| #10 建议卡 | Match 确认页、`proposal_lexicon`、validation-loop 核域 |
| #12 说明卡 | `docs/capabilities.md`、README bake、假宣称闸 |
| #13 功能名 | `feature_names.py`、`*_thicken` `_add_feature`、`order_extras`、匹配卡 `features` |
| #14 用例流程 | `usecase_descriptions._flow_spec`、`diagram_verbs` / `diagram_flow.json`、`docs/invariants.md` 论文图动词 |
| #6 错误码 | `ErrorCode` / `ErrorMessages`、bake `error-messages.json` |
| #4 控件语义 | `fieldWidgetRules.js`、`archiveFieldWidget.js`、`form_controls_widget`、`docs/form-controls.md` |

**能修原路径就修原路径**；真没有家再新建 `factory_*` 表 + `services/` + 侧栏页（对齐词表家谱）。

---

## 10. 修订

| 日期 | 说明 |
|------|------|
| 2026-11-26 | **F3 字典/菜单**：单据域优先级具名、租车/酒店售后类型；菜单 always_on×68；`_domain_rows` 具名盖 `*`；测 `test_dict_values` / `test_menu_matrix` |
| 2026-11-26 | **F2 状态话术具名**：schema 暴露的 order/ticket/reservation 全具名；`catalog_domain_gaps` + 侧栏「扫 68 域」；测 `test_status_copy` |
| 2026-11-26 | **波次 F 开刀**：测试账号 68 具名 + SHOP 动作词；`catalog_domain_gaps`；口令 `做 68 域加厚`（不烤包） |
| 2026-11-26 | **#14 用例描述流程台五段齐**：`factory_usecase_flow` + 侧栏；渲染器只读台；68 域菜单 `catalog_domain_gaps` 零缺口；测 `test_usecase_flows` |
| 2026-11-26 | **#13 功能名台立项**：过渡钉 `feature_names.py` 已收近义双挂；正式台波次 E 待令 `做功能名台` |
| 2026-11-21 | **#9 测试账号**：`factory_demo_account` + 侧栏「测试账号」；bake `schema.demoAccounts`；测 `test_demo_accounts`；与 #3 角色对齐 |
| 2026-11-21 | **#8 表关系叙事**：`factory_er_edge_copy` + 侧栏「表关系叙事」；bake `schema.erEdgeCopy`；测 `test_er_edge_copy`；≠ 结构对账 / 几何 |
| 2026-11-21 | **#7 规则参数**：`factory_rule_param` + 侧栏「规则参数」；bake `schema.ruleParams` / 落点键仅补缺；测 `test_rule_params` |
| 2026-11-21 | **#5 菜单矩阵**：`factory_menu_matrix` + 侧栏「菜单矩阵」；bake 收束补齐 `schema.menus`；测 `test_menu_matrix`；不另起 RBAC |
| 2026-11-21 | **#4 控件语义**：`factory_widget_hint` + 侧栏「控件语义」；bake 投影 `fieldWidgetRules.js`（工厂台规则形不进 ZIP）；测 `test_widget_hints`（含台↔投影等价） |
| 2026-11-21 | **#4 投影收口**：ZIP 只留学生腔关键词表；`schema.fieldWidgetRules`；删 `widgetHints.json` |
| 2026-11-21 | **#6 错误码中文**：`factory_error_copy` + 侧栏「错误码中文」+ bake `error-messages.json` / `schema.errorCopy`；测 `test_error_copy`；骨架 FALLBACK 与种子对账 |
| 2026-11-21 | **#12 能力说明**：`factory_cap_card` + 侧栏「能力说明」；`addons` README bits 改读台；宣称针诚实校验；测 `test_cap_cards` |
| 2026-11-21 | **#10 开关建议**：`factory_addon_suggest` + 侧栏「开关建议」+ `stack_scan`/`匹配确认`建议卡；种子外置；测 `test_addon_suggest`；建议不自动落确认 |
| 2026-11-20 | **#3 演示剧本**：`factory_demo_script` + 侧栏「演示剧本」+ bake `schema.demoScript`；种子 68 域外置 JSON；测 `test_demo_scripts`；迁入 `source=migrated` 只追加 |
| 2026-11-19 | **#1 状态话术**：`factory_status_copy` + 侧栏「状态话术」+ bake `schema.statusCopy` / 盖 `entities.*.states`；种子 `*` ticket + `DOM-SHOP` order；测 `test_status_copy` |
| 2026-11-16 | 立册：十二选项 + #1～#3 细案；落入 parked **q**；口令 `做资产台` |
| 2026-11-16 | §1.2：澄清「店员/买家」仅为交易域举例；全文改为本域业务角色口吻 |
| 2026-11-16 | 与 `student-copy` 规则对齐（规则已改本域本端口吻并 sync Trae） |
| 2026-11-16 | §1.2 钉死：修复范围全域全皮；口吻按域 ≠ 机制按域切开 |
