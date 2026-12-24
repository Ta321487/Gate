# 文档库索引

> **本文只负责**：专题导航（一文一事）。  
> **产品总览 / 启动**：[../README.md](../README.md) · **新对话交接**：[../HANDOFF.md](../HANDOFF.md)

看不懂域、皮、能力、功能，或分不清三套「A/B/C」：先读 [**概念地图**](./concept-map.md)。下面是按专题排列的账本。

每个专题只承载一种叙事；不要把能力表、审计红灯、开题对照写进同一文件。

---

## 工厂核心

| 文档 | 何时读 | 状态 |
|------|--------|------|
| [concept-map.md](./concept-map.md) | **域 / 皮 / 能力 / 功能**怎么分，三套编号各指什么，下一本打开哪份 | 入口 |
| [product-form-maturity.md](./product-form-maturity.md) | **内部工具 → 软件公司级产品**：成熟度；**整厂**产品形态 §2.4.5（W1～W15）；构图 §2.5；§4·P；用语 O | 活表 · 形态 `整厂产品形态` · 构图 `收卡片墙` |
| [console-product-surface.md](./console-product-surface.md) | **运营台构图 / 收卡片墙**：S1～S7、V1～V8；与 §2.4 交互层分离 | 手册已齐 · UI 待令 |
| [glossary.md](./glossary.md) | 旧绰号 → 标准名（O1） | 控制台主路径已跟 |
| [release-checklist.md](./release-checklist.md) | 发版检查单（C2 / F2） | 声称无人值守前勾选 |
| [capabilities.md](./capabilities.md) | 查 **cap id** 与挂载口径（域默认 / 开题才挂 / 壳附带） | 活表 |
| [domains.md](./domains.md) | 查 `DOM-*` 分组（**A～F 具名 → G 真交叉 → H 兜底**）与**域默认**能力组合、GENERIC/ARCH、Path B | 活表 |
| [difficulty-tiers.md](./difficulty-tiers.md) | 开题可写到哪一层（L0–L3）、加价边界 | 活表 |
| [invariants.md](./invariants.md) | 库表 6–15、3NF、论文图口径、总管/子管/员工槽位、学生端持久化 | 活表 |
| [tech-stack-delivery.md](./tech-stack-delivery.md) | 技术栈轴出包契约（jdbc/mybatis/jpa、Security 等） | 细则档案 |
| [redis-delivery.md](./redis-delivery.md) | 学生包 **Redis** 接入落点（Session 交齐；全域横切；扫词/叠层/门禁） | 规划册 · 未落地 |
| [ai-assistant-delivery.md](./ai-assistant-delivery.md) | 学生包 AI 助手岛交付契约 | 细则档案 |

## 交付与接单

| 文档 | 何时读 | 状态 |
|------|--------|------|
| [delivery-audit-rules.md](./delivery-audit-rules.md) | **怎么审**交付：主链路、红灯、老板小卡 | 活表 |
| [domain-skin-gap-analysis.md](./domain-skin-gap-analysis.md) | 换皮 **ID 册**与进度（M/S/P/C）；不论功能库存 | 活表 |
| [domain-skin-onboarding.md](./domain-skin-onboarding.md) | 域/皮 **接入施工清单**（与上行进度册分工：本册管「改哪」，上行管「齐没齐」） | 活表 |
| [opening-feature-delivery-map.md](./opening-feature-delivery-map.md) | 开题密功能 → 落点（已实现/扫词开/**待补**/不支持） | 活表 |
| [group-thicken-archives-1-1-to-1-5.md](./group-thicken-archives-1-1-to-1-5.md) | **§1.1～§1.5 加厚复盘**（借用/跟进/报修/报名/审批；明细仍以地图为准） | 已收口档案 |
| [trade-thicken-batch.md](./trade-thicken-batch.md) | **§1.6 交易组加厚** | 已收口档案 |
| [reserve-thicken-batch.md](./reserve-thicken-batch.md) | **§1.7 预约组加厚** | 已收口档案 |
| [content-thicken-batch.md](./content-thicken-batch.md) | **§1.8 内容组加厚** | 已收口档案 |
| [interact-thicken-batch.md](./interact-thicken-batch.md) | **§1.9 互动/匹配组加厚** | 已收口档案 |
| [crosscut-delivery-batch.md](./crosscut-delivery-batch.md) | **§0 通识横切**清待补（一轮一簇；非域组 thicken） | 批次册 · X-AUTH～X-UX 已齐；打印/灯箱等为基线体验；档案 Excel 已是 xlsx |
| [domain-group-ui-styles.md](./domain-group-ui-styles.md) | 域组 **UI 表面**选型（ASCII / 对标 / §0.0 闸） | 选型册 · 九组已接线 |
| [shell-color-swatch-pool.md](./shell-color-swatch-pool.md) | **壳色色点池 / 有限自配**：行业配色非担保；主色+点缀点选；池养护与 LLM 边界 | P0～P3 已接线 |
| [ui-look-thicken-batch.md](./ui-look-thicken-batch.md) | **UI 观感加厚**（公共壳 + 各组主表面；**68 域台账**） | 再磨已收口 |
| [vue-split-batch.md](./vue-split-batch.md) | **Vue 大文件拆分**（`.setup.js` + `.css`；合读护栏） | 已收口 |
| [ui-layout-prebake-gate.md](./ui-layout-prebake-gate.md) | **布局一眼病规则与闸**（几何；起包前全表） | D1～D5 已齐（助手+工厂反应） |
| [form-controls.md](./form-controls.md) | **可交互控件规则**（选型；下拉可筛选、禁造库外值） | 口径册 · C0～C5 已齐 |
| [ui-domain-diagnosis.md](./ui-domain-diagnosis.md) | **诊断结果台账**（68 域 L/C 勾选；不写细则） | 68 双 OK（共享 L 已消红） |
| [parked-work.md](./parked-work.md) | **搁置工作**台账（大线 + 碎另案） | 活表 · 大线 4（#3+#4 全族已收口）· 碎另案 f 已修 |
| [cohort-opening-title-map.md](./cohort-opening-title-map.md) | 今年选题 → 成品域/皮；只代表今年，按册一点点长 | 方向册 · 工厂未改（见搁置 j） |
| [opening-align-gate.md](./opening-align-gate.md) | **开题对齐门禁**：A 白名单 + B 扫词 + C cap（登记表双向） | **全族 A/B/C 已齐**（见搁置 #3/#4） |
| [ai-opening-delivery-map.md](./ai-opening-delivery-map.md) | 开题 AI 表述 → 助手岛产出 | 活表 |
| [capability-expansion-batch.md](./capability-expansion-batch.md) | E-01～E-14 扩岛批次 | 已收口档案（勿当当前主线） |
| [soft-fail-scan.md](./soft-fail-scan.md) | 静默失败 /「不对接＝免做」扫描 | 已收口清单 |
| [staff-posts-cross-domain.md](./staff-posts-cross-domain.md) | 跨域通用岗位 · 岗↔界面审计 | 梳理表 |
| [immersion-corners.md](./immersion-corners.md) | 沉浸感边角（毕设加分，非门禁） | 非强制清单 |
| [surface-lexicon-design.md](./surface-lexicon-design.md) | 话术层设计记录（现网 `ticket_copy_text` + `schema["lex"]`） | 批 A/B/C 已落地；下文是设计过程 |
| [factory-asset-catalogs.md](./factory-asset-catalogs.md) | **工厂可维护资产台**（词表同构：状态话术/字典/演示剧本等） | 方向册 · 未开工 · parked **q** |
| [role-boundary-copy-batch.md](./role-boundary-copy-batch.md) | **换开题抗性诚实账** + **角色边界（L4）**按域族收成结构闸 | 批次册 · §0 常读；`trade`～`fallback` **十组已齐**；L2/L5 仍是长尾 |
| [pack-overrides.md](./pack-overrides.md) | **出包微调（Overrides）**：八张材料手调、重 bake 重放、UI 定稿、闸与现网统一 | **P0～P3 已推送**；手调类图重叠去簇不回写盘（P0 验收） |
| [student-pack-hotfix-land.md](./student-pack-hotfix-land.md) | **当面学生包热修落地**：禁整文件盖骨架；手术补丁、无 BOM、compile 验收 | 现行 · 擦包验专用 |
| [thesis-diagram-export.md](./thesis-diagram-export.md) | **论文图同源导出**：SVG / Mermaid / Draw.io；正确性红线；几何债延期 | 活表 · M0/M1 开工 |
| [drawio-arrange-my-diagram.md](./drawio-arrange-my-diagram.md) | **draw.io 学习（只对工厂用）**：整理≠重排；无落点不学；对照导出/parked m | 学习笔记 · 非实现册 |
| [material-function-diagram.md](./material-function-diagram.md) | **材料功能清单 → 程序 / 功能图 / 第 4 章**：两份清单取舍、措辞合并、序列图从功能图取 | 已按册改解析与出图 |
| [thesis-absorb.md](./thesis-absorb.md) | **论文吸收 / 终稿吸收**：终稿→厂库→覆盖三态→喂助手；同材同果；控制台 `/thesis-absorb`；不出包、不硬匹配；`draft_schema_sql` 落库 | **产品已落地**（抽取 ≥42）；架构图已同步；图 OCR 仍可选 |
| [llm-determinism.md](./llm-determinism.md) | **工厂 LLM 硬原则**：不确定→确定性；审类闸先行、生成类校验回退 | 现行 |
| [validation-loop-hardening.md](./validation-loop-hardening.md) | **校验闭环加固**：假宣称/错域词 error、FAQ 默认关润色、低置信/GENERIC 强制核域 | **批 1～4 已齐** · 待提交 |
| [id-scheme-contract.md](./id-scheme-contract.md) | **编号合同**：三层；吸收 `#N`+`gf-ta`；学生包 `BizCodeIssuer` | **D1～D3 已齐** · parked **v** |

## 答辩 PPT

| 文档 | 何时读 | 状态 |
|------|--------|------|
| [defense-ppt-module.md](./defense-ppt-module.md) | 产品设计（终期答辩 PPT） | 活表 |
| [defense-ppt-backend.md](./defense-ppt-backend.md) | 后端实现与 API 契约 | 活表 |

## 运行与容量

| 文档 | 何时读 | 状态 |
|------|--------|------|
| [bake-fail-analysis.md](./bake-fail-analysis.md) | bake **失败分析**码表、A 档权威落点、B 档建议工作流 | 活表 |
| [delivery-diagnosis-orchestration.md](./delivery-diagnosis-orchestration.md) | 质检交付**诊断编排**：三层叠挡小卡、厂 LLM 只诊断、D0～D3 | 活表 · D0 已立 |
| [preview-capacity-and-batch-ops.md](./preview-capacity-and-batch-ops.md) | 预览吃多少内存/进程、为什么多开卡死、批量启停的分期与闸门 | 活表 |
| [background-reconcile-cost.md](./background-reconcile-cost.md) | 后台对账一轮花在哪、签名跳过与每轮额度怎么调、怎么复测 | 活表 |
| [factory-perf-ledger.md](./factory-perf-ledger.md) | 控制台单机卡顿账本（P1–P7：轮询/启停/Jobs/列表/overlaps/对账/图 debounce） | 活表 |

---

## 与根目录配合

| 文件 | 叙事 |
|------|------|
| [../README.md](../README.md) | 产品是什么、怎么跑、目录结构；**不**堆能力/领域长表 |
| [../HANDOFF.md](../HANDOFF.md) | 新对话开场、主线与硬边界摘要；长表一律链到上表 |
