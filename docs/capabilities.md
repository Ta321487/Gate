# 能力积木（cap 矩阵）

> **本文只负责**：接题可认的 **cap id**、挂载口径（域默认 / 开题才挂 / 壳附带）与壳/附加能力表；对齐 `capabilities.py`。  
> **不负责**：按域罗列开题密功能与待补（[`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md)）；DOM 分组（[`domains.md`](./domains.md)）。  
> **交接**：[HANDOFF.md](../HANDOFF.md) · **总览**：[README.md](../README.md) · **索引**：[README.md](./README.md) · **词分不清**：[concept-map.md](./concept-map.md)

---

对齐 `capabilities.py` / `BASELINE_RUNTIME_CAPS`。接题只认下表 **cap id**；`status=implemented` 均可进 `accept=full`。

**挂载口径（原有约定，不是新分类）**：

| 口径 | 含义 |
|------|------|
| **域默认** | 该域 bake 时直接带上（如 SHOP 带 `favorites`） |
| **开题写到才挂** | 材料里找到对应描述才写入 caps；**没有就保持原样**（如联想 / 足迹 / 多图 / 限时购） |
| **壳附带** | 有订单壳或预约壳即有，不单独占 cap（售后、物流轨迹、改约、办结） |
| **扫词写配置** | 开题写到 → 写 yml/开关，仍无独立 cap（如超时关单分钟数） |
| **扫词写代码常量** | 单据类参数与开关 → bake 生成交付包 `config/TicketPolicy.java`（不再写 `thesis.ticket-*`；见 `backend/app/bake/ticket_policy.py`） |
| **schema 开关** | 二级审批 / 互斥 / 签到 / 软删 / 周历等 → 见 [difficulty-tiers.md](./difficulty-tiers.md) L1，不另开 cap |

> **动手前必读**：改 bake / 骨架参数落点前先看规则 `param-placement`（`.cursor/rules/param-placement.mdc` · `.trae/rules/param-placement.md`）：参数落点三分法、两条写盘路径、共键守卫与验收三件套。

### 开岛三处挂载契约

新 cap **必须同时**出现在以下三处（漏一处即双轨漏接；由 `test_capability_island_audit.py` 对账）：

1. `proposal_caps` 的 `merge_*`（经 `merge_proposal_capabilities` 调用）
2. `attach_accept` 的 `apply_*`（经 `domain_schema.attach_accept` 调用）
3. `engine_sql`（与 attach 共用 hub 后再 `ensure_*` / 分支；禁止只改一侧）

另须同批：`capabilities.py` 注册 + 本表同一 id。

### Hub 例外（`HUB_BYPASS_MODULES`）

故意不走 `proposal_caps.merge_*` 的 `features/` 模块须登记白名单；新增例外必须 PR 说明「为何不能进 hub / 为何不是 cap」，白名单旁注释 + 本表同步。

| 模块 | 理由 |
|------|------|
| `user_publish` | schema 开关 `archive.userPublish`，非独立 cap |
| `temporal_field` | 日期控件精度（date/datetime），非 cap |
| `opening_align` | 开题模块对账闸，只 `apply`，不开新 cap |
| `borrow_thicken` | 借用/占用组加厚（字段/文案/校验 + 续借/预约/罚款等演示链），非独立 cap；落点见交付地图 §1.1 |
| `borrow_structural` | 借用族结构表 DDL `ensure_*`（续借日志/罚款/文库等），非独立 cap；由 bake SQL 调用 |
| `follow_thicken` | 跟进组加厚（字段/文案/校验 + 批量录用/周报催交/渠道饼图等演示链），非独立 cap；落点见交付地图 §1.2 |
| `repair_thicken` | 报修/工单组加厚（用户催办链、结单原因/摘要、SLA 分列、浅台账），非独立 cap；落点见交付地图 §1.3 |
| `apply_thicken` | 报名/申请组加厚（须知/驳回/站内信、批量审、候补、口令/费用/资格、面交确认、浏览计数、学院筛选等浅字段与规则），非独立 cap；落点见交付地图 §1.4 |
| `approve_thicken` | 审批/填报组加厚（撤回/退回再提、抄送、转审、域皮字段等），非独立 cap；落点见交付地图 §1.5 |
| `trade_thicken` | 交易组加厚（购物车/订单/选座壳通识与 SHOP/FOOD/CINEMA 域皮），非独立 cap；落点见交付地图 §1.6 与 [`trade-thicken-batch.md`](./trade-thicken-batch.md) |
| `reserve_thicken` | 预约组加厚（时段占坑通识与 HOSPITAL…INSTRUMENT 域皮），非独立 cap；落点见交付地图 §1.7 与 [`reserve-thicken-batch.md`](./reserve-thicken-batch.md) |
| `content_thicken` | 内容组加厚（archive 浏览通识与 MEDIA/MUSIC/FORUM/BLOG/DOCLIB 域皮），非独立 cap；落点见交付地图 §1.8 与 [`content-thicken-batch.md`](./content-thicken-batch.md) |
| `interact_thicken` | 互动/匹配组加厚（双选/考试/问卷/投票/拼车/时银/婚恋通识与域皮），非独立 cap；落点见交付地图 §1.9 与 [`interact-thicken-batch.md`](./interact-thicken-batch.md) |
| `auth_crosscut` | §0 X-AUTH 通识横切（登录锁定/强制改密/密保找回等），基线常开非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `msg_crosscut` | §0 X-MSG 通识横切（站内信软删/类型筛选；公告过期/强制弹窗/浅富文本；广告位），基线常开非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `workbench_crosscut` | §0 X-DASH 通识横切（工作台待办角标/角色过滤/快捷入口），基线常开非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `org_crosscut` | §0 X-ORG 通识横切：用户标签与批量启停常开；数据字典/系统外观/组织树/岗位菜单为开题扫词才挂，非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `list_crosscut` | §0 X-LIST：档案组合筛选 / 导出列勾选 / 顶栏搜索为开题扫词才挂，非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `ux_crosscut` | §0 X-UX：使用说明、文件列表、省市区、二次确认、一级佣金均为开题扫词才挂，非独立 cap；落点见 [`crosscut-delivery-batch.md`](./crosscut-delivery-batch.md) |
| `borrow_role_leads` | 借用组 L4：单据页总管 vs 一线 lead 文案 `ensure_*`，非独立 cap；见 [`role-boundary-copy-batch.md`](./role-boundary-copy-batch.md) |
| `repair_role_leads` | 报修组 L4：总管 vs 楼管/调度 lead，非独立 cap |
| `follow_role_leads` | 跟进组 L4：总管 vs 辅导员/专员 lead，非独立 cap |
| `approve_role_leads` | 审批组 L4：总管 vs 承办岗 lead，非独立 cap |
| `apply_role_leads` | 报名组 L4：总管 vs 助理 lead，非独立 cap |
| `content_role_leads` | 内容组 L4：站长 vs 版主/运营 lead，非独立 cap |
| `interact_role_leads` | 互动组 L4：总管 vs 一线 lead，非独立 cap |
| `fallback_role_leads` | 通用路径缺岗时补 Admin/Staff lead，非独立 cap |

源码：`backend/app/bake/features/proposal_caps.py` → `HUB_BYPASS_MODULES`。

### 壳与主路径

| 能力 | 状态 | 含义 | 解锁的典型题 |
|------|------|------|----------------|
| `org_users` | ✅ | 角色用户、资料、重置密码、工作台 | 全部 |
| `content` | ✅ | 公告 / 资讯 | 全部 |
| `archive` | ✅ | 分类 + 业务对象 CRUD / 检索 / 详情 | 图书、设备、商品、菜品、片单… |
| `ticket_flow` | ✅ | 提交→审/受理→完结；我的与待办 | 借阅、报修、报名… |
| `quota` | ✅ | 库存 / 名额占用与归还 | 借阅、选课、设备… |
| `deadline` | ✅ | 到期、逾期、催办、可选费用；报修三域与 **PARCEL** 为**处理时限/催领**（域默认）；借还壳另有 **应还日前 N 天站内提前催还**（`dueSoonDays` 域默认） | 借阅、租赁、宿舍/物业/IT 报修、驿站催领… |
| `loan_renew` | ✅ | 借出中/逾期单据延长应还日；**次数上限** `maxRenew` | **域默认** LIBRARY / EQUIP / INSTRUMENT（E-01）；其它借还壳开题写「续借」才挂 |
| `waitlist` | ✅ | 名额满可候补；完结/回补后 FIFO 晋升待审 | **域默认** ACTIVITY / COURSE（E-02）；TOUR / LOST 等须 ticket+quota 且开题写「候补」才挂 |
| `time_conflict` | ✅ | 起止时段相交 + 报名截止 | 选课、活动报名… |
| `slot_reserve` | ✅ | 资源时段占坑、取消与履约办结 | 挂号、车位、会议室、美发、客房 |
| `order_lines` | ✅ | 购物车 + 多明细订单（系统内余额/渠道密码；不对接商户 SDK） | 商城、点餐、客房 |
| `recommend` | ✅ | 猜你喜欢（分类偏好 + 热度 + 上新；非协同过滤） | 域默认 LIBRARY / EQUIP / MEDIA / MUSIC / BLOG 等；**FORUM 不默认**（开题写「猜你喜欢/推荐」才挂） |

### 交易附加（须已有 `order_lines`）

| 能力 | 状态 | 含义 | 挂载口径 |
|------|------|------|----------|
| `guestbook` | ✅ | 门户留言；总管删与简短回复（≠ 公告 ≠ 论坛 ≠ **条下评论**） | 域默认 SHOP/FOOD/GENERIC·TRADE 及 MEDIA/MUSIC/BLOG；否则开题写「留言」才挂 |
| `dm` | ✅ | 站内一对一私信（短轮询；不对接 IM SDK） | **开题写「私信/客服/在线沟通」才挂**；交易写「客服」或「与管理员/用户沟通」即挂；≠ guestbook |
| `ai_assistant` | ✅ | 业务壳上的客服/导购/助手问答（Spring AI + DeepSeek；无 Key → FAQ） | **开题写「智能客服/导购/大模型问答」才挂**；≠ RAG/CNN 主产品；见 [ai-assistant-delivery.md](./ai-assistant-delivery.md) |
| `item_comment` | ✅ | 档案详情下发表/列表评论；管理端删除 | **开题写「评论/影评/曲评…」才挂**；仅 MEDIA/MUSIC/BLOG；≠guestbook ≠论坛回帖 ≠订单评价 |
| `favorites` | ✅ | 收藏夹：收藏/取消；交易域可再加购；**导出/复制清单**（岗位/房源分享） | **域默认** SHOP/FOOD 与 MEDIA/MUSIC/BLOG；**开题写到才挂**：ACTIVITY / COURSE / TOUR / LOST / DATING / RECRUIT / LISTING，以及其它已有 `order_lines` 的壳 |
| `post_like` | ✅ | 档案/帖一人一赞开关与计数 | **开题写「点赞」才挂**（E-03）；FORUM/BLOG/MEDIA/MUSIC；无域默认 |
| `content_report` | ✅ | 用户举报→管理忽略/下架 | **开题写「举报」才挂**（E-03）；FORUM/DATING/BLOG；无域默认 |
| `audit_log` | ✅ | 管理端关键写/登录记入 sys_audit_log；总管可查 | **开题写「操作/审计/登录日志」才挂**（E-04）；无域默认；仅登录日志则 loginOnly |
| `message_template` | ✅ | 审单通过/驳回套模板发站内消息 | **开题写「消息/通知/站内信模板」才挂**（E-06）；无域默认；非短信邮件 |
| `coupon` | ✅ | 券模板领取 → 我的券 → 下单核销 → 过期扫标 | 开题写到才挂 |
| `flash_price` | ✅ | 档案活动价窗口；窗内下单快照活动价 | **开题写「限时购/限时折扣/早鸟票/活动价/秒杀/特价/促销信息/节日优惠」等才挂**（E-05）；无域默认；非秒杀引擎 |
| `product_spec` | ✅ | 档案规格说明；详情展示；下单明细标题可带规格快照 | **开题写「规格/规格参数」才挂**（E-14）；SHOP/FOOD+订单壳；非色码矩阵 SKU |
| `multi_category` | ✅ | 分类带维度；条目多分类关联表；浏览按维筛选 | **开题写两组以上分类维度、双维度、「按A和B分类」，或两组「按某维：选项」才挂**；DOM-SHOP/FOOD/CINEMA；开岛后不以 `category_id` 为分类来源；未开仍单 FK |
| `product_tags` | ✅ | 商品标签多选筛选与详情展示（`tag`+`product_tag`） | **开题写明「标签」才挂**；DOM-SHOP/FOOD/CINEMA；包邮/热门等不作单独触发；≠论坛默认标签 |
| `detail_attrs` | ✅ | 详情括号或「详情显示…」点名的品牌、材质、导演等独立字段；出包落档案表真列 | **开题写「详情（…）」或「详情显示辣度、份量」等才挂**；工厂用 key 列表收集；价格/简介/图片/规格不重复加；DOM-SHOP / FOOD / CINEMA |
| `line_custom` | ✅ | 下单把文字/选项/图片记入订单明细快照，不回写商品；`confirmed` 文案可作「待制作」；定制单拦无理由退 | **开题写「刻字/定制/待制作」才挂**；SHOP/FOOD+订单壳；非礼品专表 |
| `delivery_window` | ✅ | 管理端维护配送时段容量与节日加价；结算选日期+时段；当日达/预订互斥；满员与截单拒绝 | **开题写「配送时段/当日达/预订配送」才挂**；SHOP/FOOD；≠ 场地预约 `resource_slot` |
| `purchase_gate` | ✅ | 商品可要求先审再买；按人按月限购 | **开题写「处方/审方/限购」才挂**；SHOP；≠ 医院开处方 |
| `group_buy` | ✅ | 管理端维护可拼商品、人数与截止；开团/参团；人齐才可发货；过期未齐退款（`grouping`） | **开题写「拼团」才挂**；SHOP；≠ 活动报名 ≠ 拼车 |
| `blind_box` | ✅ | 付款买盒子，抽中后才扣奖品库存；奖池/权重/保底 | **开题写「盲盒」才挂**；SHOP；≠ 活动抽奖 ≠ 影院选座 |
| `consign` | ✅ | 用户寄卖→质检上架；卖出按抽成入账；提现需确认 | **开题写「寄卖」才挂**；SHOP；≠ 多商家入驻 |
| `weigh_sale` | ✅ | 按重量计价；次日达复用配送时段只能选明天；损耗赔付设上限后退回余额 | **开题写「按重量/元/斤/损耗赔付/次日达」才挂**；SHOP；≠ 整单退货 |
| `buyback` | ✅ | 旧书回收：估价→同意→上门→入库→上架；上架前不能买 | **开题写「旧书回收/上门回收」才挂**；SHOP；≠ 图书借阅 |
| `rental_bond` | ✅ | 押金/租金/逾期费分账；还车验损后退押；可租/已租/维修 | **开题写「押金/验损」才挂**；CARRENT 租约；≠ 设备借用 |
| `digital_goods` | ✅ | `fulfillMode=digital`；激活码/下载交付；跳过发货；数字单拦无理由退 | **开题写「电子书/激活码/数字商品」才挂**；SHOP；≠ 实体发货 |
| `shoot` | ✅ | 约拍：选摄影师与套餐占时段；交片后才能看文件 | **开题写「约拍/摄影师/交片」才挂**；SALON 等时段预约壳；≠ 选座 ≠ 点播 |
| `boarding` | ✅ | 寄养：按日价×天数入住；重叠占位；每日反馈日志 | **开题写「寄养/每日反馈」才挂**；HOTEL；≠ 挂号 ≠ 领养 ≠ 宠物咖啡 |
| `room_board` | ✅ | 房间实例房态板（空房/已订/入住中/待打扫/维修） | **开题写「房态/房态图」或伞扫「酒店管理」才挂**；HOTEL；民宿/寄养不挂；≠ OTA |
| `front_desk` | ✅ | 前台登记、押金、消费挂账、退房结算；依赖 `room_board` | **开题写「前台登记/入住登记/退房结算/押金+入住」才挂**；≠ 活动口令 `checkin` |
| `housekeeping` | ✅ | 待打扫清洁任务→回空房；依赖 `room_board` | **开题写「客房保洁/清洁任务」或伞扫才挂**；裸「清洁工」不够；≠ 健身房场馆保洁 |
| `venue_clean` | ✅ | 场地/会议室待清洁→完成；档案 `clean_status`；办结预约可标脏 | **开题写「保洁任务/清洁管理/场馆保洁」才挂**；SALON/MEETING/PROPERTY；裸「清洁工」不够；≠ 酒店 `housekeeping` / 房态表 |
| `lesson_pack` | ✅ | 课时包：买包后约课扣 1 节；未开始取消退节 | **开题写「课时包/消课/剩余课时」才挂**；SALON；≠ 时间银行 ≠ 选课 |
| `wallet` | ✅ | 账户余额扣/退（不对接微信支付宝商户）；管理端可充值 | 开题写到才挂 |
| `points` | ✅ | 积分三态：赠分 / 整单兑换 / 抵扣；可选登录涨分、过期清零；有明细；管理端可加积分 | **开题窄扫**（兑换≠抵扣≠仅赠分）；签到/过期写到才挂 |
| `spend_discount` | ✅ | 满减算价（与券取更优） | 开题写到才挂 |
| `member_tier` | ✅ | 会员成长等级折扣；档名语义包；可按消费或累计积分升档 | 开题写到才挂；积分升档须材料点名 |
| `order_review` | ✅ | 完成单星级+文字；管理端回复 | **域默认** SHOP / FOOD / HOTEL / CARRENT；其它订单壳开题写「订单评价/商品评价」才挂 |
| `rating_dims` | ✅ | 单据多维评分+评语+可选匿名（综合分=均值） | 域默认 DOM-EVAL（C-06） |
| `bed_occupy` | ✅ | 床位档案库存占用 + 选房/调宿申请 | 域默认 DOM-BED（C-08；复用 quota） |
| `checkin` | ✅ | 口令签到；结束未签可记爽约/缺勤 | 域默认 DOM-ACTIVITY、DOM-CHECKIN（C-10） |
| `mutual_select` | ✅ | 志愿提交后档案确认人接受/婉拒，管理可调剂 | 域默认 DOM-MUTUAL-*（C-05） |
| `pass_code` | ✅ | 审核通过签发通行码字符串（不对接闸机） | 域默认 DOM-VISITOR、DOM-CARPASS（C-09） |
| `code_qr` | ✅ | 通行码/取件码前端二维码出示与打印 | **开题写「二维码/扫码出示」才挂**（E-07）；无域默认；不对接闸机 |
| `staff_roster` | ✅ | 员工按日班次维护；预约看当班；派单标当日当班 | **开题写「排班/值班表」才挂**（E-09）；无域默认；非智能排课 |
| `room_equipment` | ✅ | 会议室档案配套设备清单；设备字典维护；详情/预约展示 | **开题写「设备清单/配套设备」才挂**（E-10）；无域默认；≠ 设备借用主路径 |
| `book_hold` | ✅ | 无库存可预约；还书后到书通知；限时确认借阅/顺延 | **开题写「图书预约/到书通知」才挂**（E-11）；LIBRARY；≠ 报名候补 |
| `book_lost` | ✅ | 借出中/逾期可申报丢失→馆员登记赔偿完成；库存不回补 | **域默认** LIBRARY；≠ 逾期罚款登记 |
| `book_suggest` | ✅ | 读者荐购→审通过/驳回台账 | **开题写「荐购」才挂**（E-13）；LIBRARY；≠PROCURE期刊遴选；不自动建档 |
| `parcel_shelf` | ✅ | 管理端维护货架/柜格编码 | **域默认** PARCEL；≠ 柜机硬件对接 |
| `parcel_ship` | ✅ | 用户寄件登记→店员受理→已寄出 | **开题写「寄件」才挂**；PARCEL；≠ 取件核销 ≠ 电子面单 |
| `post_mute` | ✅ | 设禁言截止；期内不可发帖/回复；举报可下架并禁言 | **开题写「禁言/禁止发帖」才挂**（E-12）；FORUM/BLOG；≠ enabled=0 停用 |
| `instrument_slot` | ✅ | 单域借+约（ticket+slot）；主路径约机时 | 域默认 DOM-INSTRUMENT（C-07） |
| `exam` | ✅ | 题库/组卷/作答；客观题交卷匹配，主观题教务主管阅卷；刷题·解析·限时·次数·排行·错题本按需 | 域默认 DOM-EXAM（C-01）；`exam_skin` 换皮；LABSAFE 写「准入考试/先考试」→ 挂载 + 先考后申（C-02） |
| `survey` | ✅ | 问卷配置、在线填写、回收列表、选项计数统计 | 域默认 DOM-SURVEY（C-03）；≠ 评教 ≠ 考试 |
| `vote` | ✅ | 候选档案、一票/限票、结果公示 | 域默认 DOM-VOTE（C-04）；ACTIVITY 开题写报名+投票 → 并挂（C-11） |
| `doclib` | ✅ | 资料附件、权限、下载台账 | 域默认 DOM-DOCLIB（C-12）；≠ 借阅 ≠ 博客 |
| `timebank` | ✅ | 时长账户余额、流水加减、核销审核扣减 | 域默认 DOM-TIMEBANK（C-14）；≠ 劳动认定 ≠ 活动报名 |
| `seat_select` | ✅ | 场次座位图占座 + 订单 | 域默认 DOM-CINEMA（C-15）；毕设级占座，无高并发锁座；≠ 点播 ≠ 场地预约 |
| `multi_approve` | ✅ | 固定三级单据状态机：初审→复审→终审 | 开题写「三级审批/会签」才挂（C-16）；终审仍需总管；≠ 任意流程图 |
| `stock_io` | ✅ | 管理端入库/出库登记 + 库存流水 | 域默认 DOM-ASSET（C-17）；复用档案 stock；单仓演示；≠ 多仓 ERP ≠ RFID ≠ 采购申购 |
| `stock_scrap` | ✅ | 报废登记扣库存 + scrap 流水 | **开题写「报废」才挂**（E-08）；无域默认；须配 stock_io；≠ 多仓调拨 |
| `stock_count` | ✅ | 实盘录入调库存 + 差额流水 | **开题写「盘点」才挂**（E-08）；无域默认；须配 stock_io；≠ RFID |
| `e_sign` | ✅ | 上传签章图 + 勾选同意留痕 | 域默认 DOM-INTERN（C-18）；非 CA/法大大等第三方签平台 |
| `balance_ledger` | ✅ | 账户+流水；审批扣减，余额不足拒绝 | 域默认资助/报销/用章/招聘/素拓/劳动/综测/获奖；两端菜单；仿 stock_io |
| `occupy_span` | ✅ | 占用明细 + 已有 `time_conflict`；相交拒绝 | 域默认请假/用车/出差/装修/宣传/学籍起止；用户见「我的占用」，只读周历 |
| `material_check` | ✅ | 材料清单；缺必传项不可提交 | 域默认社团/大创/伦理/党员/证明/合同/安全准入；总管维护清单，用户在申请里上传 |
| `claim_proof` | ✅ | 认领凭证；提交→核验→通过后才可审批 | 仅 DOM-LOST 默认；防点一下办结 |
| `lost_clue` | ✅ | 启事下线索/询问；游客可空 user_id | 仅 DOM-LOST 默认；不建路人账号 |
| `search_assist` | ✅ | 标题前缀联想 + 配置热搜 | 开题写到才挂（无域默认） |
| `browse_history` | ✅ | 最近浏览足迹（约 20 条） | 开题写到才挂（无域默认） |
| `archive_log` | ✅ | 挂档案的打卡/随访/评估记录；今日未打卡 | 域默认 DOM-EVENT；其它域开题写到才挂 |
| `gallery` | ✅ | 档案 `gallery_json` 多图（非 SKU） | 开题写到才挂（无域默认） |

依赖未实现能力 → `accept=reject`；上表均已落地。

**壳附带（无独立 cap）**：有 `order_lines` → 地址簿、售后、物流轨迹；有 `slot_reserve` → 办结 `complete`、改约 `reschedule`。  
**扫词写配置（无独立 cap）**：开题写「超时取消/支付超时」→ `thesis.order-timeout-minutes=30` + `@Scheduled`。  
**单据参数/开关写代码（无独立 cap）**：借期/上限/罚金/SLA/异议窗口/续借/信用/匹配文案与单据能力开关 → bake 生成交付包 `config/TicketPolicy.java`（学生可读可改；`thesis.ticket-*` 已不再出现在 `application.yml`）。改动口径、保留键与验收见规则 `param-placement`（`.cursor/rules/param-placement.mdc` · `.trae/rules/param-placement.md`）。

源码对照：`backend/app/bake/capabilities.py` 的 `CAPABILITIES` 键集 = 上表全部 id；增删能力须同步改本表与 `BASELINE_RUNTIME_CAPS`。

---
