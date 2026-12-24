# 域、皮、能力、功能（先读这一页）

出包时先定域，再定皮，再决定挂哪些能力。开题里的某一句功能，是落在这三层上的一条记录。

账本仍在各自的文件里。这一页只负责把词分开，并告诉你下一本打开哪份。

---

## 四层

| 层 | 一句话 | 代码里长什么样 | 明细在 |
|----|--------|----------------|--------|
| **域** | 这题是哪类系统。主流程、默认能力、表和菜单跟它走 | `DOM-LIBRARY` 这种 `DOM-*` | [`domains.md`](./domains.md) |
| **皮** | 还是这个域，只换行业说法、角色名、分类和演示种子 | `kind` / `niche` / deep skin | [`domain-skin-onboarding.md`](./domain-skin-onboarding.md) |
| **能力** | 可开关的积木。域默认带上，或开题写到才挂 | `ticket_flow`、`order_lines`、`favorites` | [`capabilities.md`](./capabilities.md) |
| **功能** | 开题里的一句具体做法，标成已实现 / 扫词开 / 待补 / 不支持 | 各地 `ensure_*`、`features/*_thicken.py` | [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) |

域的名单与默认能力在 `backend/app/bake/domains.py`（`DOMAIN_CAPABILITIES`）。皮的扫词在 `backend/app/bake/scene_scan.py` 的 `*_KIND_RULES`。能力正文在 `backend/app/bake/features/`。

**怎么判。** 现有某个域的主流程能盖住这题 → 做皮。要另一套默认能力、表或状态机 → 新域。只是多一块玩法 → 挂已有能力，或按 [`capabilities.md`](./capabilities.md) 开新 cap。施工勾选表在 [`domain-skin-onboarding.md`](./domain-skin-onboarding.md) 开头。

---

## 手里有什么，打开哪本

| 手里有 | 打开 |
|--------|------|
| 一道题，还不知道是新域还是换个说法 | [`domain-skin-onboarding.md`](./domain-skin-onboarding.md) §0 |
| 一个 `DOM-*` | [`domains.md`](./domains.md) 里搜这个 ID |
| 一个 cap 名（如 `favorites`） | [`capabilities.md`](./capabilities.md) |
| 开题里的一句功能（续借、候补、拼团） | [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) |
| 某张皮做完没有 | [`domain-skin-gap-analysis.md`](./domain-skin-gap-analysis.md)（进度账，M/S/P 编号） |
| 这一组界面长什么样 | [`domain-group-ui-styles.md`](./domain-group-ui-styles.md) |

换皮 ID 册、各组 `*-thicken-batch.md`、观感加厚册，都是进度和复盘。定义以这一页和上表四本为准。

---

## 组名以代码为准

运行时的组在 `DOMAIN_GROUPS`（`backend/app/bake/domains.py`）。功能地图的 §1.1–§1.9 跟这组对齐。查「借用组」「交易组」时用下表，用组 id 搜代码。

| 组 id | 中文 | 功能地图 | 里面有哪些域（节选） |
|-------|------|----------|----------------------|
| `borrow` | 借用/占用 | §1.1 | LIBRARY、EQUIP、ASSET、PARCEL、BED |
| `follow` | 跟进 | §1.2 | CRM、EVENT、ATTEND、FUND、RECRUIT、GRADE、INTERN、LISTING |
| `ticket` | 报修/工单 | §1.3 | DORM、PROPERTY、IT |
| `apply` | 报名/申请 | §1.4 | ACTIVITY、LOST、COURSE、TOUR |
| `approve` | 审批/填报 | §1.5 | SEAL、FLEET、EXPENSE、VISITOR… |
| `trade` | 交易 | §1.6 | SHOP、FOOD、CINEMA |
| `reserve` | 预约 | §1.7 | HOSPITAL、PARKING、MEETING、SALON、HOTEL、CARRENT、INSTRUMENT |
| `content` | 内容/媒资/社区 | §1.8 | MEDIA、MUSIC、FORUM、BLOG、DOCLIB |
| `interact` | 互动/匹配 | §1.9 | DATING、双选三域、CARPOOL、TIMEBANK、EXAM、SURVEY、VOTE |
| `fallback` | 兜底 | §1.10 | GENERIC |

`domains.md` 另有一套目录字母 **A–H**。字母 A 是一张大表，里面同时有借用、跟进、审批、互动。字母 B/C/D/E/F 大致对应报修、报名、交易、预约、内容。字母 G 是真交叉（Path B 三条），代码组里没有单独一组。字母 H 是兜底。看到「A」先读该节表头。

---

## 字母各算各的

先看你在哪一本里，再解释字母。四套都用过 A/B/C，意思不同。

| 出现在 | 字母指什么 |
|--------|------------|
| 上面的组表、`DOMAIN_GROUPS` | 组 id（`borrow`、`trade`…），不用字母 |
| [`domains.md`](./domains.md) 的 **A–H** | 目录顺序。A 是混排大表 |
| 换皮纪律 **A/B/C**（下一节） | 软货架 / 同壳标签 / 换种子 |
| [`parked-work.md`](./parked-work.md) #3/#4、[`opening-align-gate.md`](./opening-align-gate.md) | **挂载档**：A 壳底、B 扫词开、C 能力加深 |
| 布局闸的 D、控件闸的 C、难度的 L、产品优先级的 P | 各闸自己的阶段号，不去对域、也不去对皮 |

挂载档三句话：

| 档 | 含义 | 代码 |
|----|------|------|
| **A 壳底** | 这个域本来就该有，开题不用逐条写 | 各组 `*_A_SHELL_WHITELIST` |
| **B 扫词开** | 开题命中登记词才挂 | 各组 `*_B_ALIGN_RULES` |
| **C 能力加深** | 已经挂上某个 cap，再叠配套 | 各组 `*_C_ALIGN_RULES` |

---

## 换皮的 A / B / C

这套只描述「怎么换皮」。

| 层 | 在换什么 | 落点 |
|----|----------|------|
| **A 软货架** | 商城等同壳换分类、文案、SKU | `backend/app/bake/shop_retail_niches.py` |
| **B 同壳标签** | 预约、内容等换眉标和角色名 | `backend/app/bake/schema/kind_label_packs.py` |
| **C 换种子** | 同一个域，演示数据的样子不同 | `sql/domain_scene_seed.py` 等种子 |

跟进族还会改档案字段和菜单，落在 `deep_skin_overrides.py` 一类覆盖包里。那是深皮，仍然不换 `DOM-*`。

---

## 旁边四个词

| 词 | 指什么 |
|----|--------|
| **壳** | 一组域共用的主流程：借还、报修单、报名、下单、约时段。皮换说法，壳不变。 |
| **薄壳** | 新域不另写一套 Java/Vue 包，跟同组共用运行时。功能齐不齐看功能地图，不看有没有独立代码包。 |
| **扫词** | 开题正文写到了，这个包才挂上该能力。没写到就保持域默认。 |
| **加厚** | 九个组上已经做过的加深（字段、校验、演示链）。代码在 `features/*_thicken.py`。批次册是档案，组已收口。 |

论文里的「功能模块图」是交付材料，从菜单和角色推导，见 [`material-function-diagram.md`](./material-function-diagram.md)。它和上表的「功能」不是同一张清单。
