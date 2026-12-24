# 领域换皮全覆盖清单（工厂）

> **本文只负责**：换皮 / 新预设 / 新能力的 **ID 册**与状态列。  
> **不负责**：开题密功能全表与待补（[`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md)）；怎么审（[`delivery-audit-rules.md`](./delivery-audit-rules.md)）；**施工时改哪些文件**（[`domain-skin-onboarding.md`](./domain-skin-onboarding.md)）。  
> **工厂怎么干活 / 怎么审**：[`delivery-audit-rules.md`](./delivery-audit-rules.md)（材料→匹配→出包）。**接入施工**：[`domain-skin-onboarding.md`](./domain-skin-onboarding.md)。  
> **开题密功能对照**：[`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md)。  
> **领域组表**：[`domains.md`](./domains.md)。  
> 对照：`domains_catalog/`、`scene_scan.py`；交接见 [../HANDOFF.md](../HANDOFF.md)。  
> **索引**：[README.md](./README.md) · **词分不清**：[concept-map.md](./concept-map.md)。  
> 文档日期：2026-09-07（§9 回写 M-23/S-75～81/P-31～32；P-01～P-08 复审已齐）。

---

## 0. 列含义

| 列 | 含义 |
|----|------|
| **ID** | 稳定编号 |
| **落点** | 深皮 = 扩现有 DOM；新预设 = 新 `DOM-*`；新能力 = 新运行时玩法 |
| **近邻** | 今日易误落的域 |
| **主流程** | bake 后须能走通的答辩链 |
| **状态** | `待补` / `部分有` / `已齐`（标已齐须过交付文红灯；清单「已齐」≠未复审） |

题型须有具名落点，禁止长期 `DOM-GENERIC` 或错域冒充。硬边界见 §8。

---

## 1. 现网基座（已可 bake）

| 组 | 引擎 | 已有 DOM | 客户一句话 |
|----|------|----------|------------|
| A 借用 | 档案 → 借/领 → 审 → 还 | LIBRARY / EQUIP / ASSET | 借东西、领耗材 |
| A 跟进 | 档案 → 跟进/申请单 → 审 | CRM / EVENT / ATTEND / FUND / LABSAFE / RECRUIT / DATING / GRADE / INTERN / PARCEL | 对着档案交一单 |
| B 工单 | 独立报修单 | DORM / PROPERTY / IT | 报修受理完结 |
| C 报名 | 档案 → 报名/认领 → 审（±名额） | ACTIVITY / LOST / COURSE | 占名额申请 |
| D 交易 | 购物车下单 | SHOP / FOOD | 买/点餐 |
| E 预约 | 时段占坑 | HOSPITAL / PARKING / MEETING / SALON / HOTEL / CARRENT | 约时间 / 按日租 |
| F 内容 | 浏览/播/帖/文 | MEDIA / MUSIC / FORUM / BLOG | 内容站 |
| G 真交叉 | 两套玩法 | X-BORROW-SHOP / X-BORROW-RESERVE / X-SHOP-RESERVE | Path B 白名单；落 GENERIC 壳 |
| H 兜底 | 无贴切行业皮 | DOM-GENERIC + ARCH 粗捆 | 排全部具名之后；禁止冒充具名域 |

同组差别应是文案 / 种子 / 场景身份，不是另一套 Store。  
**清单目标**：下表每一行最终状态 = `已齐`。

---

## 2. 易混对（全覆盖时必须双清）

匹配、帮助文档、种子与菜单文案须同时成立，禁止只显一侧。

| ID | 客户容易以为 | 工厂正确落点 | 须补的澄清 | 状态 |
|----|--------------|--------------|------------|------|
| M-01 | 选多家单位投递入职 | INTERN：默认「我的周报」选已建档岗；开题绑岗→资料绑岗 | 菜单/hero/种子；岗位说明≠我的多岗；≠ RECRUIT；`test_intern_bind` | 已齐 |
| M-02 | 投简历找工作 | RECRUIT：岗 → 投递 → 初筛 | 与 INTERN 分流关键词 | 已齐 |
| M-03 | 活动报名 = 选课学分 | ACTIVITY vs COURSE | match_hint + 样例开题 | 已齐 |
| M-04 | 请假 = 硬件考勤打卡 | ATTEND：假勤单据 | 文案不承诺人脸/GPS；打卡类走 EVENT/新能力 | 已齐 |
| M-05 | 健康打卡 = 请假 | EVENT vs ATTEND | 上报/随访 ≠ 请销假 | 已齐 |
| M-06 | 宠物医院 = 领养 | HOSPITAL（挂号）vs LOST（认领壳） | 题名分流 | 已齐 |
| M-07 | 快递 = 跑腿商城 | PARCEL：驿站取件 | 跑腿另挂交易/工单皮（见 S/P） | 已齐 |
| M-08 | 宾馆 = 会议室+商城乱拼 | HOTEL 单域；交叉走 G | 三合一仍 reject | 已齐 |
| M-09 | 实验室准入 = 物资领用 | LABSAFE vs ASSET | match_hint 双侧 | 已齐 |
| M-10 | 报修 = 投诉建议专版 | DORM/PROPERTY/IT vs 投诉深皮/预设 | 投诉具名落点 | 已齐 |
| M-11 | 资助 = 报销/用章 | FUND vs CERT/EXPENSE/SEAL | 叙事分立 | 已齐 |
| M-12 | 相亲 = 导师双选 | DATING vs MUTUAL-TUTOR | 叙事分立 | 已齐 |
| M-13 | 场地预约 = 仪器机时 | MEETING vs **DOM-INSTRUMENT** | 借+约一体具名域 | 已齐 |
| M-14 | 宿舍报修 = 分床调宿 | DORM vs BED | 叙事分立 | 已齐 |
| M-15 | 成绩更正 = 综测/评教 | GRADE vs MORAL/EVAL | 叙事分立 | 已齐 |
| M-16 | 旅行社线路 = 酒店/社团/拼车 | TOUR vs HOTEL/ACTIVITY/CARPOOL/TRIP | match_hint + `test_tour_p31` | 已齐 |
| M-17 | 家政上门预约 = 物业报修工单 | SALON vs PROPERTY | match_hint + `test_confusion_pairs` M-17a/b | 已齐 |
| M-18 | 设备巡检打卡 = IT 报修工单 | EVENT vs IT | match_hint + `test_confusion_pairs` M-18a/b | 已齐 |
| M-19 | 景区演出领票 = 影院选座购票 | ACTIVITY vs CINEMA | match_hint + `test_confusion_pairs` M-19a/b | 已齐 |
| M-20 | 校园跑腿代买 = 驿站取件核销 | SHOP vs PARCEL | match_hint + `test_confusion_pairs` M-20a/b | 已齐 |
| M-21 | 充电桩车位预约 = 车辆通行证备案 | PARKING vs CARPASS | match_hint + `test_confusion_pairs` M-21a/b | 已齐 |
| M-22 | 点播课视频库 = 公选课选课；表白墙 = 院刊资讯 | MEDIA vs COURSE；FORUM vs BLOG | match_hint + `test_confusion_pairs` M-22a～d | 已齐 |
| M-23 | 四轮商业租车 = 公务用车/客房/车位/器材借 | **DOM-CARRENT** vs FLEET/HOTEL/PARKING/EQUIP | match_hint + `test_carrent_p32` / M-23 | 已齐 |
| M-24 | 食安风险排查 = 食堂点餐 | EVENT vs FOOD | 题名含食品安全/风险排查 → EVENT；正文食堂/档口勿抬点餐（`catalog` 硬分流 + `test_confusion_pairs` M-24） | 已齐 |

---

## 3. 深皮全册（落点=深皮，表内以已齐为主）

> 不新开 DOM；补 `keywords` / `scene_scan` / preset 文案 / 种子 / flavor / 样例开题，使该题型稳定命中挂靠域且界面不穿帮。新行默认 `待补`，收口后改 `已齐`。

### 3.1 借用族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-01 | 档案室/卷宗/档案借阅 | LIBRARY 或 EQUIP | 检索档案 → 借阅申请 → 审 → 还 | 关键词、archive 字段标签、种子 | 已齐 |
| S-02 | 雨伞/钥匙/门禁卡/充电宝租借 | EQUIP | 选物 → 借 → 审 → 还 | 校园轻资产种子与分类 | 已齐 |
| S-03 | 服装/道具/演出器材租借 | EQUIP | 同上 | 文案与种子 | 已齐 |
| S-04 | 危化品/试剂/耗材领用 | ASSET | 申领 → 审出库 → 可选退库 | 与 LABSAFE 分流 hint | 已齐 |
| S-05 | 办公用品/劳保领用 | ASSET | 同上 | 企业/校园场景皮 | 已齐 |
| S-06 | 图书漂流（仍借还审核） | LIBRARY | 漂流册 → 借阅/流转单 → 审 | 标题与须知皮；真「无审交换」另见能力册 | 已齐 |
### 3.2 跟进族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-10 | 家访 / 谈心谈话记录 | CRM 或 EVENT | 对象建档 → 跟进/记录单 → 审完结 | 校园学工场景文案 | 已齐 |
| S-11 | 网格员走访 / 社区矫正打卡台账（无 GPS） | EVENT | 对象 → 打卡/上报 → 处置 | 社区场景词与种子 | 已齐 |
| S-12 | 消防/设备巡检打卡 | EVENT | 点位档案 → 巡检记录/异常上报 | 巡检皮文案；维保工单见 S-22 | 已齐 |
| S-13 | 员工周报/日报/工时填报 | INTERN（enterprise）或 ATTEND | 事项/岗 → 提交周期报告 → 审 | 企业场景双显；与学生实习皮并存 | 已齐 |
| S-14 | 法律援助/律所案件跟进 | CRM | 案件档案 → 跟进单 → 审 | 行业皮关键词与种子 | 已齐 |
| S-15 | 校企合作单位库跟进 | CRM | 单位建档 → 跟进 → 审 | 校园合作皮 | 已齐 |
| S-16 | 慢病/家庭医生随访（演示台账） | EVENT | 对象 → 随访记录/异常 | 医疗随访皮；≠挂号 HOSPITAL | 已齐 |
| S-17 | 勤工助学岗/助教岗（投递向） | RECRUIT | 岗发布 → 申请投递 → 初筛 | 校园岗类型种子与词表 | 已齐 |
| S-18 | 社会招聘/内部竞聘 | RECRUIT | 同上 | enterprise 人事皮加固 | 已齐 |
| S-19 | 内训成绩/岗位认证更正申请 | GRADE（enterprise） | 课程/科目 → 成绩申请 → 审 | 已有线索，补样例与词 | 已齐 |
| S-20 | 助学贷款/困难认定（资助向） | FUND | 项目 → 申请 → 审 | 词表与须知；≠银行直发 | 已齐 |
### 3.3 工单族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-21 | 投诉建议 / 信访工单（单流） | PROPERTY 或 IT | 提交投诉 → 受理 → 完结 | 关键词、类型字典、菜单动词 | 已齐 |
| S-22 | 设备维保工单 | IT | 报修/维保单 → 受理 → 完结 | 维保类型与文案；巡检走 EVENT | 已齐 |
| S-23 | 客服/售后工单 | IT 或 PROPERTY | 同上 | 售后皮 | 已齐 |
| S-24 | 校园网/邮箱/账号类报修 | IT | 同上 | 已有主体，补账号类类型种子 | 已齐 |
| S-25 | 路灯/井盖/市政报修 | PROPERTY | 同上 | 市政社区皮 | 已齐 |
### 3.4 报名族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-30 | 讲座/志愿/社团/三下乡报名 | ACTIVITY | 浏览 → 报名 → 审占名额 | 已有主体，补长尾词与样例 | 已齐 |
| S-31 | 培训班/证书报考/四六级报名（名额向） | ACTIVITY 或 COURSE | 报名 → 审 | 与选课学分分流；证书向 ACTIVITY | 已齐 |
| S-32 | 研学/夏令营/赛事报名 | ACTIVITY | 同上 | 词与种子 | 已齐 |
| S-33 | 景区/演出票务（名额，非选座） | ACTIVITY | 项目 → 领票/报名 → 审 | 票务皮文案 | 已齐 |
| S-34 | 献血/开放日报名 | ACTIVITY | 同上 | 词表 | 已齐 |
| S-35 | 宠物领养（认领壳） | LOST | 启事 → 领养申请 → 审 | 已有领养皮，补样例与 QA 防医院误落 | 已齐 |
| S-36 | 捐赠物资认领 | LOST 或 ASSET | 名录 → 认领申请 → 审 | 认领皮文案 | 已齐 |
| S-37 | 公选课选课（学分名额） | COURSE | 浏览 → 选课 → 审占名额 | 与活动报名分流；深皮样例 | 已齐 |
| — | 旅行社线路/跟团报名（非校园活动） | **DOM-TOUR**（P-31） | 线路 → 报名 → 审占名额 → 出团 | 具名预设，勿吞进 ACTIVITY | 已齐 |
### 3.5 预约族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-40 | 心理咨询/辅导预约 | SALON | 选服务 → 约时段 → 到店/完成 | 关键词与角色文案 | 已齐 |
| S-41 | 驾校练车/陪驾预约 | SALON | 同上 | 词与种子 | 已齐 |
| S-42 | 家政/上门维修预约（时段） | SALON | 同上 | 与 PROPERTY 报修分流 | 已齐 |
| S-43 | 家教/技能辅导预约 | SALON | 同上 | 词表 | 已齐 |
| S-44 | 博物馆/党史馆/展览预约 | MEETING 或 HOSPITAL | 选场馆/场次 → 约 → 履约 | 文化场馆场景皮 | 已齐 |
| S-45 | 政务/银行/车管窗口取号预约 | HOSPITAL | 窗口/业务 → 约时段 → 履约 | 窗口取号皮（复用挂号引擎） | 已齐 |
| S-46 | 疫苗/HPV/入职体检预约 | HOSPITAL | 已有医疗向，补体检套餐皮 | 词与种子 | 已齐 |
| S-47 | 宠物医院挂号 | HOSPITAL | 已有 pet 场景，补样例巩固 | 防 LOST 误落 | 已齐 |
| S-48 | 游泳馆/羽毛球/琴房/创客工位 | MEETING | 已有场地向，补细分种子 | 分类与标题 | 已齐 |
| S-49 | 充电桩/共享车位长尾 | PARKING | 车位时段预约 | 词表 | 已齐 |
| S-50 | 探视预约（医院/养老） | HOSPITAL 或 MEETING | 约时段 | 探视皮 | 已齐 |
| S-51 | 乡村民宿/客房预订 | HOTEL | 选房型 → 预订订单 → 入住离店 | 民宿叠层种子；≠会议室 | 已齐 |
### 3.6 交易族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-60 | 二手教材/闲置/跳蚤 | SHOP | 浏览 → 加购 → 下单 | 校园/社区场景巩固 | 已齐 |
| S-61 | 文印/打印店订单 | SHOP | 同上 | 文印分类种子 | 已齐 |
| S-62 | 农资/特产/鲜花零售 | SHOP | 同上 | retail 皮巩固 | 已齐 |
| S-63 | 积分兑换商城（演示积分） | SHOP + loyalty（若开题扫到） | 浏览 → 下单/兑换 | 与 loyalty 能力对齐文案 | 已齐 |
| S-64 | 奶茶/档口/食堂 | FOOD | 已有，补餐厅 vs 食堂场景 | 场景词 | 已齐 |
| S-65 | 校园跑腿代买（订单向） | SHOP 或 FOOD | 下单 → 办理 | 跑腿皮；≠ PARCEL 驿站 | 已齐 |
### 3.7 内容族

| ID | 题型说法 | 挂靠 | 主流程（演示级） | 须补内容 | 状态 |
|----|----------|------|------------------|----------|------|
| S-70 | 校园资讯/院刊 CMS | BLOG | 发布/浏览/收藏 | 校园内容场景 | 已齐 |
| S-71 | 表白墙/树洞（帖+回复审） | FORUM | 发帖 → 回复审 | 词与版块种子 | 已齐 |
| S-72 | 记者站/广播稿件 | BLOG 或 FORUM | 投稿/发文 → 展示 | 稿件皮 | 已齐 |
| S-73 | 点播课/课程视频库（非选课） | MEDIA | 浏览 → 播放 → 收藏 | 与 COURSE 分流 hint | 已齐 |
| S-74 | 曲库/点歌台（非直播） | MUSIC | 浏览 → 播放 → 收藏 | 点歌皮文案 | 已齐 |
| S-75 | 防返贫/帮扶户走访上报 | EVENT（household） | 户档 → 走访打卡 → 上报 | 词表+皮+种子；无资金直发 | 已齐 |
| S-76 | 裸献血管理（场次报名） | ACTIVITY（blood） | 场次 → 报名 → 审 | 补「献血管理」硬分流 | 已齐 |
| S-77 | 防暴恐/安全培训报名 | ACTIVITY（cert） | 项目 → 报名 → 审 | ± exam 开题点名 | 已齐 |
| S-78 | 歌剧院演出领票 | ACTIVITY（ticket） | 场次 → 领票 → 审 | ≠ CINEMA 选座 | 已齐 |
| S-79 | 学术期刊遴选荐购 | PROCURE（journal） | 品目 → 遴选单 → 审 | ≠ DOCLIB；无算法 | 已齐 |
| S-80 | 航班行李挂失认领 | LOST（baggage） | 启事 → 认领 → 审 | ≠ 全航迹/RFID | 已齐 |
| S-81 | 威客任务接单初筛 | RECRUIT（witkey） | 任务岗 → 投递 → 初筛 | ≠ 托管支付 | 已齐 |
### 3.8 深皮配套（每个深皮条目交付时勾选）

每个 `S-*` 补齐时默认包含：

1. `domains_catalog` keywords + match_hint  
2. 场景（若分校园/企业/社区）`scene_scan` + 测试  
3. schema 菜单/动词/banner/须知  
4. SQL 种子与分类不少于可演示条数  
5. `data/samples` 样例开题至少 1 份  
6. 匹配回归：正命中挂靠域；§2 易混对不互抢  

---

## 4. 新预设全册（落点=新预设）

> 引擎仍是 archive+ticket / slot / order 等，但须**具名 DOM 或等价 preset**，禁止再误落到近邻域。

| ID | 题型说法 | 近邻（今日误落） | 建议形态 | 主流程（演示级） | 状态 |
|----|----------|------------------|----------|------------------|------|
| P-01 | 用章申请 | ATTEND / FUND / GENERIC | **DOM-SEAL**：印章事项 + 用章申请 | 选事项 → 申请 → 审 | 已齐 |
| P-02 | 用车申请 | 同上 | **DOM-FLEET**：车辆 + 用车申请 | 选车 → 申请 → 审 | 已齐 |
| P-03 | 开具证明（在读/成绩单/在职） | FUND / GRADE / GENERIC | **DOM-CERT**：证明类型 + 开具申请 | 选类型 → 填信息 → 审 | 已齐 |
| P-04 | 横幅/海报/户外宣传审批 | ACTIVITY / GENERIC | **DOM-PROMO**：宣传事项 + 宣传审批 | 提交方案 → 审 | 已齐 |
| P-05 | 装修/进场施工备案 | PROPERTY / EVENT | **DOM-FITOUT**：施工区域 + 装修备案 | 提交 → 审/备案 | 已齐 |
| P-06 | 学籍异动/转专业/缓考申请 | GRADE / COURSE / ATTEND | **DOM-ACAD**：异动事项 + 异动申请 | 选事项 → 申请 → 审 | 已齐 |
| P-07 | 出差/加班审批 | ATTEND | **DOM-TRIP**：事项类型 + 出差加班单 | 提交 → 审 → 销 | 已齐 |
| P-08 | 报销/经费报销（演示级，无银行） | FUND | **DOM-EXPENSE**：经费项目 + 报销单 | 填单据 → 审 | 已齐 |
| P-09 | 导师双选 | RECRUIT / DATING | **DOM-MUTUAL-TUTOR** + `mutual_select`（对方确认/管理调剂） | 浏览导师 → 提交志愿 → 对方确认 | 已齐 |
| P-10 | 毕设选题双选 | RECRUIT / COURSE | **DOM-MUTUAL-TOPIC** + `mutual_select` | 浏览选题 → 志愿 → 确认 | 已齐 |
| P-11 | 竞赛组队/学习搭子匹配 | DATING / ACTIVITY | **DOM-MUTUAL-TEAM** + `mutual_select` | 建资料 → 意向 → 确认组队 | 已齐 |
| P-12 | 第二课堂学分认定 | ACTIVITY / GRADE | **DOM-CREDIT**：认定项目 + 学分认定 | 选项目 → 举证申请 → 审认定 | 已齐 |
| P-13 | 劳动教育/志愿时长认定 | ACTIVITY / ATTEND | **DOM-LABOR**：劳动项目 + 时长认定 | 记录/申请 → 审 | 已齐 |
| P-14 | 评教 / 教学评价 | GRADE / FORUM | **DOM-EVAL**：评教课程 + 评教卷 + `rating_dims`（教学/态度/收获，可选匿名） | 选课 → 多维评分与评语 → 提交完结 | 已齐 |
| P-15 | 综测 / 德育分申报 | GRADE / FUND | **DOM-MORAL**：测评指标 + 加减分申请 | 申报 → 审 → 台账 | 已齐 |
| P-16 | 创新学分/竞赛获奖登记 | FUND / GRADE | **DOM-AWARD**：成果类型 + 成果登记 | 登记 → 审 | 已齐 |
| P-17 | 访客登记 / 临时门禁申请 | LABSAFE / MEETING | **DOM-VISITOR** + `pass_code`（审过签发演示通行码） | 预约到访 → 审 → 发卡 | 已齐 |
| P-18 | 车辆通行证 / 临时车牌备案 | PARKING / LABSAFE | **DOM-CARPASS** + `pass_code`（审过签发演示通行码） | 备案申请 → 审 → 通行码 | 已齐 |
| P-19 | 大型仪器 / 机时预约 | EQUIP + MEETING | **DOM-INSTRUMENT** + `instrument_slot`（archive+ticket+slot） | 选仪器 → 约机时 → 审/履约；（可选）借用单 | 已齐 |
| P-20 | 宿舍分配 / 选房 | DORM | **DOM-BED**：床位档案 + 选房申请（quota 占用；分配后 stage↔stock） | 浏览床位 → 申请 → 审分配 | 已齐 |
| P-21 | 调宿 / 退宿 | DORM | **DOM-BED**（申请类型含调宿/退宿；ER `contact_channel`→申请类型） | 申请 → 审 | 已齐 |
| P-22 | 查寝 / 归寝签到（单据向） | DORM / ATTEND | **DOM-CHECKIN**：本人寝室绑定 + 归寝登记审核 + 口令签到（缺勤） | 资料绑寝 →「我的归寝」本寝登记 → 待审 → 签到中 → 口令已签到；窗后未签→缺勤 | 已齐 |
| P-23 | 房源中介 / 带看跟进 | CRM / HOTEL / SHOP | **DOM-LISTING**：房源档案 + 带看/意向单 | 挂牌 → 带看跟进 → 完结 | 已齐 |
| P-24 | 采购申请 / 申购单 | ASSET / FUND | **DOM-PROCURE**：采购品目 + 申购单 | 申购 → 审 → 台账 | 已齐 |
| P-25 | 社团注册/年审 | ACTIVITY / FUND | **DOM-CLUB**：社团事项 + 注册年审 | 提交材料 → 审 | 已齐 |
| P-26 | 项目申报 / 大创中期检查 | FUND | **DOM-PROJ**：申报项目 + 申报/检查单 | 项目档案 → 申报/检查 → 审 | 已齐 |
| P-27 | 伦理/开题答辩材料审核 | GRADE / LABSAFE | **DOM-ETHIC**：审核事项 + 材料审核 | 提交 → 审 | 已齐 |
| P-28 | 党员发展/入党申请台账 | FUND / EVENT | **DOM-PARTY**：发展阶段 + 阶段材料 | 建档 → 阶段材料 → 审 | 已齐 |
| P-29 | 合同审批（单级演示） | CRM / ATTEND | **DOM-CONTRACT**：合同类型 + 合同审批 | 登记 → 审 | 已齐 |
| P-30 | 印章+用车+证明（OA 三联） | GENERIC 多单 | **禁止一题三引擎冒充**：`scan_out_of_scope` 命中三联 → reject；裁成 P-01～P-03 之一 | 单主路径可 bake | 已齐 |
| P-31 | 旅行社线路/跟团报名 | ACTIVITY / HOTEL / GENERIC | **DOM-TOUR**：线路档案 + 报名占名额（`test_tour_p31`）；≠酒店≠校园活动≠拼车≠出差≠商城 | 浏览线路 → 报名 → 审 → 出团 | 已齐 |
| P-32 | 四轮商业租车（神州/一嗨） | FLEET / HOTEL / PARKING / EQUIP | **DOM-CARRENT**：车型档案 + 按日租期 + 订单取还车（`test_carrent_p32`）；≠公务用车≠客房≠车位≠器材借；哈啰两轮不交 | 选车 → 选租期 → 下单 → 取还车 | 已齐 |

### 4.1 新预设交付清单（每个 `P-*`）

1. `domains_catalog` 新条目（或正式挂名 preset id）  
2. schema builder / followup|apply preset  
3. SQL 表名映射 + 种子  
4. `DOMAIN_CAPABILITIES` / gate / HANDOFF 表行  
5. `domain_skin` flavor + traits  
6. staff_posts / 场景身份  
7. 样例开题 + 匹配测试（正命中、近邻不互抢）  
8. 学生 README 主流程一段话  

---

## 5. 新能力全册（落点=新能力，演示级）

> 现有 archive/ticket/slot/order/content **主路径不够**时入册。目标是工厂可 bake 的演示能力，不是外部真系统对接。

| ID | 题型说法 | 今日若硬挂 | 能力要点（演示级） | 状态 |
|----|----------|------------|--------------------|------|
| C-01 | 在线考试 / 题库刷题 / 结业考 | FORUM / LABSAFE 冒充 | **DOM-EXAM** + `exam`：题库/组卷/作答/自动判分；刷题·解析·限时·次数·排行·错题本按需；`exam_skin` 换皮 | 已齐 |
| C-02 | 党建答题 / 安全准入考试 | LABSAFE 仅申请单 | 复用 C-01 皮肤（party/safety）；LABSAFE 开题写「准入考试/先考试」→ 挂 `exam` + TicketStore 先考后申（`test_labsafe_exam_gate_c02`） | 已齐 |
| C-03 | 问卷调研 / 简易量表 | EVENT out_of_mvp | **DOM-SURVEY** + `survey`：问卷配置、填写、回收列表、选项计数统计（`test_survey_c03`） | 已齐 |
| C-04 | 投票评选（十佳、选票） | ACTIVITY 仅报名 | **DOM-VOTE** + `vote`：候选档案、一票/限票、结果公示（`test_vote_c04`）；投票+报名复合仍见 C-11 | 已齐 |
| C-05 | 互选确认引擎（双选） | 无 | `mutual_select`/`peerAccept`：档案确认人接受/婉拒 + 管理调剂；供 P-09～P-11 | 已齐 |
| C-06 | 评分评价引擎（评教） | 无 | 维度分 + 评语 + 是否匿名；供 P-14 | 已齐 |
| C-07 | 仪器机时（借+约一体） | 交叉话术不稳 | **DOM-INSTRUMENT** + `instrument_slot`：archive+ticket_flow+slot_reserve；门禁并集；主 CTA 约机时 | 已齐 |
| C-08 | 床位分配（库存床位） | DORM 仅报修 | 床位库存/占用状态 + 申请单；供 P-20/P-21（`DOM-BED`+`bed_occupy`/`quota`；stock 扣至 0 同步 stage=已分配） | 已齐 |
| C-09 | 访客通行码 | 无硬件 | `pass_code`/`issuePassCode`：审过签发通行码字符串；供 P-17 | 已齐 |
| C-10 | 打卡签到（口令/列表，非人脸 GPS） | ACTIVITY 部分有 | 通用 `checkin` 能力挂 ACTIVITY/CHECKIN；CHECKIN=`autoApprove=false` 登记→审→口令；结束未签记缺勤/爽约（`test_checkin_c10`） | 已齐 |
| C-11 | 投票+报名复合 | — | ACTIVITY 开题同时写报名+投票 → 挂 `vote` + 注入选票表（`test_vote_signup_c11`）；纯投票仍 DOM-VOTE | 已齐 |
| C-12 | 简易知识库/文库下载台账 | BLOG / LIBRARY | **DOM-DOCLIB** + `doclib`：资料附件、权限、下载台账（`test_doclib_c12`）；≠借阅≠博客 | 已齐 |
| C-13 | 拼车/结伴信息对接 | DATING / ACTIVITY | **DOM-CARPOOL**：用户发行程 + 同行意向 + 车主确认（`test_carpool_c13`）；≠婚恋≠搭子≠报名；无地图 | 已齐 |
| C-14 | 时间银行/志愿时长账户 | ACTIVITY | **DOM-TIMEBANK** + `timebank`：账户余额、流水加减、核销审核扣减（`test_timebank_c14`）；≠劳动认定≠活动报名 | 已齐 |
| C-15 | 选座购票（影院级） | MEDIA out_of_mvp | **DOM-CINEMA** + `seat_select`：场次座位图占座+订单（`test_cinema_c15`）；≠点播≠场地预约≠报名领票 | 已齐 |
| C-16 | 多级会签（≤3 级） | 单级审 | **`multi_approve`**：固定 pending→pending_mid→pending_final→approved（`test_multi_approve_c16`）；开题写三级才挂；≠任意流程图 | 已齐 |
| C-17 | 进销存浅层（入出存） | ASSET 仅申领 | **`stock_io`** 挂 DOM-ASSET：入库/出库登记+流水，复用 `stock`（`test_stock_io_c17`）；RFID/多仓ERP 仍硬边界 | 已齐 |
| C-18 | 电子签（本地签章图） | INTERN 三方签 out | **`e_sign`** 挂 DOM-INTERN：上传签章图+勾选同意留痕（`test_e_sign_c18`）；CA/法大大仍硬边界 | 已齐 |

### 5.1 新能力交付清单（每个 `C-*`）

1. `capabilities.py` 能力 id + HANDOFF 能力表  
2. 基线 Store/API/前端最小闭环  
3. 至少 1 个 DOM 或 GENERIC-ARCH 挂载样例  
4. gate 断言  
5. 样例开题（accept=full）  
6. out_of_mvp 仅保留真外部依赖（人脸/真支付/物联网等），演示能力不得长期停在「不支持」口水  

---

## 6. 真交叉加固（已有三条，全覆盖补皮）

| ID | 交叉 | 须补的行业皮/样例 | 状态 |
|----|------|-------------------|------|
| X-01 | X-BORROW-SHOP | 借阅+二手样例；点餐+报修 `交叉预设开题/X-01-*.txt`（`test_x01_sample_files_ft_full`） | 已齐 |
| X-02 | X-BORROW-RESERVE | 仪器借+机时 → DOM-INSTRUMENT；图书+座位 `交叉预设开题/X-02-*.txt`（`test_x02_sample_files_fr_full`） | 已齐 |
| X-03 | X-SHOP-RESERVE | 会议室+小卖部、到店预约+套餐商城样例（`交叉预设开题/X-03-*.txt`，`test_x03_sample_files_tr_full`） | 已齐 |
| X-04 | 文档口径 | Help/HANDOFF：三合一 reject；交叉须开题写清两套玩法；宾馆≠会议室+小卖部 | 已齐 |

---

## 7. 匹配 / QA / 帮助（全覆盖配套，非可选）

| ID | 项 | 内容 | 状态 |
|----|----|------|------|
| Q-01 | 易混对回归 | §2 每条正反开题断言（`test_confusion_pairs`） | 已齐 |
| Q-02 | 匹配页双显 | 多 ARCH 并集；拟选叙事/关键词 ≠ 推荐时双显；手改骨架领域 vs 出包 | 已齐 |
| Q-03 | 运营帮助文档 | §2 易混 + 清单索引卡挂 Help（深皮/预设/能力/交叉样例路径） | 已齐 |
| Q-04 | QA agent 词表 | `_SYS` 诚实口径 + `_honesty_findings`：硬边界不得写成已支持；错域实体词 warn | 已齐 |
| Q-05 | domains.md / README | 能力组表与样例目录同步；链到 gap 清单 §9 | 已齐 |
| Q-06 | 域开题样例库 | S/P/C 库存断言（`test_sample_inventory_q06`；C-05～C-10 由挂载 P 覆盖） | 已齐 |
---

## 8. 硬边界（不是缺口，保持不接）

下列**不纳入**换皮全覆盖，继续 reject 或 out_of_mvp：

| 边界 | 说明 |
|------|------|
| 人脸 / 指纹 / 闸机硬件 | L3 |
| 真微信支付 / 支付宝对接 | L3；系统内余额+渠道密码可留（不对接商户 SDK） |
| 小程序 / iOS / Android 原生 | L3 |
| 物联网传感器 / 真门禁开锁 | L3 |
| GPS 轨迹考勤 / 社区矫正定位 | L3 |
| 协同过滤深度推荐 / 大数据作业 | L3 |
| 疾控/医保/银行直连 | 外部系统 |
| 智慧校园 N 合一 / 三主路径以上 | 现网 Path B 拒绝 |
| 硕博真实全流程业务系统 | 接题边界 |

系统内替代已在 §5（如 C-09 通行码、C-18 签章图、C-17 浅库存），不得用硬边界当借口推迟 §3～§5。

---

## 9. 数量总览（回写进度用）

| 落点 | ID 前缀 | 条数 | 已齐 | 部分有 | 待补 |
|------|---------|------|------|--------|------|
| 易混对 | M-* | 24 | 24 | 0 | 0 |
| 深皮 | S-* | 60 | 60 | 0 | 0 |
| 新预设 | P-* | 32 | 32 | 0 | 0 |
| 新能力 | C-* | 18 | 18 | 0 | 0 |
| 交叉加固 | X-* | 4 | 4 | 0 | 0 |
| 匹配 QA | Q-* | 6 | 6 | 0 | 0 |

实现时只改「状态」列与本表计数，不删行。若发现新题型，**追加 ID**，不替换既有行。
清单计数回写：2026-09-07（M=24 / S=60 / P=32）；此前：M-17～M-22、S-37/S-51 于 2026-08-12 追加；M-23 / P-32（CARRENT）已齐；S-75～S-81、M-24（食安≠点餐）于 2026-09 追加。组审计另计（见 §10）；P-01～P-08 于 2026-08-03 复审已齐；报修/工单、报名、交易、预约、内容组于 2026-08-12 收口。

---

## 10. 改哪里 / 回写

皮 **不止** 申请/跟进。完整分层（A 软货架 / B 同壳标签 / C 种子 / 跟进·交易·预约·内容·互动结构皮 / 话术 / 视觉轴 / 旁路）以 [`delivery-audit-rules.md`](./delivery-audit-rules.md) **§5.1** 为准，勿只改 `*_presets` 或单个 builder。

| 要补 | 位置（摘要） |
|------|----------|
| 域 / 关键词 / hint | `domains_catalog/*.py`；长尾 `match_recommend` |
| 软皮 A/B/C | `shop_retail_niches` / `kind_label_packs` / `domain_scene_seed` 等（见 domains 换皮纪律） |
| 结构皮（各族） | followup presets + `builders_archive`/`ticket`/`slot`/`content`；交易勿在 slot 写 niche 分支 |
| 话术 / 串味门禁 | `ticket_copy_text`、`domain_vocab` |
| 场景身份 / 视觉 | `scene_scan`、表面键 / 观感册 |
| 能力 | capabilities、基线 Store、gate |
| 状态列 | 本文对应行 + §9 计数 |

标已齐：过 [`delivery-audit-rules.md`](./delivery-audit-rules.md) 红灯；伤旧不得标。  
匹配：keywords 硬分流 + `match_recommend` 长尾，勿无限堆近义词。

### 易混时先问一句

| 客户原话 | 先问清 |
|----------|--------|
| 实习管理 | 交周报，还是投简历？ → INTERN / RECRUIT |
| 宿舍管理 | 报修，还是分床？ → DORM / BED |
| 实验室 | 准入、借器材，还是领试剂？ → LABSAFE / EQUIP / ASSET |
| 考勤 | 请假单，还是打卡？ → ATTEND / CHECKIN |

### 交付审计进度（借用/占用组）

> **组结论（2026-08-04）**：**已收口**。HANDOFF 组 A + 收口簇 `DOM-CINEMA` 共 **47 域**：H23（时间/下架/糊栏）+ 档案列契约（默认 preset 标签 = 物理列 ER）工厂侧齐，回归 `test_borrow_archive_label_align`。  
> 字段/ER/常见好做类问题可按毕设成品口径放心；抽检 bake 仅例行冒烟，非本轮已知洞。  
> **下一组（当时）**：报修 / 工单 → 已于 2026-08-12 收口，见下节。

| 批次 | 域 | 结论 | 日期 |
|------|-----|------|------|
| 已验 | LIBRARY / ASSET / EQUIP / BED / CHECKIN | 已齐 | 更早轮次 |
| P-01～P-08 | SEAL / FLEET / CERT / PROMO / FITOUT / ACAD / TRIP / EXPENSE | **复审已齐** | 2026-08-03 |
| C-13～C-15 | CARPOOL / TIMEBANK / CINEMA | **H23 已补**（含组内连带） | 2026-08-04 |
| H23 连带 | CHECKIN / FLEET / FITOUT / INSTRUMENT / BED / OA须知 | 查寝按 **end** 下架；糊栏分列/种子；SQL 须知跟 preset | 2026-08-04 |
| H23 非时间 | SEAL/CERT/PROMO/ACAD/TRIP/EXPENSE | 档案列契约跟 preset；SEAL 种子去糊合 | 2026-08-04 |
| H23 一致 | **47 域全组** | preset↔物理列 ER；BED `layout_note`≠CHECKIN `room_note`；VISITOR/CARPASS 脱离 GENERIC subtitle | 2026-08-04 |
| **收口** | 组 A + CINEMA | **已齐**（工厂侧） | 2026-08-04 |

**H23 / 列契约要点（收口备忘）**

| 域 / 范围 | 结论 |
|-----------|------|
| CINEMA | 厅/开场分栏、排×列、过开场下架；`price_yuan`→价格 |
| CARPOOL | 出发时间 + 地点备注；过出发下架 |
| SlotStore / INSTRUMENT | 过期时段不可约；型号规格列契约 |
| CHECKIN | 按 **end** 下架；`room_note` 房型说明 |
| BED | `layout_note` 布局说明（与查寝分列） |
| FLEET / FITOUT / OA 六域 | 列契约 + 种子/须知单概念 |
| CRM～PARCEL、学工、互选、访客/通行证、长尾、能力四域 | 档案列语义化；默认 schema↔ER |
| LIBRARY / EQUIP / ASSET / TIMEBANK 等 | 本轮无同级洞 |

### 交付审计进度（报修/工单组）

> **组结论（2026-08-12）**：**已收口**。`DOM-DORM` / `DOM-PROPERTY` / `DOM-IT`（含深皮 S-21～25）：审计黄灯已清；工厂侧可按工单主路径放心出包。  
> **下一组（当时）**：报名 → 已于同日收口，见下节。

| 批次 | 项 | 结论 | 日期 |
|------|-----|------|------|
| H20 | Lookup 单元列「容量」宿舍床位壳残留 | PROPERTY/IT 隐藏容量列；DORM 标「床位数」（`lookup_unit_capacity_label`） | 2026-08-12 |
| 种子 | 三域无 pending 工单 | 模板 + scene overlay 各补待审单；golden 对齐 | 2026-08-12 |
| 易混 | PROPERTY↔SALON、IT↔EVENT | `test_confusion_pairs` M-17a/b、M-18a/b | 2026-08-12 |
| 深皮样例 | S-21～25 工厂套话 | 改真实开题文体（实习/现场叙事） | 2026-08-12 |
| **收口** | DORM / PROPERTY / IT | **已齐**（工厂侧） | 2026-08-12 |

### 交付审计进度（报名组）

> **组结论（2026-08-12）**：**换皮/匹配已收口**。`DOM-ACTIVITY` / `DOM-LOST` / `DOM-COURSE` / `DOM-TOUR`（深皮 S-30～37、P-31）。  
> 功能库存与待补**不在本册**，见 [`opening-feature-delivery-map.md`](./opening-feature-delivery-map.md) §1.3。  
> **下一组（当时）**：交易 → 已于同日收口，见下节。

| 批次 | 项 | 结论 | 日期 |
|------|-----|------|------|
| H23 | TOUR 无报名截止；满员 stage 不跟 stock | 补 `apply_deadline_at` + schema 字段；`syncOccupyStageWithStock` 开放报名↔满员 | 2026-08-12 |
| H21 | TOUR「确认出团/完结」与占名额/回补穿帮 | 审=确认报名、return=取消报名；已出团/下架拦报名并同步 status | 2026-08-12 |
| H20 | TOUR 档案列落 GENERIC | `ARCHIVE_COLUMN_SPEC`→`planner`/`highlight_note`；ER 词表对齐 | 2026-08-12 |
| 易混 | ACTIVITY 领票↔CINEMA 选座 | `test_confusion_pairs` M-19a/b；Help 补一句 | 2026-08-12 |
| 深皮样例 | S-30～36 工厂套话；COURSE 无深皮 | 改文体；补 S-37 公选课选课 | 2026-08-12 |
| 身份档 | LOST 捐赠复用社区 profile | `_LOST_DONATE`（认领用途等）+ 种子对齐 | 2026-08-12 |
| **收口** | ACTIVITY / LOST / COURSE / TOUR | **已齐**（工厂侧） | 2026-08-12 |

### 交付审计进度（交易组）

> **组结论（2026-08-12）**：**已收口**。`DOM-SHOP` / `DOM-FOOD`（深皮 S-60～65）：pending 订单种子、行业货皮、易混与样例文体已清。  
> **下一组（当时）**：预约 → 已于同日收口，见下节。

| 批次 | 项 | 结论 | 日期 |
|------|-----|------|------|
| 种子 | 无 pending 订单 | SHOP/FOOD 模板 + scene overlay 各补待确认/待出餐单 | 2026-08-12 |
| 货皮 | 文印/鲜花/跑腿落「基础款」或二手键盘 | `shop_product_kind` 分 print/flowers/errand/points/campus/retail + 专用种子 | 2026-08-12 |
| 易混 | 跑腿↔驿站 | M-20a/b；Help 补一句 | 2026-08-12 |
| 深皮样例 | S-60～65 工厂套话 | 改真实开题文体 | 2026-08-12 |
| H21 | FOOD 确认按钮通用 | schema verbs「接单」+ OrdersAdmin `confirmVerb` | 2026-08-12 |
| **收口** | SHOP / FOOD | **已齐**（工厂侧）；允许开预约组 | 2026-08-12 |

### 交付审计进度（预约组）

> **组结论（2026-08-12）**：**已收口**。`DOM-MEETING` / `DOM-HOSPITAL` / `DOM-SALON` / `DOM-PARKING` / `DOM-HOTEL`（深皮 S-40～51）：行业种子、预约演示行、表单皮与易混已清。  
> **下一组（当时）**：内容 → 已于同日收口，见下节。

| 批次 | 项 | 结论 | 日期 |
|------|-----|------|------|
| 种子 | 窗口/探视/咨询等仍医生或剪发皮；无 reservation 行 | `reserve_scene_overlays` + 模板/既有 overlay 各补 confirmed 预约占坑 | 2026-08-12 |
| H20 | SlotBook/MyReservations 写死「就诊人」「偏好技师」 | schema `patientNameLabel`/`stylistLabel` 等驱动前端 | 2026-08-12 |
| 身份档 | window/visit 仍就诊卡 profile | `_HOSPITAL_WINDOW`/`_VISIT`/`_VACCINE`；er_zh 补 fee_yuan 等 | 2026-08-12 |
| 易混 | 充电车位↔通行证 | M-21a/b；Help 补一句 | 2026-08-12 |
| 深皮样例 | S-40～50 工厂套话 | 改真实开题文体 | 2026-08-12 |
| HOTEL | 邻域未加厚 | 预约+订单种子、民宿叠层、S-51、入住人表单皮 | 2026-08-12 |
| **收口** | MEETING / HOSPITAL / SALON / PARKING / HOTEL | **已齐**（工厂侧） | 2026-08-12 |

### 交付审计进度（内容组）

> **组结论（2026-08-12）**：**已收口**。`DOM-BLOG` / `DOM-FORUM` / `DOM-MEDIA` / `DOM-MUSIC`（深皮 S-70～74）：行业种子、表白墙版块、易混与样例文体已清。  
> **下一组**：按清单另开。

| 批次 | 项 | 结论 | 日期 |
|------|-----|------|------|
| 种子/场景 | 记者站/点播课/点歌台落商业错档 | `blog/media/music/forum_product_kind` + `content_scene_overlays`；扩展校园 hint | 2026-08-12 |
| 表白墙 | 版块仍学习交流 | `_FORUM_WALL`；社区档补 pending 回复 | 2026-08-12 |
| 易混 | 点播≠选课；表白墙≠院刊 | M-22a～d；Help 补一句 | 2026-08-12 |
| 深皮样例 | S-70～74 工厂套话 | 改真实开题文体 | 2026-08-12 |
| H01 | er_zh 缺 play_url 等 | 补 `cast_info`/`play_url`/`body_html`/`artist` | 2026-08-12 |
| **收口** | BLOG / FORUM / MEDIA / MUSIC | **已齐**（工厂侧） | 2026-08-12 |

防坑纪律（错域冒充、改开题、场景两套 hint、「我的」=全站目录等）见交付文红灯表；本文不再重复长章。
