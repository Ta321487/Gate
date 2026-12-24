# 领域清单（组 A–H）

> **本文只负责**：具名 `DOM-*` 分组（bake 目录 A–H）、各域**默认**能力组合、GENERIC/ARCH 兜底绑壳（**仅** H；真交叉落点见 G）、Path B 白名单与答辩口径。  
> **不负责**：开题密功能全表 / 待补清单（[`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md)）；cap 挂载细则（[`capabilities.md`](./capabilities.md)）；换皮 ID 册（[`domain-skin-gap-analysis.md`](./domain-skin-gap-analysis.md)）；**新增/修改域或皮改哪些文件**（[`domain-skin-onboarding.md`](./domain-skin-onboarding.md)）；组 UI 表面选型（[`domain-group-ui-styles.md`](./domain-group-ui-styles.md)）；UI 观感加厚进度（[`ui-look-thicken-batch.md`](./ui-look-thicken-batch.md)）。  
> **口径**：具名域 bake 真源 = 能力矩阵；`ARCH-*` 不替代 `DOM-*`，也不表达技术栈 spine。  
> **交接**：[HANDOFF.md](../HANDOFF.md) · **总览**：[README.md](../README.md) · **索引**：[README.md](./README.md) · **词分不清**：[concept-map.md](./concept-map.md)

---

**薄壳（架构）**：不另起厚 DOM 代码包；同组共运行时，差别主要在 schema 文案 / 种子 / 菜单。禁止新开厚包。  
**薄壳 ≠ 功能稀薄**：密功能是否齐看地图 §1.x 与各组 `*_thicken`；加厚是在薄壳上钉四件套，不是改成独立厚域。  
阅读顺序：具名 **A～F** → 真交叉 **G** → 兜底 **H**（与 `DOMAIN_GROUPS` 末位 `fallback` 对齐）。

**两组编号**：本文 **A–H** 服务 bake 目录与 Path B；清待补 / 加厚按地图 **§1.1～§1.10**。查库存与待补以地图为准。对照如下（A 族大表会拆到多个 §1.x）：

| domains 组 | 大致落点 | 地图加厚节 | 复盘 / batch |
|------------|----------|------------|--------------|
| **A** 大表（借阅+跟进+审批+双选+考试…混排） | bake 能力组合与表预算 | **拆开**：借用 §1.1 · 跟进 §1.2 · 审批 §1.5 · 互动 §1.9（双选/考试/拼车等）· 文库等见内容 §1.8 | §1.1～§1.5 见 [`group-thicken-archives-1-1-to-1-5.md`](./group-thicken-archives-1-1-to-1-5.md)；§1.9 见 [`interact-thicken-batch.md`](./interact-thicken-batch.md) |
| **B** 报修 | DORM / PROPERTY / IT | §1.3 | 同上复盘册 §3 |
| **C** 报名 | ACTIVITY / LOST / COURSE / TOUR | §1.4 | 同上复盘册 §4 |
| **D** 交易 | SHOP / FOOD / CINEMA | §1.6 | [`trade-thicken-batch.md`](./trade-thicken-batch.md) |
| **E** 预约 | HOSPITAL…CARRENT；INSTRUMENT | §1.7 | [`reserve-thicken-batch.md`](./reserve-thicken-batch.md) |
| **F** 内容 | MEDIA / MUSIC / FORUM / BLOG（DOCLIB 常跟内容组） | §1.8 | [`content-thicken-batch.md`](./content-thicken-batch.md)（已收口） |
| **G** 真交叉 | Path B 三条 | 不按 §1.x 加厚；交叉白名单 | 本文组 G |
| **H** 兜底 | GENERIC + ARCH（粗捆绑壳；非具名域真源） | §1.10 | 导引浅清已齐（`cross_path_guide`；不开 thicken） |

例：CRM 写在本文 **A** 表，加厚归地图 **§1.2**；SEAL 亦在 A 表，加厚归 **§1.5**。勿按 A 族一次清完。

| 相关专题 | 链接 |
|----------|------|
| 能力组合含义 | [`capabilities.md`](./capabilities.md) |
| 开题密功能对照 | [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) |
| §1.1～§1.5 加厚复盘 | [`group-thicken-archives-1-1-to-1-5.md`](./group-thicken-archives-1-1-to-1-5.md) |
| 换皮 ID 册 / 组审进度 | [`domain-skin-gap-analysis.md`](./domain-skin-gap-analysis.md) |
| 新增/修改域或皮 · 同步落点 | [`domain-skin-onboarding.md`](./domain-skin-onboarding.md) |
| 怎么审交付 | [`delivery-audit-rules.md`](./delivery-audit-rules.md) |
| 域组 UI 表面选型 | [`domain-group-ui-styles.md`](./domain-group-ui-styles.md) |
| UI 观感加厚（68 域台账） | [`ui-look-thicken-batch.md`](./ui-look-thicken-batch.md) |

### 换皮纪律（A / B / C）

避免「来一单手改 builder」：新行业只加数据，不散落 `if niche/kind ==`。

| 层 | 含义 | 落点 | 新皮怎么加 |
|----|------|------|------------|
| **A 软货架** | 同壳换分类/文案/SKU（商城 `retail_*`） | [`shop_retail_niches.py`](../backend/app/bake/shop_retail_niches.py) | 加一条 pack + 测试；禁止改 `builders_slot` 写 niche 分支 |
| **B 同壳标签** | 预约/内容等同壳换眉标角色名 | [`kind_label_packs.py`](../backend/app/bake/schema/kind_label_packs.py)（CRM 见 `deep_skin_overrides`） | 加 pack；扫词仍走 `scene_scan.*_KIND_RULES` |
| **C 换表/种子** | 种子 SQL 形态不同（EQUIP/ACTIVITY…） | 各域 seed blob / `_EQUIP_SEEDS` | rules + seed/pack **同到**；本周不拆 SQL 生成器 |

运营日常：只传开题 → 匹配 → bake。新皮由对话助手改登记表，不改当面学生 ZIP。开题平台名（如「方木」）禁止写入多店 `mp_shops`。  
**施工全表**（域一套 / 皮一套，防漏改）：[`domain-skin-onboarding.md`](./domain-skin-onboarding.md)。

### A. 借用 / 占用流（薄壳 + 能力组合；密功能见地图）

出包表数 **10～15**（全厂下限仍是 6）。审单默认挂额度台账 / 时段占用 / 材料清单之一：管理端能管，用户端能看见。挂上的能力走现有 `ensure_*` 与基线 Store，不另起引擎。  
密功能见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.1（级联「借用/占用」，**待补已清**；跟进类见 §1.2 亦已清，审批填报见 §1.5）。

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-LIBRARY** | 图书、图书馆、借阅、读者 | archive + ticket_flow + quota + deadline + content + org_users + **recommend** + **loan_renew** + **book_lost** |
| **DOM-EQUIP** | 设备借用、器材、实验室物资 | archive + ticket_flow + quota + deadline + content + org_users + **recommend** + **loan_renew**（归还验图 + **用途必填** + 档案「维修中」为域皮） |
| **DOM-ASSET** | 固定资产领用、耗材申领、物资台账、浅进销存 | archive + ticket_flow + quota + content + org_users + **stock_io**（无 deadline；与 EQUIP 设备借用区分；≠ 采购申购） |
| **DOM-CRM** | 客户关系、客户跟进、销售线索 | archive + ticket_flow + content + org_users（轻量跟进单；不接公海/外呼） |
| **DOM-EVENT** | 事件上报、公卫/院感、晨检随访、健康监测、隐患上报 | archive + ticket_flow + **archive_log** + content + org_users（档案 `event_case`、单据 `event_report`、记录 `archive_log`） |
| **DOM-ATTEND** | 考勤请假、请销假、假勤台账 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（人员 `staff_person`、请假 `leave_req`） |
| **DOM-FUND** | 资助、奖学金、助学金、困难补助申请 | archive + ticket_flow + content + org_users + **balance_ledger**（项目 `fund_program`、申请 `fund_apply`）；申请通过后可登记**公示**（`fund_publicity`）与**发放台账**（`fund_disburse`），表默认随域出，不扩申请单状态机 |
| **DOM-LABSAFE** | 实验室安全准入、入室许可、安全培训证明 | archive + ticket_flow + content + org_users + **material_check**（实验室 `lab_room`、准入 `access_apply`）；开题写准入考试 → 另挂 **exam**（先考后申） |
| **DOM-RECRUIT** | 校园招聘、岗位发布、简历投递 | archive + ticket_flow + content + org_users + **balance_ledger**（岗位 `job_post`、投递 `job_apply`） |
| **DOM-DATING** | 婚恋交友、资料配对、意向跟进 | archive + ticket_flow + content + org_users + **dm**（资料 `dating_profile`、意向单；**不支持**协同过滤；举报等见扫词） |
| **DOM-GRADE** | 教务成绩、补考/成绩更正申请 | archive + ticket_flow + content + org_users（课程 `course_item`、申请 `grade_apply`）；我的成绩申请填单优先；演示库按学号软筛本人课（无匹配回退开放课）；`grade_score` 域默认登记、课内名次、CSV 导入导出、改分留痕（含删除留痕）、分布与及格率 |
| **DOM-INTERN** | 实习岗位、实习周报审阅、鉴定本地签章 | archive + ticket_flow + content + org_users + **e_sign**（实习岗 `intern_post`、周报 `week_report`；≠ CA）；默认我的周报填单选岗；开题绑岗→资料 `internOrg`/`internPost` + matchProfileRoom |
| **DOM-PARCEL** | 校园快递驿站、取件核销 | archive + ticket_flow + quota + **deadline** + content + org_users + **parcel_shelf**（包裹 `parcel`、取件 `parcel_claim`）；催领域默认；我的取件 + 手机号本人件硬筛 + 凭码；开题写「寄件」另挂 **parcel_ship** |
| **DOM-SEAL** | 用章、印章申请、公章使用 | archive + ticket_flow + content + org_users + **balance_ledger**（事项 `seal_item`、申请 `seal_apply`） |
| **DOM-FLEET** | 用车申请、公务用车、派车 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（车辆 `fleet_vehicle`、申请 `fleet_apply`） |
| **DOM-CERT** | 开具证明、在读/在职/成绩单证明 | archive + ticket_flow + content + org_users + **material_check**（类型 `cert_type`、申请 `cert_apply`） |
| **DOM-PROMO** | 横幅/海报/户外宣传审批 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（事项 `promo_matter`、审批 `promo_apply`） |
| **DOM-FITOUT** | 装修备案、进场施工 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（区域 `fitout_site`、备案 `fitout_apply`） |
| **DOM-ACAD** | 学籍异动、转专业、缓考/休复学 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（事项 `acad_matter`、申请 `acad_apply`） |
| **DOM-TRIP** | 出差、加班审批 | archive + ticket_flow + content + org_users + **occupy_span** + **time_conflict**（事项 `trip_matter`、单 `trip_apply`） |
| **DOM-EXPENSE** | 经费报销、差旅报销（演示级） | archive + ticket_flow + content + org_users + **balance_ledger** + **multi_approve**（项目 `expense_project`、报销 `expense_apply`） |
| **DOM-CREDIT** | 第二课堂、素拓学分认定 | archive + ticket_flow + content + org_users + **balance_ledger**（项目 `credit_item`、认定 `credit_apply`） |
| **DOM-LABOR** | 劳动教育、志愿时长认定 | archive + ticket_flow + content + org_users + **balance_ledger**（项目 `labor_item`、认定 `labor_apply`） |
| **DOM-EVAL** | 网上评教、教学评价（多维+评语+可选匿名） | archive + ticket_flow + content + org_users + **rating_dims**（课程 `eval_course`、评教卷 `eval_sheet`） |
| **DOM-MORAL** | 综测、德育分加减分申报 | archive + ticket_flow + content + org_users + **balance_ledger**（指标 `moral_item`、申请 `moral_apply`） |
| **DOM-AWARD** | 创新学分、竞赛获奖登记 | archive + ticket_flow + content + org_users + **balance_ledger**（类型 `award_item`、登记 `award_apply`） |
| **DOM-BED** | 床位分配、选房、调宿/退宿 | archive + ticket_flow + **quota** + content + org_users + **bed_occupy**（床位 `bed`、申请 `bed_apply`） |
| **DOM-CHECKIN** | 查寝、本人寝室归寝登记审核、口令签到、缺勤 | archive + ticket_flow + **quota** + content + org_users + **checkin**（资料绑楼栋/房间 + `matchProfileRoom`；寝室 `dorm_room`、登记 `checkin_apply`；主路径「我的归寝」；非直签） |
| **DOM-MUTUAL-TUTOR** | 导师双选 | archive + ticket_flow + **quota** + content + org_users + **mutual_select** |
| **DOM-MUTUAL-TOPIC** | 毕设选题双选 | 同上（选题档案） |
| **DOM-MUTUAL-TEAM** | 竞赛组队/学习搭子 | 同上（组队资料） |
| **DOM-VISITOR** | 访客登记、临时门禁申请 | archive + ticket_flow + **quota** + content + org_users + **pass_code** |
| **DOM-CARPASS** | 车辆通行证、临时车牌备案 | archive + ticket_flow + **quota** + content + org_users + **pass_code** |
| **DOM-LISTING** | 房源挂牌、带看意向跟进 | archive + ticket_flow + content + org_users |
| **DOM-PROCURE** | 采购申购、物资申购单 | archive + ticket_flow + **quota** + content + org_users |
| **DOM-CLUB** | 社团注册、年审材料 | archive + ticket_flow + content + org_users + **material_check** |
| **DOM-PROJ** | 大创/项目申报、中期检查 | archive + ticket_flow + content + org_users + **material_check** + **multi_approve** |
| **DOM-ETHIC** | 伦理审查、开题答辩材料 | archive + ticket_flow + content + org_users + **material_check** + **multi_approve** |
| **DOM-PARTY** | 党员发展、入党阶段材料 | archive + ticket_flow + content + org_users + **material_check** |
| **DOM-CONTRACT** | 合同登记、审批 | archive + ticket_flow + content + org_users + **material_check** + **multi_approve** |
| **DOM-INSTRUMENT** | 大型仪器借用 + 机时预约 | archive + ticket_flow + **slot_reserve** + quota + deadline + content + org_users + **instrument_slot** + **loan_renew** |
| **DOM-EXAM** | 在线考试、题库、组卷、结业考、党建/驾校/安全答题皮 | archive + **exam** + content + org_users（无单据；刷题/解析/限时/次数/排行/错题本开题按需） |
| **DOM-SURVEY** | 问卷调查、满意度调研、简易量表（非评教/非考试） | archive + **survey** + content + org_users（无单据；配置/填写/回收统计） |
| **DOM-VOTE** | 投票评选、十佳选票、结果公示（非报名） | archive + **vote** + content + org_users（无单据；候选人/限票/计票） |
| **DOM-DOCLIB** | 知识库/文库资料下载台账（非借阅/非博客） | archive + **doclib** + content + org_users（无单据；附件权限/下载台账） |
| **DOM-CARPOOL** | 拼车/结伴行程与同行意向（非地图） | archive + ticket_flow + **quota** + content + org_users（行程 `trip_route`、意向 `carpool_intent`） |
| **DOM-TIMEBANK** | 时间银行志愿时长账户存取核销 | archive + ticket_flow + content + org_users + **timebank**（服务事项、账户/流水、核销扣减；无 quota） |

### B. 报修 / 工单流（能力齐）

密功能 / 待补见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.3。

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-DORM** | 宿舍报修、水电、寝室 | ticket_flow + **deadline** + content + org_users；报修表单按资料楼栋/房间预填 lookup |
| **DOM-PROPERTY** | 物业报修、社区维修 | 同上（house* / 校园皮 dorm*）；可选窄扫 **venue_clean** |
| **DOM-IT** | 校园网报修、IT 运维工单 | 同上 |

### C. 报名 / 申请流（能力齐）

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-ACTIVITY** | 社团活动、志愿活动报名 | archive + ticket_flow + quota + content + org_users + **time_conflict** + **checkin** + **waitlist**；开题写报名+投票 → 另挂 **vote**（C-11） |
| **DOM-LOST** | 失物招领；宠物领养（认领壳换皮） | archive + ticket_flow + **quota** + content + org_users + **claim_proof** + **lost_clue** |
| **DOM-COURSE** | 选课、公选课（名额） | archive + ticket_flow + quota + content + org_users + **time_conflict** + **waitlist**（+ L1 互斥/分类限额） |
| **DOM-TOUR** | 旅行社线路、跟团游报名、出团确认 | archive + ticket_flow + **quota** + content + org_users（线路 `tour_line`、报名 `tour_signup`；≠酒店≠校园活动≠拼车≠出差） |

密功能 / 扫词岛 / 待补见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.4。

### D. 交易 / 点餐（`order_lines` 已开）

密功能 / 待补见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.6。

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-SHOP** | 商城、二手、购物车、订单 | archive + order_lines + quota + content + org_users + **guestbook** + **favorites** + **order_review**（开题可再扫 coupon / loyalty / 联想·足迹·多图；多商家扫词开） |
| **DOM-FOOD** | 食堂、点餐、外卖档口 | 同上（骑手岗开题扫词开） |
| **DOM-CINEMA** | 影院/演艺选座购票、座位图占座 | archive + order_lines + quota + content + org_users + **seat_select** + guestbook（场次 `cinema_show`、座位 `cinema_seat`；无购物车主路径；**多主办方**扫词开 `shopMarketplace`，默认单场馆；**演艺皮**扫词开 `cinemaSkin=performance`，默认影院皮）。**演艺皮定稿（对标大麦）**：头图=广告位轮播；分类=管理端文字条（多则横滑，不猜图标）；场次分栏按 `soldCount`；详情→选座；禁「热卖色块头图 / 货架」腔；壳色不在工厂写死浅蓝（擦包另说） |

交易答辩口径：下单 → 管理确认/发货 → 用户看物流轨迹 → 完成；可选领券核销、售后、收藏再加购、评价。影院为选座确认后即时占座生成订单。

### E. 预约流（`slot_reserve` 已开）

密功能 / 待补见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.7（含 INSTRUMENT）。

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-HOSPITAL** | 挂号、门诊预约、宠物医院挂号、疫苗/HPV 接种预约 | archive + slot_reserve + content + org_users |
| **DOM-PARKING** | 车位预约 | archive + slot_reserve + content + org_users |
| **DOM-MEETING** | 会议室 / 球馆 / 自习室 / 座位占坑预约 | archive + slot_reserve + content + org_users；可选窄扫 **venue_clean**（写满保洁任务才挂） |
| **DOM-SALON** | 美发美容 / 健身私教服务预约 | archive + slot_reserve + content + org_users；可选窄扫 **venue_clean**（裸清洁工不挂） |
| **DOM-HOTEL** | 客房预约（宾馆/民宿） | archive + slot_reserve + order_lines + content + org_users + **guestbook** + **order_review**；可选扫词开 **boarding** / **room_board** / **front_desk** / **housekeeping**（PMS；民宿寄养不开 PMS） |
| **DOM-CARRENT** | 汽车租赁 | archive + slot_reserve + order_lines + content + org_users + **guestbook** + **order_review** |

预约答辩口径：选时段占坑 →（可选确认）→ 管理端履约办结 / 用户取消或改约。状态含 `completed`（入场/就诊/到店/入住离店等文案随 schema）。

### F. 内容 / 媒资 / 社区（薄壳 + 能力组合；密功能见地图 §1.8）

密功能 / 待补见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.8；互动/匹配类（婚恋/双选/考试等）见 §1.9 与 [`interact-thicken-batch.md`](./interact-thicken-batch.md)。

| 领域 ID | 覆盖题目关键词 | 能力组合 |
|---------|----------------|----------|
| **DOM-MEDIA** | 影视、电影、电视剧、综艺、视频点播、在线视频、片库 | archive + **favorites** + content + org_users + recommend + guestbook |
| **DOM-MUSIC** | 音乐、歌曲、歌单、在线音乐、音乐播放器、听歌 | 同上 |
| **DOM-FORUM** | 论坛、BBS、贴吧、社区帖子、板块 | archive + ticket_flow + content + org_users + **content_report** + **post_mute**（**recommend / dm / favorites 开题扫词开**） |
| **DOM-BLOG** | 博客、个人博客、文章系统、资讯发布、CMS | archive + favorites + content + org_users + recommend + guestbook |

**媒资（MEDIA/MUSIC）**：播放为外链 / HTML5（`isbn` 映射播放链接）；收藏走即时 `favorites`（`user_favorite`），**无审核单据**。影院选座购票走 **DOM-CINEMA**；不接直播、转码 CDN。

**论坛 / 博客（FORUM/BLOG）** — 薄配置语义（复用 archive；FORUM 另挂 reply 审核，BLOG 收藏同媒资即时收藏）：

| 概念 | 运行时映射 | 说明 |
|------|------------|------|
| 板块 / 分类 | `category` | 总管主数据 |
| 版主任职（FORUM） | `board_moderator` | 子管挂板块；种子/ER 用，非厚 Store |
| 主帖 / 文章 | archive 主表（`post` / `article`） | FORUM：用户可发帖即时可见，站长软删下架；BLOG：总管 CRUD；`isbn`=`TEXT` 富文本 HTML（`type: richtext`） |
| 标签 / 附件（FORUM） | `tag` + `post_tag` + `post_attach` / `reply_attach` | 补齐库表与 ER；运行时仍以 archive+reply 为主路径 |
| **回复 / 楼层（FORUM）** | `ticket_flow`（`reply`） | 挂主帖；`remark`=富文本；`allow_multi_ticket` 可多次跟帖 |
| 收藏 / 订阅（BLOG） | `favorites`（`user_favorite`） | 读者一键收藏，无编辑确认 |
| 站内公告 | `content` | 与帖文分离，勿混用 |
| 猜你喜欢 | `recommend` | MEDIA/MUSIC/BLOG 默认；FORUM 开题点名再挂 |

**富文本（在范围内）**：基线 `RichTextEditor` / `RichTextView`（粗斜体、列表、链接；前端消毒）。主帖/文章与论坛回复走富文本；**不是**多人协同编辑。

**楼中楼（FORUM，在范围内）**：同一主帖下多条回复即楼层；「回复某人」用正文 `@昵称` 一层引用。不接无限深度树形引擎。

**刻意不接（reject / out_of_mvp）**：WebSocket/IM SDK 实时推送、富文本协同编辑、人脸、协同过滤/深度推荐、物联网、真支付、小程序/安卓原生、大数据作业等（见 `OUT_OF_SCOPE_SIGNALS`）。毕设级一对一私信已落地为 `dm`（短轮询）。域目录 `out_of_mvp` 只是壳默认示意，可改 `domains_catalog/` 各条目；项目交付清单由 `compose_out_of_mvp`（相关默认项 ∪ 开题扫词）合成。

轻量「猜你喜欢」（`recommend` 能力）：档案域按分类偏好 + 热度 + 上新兜底，挂 LIBRARY / EQUIP / MEDIA / MUSIC / BLOG；**FORUM 不默认**（开题写「猜你喜欢/推荐模块」才扫入）；**不是**协同过滤。

### G. 真交叉（专科/本科·课设常见；Path B 已可 full）

与组 A～F **单域换皮**并列；开题写清**两套玩法**时匹配降 `DOM-GENERIC` 并保留行为并集（不再挤掉借用/审核）。壳与 ARCH 绑法见组 **H**。  
样例开题（可上传匹配）：
- X-BORROW-SHOP：`data/samples/快速试传/图书借阅与二手交叉开题.txt`；`交叉预设开题/X-01-*.txt`（点餐+报修）
- X-BORROW-RESERVE：`data/samples/交叉预设开题/X-02-*.txt`（图书+座位；仪器借+机时 → DOM-INSTRUMENT）
- X-SHOP-RESERVE：`data/samples/交叉预设开题/X-03-*.txt`
三合一 / 智慧校园大杂烩 → reject。宾馆客房预约+附加消费 → 具名 DOM-HOTEL（非本交叉壳）。

| 交叉 ID | 覆盖题目关键词（开题常见说法） | 两套玩法 | 生成落点 | 状态 |
|---------|-------------------------------|----------|----------|------|
| **X-BORROW-SHOP** | 二手/跳蚤 + 借阅；点餐 + 报修；闲置交易 + 物品借用 | 申请/借用审核 + 购物车下单 | GENERIC 单据壳 + 订单路由 | ✅ |
| **X-BORROW-RESERVE** | 图书借阅 + 座位预约；场地预约 + 设备借用；报修 + 活动室预约 | 申请/借用审核 + 时段占坑 | GENERIC 单据壳 + 预约路由 | ✅ |
| **X-SHOP-RESERVE** | 小卖部 + 会议室预约；到店预约 + 卖套餐（非宾馆） | 下单 + 时段占坑 | GENERIC 订单壳 + 预约路由 | ✅ |
| （具名优先） | 宾馆 / 民宿 / 酒店客房 + 附加消费 | 预约 + 订单 | **DOM-HOTEL** 单域 | ✅ 走组 E |
| — | 借阅+二手+预约三套；智慧校园 N 合一 | — | reject / 裁成上表一条 | ❌ |

**答辩演示（三条共用口径，种子账号 bake 后见交付 README）**  
1. 借用+下单：门户提交借阅 → 管理端审核；再加购下单 → 订单办理。  
2. 借用+预约：借阅审核一路 + 选资源约时段（约满不可再约）一路。  
3. 下单+预约：约时段一路 + 购物车订单一路（宾馆题优先 DOM-HOTEL）。

匹配原则（`reconcile_match`）：行业皮盖不住开题里任一主路径 → **改用通用壳，保留全部路径**（禁止「留商城、丢借阅」）。

**Path B 白名单**（`cross_paths.py`）：上表三条可 full；实现键内部为 FT/FR/TR。  
SQL golden：`DOM-GENERIC__ARCH-FLOW_ARCH-TRADE` / `…FLOW_ARCH-RESERVE` / `…TRADE_ARCH-RESERVE`。  
**禁止**：DOM×DOM 厚融合；L3；硕博；真实业务全流程；三合一装全文。  
代码：`evaluate_cross_path` + `reconcile_match` + `resolve_accept`。

### H. 兜底

密功能 / 导引见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.10（导引浅清已齐；**不开** `generic_thicken`）。  
排在全部具名组（A～F）与真交叉（G）之后；对不上行业皮或盖不住主路径时才落此组。

| 领域 ID | 覆盖 | 能力 |
|---------|------|------|
| **DOM-GENERIC** | 对不上具体行业关键词时的兜底域 | 按 **ARCH-*** 绑壳：CRUD / FLOW / TRADE / RESERVE（见下） |

未命中具体 `DOM-*` 时 **禁止**误落 LIBRARY：`score_catalog(..., fallback="DOM-GENERIC")`。  
匹配原则：**行为词桶（ARCH）有上限**，不堆行业百科；具体 DOM 若盖不住原型能力 → 降 `DOM-GENERIC`（`reconcile_match`）。  
上传开题时对**全文**匹配，并优先加权「主要功能 / 研究内容」段（`proposal_focus_for_match`）：开题写到的行为应对齐可交付壳。  
小程序/人脸/真支付等 L3 与业务过重信号 → **`accept=reject`（Path B）**，不可 degraded 出 ZIP。  
**多主路径**：功能段命中多条 ARCH 时写入 `archetypes` 并集；须命中交叉白名单且 `defense_ready`（见组 G），否则 reject。  
GENERIC SQL 由 `sql/compose` 拼装；前端 `withExtraBizRoutes` 追加预约/订单路由。

**适用范围（防写飞）**：下表**仅**服务 `DOM-GENERIC` / Path B 交叉。具名 `DOM-*` 以 [`capabilities.md`](./capabilities.md) / `DOMAIN_CAPABILITIES` + features / `ensure_*` 为准，**不要**拿 ARCH→SQL 当全厂 bake 真源。  
`ARCH-*` = 匹配**行为词桶** + 兜底**粗捆绑壳**（`archetype_shells.py`）；**不是**技术栈 spine，也不是具名域能力轴。  
**冻结**：禁止新开 `ARCH-*` / 新 `DOM-GENERIC-*.sql` / `generic_thicken`；STOCK·CONTENT 并进 FLOW SQL 是刻意粗捆，不是漏拆。密功能继续进具名域与能力岛。

GENERIC 再按原型选 SQL/runtime/gate：

| ARCH | 能力 | bake SQL |
|------|------|----------|
| ARCH-CRUD | archive + content + org_users | `DOM-GENERIC.sql` |
| ARCH-FLOW / STOCK / CONTENT | + ticket_flow（±quota） | `DOM-GENERIC-FLOW.sql` |
| ARCH-TRADE | + order_lines + **guestbook**（+ 默认 **favorites**） | `DOM-GENERIC-TRADE.sql` |
| ARCH-RESERVE | + slot_reserve | `DOM-GENERIC-RESERVE.sql` |

**ARCH 绑壳与 DOM 具名优先级**：能落到具名 `DOM-*` 时优先具名；仅当行业皮盖不住开题主路径（或真交叉）时降 `DOM-GENERIC` 并保留 ARCH 并集。禁止为「看起来更行业」而静默改 Dom 标签冒充具名域。

**行业词浅替换**：题名经 `product_name_from_title` 写入 `domain_label` / `industry` 与壳文案，只改可见称呼，**不**改 `domain` 字段。出包后勿把通用壳说成已换成某具名行业皮。

**交叉导引（代码）**：`backend/app/bake/cross_path_guide.py` — 真交叉多路径时注入 README `${CROSS_PATH_GUIDE}`、门户 `portalHomeLead`、菜单 `navSection` 分区；工厂 MatchTab 对 `DOM-GENERIC` 显示禁止静默改 Dom 提示。

**覆盖率怎么理解**：A～F 具名 + **G（真交叉三条）** + H 兜底 ≈ 常见 Web 管理类毕设主体；不是 100% 开题都能 full。L3 / 三合一 → **reject**（Path B）。

---

## 修订

| 日期 | 说明 |
|------|------|
| 2026-10-22 | **组序纠正**：正文与对照表改为 A～E → **F 内容** → **G 真交叉** → **H 兜底**（与 `DOMAIN_GROUPS` 末位 fallback 对齐）。旧字母「F=兜底 / G=内容 / H=真交叉」作废；外链已迁。 |

---
