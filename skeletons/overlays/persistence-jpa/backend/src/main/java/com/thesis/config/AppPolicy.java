package com.thesis.config;

/**
 * 表名、数量上限和功能开关。
 * <p>要改规则就改这里的常量。</p>
 */
public final class AppPolicy {

    private AppPolicy() {}

    // ---------- 相关表名 ----------
    /** 分类表 */
    public static final String ARCHIVE_CATEGORY_TABLE = "category";
    /** 业务主表 */
    public static final String ARCHIVE_ITEM_TABLE = "book";
    /** 标签表；空=未开 */
    public static final String ARCHIVE_TAG_TABLE = "";
    /** 条目与标签关联表；空=未开 */
    public static final String ARCHIVE_ITEM_TAG_TABLE = "";
    /** 购物车表；空=未开订单 */
    public static final String ORDER_CART_TABLE = "";
    /** 订单表 */
    public static final String ORDER_TABLE = "";
    /** 订单明细表 */
    public static final String ORDER_LINE_TABLE = "";
    /** 可预约时段表 */
    public static final String SLOT_TABLE = "";
    /** 预约记录表 */
    public static final String RESERVATION_TABLE = "";
    /** 楼栋/站点表 */
    public static final String LOOKUP_SITE_TABLE = "";
    /** 房间/单元表 */
    public static final String LOOKUP_UNIT_TABLE = "";
    /** 类型表 */
    public static final String LOOKUP_TYPE_TABLE = "";

    // ---------- 下拉列名 ----------
    /** 楼栋/站点列名 */
    public static final String LOOKUP_SITE_LABEL = "楼栋";
    /** 房间/单元列名 */
    public static final String LOOKUP_UNIT_LABEL = "房间";
    /** 容量列名；空=不显示 */
    public static final String LOOKUP_UNIT_CAPACITY_LABEL = "容量";
    /** 类型列名 */
    public static final String LOOKUP_TYPE_LABEL = "类型";

    // ---------- 数量与天数 ----------
    /** 库存预警件数 */
    public static final int STOCK_WARN_BELOW = 10;
    /** 消费一元送多少积分 */
    public static final int POINTS_EARN_PER_YUAN = 1;
    /** 开始前几小时内可免费取消；0=不限 */
    public static final int CANCEL_FREE_HOURS = 0;
    /** 最多改约几次；0=不限 */
    public static final int RESCHEDULE_MAX_TIMES = 0;
    /** 开始前多少分钟站内信提醒；0=关 */
    public static final int REMIND_AHEAD_MINUTES = 0;
    /** 爽约次数上限；0=不限 */
    public static final int NO_SHOW_LIMIT = 0;
    /** 签到迟到宽限（分钟） */
    public static final int LATE_GRACE_MINUTES = 15;
    /** 开诊前几分钟截止退号；0=不额外限制 */
    public static final int HOSPITAL_CANCEL_CUTOFF_MINUTES = 0;
    /** 同一就诊人每天限号；0=不限 */
    public static final int HOSPITAL_ID_LIMIT_PER_DAY = 0;
    /** 每天最多发帖数；0=不限 */
    public static final int FORUM_DAILY_POST_LIMIT = 0;
    /** 文库每天下载上限；0=不限 */
    public static final int DOCLIB_DAILY_DOWNLOAD_LIMIT = 0;
    /** 标精华时奖励作者多少积分；0=不奖 */
    public static final int ESSENCE_POINTS_REWARD = 0;
    /** 每天登录送多少积分 */
    public static final int POINTS_CHECK_IN_AMOUNT = 10;
    /** 举报处理时限（天）；0=不设 */
    public static final int REPORT_HANDLE_DAYS = 0;
    /** 车位每小时多少元；0=不计时费 */
    public static final int PARKING_HOURLY_YUAN = 0;
    /** 超时加收默认金额；0=未开 */
    public static final int PARKING_OVERTIME_YUAN = 0;
    /** 会议室最少约多久（分钟）；0=不限 */
    public static final int MEETING_MIN_DURATION_MINUTES = 0;
    /** 改约手续费默认金额；0=未开 */
    public static final int SALON_RESCHEDULE_FEE_YUAN = 0;
    /** 延迟退房加收默认金额；0=未开 */
    public static final int HOTEL_LATE_CHECKOUT_FEE_YUAN = 0;
    /** 里程超支加收默认金额；0=未开 */
    public static final int CARRENT_MILEAGE_OVER_FEE_YUAN = 0;
    /** 机时超时加收默认金额；0=未开 */
    public static final int INSTRUMENT_OVERTIME_YUAN = 0;
    /** 连续登错几次后暂时锁住 */
    public static final int AUTH_LOCK_MAX_ATTEMPTS = 5;
    /** 锁住多少分钟 */
    public static final int AUTH_LOCK_MINUTES = 15;
    /** 密码最多用多少天；0=不强制换 */
    public static final int AUTH_PASSWORD_MAX_DAYS = 0;
    /** 勾选记住登录后延长几天 */
    public static final int AUTH_REMEMBER_DAYS = 7;
    /** 密码最短位数 */
    public static final int AUTH_PASSWORD_MIN_LENGTH = 6;
    /** 多久没操作提示重新登录（分钟） */
    public static final int AUTH_SESSION_IDLE_MINUTES = 30;
    /** 同一账号最多同时在线几个 */
    public static final int AUTH_MAX_SESSIONS = 5;
    /** 注册要不要邀请码；1=要 */
    public static final int AUTH_REQUIRE_INVITE = 0;
    /** 注册后要不要激活；1=要 */
    public static final int AUTH_REQUIRE_EMAIL_ACTIVATE = 1;

    // ---------- 功能开关 ----------
    /** 删除只做标记，不直接清库 */
    public static final boolean ARCHIVE_SOFT_DELETE = false;
    /** 用户可以自己发布内容 */
    public static final boolean ARCHIVE_USER_PUBLISH = false;
    /** 用户发布先审再上架 */
    public static final boolean ARCHIVE_PUBLISH_REVIEW = false;
    /** 资料变更记录 */
    public static final boolean ARCHIVE_LOG_ENABLED = false;
    /** 多商家入驻 */
    public static final boolean SHOP_MARKETPLACE = false;
    /** 库存偏低时提醒 */
    public static final boolean STOCK_WARN_NOTIFY = false;
    /** 进出货流水 */
    public static final boolean STOCK_IO_ENABLED = false;
    /** 钱包余额 */
    public static final boolean WALLET_ENABLED = false;
    /** 积分 */
    public static final boolean POINTS_ENABLED = false;
    /** 积分可抵钱 */
    public static final boolean POINTS_PAY_ENABLED = false;
    /** 订单评价 */
    public static final boolean ORDER_REVIEW_ENABLED = false;
    /** 收藏 */
    public static final boolean FAVORITES_ENABLED = false;
    /** 物资核对 */
    public static final boolean MATERIAL_CHECK_ENABLED = false;
    /** 占用时段登记 */
    public static final boolean OCCUPY_SPAN_ENABLED = false;
    /** 在线选座 */
    public static final boolean SEAT_SELECT_ENABLED = false;
    /** 包裹上架 */
    public static final boolean PARCEL_SHELF_ENABLED = false;
    /** 领取凭证 */
    public static final boolean CLAIM_PROOF_ENABLED = false;
    /** 失物线索 */
    public static final boolean LOST_CLUE_ENABLED = false;
    /** 帖子禁言 */
    public static final boolean POST_MUTE_ENABLED = false;
    /** 内容举报 */
    public static final boolean CONTENT_REPORT_ENABLED = false;
    /** 发帖跟帖拦敏感词 */
    public static final boolean CONTENT_SENSITIVE_FILTER = false;
    /** 跟帖 @别人 时站内信提醒 */
    public static final boolean CONTENT_MENTION_NOTIFY = false;
    /** 订阅专栏/分类，有更新发站内信 */
    public static final boolean CONTENT_CATEGORY_FOLLOW = false;
    /** 博客新评论通知作者 */
    public static final boolean CONTENT_COMMENT_AUTHOR_NOTIFY = false;
    /** 博客友情链接 */
    public static final boolean CONTENT_FRIEND_LINKS = false;
    /** 播放进度和是否看完 */
    public static final boolean CONTENT_PLAY_PROGRESS = false;
    /** 选集分集 */
    public static final boolean CONTENT_MEDIA_EPISODE = false;
    /** 片单分享码（只读） */
    public static final boolean CONTENT_SHARE_CODE = false;
    public static final boolean CONTENT_FAVORITE_GROUP = false;
    /** 文库章节和版本 */
    public static final boolean CONTENT_DOCLIB_CHAPTER = false;
    /** 文库纠错与侵权投诉 */
    public static final boolean CONTENT_DOCLIB_FEEDBACK = false;
    /** 文库热门标签 */
    public static final boolean CONTENT_DOCLIB_TAG_CLOUD = false;
    /** 文库预览、权限、限额、审核、水印 */
    public static final boolean CONTENT_DOCLIB_DOWNLOAD_GATE = false;
    /** 下载扣积分/点券 */
    public static final boolean CONTENT_DOCLIB_POINTS_DOWNLOAD = false;
    /** 精华帖送积分 */
    public static final boolean CONTENT_ESSENCE_POINTS_REWARD = false;
    /** 每天登录送积分 */
    public static final boolean POINTS_CHECK_IN_ENABLED = false;
    /** 举报原因选项 */
    public static final boolean CONTENT_REPORT_REASON_DICT = false;
    /** 评论举报 */
    public static final boolean CONTENT_COMMENT_REPORT = false;
    /** 评论仅粉丝可见 */
    public static final boolean CONTENT_FOLLOWERS_ONLY_COMMENT = false;
    /** 投稿通过后站内信通知 */
    public static final boolean CONTENT_PUBLISH_APPROVE_NOTIFY = false;
    /** 私信只能找商家客服 */
    public static final boolean DM_SHOP_CS = false;
    /** 本地签章 */
    public static final boolean E_SIGN_ENABLED = false;
    /** 在线考试 */
    public static final boolean EXAM_ENABLED = false;
    /** 文档库 */
    public static final boolean DOCLIB_ENABLED = false;
    /** 问卷 */
    public static final boolean SURVEY_ENABLED = false;
    /** 投票 */
    public static final boolean VOTE_ENABLED = false;
    /** 时间银行 */
    public static final boolean TIMEBANK_ENABLED = false;
    /** 审核通过时兑时间币 */
    public static final boolean TIMEBANK_REDEEM_ON_APPROVE = false;
    /** 成绩分数 */
    public static final boolean GRADE_SCORES_ENABLED = false;
    /** 余额流水 */
    public static final boolean BALANCE_LEDGER_ENABLED = false;
    /** 审核通过时扣余额 */
    public static final boolean BALANCE_LEDGER_DEBIT_ON_APPROVE = false;
    /** 预约必须写备注 */
    public static final boolean SLOT_REQUIRE_REMARK = false;
    /** 预约要管理员确认 */
    public static final boolean SLOT_REQUIRE_CONFIRM = false;
    /** 办完后可以评价 */
    public static final boolean SLOT_ALLOW_RATING = false;
    /** 预约黑名单和申诉 */
    public static final boolean RESERVE_BLACKLIST_ENABLED = false;
    /** 号满了可以候补 */
    public static final boolean HOSPITAL_WAITLIST_ENABLED = false;
    /** 可维护多个就诊人 */
    public static final boolean PATIENT_PROFILE_ENABLED = false;
    /** 停车次卡 */
    public static final boolean PARKING_PASS_ENABLED = false;
    /** 散会后要上传纪要 */
    public static final boolean MEETING_MINUTES_REQUIRED = false;
    /** 订房须勾选入住须知 */
    public static final boolean HOTEL_NOTICE_REQUIRED = false;
    /** 约机时须勾选已培训 */
    public static final boolean INSTRUMENT_TRAINING_REQUIRED = false;
    /** 删除、驳回要再确认一次 */
    public static final boolean SENSITIVE_CONFIRM = false;
    /** 一级佣金 */
    public static final boolean COMMISSION_ENABLED = false;
}
