package com.thesis.service;

import com.thesis.capability.ArchiveStore;
import com.thesis.capability.CouponStore;
import com.thesis.capability.FavoriteStore;
import com.thesis.capability.LoyaltyStore;
import com.thesis.capability.OrderStore;
import com.thesis.capability.RecommendStore;
import com.thesis.capability.SlotStore;
import com.thesis.capability.TicketLookupStore;
import com.thesis.capability.TicketStore;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * AI 助手只读业务摘录：意图词 + {@code Store.enabled} 才调用现有 API。
 * 禁止另写 SQL / 下单改状态；未开能力自动跳过（其它域不是「没写死就废」）。
 */
public final class AiBizContext {

    private static final int LIMIT = 5;
    private static final Pattern QTY_DIGIT = Pattern.compile(
            "(\\d{1,4})\\s*(份|个|件|盒|袋|斤|瓶|箱|本|册|次)");
    private static final Pattern QTY_CN = Pattern.compile(
            "([一两二俩三四五六七八九十百]+)\\s*(份|个|件|盒|袋|斤|瓶|箱|本|册|次)");
    private static final Pattern BRACKET_MARK = Pattern.compile("【([^】]{1,32})】");
    private static final Pattern EN_STATUS = Pattern.compile(
            "(?i)状态\\s*(available|unavailable|pending_review|pending_pay|pending|shipped|paid)\\b");

    private AiBizContext() {}

    /**
     * @return 仅供模型上下文的业务摘录，禁止原样进用户气泡；无匹配或能力未开则 null
     */
    public static String buildExcerpt(String username, String question, String categoryHint) {
        return buildExcerpt(username, question, categoryHint, null);
    }

    /**
     * @param priorUserText 本会话上一轮实义用户问句（短追问无品名时拼回上文）
     */
    public static String buildExcerpt(
            String username, String question, String categoryHint, String priorUserText) {
        String q = question == null ? "" : question.trim();
        if (q.isBlank()) return null;
        // 「两份 / 这个还有吗 / 就买它」——剥完虚词无品名时，用上文实义问句查货架
        if (isSessionFollowUp(q) && priorUserText != null && !priorUserText.isBlank()) {
            q = priorUserText.trim() + " " + q;
        }

        String hint = categoryHint == null ? "" : categoryHint.trim();
        StringBuilder sb = new StringBuilder();
        try {
            // —— 货架 / 文库 ——
            // 意图词或「直接报商品名」都查货架；禁止「品类框有值就灌」——点 FAQ 热门会带分类
            if (wantCatalog(q)) {
                if (DoclibStore.enabled() && DoclibStore.ready()
                        && containsAny(q, "资料", "文件", "下载", "课件", "制度", "文库", "模板")) {
                    appendDoclib(sb);
                } else {
                    appendCatalog(sb, q, hint);
                }
            }
            // —— 交易 ——
            if (wantOrder(q) && OrderStore.enabled()) {
                appendCart(sb, username);
                appendOrders(sb, username);
            }
            // —— 借阅 / 报修 / 请假等办理票 ——
            if (wantTicket(q) && TicketStore.enabled()) {
                appendTicketTypes(sb);
                appendTickets(sb, username);
            }
            // —— 预约时段 ——
            if (wantReserve(q) && SlotStore.enabled()) {
                appendReservations(sb, username);
            }
            // —— 公告（基线常驻） ——
            if (wantNotice(q)) {
                appendNotices(sb);
            }
            // —— 规则推荐 / 收藏 ——
            if (wantRecommend(q)) {
                appendRecommend(sb, username);
            }
            if (wantFavorite(q) && FavoriteStore.enabled()) {
                appendFavorites(sb, username);
            }
            // —— 积分 / 券 ——
            if (wantLoyalty(q) && LoyaltyStore.anyEnabled()) {
                appendLoyalty(sb, username);
            }
            if (wantCoupon(q) && CouponStore.enabled()) {
                appendCoupons(sb, username);
            }
            // —— 考试 / 问卷 / 投票 ——
            if (wantExam(q) && ExamStore.enabled()) {
                appendExam(sb, username);
            }
            if (wantSurvey(q) && SurveyStore.enabled()) {
                appendSurvey(sb, username);
            }
            if (wantVote(q) && VoteStore.enabled()) {
                appendVote(sb, username);
            }
            // —— 选座 / 时间银行 / 电子签 ——
            if (wantSeat(q) && SeatStore.enabled()) {
                appendSeat(sb);
            }
            if (wantTimebank(q) && TimebankStore.enabled()) {
                appendTimebank(sb, username);
            }
            if (wantEsign(q) && ESignStore.enabled()) {
                appendEsign(sb, username);
            }
        } catch (Exception ignored) {
            // 域未绑表时静默，回落 FAQ
        }
        String out = sb.toString().trim();
        return out.isBlank() ? null : out;
    }

    private static boolean wantCatalog(String q) {
        // 问活动/公告且没有品名：走公告表，不要空货架盖成「没查到在售商品」
        if (wantNotice(q) && extractKeyword(q, List.of()).isBlank()) {
            return false;
        }
        // 常识/保存/挑选类走 FAQ，不抢货架摘录；「种什么/土壤」要拉货架，勿被「种植」误拦
        if (containsAny(q, "如何挑选", "怎么挑", "保存", "储存", "食用建议", "常识", "技巧")
                && !containsAny(q, "种什么", "土壤", "种子", "工具", "农具", "播种", "备耕")) {
            if (!containsAny(q, "有什么", "有哪些", "库存", "在架", "上架", "买什么", "有哪")) {
                return false;
            }
        }
        if (containsAny(q,
                "有什么", "有哪些", "库存", "分类", "商品", "图书", "菜品", "套餐", "面食", "饮品",
                "选购", "买", "借什么", "在馆", "资料", "文件", "下载", "课件", "制度", "热销", "配件",
                "水果", "蔬菜", "粮油", "粮食", "种子", "工具", "农具", "地膜",
                "种什么", "土壤", "播种", "备耕", "教材", "数码", "条目", "上架", "在架",
                "多少钱", "单价", "价格", "报价", "售价", "价钱", "价位", "花多少", "贵不贵", "怎么卖",
                "啥价", "啥价钱", "什么价", "多钱",
                "还有吗", "有货", "没货", "缺货", "卖完", "还剩", "余量", "几件", "多少件", "现货",
                "产地", "哪里产", "哪儿产", "产自", "采摘", "保质期", "过期", "简介", "须知",
                "产了什么", "产了啥", "盛产")) {
            return true;
        }
        // 「五常大米」「浇水壶」「小锄头」——用户直接报品名，无意图词也要查在架
        return looksLikeShelfProbe(q);
    }

    /** 裸品名/短查询：剥掉虚词后仍有实义字 */
    static boolean looksLikeShelfProbe(String q) {
        if (q == null || q.isBlank()) return false;
        if (containsAny(q, "你好", "您好", "在吗", "谢谢", "再见")) return false;
        String kw = extractKeyword(q, List.of());
        return kw.length() >= 2;
    }

    /**
     * 本轮短追问：无独立品名，须承接会话上文（数量、指代、续问价格库存等，不限「两份」）。
     */
    static boolean isSessionFollowUp(String q) {
        if (q == null || q.isBlank()) return false;
        String kw = extractKeyword(q, List.of());
        if (kw.length() >= 2) return false;
        return containsAny(q,
                "买", "要", "来", "份", "个", "件", "盒", "袋", "斤", "瓶", "箱", "本", "册",
                "这个", "那个", "这款", "那款", "它", "刚才", "上面", "前面", "同上",
                "还有吗", "有货吗", "多少钱", "贵不贵", "啥价", "下单", "加入",
                "就它", "就这个", "同款", "再来", "继续", "然后",
                "产地", "哪里", "哪儿", "产的", "采摘", "保质", "过期", "规格");
    }

    /** @deprecated 兼容旧名；请用 {@link #isSessionFollowUp} */
    static boolean isQtyFollowUp(String q) {
        return isSessionFollowUp(q);
    }

    /** 货架摘录已带条目时，勿再用「储存常识」类 FAQ 盖住价格库存 */
    static boolean hasCatalogItems(String bizExcerpt) {
        return bizExcerpt != null && bizExcerpt.contains("【条目】");
    }

    /** 用户气泡里出现了摘录标记、竖线货架行或英文状态码。 */
    static boolean looksLikeInternalDump(String text) {
        if (text == null || text.isBlank()) return false;
        if (text.indexOf('【') >= 0) return true;
        if (text.contains("｜规格 ") || text.contains("｜库存 ") || text.contains("｜单价 ")
                || text.contains("｜分类 ") || text.contains("｜状态 ")) {
            return true;
        }
        return EN_STATUS.matcher(text).find();
    }

    /** 出气泡前最后一闸：摘录原文改导购口吻，其余剥掉【】和英文状态。 */
    static String sanitizeUserReply(String answer, String excerpt) {
        if (answer == null || answer.isBlank()) return answer;
        if (looksLikeInternalDump(answer) && hasCatalogItems(excerpt)) {
            return toBuyerReply(excerpt);
        }
        return softenDump(answer);
    }

    static List<String> catalogSpecTokens(String excerpt) {
        List<String> out = new ArrayList<>();
        if (excerpt == null) return out;
        for (String t : catalogItemRawLines(excerpt)) {
            String spec = fieldAfter(t, "｜规格 ");
            if (!spec.isBlank()) out.add(spec);
        }
        return out;
    }

    /** 「5斤装」与摘录「5 斤装」算同一规格，禁止因此再贴一份货架。 */
    static boolean answerMentionsSpec(String answer, String spec) {
        if (answer == null || spec == null || spec.isBlank()) return false;
        String a = compactText(answer);
        String s = compactText(spec);
        return !s.isEmpty() && a.contains(s);
    }

    static String compactText(String t) {
        return t == null ? "" : t.replaceAll("[\\s　]+", "");
    }

    static String keepCatalogSpecs(String answer, String bizExcerpt) {
        if (answer == null || answer.isBlank() || bizExcerpt == null) return answer;
        // 只替换整段摘录照抄；禁止把货架清单追加到已确认规格的人话后面
        if (looksLikeInternalDump(answer) && hasCatalogItems(bizExcerpt)) {
            return toBuyerReply(bizExcerpt);
        }
        return answer;
    }

    /** 导购口吻：规格/库存/价格；不含【条目】和英文状态。 */
    static String toBuyerReply(String excerpt) {
        List<String> lines = buyerCatalogLines(excerpt);
        if (lines.isEmpty()) {
            return softenDump(excerpt);
        }
        StringBuilder sb = new StringBuilder();
        sb.append("有这些在售：\n");
        for (String l : lines) {
            sb.append("- ").append(l).append('\n');
        }
        if (lines.size() > 1) {
            sb.append("请问要哪一种？");
        }
        return sb.toString().trim();
    }

    static String softenDump(String excerpt) {
        if (excerpt == null) return "";
        String t = excerpt.replaceAll("【[^】]{0,32}】(空|暂无)[\\n]?", "");
        t = BRACKET_MARK.matcher(t).replaceAll("$1：");
        t = t.replace("状态 available", "在售")
                .replace("状态 unavailable", "已下架")
                .replace("状态 pending_review", "待审核")
                .replace("状态 pending_pay", "待付款")
                .replace("状态 pending", "待处理")
                .replace("状态 shipped", "已发货")
                .replace("状态 paid", "已付款");
        t = EN_STATUS.matcher(t).replaceAll(mr -> zhStatus(mr.group(1)));
        return t.replaceAll("\\n{3,}", "\n\n").trim();
    }

    private static String zhStatus(String raw) {
        if (raw == null) return "";
        String s = raw.trim().toLowerCase(Locale.ROOT);
        return switch (s) {
            case "available" -> "在售";
            case "unavailable" -> "已下架";
            case "pending_review" -> "待审核";
            case "pending_pay" -> "待付款";
            case "pending" -> "待处理";
            case "shipped" -> "已发货";
            case "paid" -> "已付款";
            default -> "";
        };
    }

    private static List<String> catalogItemRawLines(String excerpt) {
        List<String> out = new ArrayList<>();
        if (excerpt == null) return out;
        int mark = excerpt.indexOf("【条目】");
        if (mark < 0) return out;
        String items = excerpt.substring(mark);
        int next = items.indexOf("\n【", 1);
        if (next > 0) items = items.substring(0, next);
        for (String raw : items.split("\n")) {
            String t = raw.trim();
            if (t.startsWith("- ")) out.add(t);
        }
        return out;
    }

    private static List<String> buyerCatalogLines(String excerpt) {
        List<String> out = new ArrayList<>();
        String stockKey = "｜" + ArchiveStore.stockLabel() + " ";
        for (String t : catalogItemRawLines(excerpt)) {
            t = t.substring(2).trim();
            String titlePart = t;
            int firstBar = t.indexOf("｜");
            if (firstBar >= 0) titlePart = t.substring(0, firstBar).trim();
            String spec = fieldAfter(t, "｜规格 ");
            if (!spec.isBlank()) {
                String wrapped = "（" + spec + "）";
                if (titlePart.contains(wrapped)) {
                    titlePart = titlePart.replace(wrapped, "").trim();
                }
            }
            String stock = fieldAfter(t, stockKey);
            if (stock.isBlank()) stock = fieldAfter(t, "｜库存 ");
            String price = fieldAfter(t, "｜单价 ");
            String status = fieldAfter(t, "｜状态 ");
            StringBuilder line = new StringBuilder(titlePart);
            if (!spec.isBlank()) line.append("，规格 ").append(spec);
            if (!stock.isBlank()) line.append("，库存 ").append(stock);
            if (!price.isBlank()) {
                line.append("，").append(price);
                if (!price.contains("元")) line.append(" 元");
            }
            if (!status.isBlank() && !"available".equalsIgnoreCase(status)) {
                if ("unavailable".equalsIgnoreCase(status)) line.append("（已下架）");
                else if ("pending_review".equalsIgnoreCase(status)) line.append("（待审核）");
            }
            for (String part : t.split("｜")) {
                String p = part.trim();
                if (p.isBlank() || p.equals(titlePart)) continue;
                if (p.startsWith("规格 ") || p.startsWith("分类 ") || p.startsWith("状态 ")
                        || p.startsWith("单价 ") || p.startsWith("库存 ")
                        || p.startsWith(ArchiveStore.stockLabel() + " ")) {
                    continue;
                }
                line.append("，").append(p);
            }
            if (!titlePart.isBlank()) out.add(line.toString());
        }
        return out;
    }

    private static String fieldAfter(String line, String key) {
        int i = line.indexOf(key);
        if (i < 0) return "";
        int from = i + key.length();
        int bar = line.indexOf("｜", from);
        return (bar < 0 ? line.substring(from) : line.substring(from, bar)).trim();
    }

    private static boolean wantOrder(String q) {
        return containsAny(q,
                "订单", "物流", "发货", "收货", "购物车", "我买了", "下单了", "待支付", "退款",
                "我的订单", "查订单", "买过", "待发货", "已发货", "付款", "支付了", "购物车里",
                "运单", "快递", "到哪了");
    }

    private static boolean wantTicket(String q) {
        return containsAny(q,
                "报修", "工单", "进度", "借阅", "我的借", "逾期", "续借", "归还", "请假", "销假", "审批", "假条");
    }

    private static boolean wantReserve(String q) {
        return containsAny(q, "预约", "我的预约", "时段", "订场", "车位", "会议室");
    }

    private static boolean wantNotice(String q) {
        return containsAny(q, "公告", "通知", "须知", "最新消息", "活动", "促销", "优惠活动");
    }

    private static boolean wantRecommend(String q) {
        return containsAny(q, "猜你喜欢", "推荐", "相关推荐");
    }

    private static boolean wantFavorite(String q) {
        return containsAny(q, "收藏", "我的收藏");
    }

    private static boolean wantLoyalty(String q) {
        return containsAny(q, "积分", "余额", "钱包", "会员等级", "我的积分");
    }

    private static boolean wantCoupon(String q) {
        return containsAny(q, "优惠券", "代金券", "我的券", "领券");
    }

    private static boolean wantExam(String q) {
        return containsAny(q, "考试", "试卷", "答题", "成绩", "错题", "我的考试");
    }

    private static boolean wantSurvey(String q) {
        return containsAny(q, "问卷", "调研", "填写问卷");
    }

    private static boolean wantVote(String q) {
        return containsAny(q, "投票", "选举", "评选");
    }

    private static boolean wantSeat(String q) {
        return containsAny(q, "选座", "场次", "影票", "座位");
    }

    private static boolean wantTimebank(String q) {
        return containsAny(q, "时间银行", "志愿时", "服务时长");
    }

    private static boolean wantEsign(String q) {
        return containsAny(q, "电子签", "签章", "签署", "我的签署");
    }

    private static boolean containsAny(String q, String... keys) {
        String s = q.toLowerCase(Locale.ROOT);
        for (String k : keys) {
            if (k != null && !k.isBlank() && s.contains(k.toLowerCase(Locale.ROOT))) return true;
        }
        return false;
    }

    private static void appendCatalog(StringBuilder sb, String question, String categoryHint) {
        List<Map<String, Object>> cats;
        try {
            cats = ArchiveStore.listCategories();
        } catch (Exception e) {
            return;
        }
        if (cats == null || cats.isEmpty()) return;

        List<String> names = new ArrayList<>();
        for (Map<String, Object> c : cats) {
            String n = str(c.get("name"));
            if (!n.isBlank()) names.add(n);
        }

        Long catId = resolveCategoryId(cats, categoryHint, question);
        // 先用在架品名反查问句（浇水壶啥价钱 → 浇水壶），勿先撞虚词表把品名剥残
        String mentioned = findMentionedTitle(question, catId);
        if (mentioned.isBlank() && catId != null) {
            mentioned = findMentionedTitle(question, null);
        }
        String kw = !mentioned.isBlank() ? mentioned : extractKeyword(question, names);
        List<Map<String, Object>> list = new ArrayList<>();
        // 问句已点名在架分类（水果/蔬菜）时按该类导购；勿因「地块」把果蔬问句改去种子+工具
        boolean namedLiveCat = false;
        if (question != null) {
            for (String n : names) {
                if (!n.isBlank() && question.contains(n)) {
                    namedLiveCat = true;
                    break;
                }
            }
        }
        if (!namedLiveCat && containsAny(question, "种什么", "土壤", "播种", "育苗", "备耕", "种子")) {
            appendPageItems(list, kw, findCategoryIdByName(cats, "种子"));
            appendPageItems(list, kw, findCategoryIdByName(cats, "工具"));
        }
        if (list.isEmpty()) {
            appendCatalogByKeyword(list, kw, catId);
        }
        // 反过来问字段值：绥化产了什么 / 5斤装多少钱 —— 问句里出现公开列的值即命中
        if (list.isEmpty()) {
            appendCatalogByPublicValue(list, question, catId);
        }
        if (list.isEmpty() && catId != null) {
            appendCatalogByPublicValue(list, question, null);
        }
        // 无在架条目时不写空货架摘录，避免无 Key 时顶掉 FAQ
        if (list.isEmpty()) {
            return;
        }
        int qty = extractQty(question);
        sb.append("【分类】").append(String.join("、", names)).append('\n');
        if (qty > 1) {
            sb.append("【询价数量】").append(qty).append('\n');
        }
        sb.append("【条目】\n");
        int n = 0;
        for (Map<String, Object> it : list) {
            if (n++ >= LIMIT * 2) break;
            Double unit = moneyNum(it);
            String spec = ArchiveStore.productSpecText(it);
            sb.append("- ")
                    .append(ArchiveStore.lineTitleWithSpec(it));
            if (!spec.isBlank()) {
                sb.append("｜规格 ").append(spec);
            }
            sb.append("｜分类 ").append(str(it.get("categoryName")))
                    .append("｜").append(ArchiveStore.stockLabel()).append(' ').append(str(it.get("stock")))
                    .append("｜状态 ").append(str(it.get("status")));
            if (unit != null) {
                sb.append("｜单价 ").append(formatMoney(unit));
                if (qty > 1) {
                    sb.append("｜").append(qty).append("×单价≈").append(formatMoney(unit * qty));
                }
            }
            appendPublicAttrs(sb, it);
            sb.append('\n');
        }
    }

    private static String[][] publicAttrPairs() {
        return new String[][] {
                {"region", "产地"},
                {"harvestOn", "采摘"},
                {"summary", "简介"},
                {"expireOn", "保质"},
                {"batchNo", "批次"},
                {"holdingLoc", "存放"},
                {"campusZone", "校区"},
                {"shelfNo", "货位"},
                {"publisher", "出版社"},
                {"callNo", "索书号"},
                {"conditionGrade", "成色"},
                {"spicyLevel", "辣度"},
                {"buyNotice", "须知"},
                {"sellerNote", "说明"},
                {"weightUnit", "计量"},
                {"itemKind", "品类"},
        };
    }

    /** 货架公开列进摘录；敏感列不进。空值跳过。 */
    private static void appendPublicAttrs(StringBuilder sb, Map<String, Object> it) {
        if (it == null) return;
        for (String[] a : publicAttrPairs()) {
            String v = str(it.get(a[0])).trim();
            if (v.isBlank() || "0".equals(v) || "null".equalsIgnoreCase(v)) continue;
            sb.append("｜").append(a[1]).append(' ').append(v);
        }
    }

    /**
     * 问句里是否点了在架商品名：用货架标题反查，最长命中优先。
     * 比虚词表减法稳——口语怎么问都不靠再加「啥价钱」。
     */
    static String findMentionedTitle(String question, Long catId) {
        if (question == null || question.isBlank()) return "";
        String q = question.trim();
        Map<String, Object> page;
        try {
            page = ArchiveStore.pageItems(null, catId, null, false, 1, 80, true);
        } catch (Exception e) {
            try {
                page = ArchiveStore.pageItems(null, catId, 1, 80);
            } catch (Exception e2) {
                return "";
            }
        }
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> rows = page == null ? null : (List<Map<String, Object>>) page.get("list");
        if (rows == null || rows.isEmpty()) return "";
        String best = "";
        for (Map<String, Object> it : rows) {
            String title = str(it.get("title")).trim();
            if (title.length() < 2) continue;
            if (q.contains(title) && title.length() > best.length()) {
                best = title;
            }
        }
        return best;
    }

    /** 整词搜不到时按空格拆片段再搜（虚词剥离兜底）。 */
    private static void appendCatalogByKeyword(List<Map<String, Object>> out, String kw, Long catId) {
        appendPageItems(out, kw, catId);
        if (!out.isEmpty() || kw == null || kw.isBlank() || !kw.contains(" ")) return;
        for (String part : kw.split("\\s+")) {
            if (part.length() < 2) continue;
            appendPageItems(out, part, catId);
            if (!out.isEmpty()) return;
        }
    }

    /** 问句带了某条货的公开字段值（产地/规格/分类名等）则纳入摘录。 */
    private static void appendCatalogByPublicValue(
            List<Map<String, Object>> out, String question, Long catId) {
        if (out == null || question == null || question.isBlank()) return;
        Map<String, Object> page;
        try {
            page = ArchiveStore.pageItems(null, catId, null, false, 1, 80, true);
        } catch (Exception e) {
            try {
                page = ArchiveStore.pageItems(null, catId, 1, 80);
            } catch (Exception e2) {
                return;
            }
        }
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> rows = page == null ? null : (List<Map<String, Object>>) page.get("list");
        if (rows == null) return;
        for (Map<String, Object> it : rows) {
            if (!questionMentionsPublicValue(question, it)) continue;
            out.add(it);
            if (out.size() >= LIMIT * 2) return;
        }
    }

    static boolean questionMentionsPublicValue(String question, Map<String, Object> item) {
        if (item == null) return false;
        String q = compactText(question);
        if (q.length() < 2) return false;
        if (compactContains(q, str(item.get("title")))) return true;
        if (compactContains(q, ArchiveStore.productSpecText(item))) return true;
        if (compactContains(q, str(item.get("categoryName")))) return true;
        for (String[] a : publicAttrPairs()) {
            if (compactContains(q, str(item.get(a[0])))) return true;
        }
        return false;
    }

    private static boolean compactContains(String compactQ, String raw) {
        String v = compactText(raw);
        return v.length() >= 2 && compactQ.contains(v);
    }

    private static void appendPageItems(List<Map<String, Object>> out, String kw, Long catId) {
        Map<String, Object> page;
        try {
            page = ArchiveStore.pageItems(kw, catId, null, false, 1, LIMIT, true);
        } catch (Exception e) {
            try {
                page = ArchiveStore.pageItems(kw, catId, 1, LIMIT);
            } catch (Exception e2) {
                return;
            }
        }
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> list = page == null ? null : (List<Map<String, Object>>) page.get("list");
        if (list == null || list.isEmpty()) return;
        for (Map<String, Object> it : list) {
            out.add(it);
        }
    }

    private static Long findCategoryIdByName(List<Map<String, Object>> cats, String name) {
        if (name == null || name.isBlank()) return null;
        for (Map<String, Object> c : cats) {
            if (name.equals(str(c.get("name")))) {
                Object id = c.get("id");
                if (id instanceof Number num) return num.longValue();
            }
        }
        return null;
    }

    private static Long resolveCategoryId(List<Map<String, Object>> cats, String hint, String question) {
        String probe = (hint == null ? "" : hint) + " " + (question == null ? "" : question);
        for (Map<String, Object> c : cats) {
            String n = str(c.get("name"));
            if (!n.isBlank() && probe.contains(n)) {
                Object id = c.get("id");
                if (id instanceof Number num) return num.longValue();
            }
        }
        // 场景软映射：不问死某一个土名，落到本站已有分类
        if (containsAny(probe, "农具", "地膜", "锄", "浇水", "修枝", "工具")) {
            Long id = findCategoryIdByName(cats, "工具");
            if (id != null) return id;
        }
        if (containsAny(probe, "种什么", "种子", "播种", "育苗", "土壤")) {
            Long id = findCategoryIdByName(cats, "种子");
            if (id != null) return id;
        }
        if (containsAny(probe, "粮食", "大米", "黄豆", "粮油")) {
            Long id = findCategoryIdByName(cats, "粮食");
            if (id == null) id = findCategoryIdByName(cats, "粮油");
            if (id != null) return id;
        }
        return null;
    }

    private static String extractKeyword(String question, List<String> catNames) {
        if (question == null || question.isBlank()) return "";
        String q = question.trim();
        for (String n : catNames) {
            if (n != null && q.contains(n)) q = q.replace(n, " ");
        }
        q = QTY_DIGIT.matcher(q).replaceAll(" ");
        q = QTY_CN.matcher(q).replaceAll(" ");
        // 长词优先：否则「啥价钱」先剥「啥价」会剩「浇水壶钱」，货架 LIKE 对不上
        List<String> noise = new ArrayList<>(List.of(
                "有什么", "有哪些", "推荐", "库存", "分类", "商品", "图书", "怎么", "如何", "一下",
                "查询", "看看", "介绍", "选购", "买", "借", "的",
                "我想", "我要", "需要", "花多少钱", "多少钱", "啥价钱", "什么价钱", "什么价",
                "单价", "价格", "报价", "售价", "价钱", "价位", "多钱",
                "贵不贵", "怎么卖", "啥价", "一共", "总共", "大概", "左右", "请问", "麻烦",
                "还有吗", "有货吗", "有货", "没货", "缺货", "卖完了", "卖完", "还剩", "余量",
                "几件", "多少件", "现货", "库存吗", "库存",
                "这个", "那个", "这款", "那款", "它", "刚才", "上面", "前面", "同上",
                "就它", "就这个", "同款", "再来", "继续", "然后", "下单", "加入",
                "有没有", "最新消息", "优惠活动", "公告", "通知", "须知", "活动", "促销",
                "哪里产的", "哪儿产的", "什么地方", "产地在哪", "哪里产", "哪儿产",
                "产了什么", "产了啥", "出产什么", "盛产", "产了",
                "产自", "产地", "产的", "哪里", "哪儿", "采摘日期", "采摘时间", "采摘",
                "保质期", "过期日", "过期", "简介", "须知"));
        noise.sort((a, b) -> Integer.compare(b.length(), a.length()));
        for (String n : noise) {
            q = q.replace(n, " ");
        }
        q = q.replaceAll("[\\s，,。？?！!、]+", " ").trim();
        // 丢掉单字残渣（钱/吗/呢），只保留 ≥2 字的品名片段
        StringBuilder kept = new StringBuilder();
        for (String part : q.split("\\s+")) {
            if (part.length() < 2) continue;
            if (kept.length() > 0) kept.append(' ');
            kept.append(part);
        }
        q = kept.toString().trim();
        if (q.length() < 2) return "";
        return q.length() > 32 ? q.substring(0, 32) : q;
    }

    /** 问句里的采购数量；识别不到则按 1 */
    static int extractQty(String question) {
        if (question == null || question.isBlank()) return 1;
        Matcher md = QTY_DIGIT.matcher(question);
        if (md.find()) {
            try {
                int n = Integer.parseInt(md.group(1));
                if (n >= 1 && n <= 9999) return n;
            } catch (NumberFormatException ignored) {
            }
        }
        Matcher mc = QTY_CN.matcher(question);
        if (mc.find()) {
            int n = cnNumeral(mc.group(1));
            if (n >= 1 && n <= 9999) return n;
        }
        return 1;
    }

    private static int cnNumeral(String raw) {
        if (raw == null || raw.isBlank()) return 0;
        String s = raw.trim();
        return switch (s) {
            case "一", "壹" -> 1;
            case "二", "两", "俩", "贰" -> 2;
            case "三", "叁" -> 3;
            case "四", "肆" -> 4;
            case "五", "伍" -> 5;
            case "六", "陆" -> 6;
            case "七", "柒" -> 7;
            case "八", "捌" -> 8;
            case "九", "玖" -> 9;
            case "十", "拾" -> 10;
            case "百" -> 100;
            default -> 0;
        };
    }

    private static Double moneyNum(Map<String, Object> it) {
        if (it == null) return null;
        for (String k : List.of("priceYuan", "listPriceYuan", "author")) {
            Double v = toMoney(it.get(k));
            if (v != null) return v;
        }
        return null;
    }

    private static Double toMoney(Object raw) {
        if (raw == null) return null;
        if (raw instanceof Number n) {
            double d = n.doubleValue();
            return d >= 0 && Double.isFinite(d) ? d : null;
        }
        String s = String.valueOf(raw).trim().replace("¥", "").replace("元", "").replace(",", "");
        if (s.isBlank()) return null;
        try {
            double d = Double.parseDouble(s);
            return d >= 0 && Double.isFinite(d) ? d : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private static String formatMoney(double v) {
        if (Math.abs(v - Math.rint(v)) < 1e-9) {
            return String.valueOf((long) Math.rint(v));
        }
        return String.format(Locale.ROOT, "%.2f", v);
    }

    private static void appendCart(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        List<Map<String, Object>> cart = OrderStore.listCart(username);
        sb.append("【购物车】");
        if (cart == null || cart.isEmpty()) {
            sb.append("空\n");
            return;
        }
        sb.append('\n');
        int n = 0;
        for (Map<String, Object> row : cart) {
            if (n++ >= LIMIT) break;
            sb.append("- ")
                    .append(str(row.get("title")))
                    .append(" × ").append(str(row.get("qty")))
                    .append("｜小计 ").append(str(row.get("lineYuan")))
                    .append('\n');
        }
    }

    private static void appendOrders(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        Map<String, Object> page = OrderStore.pageOrders(username, null, 1, LIMIT);
        appendNamedList(sb, "【我的订单】", page, row ->
                "- #" + str(row.get("id"))
                        + "｜状态 " + str(row.get("status"))
                        + "｜金额 " + str(row.get("totalYuan")));
    }

    private static void appendTicketTypes(StringBuilder sb) {
        try {
            List<Map<String, Object>> types = TicketLookupStore.listTypes();
            if (types == null || types.isEmpty()) return;
            List<String> names = new ArrayList<>();
            for (Map<String, Object> t : types) {
                String n = str(t.get("name"));
                if (!n.isBlank()) names.add(n);
            }
            if (!names.isEmpty()) sb.append("【业务类型】").append(String.join("、", names)).append('\n');
        } catch (Exception ignored) {
        }
    }

    private static void appendTickets(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        Map<String, Object> page = TicketStore.page(username, null, 1, LIMIT);
        appendNamedList(sb, "【我的办理】", page, row ->
                "- #" + str(row.get("id"))
                        + " " + str(row.get("title"))
                        + "｜状态 " + str(row.get("status")));
    }

    private static void appendReservations(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        Map<String, Object> page = SlotStore.pageReservations(username, null, 1, LIMIT);
        appendNamedList(sb, "【我的预约】", page, row ->
                "- #" + str(row.get("id"))
                        + "｜状态 " + str(row.get("status"))
                        + "｜" + str(row.get("startAt")) + "~" + str(row.get("endAt")));
    }

    private static void appendNotices(StringBuilder sb) {
        Map<String, Object> page = NoticeStore.page(1, LIMIT, true);
        appendNamedList(sb, "【公告】", page, row ->
                "- " + str(row.get("title")));
    }

    private static void appendRecommend(StringBuilder sb, String username) {
        Map<String, Object> rec = RecommendStore.recommend(username, LIMIT);
        if (rec == null) return;
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> list = (List<Map<String, Object>>) rec.get("list");
        sb.append("【推荐】模式 ").append(str(rec.get("mode")));
        if (list == null || list.isEmpty()) {
            sb.append("｜暂无\n");
            return;
        }
        sb.append('\n');
        for (Map<String, Object> it : list) {
            sb.append("- ")
                    .append(str(it.get("title")))
                    .append('\n');
        }
    }

    private static void appendFavorites(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        Map<String, Object> page = FavoriteStore.page(username, 1, LIMIT);
        appendNamedList(sb, "【我的收藏】", page, row ->
                "- " + str(row.get("title")));
    }

    private static void appendLoyalty(StringBuilder sb, String username) {
        Map<String, Object> acc = LoyaltyStore.getAccount(username);
        if (acc == null) return;
        sb.append("【账户】");
        if (LoyaltyStore.isPointsEnabled()) sb.append("积分 ").append(str(acc.get("points"))).append(' ');
        if (LoyaltyStore.isWalletEnabled()) sb.append("余额 ").append(str(acc.get("balanceYuan"))).append(' ');
        String tier = str(acc.get("memberTierLabel"));
        if (tier.isBlank()) tier = str(acc.get("memberTier"));
        if (!tier.isBlank()) sb.append("会员 ").append(tier).append(' ');
        sb.append('\n');
        if (username != null && !username.isBlank() && LoyaltyStore.isPointsEnabled()) {
            try {
                List<Map<String, Object>> ledger = LoyaltyStore.listLedger(username, LIMIT);
                if (ledger != null && !ledger.isEmpty()) {
                    sb.append("【积分流水】\n");
                    for (Map<String, Object> row : ledger) {
                        sb.append("- ").append(str(row.get("remark")))
                                .append("｜").append(str(row.get("delta")))
                                .append('\n');
                    }
                }
            } catch (Exception ignored) {
            }
        }
    }

    private static void appendCoupons(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        Map<String, Object> page = CouponStore.pageMine(username, null, 1, LIMIT);
        appendNamedList(sb, "【我的优惠券】", page, row ->
                "- " + str(row.get("label"))
                        + "｜" + str(row.get("code"))
                        + "｜状态 " + str(row.get("status")));
    }

    private static void appendExam(StringBuilder sb, String username) {
        try {
            List<Map<String, Object>> papers = ExamStore.listPublishedPapers();
            sb.append("【可考试卷】");
            if (papers == null || papers.isEmpty()) {
                sb.append("暂无\n");
            } else {
                sb.append('\n');
                int n = 0;
                for (Map<String, Object> p : papers) {
                    if (n++ >= LIMIT) break;
                    sb.append("- ").append(str(p.get("title"))).append('\n');
                }
            }
        } catch (Exception ignored) {
        }
        if (username != null && !username.isBlank()) {
            try {
                Map<String, Object> page = ExamStore.pageMyAttempts(username, 1, LIMIT);
                appendNamedList(sb, "【我的答题】", page, row ->
                        "- " + str(row.get("paperTitle"))
                                + "｜分数 " + str(row.get("score")));
            } catch (Exception ignored) {
            }
        }
    }

    private static void appendSurvey(StringBuilder sb, String username) {
        try {
            List<Map<String, Object>> forms = SurveyStore.listOpenForms(
                    username == null ? "" : username);
            sb.append("【开放问卷】");
            if (forms == null || forms.isEmpty()) {
                sb.append("暂无\n");
            } else {
                sb.append('\n');
                int n = 0;
                for (Map<String, Object> f : forms) {
                    if (n++ >= LIMIT) break;
                    sb.append("- ").append(str(f.get("title"))).append('\n');
                }
            }
        } catch (Exception ignored) {
        }
        if (username != null && !username.isBlank()) {
            try {
                Map<String, Object> page = SurveyStore.pageMine(username, 1, LIMIT);
                appendNamedList(sb, "【我的问卷】", page, row ->
                        "- " + str(row.get("formTitle")) + "｜" + str(row.get("status")));
            } catch (Exception ignored) {
            }
        }
    }

    private static void appendVote(StringBuilder sb, String username) {
        try {
            List<Map<String, Object>> camps = VoteStore.listOpenCampaigns();
            sb.append("【开放投票】");
            if (camps == null || camps.isEmpty()) {
                sb.append("暂无\n");
            } else {
                sb.append('\n');
                int n = 0;
                for (Map<String, Object> c : camps) {
                    if (n++ >= LIMIT) break;
                    sb.append("- ").append(str(c.get("title"))).append('\n');
                }
            }
        } catch (Exception ignored) {
        }
        if (username != null && !username.isBlank()) {
            try {
                Map<String, Object> page = VoteStore.pageMine(username, 1, LIMIT);
                appendNamedList(sb, "【我的投票】", page, row ->
                        "- " + str(row.get("campaignTitle")));
            } catch (Exception ignored) {
            }
        }
    }

    private static void appendSeat(StringBuilder sb) {
        try {
            List<Map<String, Object>> shows = SeatStore.listOpenShows();
            sb.append("【开放场次】");
            if (shows == null || shows.isEmpty()) {
                sb.append("暂无\n");
                return;
            }
            sb.append('\n');
            int n = 0;
            for (Map<String, Object> s : shows) {
                if (n++ >= LIMIT) break;
                sb.append("- ").append(str(s.get("title"))).append('\n');
            }
        } catch (Exception ignored) {
        }
    }

    private static void appendTimebank(StringBuilder sb, String username) {
        try {
            List<Map<String, Object>> services = TimebankStore.listOpenServices();
            sb.append("【开放服务】");
            if (services == null || services.isEmpty()) {
                sb.append("暂无\n");
            } else {
                sb.append('\n');
                int n = 0;
                for (Map<String, Object> s : services) {
                    if (n++ >= LIMIT) break;
                    sb.append("- ").append(str(s.get("title"))).append('\n');
                }
            }
        } catch (Exception ignored) {
        }
        if (username != null && !username.isBlank()) {
            try {
                Map<String, Object> page = TimebankStore.pageLedgerMine(username, 1, LIMIT);
                appendNamedList(sb, "【我的时长流水】", page, row ->
                        "- " + str(row.get("remark")) + "｜" + str(row.get("delta")));
            } catch (Exception ignored) {
            }
        }
    }

    private static void appendEsign(StringBuilder sb, String username) {
        if (username == null || username.isBlank()) return;
        try {
            Map<String, Object> page = ESignStore.pageMine(username, 1, LIMIT);
            appendNamedList(sb, "【我的签署】", page, row ->
                    "- " + str(row.get("title")) + "｜状态 " + str(row.get("status")));
        } catch (Exception ignored) {
        }
    }

    private static void appendDoclib(StringBuilder sb) {
        List<Map<String, Object>> items = DoclibStore.listOpenItems(false);
        sb.append("【文库资料】");
        if (items == null || items.isEmpty()) {
            sb.append("暂无开放条目\n");
            return;
        }
        sb.append('\n');
        int n = 0;
        for (Map<String, Object> it : items) {
            if (n++ >= LIMIT) break;
            sb.append("- ")
                    .append(str(it.get("title")))
                    .append("｜权限 ").append(str(it.get("accessLevel")))
                    .append('\n');
        }
    }

    private interface LineFn {
        String line(Map<String, Object> row);
    }

    private static void appendNamedList(
            StringBuilder sb, String title, Map<String, Object> page, LineFn fn) {
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> list = page == null ? null : (List<Map<String, Object>>) page.get("list");
        sb.append(title);
        if (list == null || list.isEmpty()) {
            sb.append("暂无\n");
            return;
        }
        sb.append('\n');
        int n = 0;
        for (Map<String, Object> row : list) {
            if (n++ >= LIMIT) break;
            sb.append(fn.line(row)).append('\n');
        }
    }

    private static String str(Object o) {
        return o == null ? "" : String.valueOf(o).trim();
    }
}
