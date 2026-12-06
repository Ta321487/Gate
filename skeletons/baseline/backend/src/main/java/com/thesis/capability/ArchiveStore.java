package com.thesis.capability;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.thesis.config.DomainResourceJson;
import com.thesis.config.JdbcSupport;
import com.thesis.service.UserStore;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.jdbc.support.KeyHolder;

import java.math.BigDecimal;
import java.sql.PreparedStatement;
import java.sql.Statement;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 能力 archive：分类 + 业务对象 CRUD / 检索 / 库存字段。
 * 默认表名兼容 LIBRARY（category / book）；其它领域可 bind 换表。
 */
public final class ArchiveStore {

    private static String CAT = "category";
    private static String ITEM = "book";
    /** 逻辑键 author/isbn 对应的物理列（见 domain-archive-columns.json） */
    private static String COL_AUTHOR = "author";
    private static String COL_ISBN = "isbn";
    private static Boolean hasStartAt;
    private static Boolean hasEndAt;
    private static Boolean hasApplyDeadline;
    private static Boolean hasMutexCode;
    private static Boolean hasDeletedAt;
    private static Boolean hasCheckinCode;
    private static Boolean hasOwnerUsername;
    private static Boolean hasGalleryJson;
    private static Boolean hasEquipmentJson;
    static boolean softDeleteEnabled = false;
    static boolean userPublishEnabled = false;
    /** 开启「先审后发」：用户发布为 pending_review，通过后才进公开目录。 */
    static boolean publishReviewEnabled = false;
    /** 论坛每日发帖上限；0 表示不限制（草稿不计入）。 */
    static int forumDailyPostLimit = 0;
    private static boolean galleryEnabled = false;
    private static boolean detailAttrsEnabled = false;
    private static List<String> detailAttrKeys = List.of();
    private static Map<String, String> detailAttrTypes = Map.of();
    private static Boolean hasDetailJson;
    private static boolean roomEquipmentEnabled = false;

    static boolean flashPriceEnabled = false;
    private static Boolean hasPromoPrice;

    static boolean productSpecEnabled = false;
    private static Boolean hasDedicatedSpecNote;

    static boolean stockWarnNotify = false;
    static int stockWarnBelow = 10;

    public static void configureFlashPrice(boolean enabled) {
        flashPriceEnabled = enabled;
        hasPromoPrice = null;
        if (flashPriceEnabled) {
            ensurePromoColumns();
        }
    }

    public static void configureStockWarn(boolean notify, int below) {
        ArchiveCfgOps.configureStockWarn(notify, below);
    }

    public static boolean flashPriceEnabled() {
        return flashPriceEnabled;
    }

    private static void ensurePromoColumns() {
        if (ITEM == null || ITEM.isBlank()) return;
        for (String col : new String[] {"promo_price", "promo_start", "promo_end"}) {
            try {
                db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `" + col + "` "
                        + ("promo_price".equals(col) ? "DECIMAL(10,2) NULL" : "DATETIME NULL"));
            } catch (Exception ignored) {
            }
        }
        hasPromoPrice = hasItemColumn("promo_price");
    }

    private static boolean hasPromoPrice() {
        if (!flashPriceEnabled) return false;
        if (hasPromoPrice == null) hasPromoPrice = hasItemColumn("promo_price");
        return Boolean.TRUE.equals(hasPromoPrice);
    }

    public static void configureProductSpec(boolean enabled) {
        productSpecEnabled = enabled;
        hasDedicatedSpecNote = null;
        if (productSpecEnabled) {
            ensureDedicatedSpecNoteColumn();
        }
    }

    public static boolean productSpecEnabled() {
        return productSpecEnabled;
    }

    /** isbn 物理列已是 spec_note（如 FOOD）时不另开列；SHOP 货号场景才补 spec_note。 */
    private static void ensureDedicatedSpecNoteColumn() {
        if (ITEM == null || ITEM.isBlank()) return;
        if ("spec_note".equalsIgnoreCase(isbnColumn())) return;
        try {
            db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `spec_note` VARCHAR(128) DEFAULT ''");
        } catch (Exception ignored) {
        }
        hasDedicatedSpecNote = hasItemColumn("spec_note");
    }

    static boolean usesDedicatedSpecNote() {
        if (!productSpecEnabled) return false;
        if ("spec_note".equalsIgnoreCase(isbnColumn())) return false;
        if (hasDedicatedSpecNote == null) hasDedicatedSpecNote = hasItemColumn("spec_note");
        return Boolean.TRUE.equals(hasDedicatedSpecNote);
    }

    /** 规格文案：专用列或 isbn（FOOD/农产规格）。 */
    public static String productSpecText(Map<String, Object> item) {
        return ArchivePriceOps.productSpecText(item);
    }

    /** 下单明细标题快照：有规格则追加「（规格）」。 */
    public static String lineTitleWithSpec(Map<String, Object> item) {
        return ArchivePriceOps.lineTitleWithSpec(item);
    }

    private static double parseMoney(Object raw) {
        return ArchivePriceOps.parseMoney(raw);
    }

    private static double parseMoneySoft(Object raw) {
        return ArchivePriceOps.parseMoneySoft(raw);
    }

    /** 列表价（原价）：author / priceYuan。浏览用软解析（author 可能是书名作者）。 */
    public static double listUnitPrice(Map<String, Object> item) {
        return ArchivePriceOps.listUnitPrice(item, false);
    }

    /** 窗内活动价，否则原价。未挂 flash_price 时等同 listUnitPrice。下单路径严格校验。 */
    public static double effectiveUnitPrice(Map<String, Object> item) {
        return ArchivePriceOps.effectiveUnitPrice(item);
    }

    public static boolean isPromoActive(Map<String, Object> item) {
        return ArchivePriceOps.isPromoActive(item);
    }


    static boolean shopMarketplaceEnabled = false;
    private static String TAG = "";
    private static String ITEM_TAG = "";
    private static String ITEM_CAT = "";
    static boolean multiCategoryEnabled = false;
    static Boolean hasDimensionCol = null;
    private static String itemTagFk = "post_id";
    /** 库存/名额等展示用列名，供不足提示复用 */
    static String STOCK_LABEL = "库存";

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private ArchiveStore() {}

    public static void configureStockLabel(String label) {
        ArchiveCfgOps.configureStockLabel(label);
    }

    public static String stockLabel() {
        return ArchivePriceOps.stockLabel();
    }

    public static String stockShortage(int remain) {
        return ArchivePriceOps.stockShortage(remain);
    }

    public static String stockShortageNeed(int need) {
        return ArchivePriceOps.stockShortageNeed(need);
    }

    public static String stockShortageTitled(String title, int remain) {
        return ArchivePriceOps.stockShortageTitled(title, remain);
    }

    /** 单据文案见 domain-ticket-copy.json；无单据域也会有 stockLabel */
    private static void loadStockLabelFromResource() {
        Map<String, Object> root = DomainResourceJson.loadObjectMap("domain-ticket-copy.json");
        String lab = DomainResourceJson.str(root, "stockLabel", "");
        if (!lab.isBlank()) STOCK_LABEL = lab;
    }

    /** 换表（新领域薄落地时调用一次） */
    public static void bind(String categoryTable, String itemTable) {
        if (categoryTable != null && !categoryTable.isBlank()) CAT = categoryTable.trim();
        if (itemTable != null && !itemTable.isBlank()) ITEM = itemTable.trim();
        hasStartAt = null;
        hasEndAt = null;
        hasApplyDeadline = null;
        hasMutexCode = null;
        hasDeletedAt = null;
        hasCheckinCode = null;
        hasOwnerUsername = null;
        hasGalleryJson = null;
        hasEquipmentJson = null;
        TAG = "";
        ITEM_TAG = "";
        ITEM_CAT = "";
        hasDimensionCol = null;
        COL_AUTHOR = "author";
        COL_ISBN = "isbn";
        loadStockLabelFromResource();
        loadColumnMapFromResource();
    }

    private static void loadColumnMapFromResource() {
        Map<String, Object> root = DomainResourceJson.loadObjectMap("domain-archive-columns.json");
        COL_AUTHOR = DomainResourceJson.str(root, "authorColumn", "author");
        COL_ISBN = DomainResourceJson.str(root, "isbnColumn", "isbn");
    }

    /** 物理列名（SQL）；API JSON 仍用逻辑键 author / isbn */
    public static String authorColumn() {
        return COL_AUTHOR == null || COL_AUTHOR.isBlank() ? "author" : COL_AUTHOR;
    }

    public static String isbnColumn() {
        return COL_ISBN == null || COL_ISBN.isBlank() ? "isbn" : COL_ISBN;
    }

    public static void configureGallery(boolean enabled) {
        galleryEnabled = enabled;
        if (enabled) ensureGalleryColumn();
    }

    public static void configureDetailAttrs(boolean enabled, String keysCsv) {
        detailAttrsEnabled = enabled;
        Map<String, String> types = new LinkedHashMap<>();
        detailAttrKeys = parseDetailKeys(keysCsv, types);
        detailAttrTypes = Map.copyOf(types);
        if (detailAttrsEnabled && !detailAttrKeys.isEmpty()) {
            ensureDetailAttrColumns();
        }
    }

    public static boolean galleryEnabled() {
        return galleryEnabled;
    }

    public static void configureRoomEquipment(boolean enabled) {
        roomEquipmentEnabled = enabled;
    }

    public static boolean roomEquipmentEnabled() {
        return roomEquipmentEnabled;
    }

    public static void configureSoftDelete(boolean enabled) {
        ArchiveCfgOps.configureSoftDelete(enabled);
        if (enabled) ensureSoftDeleteColumn();
    }

    public static boolean softDeleteEnabled() {
        return softDeleteEnabled;
    }

    public static void configureUserPublish(boolean enabled) {
        ArchiveCfgOps.configureUserPublish(enabled);
    }

    public static boolean userPublishEnabled() {
        return userPublishEnabled;
    }

    public static void configurePublishReview(boolean enabled) {
        ArchiveCfgOps.configurePublishReview(enabled);
    }

    public static boolean publishReviewEnabled() {
        return publishReviewEnabled;
    }

    private static boolean essencePointsRewardOn = false;
    private static int essencePointsRewardAmount = 0;
    private static boolean publishApproveNotifyOn = false;

    /** 精华奖分 / 投稿审过通知。 */
    public static void configureContentIslands(
            boolean essenceReward, int essenceAmount, boolean publishApproveNotify) {
        essencePointsRewardOn = essenceReward;
        essencePointsRewardAmount = Math.max(0, essenceAmount);
        publishApproveNotifyOn = publishApproveNotify;
    }

    public static void configureForumDailyPostLimit(int limit) {
        ArchiveCfgOps.configureForumDailyPostLimit(limit);
    }

    /** 锁定帖禁止跟帖/申请。 */
    public static void assertNotLocked(Map<String, Object> item) {
        if (item == null) return;
        if (toInt(item.get("locked")) > 0) {
            throw new IllegalStateException("该帖已锁定，暂时不能回复");
        }
    }

    public static void configureShopMarketplace(boolean enabled) {
        ArchiveCfgOps.configureShopMarketplace(enabled);
    }

    public static boolean shopMarketplaceEnabled() {
        return shopMarketplaceEnabled;
    }

    /** L1 标签：FORUM 的 tag + post_tag */
    public static void bindTags(String tagTable, String itemTagTable) {
        TAG = tagTable == null ? "" : tagTable.trim();
        ITEM_TAG = itemTagTable == null ? "" : itemTagTable.trim();
        if (!ITEM_TAG.isBlank()) {
            itemTagFk = ITEM_TAG.contains("post") ? "post_id" : "item_id";
        }
    }

    public static boolean tagsEnabled() {
        return TAG != null && !TAG.isBlank() && ITEM_TAG != null && !ITEM_TAG.isBlank();
    }

    /** 多维分类：商品-分类关联表（如 product_category） */
    public static void bindItemCategories(String table) {
        ITEM_CAT = table == null ? "" : table.trim();
    }

    public static void configureMultiCategory(boolean enabled) {
        ArchiveCfgOps.configureMultiCategory(enabled);
    }

    public static boolean multiCategoryEnabled() {
        return multiCategoryEnabled;
    }

    private static boolean multiCategoryActive() {
        return multiCategoryEnabled && ITEM_CAT != null && !ITEM_CAT.isBlank();
    }

    /**
     * 市面多维筛：同维 OR、跨维 AND；无维列或单 id 时按勾选 OR/单点。
     * 禁止对每个 id 一律 AND EXISTS（勾「减脂+哑铃」会空列表）。
     */
    private static void appendMultiCategoryFilter(
            StringBuilder where, List<Object> args, List<Long> rawIds) {
        List<Long> cids = new ArrayList<>();
        for (Long cid : rawIds) {
            if (cid != null && cid > 0) cids.add(cid);
        }
        if (cids.isEmpty()) return;

        Map<String, List<Long>> byDim = new LinkedHashMap<>();
        if (hasDimensionColumn() && cids.size() > 1) {
            String ph = String.join(",", Collections.nCopies(cids.size(), "?"));
            List<Map<String, Object>> rows = db().query(
                    "SELECT id, IFNULL(dimension,'') AS dimension FROM " + CAT
                            + " WHERE id IN (" + ph + ")",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("id", rs.getLong("id"));
                        String d = rs.getString("dimension");
                        m.put("dimension", d == null ? "" : d.trim());
                        return m;
                    },
                    cids.toArray());
            Map<Long, String> dimOf = new HashMap<>();
            for (Map<String, Object> row : rows) {
                dimOf.put(toLong(row.get("id")), String.valueOf(row.get("dimension")));
            }
            for (Long cid : cids) {
                byDim.computeIfAbsent(dimOf.getOrDefault(cid, ""), k -> new ArrayList<>()).add(cid);
            }
        } else {
            byDim.put("", cids);
        }

        for (List<Long> group : byDim.values()) {
            if (group == null || group.isEmpty()) continue;
            if (group.size() == 1) {
                where.append(" AND EXISTS (SELECT 1 FROM ").append(ITEM_CAT)
                        .append(" ic WHERE ic.item_id=").append(ITEM)
                        .append(".id AND ic.category_id=?)");
                args.add(group.get(0));
            } else {
                String inPh = String.join(",", Collections.nCopies(group.size(), "?"));
                where.append(" AND EXISTS (SELECT 1 FROM ").append(ITEM_CAT)
                        .append(" ic WHERE ic.item_id=").append(ITEM)
                        .append(".id AND ic.category_id IN (").append(inPh).append("))");
                args.addAll(group);
            }
        }
    }

    public static boolean hasDimensionColumn() {
        if (hasDimensionCol == null) hasDimensionCol = hasCategoryColumn("dimension");
        return hasDimensionCol;
    }

    public static String categoryTable() {
        return CAT;
    }

    public static String itemTable() {
        return ITEM;
    }

    private static JdbcTemplate db() {
        return JdbcSupport.jdbc();
    }

    private static String fmt(Object o) {
        if (o == null) return null;
        if (o instanceof Timestamp ts) return ts.toLocalDateTime().format(FMT);
        if (o instanceof LocalDateTime ldt) return ldt.format(FMT);
        String s = String.valueOf(o);
        return (s.isBlank() || "null".equals(s)) ? null : s;
    }

    private static long toLong(Object o) {
        if (o == null) return 0L;
        if (o instanceof Number n) return n.longValue();
        return Long.parseLong(String.valueOf(o));
    }

    private static int toInt(Object o) {
        if (o == null) return 0;
        if (o instanceof Number n) return n.intValue();
        if (o instanceof Boolean b) return b ? 1 : 0;
        String s = String.valueOf(o).trim();
        if ("true".equalsIgnoreCase(s) || "yes".equalsIgnoreCase(s) || "on".equalsIgnoreCase(s)) return 1;
        if ("false".equalsIgnoreCase(s) || "no".equalsIgnoreCase(s) || "off".equalsIgnoreCase(s) || s.isBlank()) return 0;
        return Integer.parseInt(s);
    }

    public static long addCategory(String name) {
        return addCategory(name, null);
    }

    public static long addCategory(String name, String dimension) {
        String n = name == null ? "" : name.trim();
        if (n.isBlank()) throw new IllegalArgumentException("分类名不能为空");
        Integer dup = db().queryForObject("SELECT COUNT(*) FROM " + CAT + " WHERE name=?", Integer.class, n);
        if (dup != null && dup > 0) throw new IllegalStateException("分类名已存在");
        String dim = dimension == null ? "" : dimension.trim();
        boolean withDim = multiCategoryActive() && hasDimensionColumn() && !dim.isBlank();
        KeyHolder kh = new GeneratedKeyHolder();
        db().update(con -> {
            PreparedStatement ps = con.prepareStatement(
                    withDim
                            ? "INSERT INTO " + CAT + " (name, dimension) VALUES (?,?)"
                            : "INSERT INTO " + CAT + " (name) VALUES (?)",
                    Statement.RETURN_GENERATED_KEYS);
            ps.setString(1, n);
            if (withDim) ps.setString(2, dim);
            return ps;
        }, kh);
        Number key = kh.getKey();
        return key == null ? 0L : key.longValue();
    }

    public static Map<String, Object> createCategory(String name) {
        return createCategory(name, null, null);
    }

    public static Map<String, Object> createCategory(String name, String dimension) {
        return createCategory(name, dimension, null);
    }

    public static Map<String, Object> createCategory(String name, String dimension, Boolean requiredPick) {
        long id = addCategory(name, dimension);
        applyRequiredPick(id, requiredPick);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", id);
        m.put("name", name.trim());
        m.put("bookCount", 0);
        m.put("itemCount", 0);
        String dim = dimension == null ? "" : dimension.trim();
        if (multiCategoryActive() && hasDimensionColumn() && !dim.isBlank()) {
            m.put("dimension", dim);
        }
        if (hasRequiredPickCategories()) {
            m.put("requiredPick", Boolean.TRUE.equals(requiredPick));
        }
        return m;
    }

    public static Map<String, Object> updateCategory(long id, String name) {
        return updateCategory(id, name, null, null);
    }

    public static Map<String, Object> updateCategory(long id, String name, String dimension) {
        return updateCategory(id, name, dimension, null);
    }

    public static Map<String, Object> updateCategory(long id, String name, String dimension, Boolean requiredPick) {
        return updateCategory(id, name, dimension, requiredPick, null);
    }

    public static Map<String, Object> updateCategory(
            long id, String name, String dimension, Boolean requiredPick, String sectionNotice) {
        Integer exists = db().queryForObject("SELECT COUNT(*) FROM " + CAT + " WHERE id=?", Integer.class, id);
        if (exists == null || exists == 0) throw new IllegalArgumentException("分类不存在");
        String n = name == null ? "" : name.trim();
        if (n.isBlank()) throw new IllegalArgumentException("分类名不能为空");
        Integer dup = db().queryForObject(
                "SELECT COUNT(*) FROM " + CAT + " WHERE name=? AND id<>?", Integer.class, n, id);
        if (dup != null && dup > 0) throw new IllegalStateException("分类名已存在");
        String dim = dimension == null ? "" : dimension.trim();
        if (multiCategoryActive() && hasDimensionColumn() && !dim.isBlank()) {
            db().update("UPDATE " + CAT + " SET name=?, dimension=? WHERE id=?", n, dim, id);
        } else {
            db().update("UPDATE " + CAT + " SET name=? WHERE id=?", n, id);
        }
        applyRequiredPick(id, requiredPick);
        if (sectionNotice != null && hasCategoryColumn("section_notice")) {
            String notice = sectionNotice.trim();
            if (notice.length() > 512) notice = notice.substring(0, 512);
            db().update("UPDATE " + CAT + " SET section_notice=? WHERE id=?", notice, id);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", id);
        m.put("name", n);
        if (multiCategoryActive() && hasDimensionColumn() && !dim.isBlank()) {
            m.put("dimension", dim);
        }
        if (hasRequiredPickCategories() && requiredPick != null) {
            m.put("requiredPick", requiredPick);
        }
        if (hasCategoryColumn("section_notice")) {
            try {
                String sn = db().queryForObject(
                        "SELECT section_notice FROM " + CAT + " WHERE id=?", String.class, id);
                m.put("sectionNotice", sn == null ? "" : sn);
            } catch (Exception ignored) {
            }
        }
        return m;
    }

    public static void deleteCategory(long id) {
        Integer exists = db().queryForObject("SELECT COUNT(*) FROM " + CAT + " WHERE id=?", Integer.class, id);
        if (exists == null || exists == 0) throw new IllegalArgumentException("分类不存在");
        Integer used;
        if (multiCategoryActive()) {
            used = db().queryForObject(
                    "SELECT COUNT(*) FROM " + ITEM_CAT + " WHERE category_id=?", Integer.class, id);
        } else {
            used = db().queryForObject(
                    softDeleteEnabled && hasDeletedAt()
                            ? "SELECT COUNT(*) FROM " + ITEM + " WHERE category_id=? AND deleted_at IS NULL"
                            : "SELECT COUNT(*) FROM " + ITEM + " WHERE category_id=?",
                    Integer.class, id);
        }
        if (used != null && used > 0) {
            throw new IllegalStateException("该分类下仍有 " + used + " 条记录，无法删除");
        }
        db().update("DELETE FROM " + CAT + " WHERE id=?", id);
    }

    public static boolean hasRequiredPickCategories() {
        return hasCategoryColumn("required_pick");
    }

    public static List<Long> listRequiredCategoryIds() {
        if (!hasRequiredPickCategories()) return List.of();
        try {
            return db().query("SELECT id FROM " + CAT + " WHERE required_pick=1", (rs, i) -> rs.getLong("id"));
        } catch (Exception e) {
            return List.of();
        }
    }

    private static void applyRequiredPick(long id, Boolean requiredPick) {
        if (requiredPick == null || !hasRequiredPickCategories() || id <= 0) return;
        db().update("UPDATE " + CAT + " SET required_pick=? WHERE id=?", requiredPick ? 1 : 0, id);
    }

    public static List<Map<String, Object>> listCategories() {
        String cntSql;
        if (multiCategoryActive()) {
            cntSql = softDeleteEnabled && hasDeletedAt()
                    ? "(SELECT COUNT(DISTINCT ic.item_id) FROM " + ITEM_CAT + " ic JOIN " + ITEM
                            + " b ON b.id=ic.item_id WHERE ic.category_id=c.id AND b.deleted_at IS NULL)"
                    : "(SELECT COUNT(DISTINCT ic.item_id) FROM " + ITEM_CAT
                            + " ic WHERE ic.category_id=c.id)";
        } else {
            cntSql = softDeleteEnabled && hasDeletedAt()
                    ? "(SELECT COUNT(*) FROM " + ITEM + " b WHERE b.category_id=c.id AND b.deleted_at IS NULL)"
                    : "(SELECT COUNT(*) FROM " + ITEM + " b WHERE b.category_id=c.id)";
        }
        String dimSel = multiCategoryActive() && hasDimensionColumn() ? ", c.dimension" : "";
        String pickSel = hasRequiredPickCategories() ? ", c.required_pick" : "";
        String noticeSel = hasCategoryColumn("section_notice") ? ", c.section_notice" : "";
        return db().query(
                "SELECT c.id, c.name" + dimSel + pickSel + noticeSel + ", " + cntSql + " AS item_count "
                        + "FROM " + CAT + " c ORDER BY c.id",
                (rs, i) -> {
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("id", rs.getLong("id"));
                    row.put("name", rs.getString("name"));
                    if (multiCategoryActive() && hasDimensionColumn()) {
                        try {
                            row.put("dimension", rs.getString("dimension"));
                        } catch (Exception ignored) {
                        }
                    }
                    if (hasRequiredPickCategories()) {
                        try {
                            row.put("requiredPick", rs.getInt("required_pick") > 0);
                        } catch (Exception ignored) {
                        }
                    }
                    if (hasCategoryColumn("section_notice")) {
                        try {
                            String sn = rs.getString("section_notice");
                            row.put("sectionNotice", sn == null ? "" : sn);
                        } catch (Exception ignored) {
                        }
                    }
                    long cnt = rs.getLong("item_count");
                    row.put("bookCount", cnt);
                    row.put("itemCount", cnt);
                    return row;
                });
    }

    public static Map<String, Object> addItem(String title, String author, String isbn, long categoryId, int stock, String coverUrl) {
        return addItem(title, author, isbn, categoryId, stock, coverUrl, null);
    }

    public static Map<String, Object> addItem(
            String title, String author, String isbn, long categoryId, int stock, String coverUrl, Map<String, Object> extra) {
        String status = stock > 0 ? "available" : "unavailable";
        KeyHolder kh = new GeneratedKeyHolder();
        db().update(con -> {
            PreparedStatement ps = con.prepareStatement(
                    "INSERT INTO " + ITEM + " (title," + authorColumn() + "," + isbnColumn()
                            + ",category_id,stock,status,cover_url) VALUES (?,?,?,?,?,?,?)",
                    Statement.RETURN_GENERATED_KEYS);
            ps.setString(1, title);
            ps.setString(2, author);
            ps.setString(3, isbn);
            ps.setLong(4, categoryId);
            ps.setInt(5, stock);
            ps.setString(6, status);
            ps.setString(7, coverUrl == null ? "" : coverUrl);
            return ps;
        }, kh);
        Number key = kh.getKey();
        long id = key == null ? 0L : key.longValue();
        if (extra != null && id > 0) {
            updateItem(id, extra);
        }
        Map<String, Object> visible = getItem(id);
        if (visible != null) return visible;
        // 待审 / 草稿：公开 getItem 隐藏，创建后仍要回给作者
        if (publishReviewEnabled || (extra != null && "draft".equals(str(extra.get("status"))))) {
            return getItemAdmin(id);
        }
        return null;
    }

    /**
     * 门户用户发布档案：默认即时上架；开启「先审后发」时 status=pending_review。
     * owner_username 固定登录名（「我的」归属）。
     * author 可填业务字段（如联系人）；未传则仍用登录名。
     * stock 可填余座等；未传或非法则 1。
     * 正文走 isbn 逻辑键（论坛 richtext 可为 HTML）；站长下架走 soft-delete。
     */
    public static Map<String, Object> addUserPost(String username, String title, String body, long categoryId) {
        return addUserPost(username, title, body, categoryId, null, null, false);
    }

    public static Map<String, Object> addUserPost(
            String username,
            String title,
            String body,
            long categoryId,
            String authorOpt,
            Integer stockOpt) {
        return addUserPost(username, title, body, categoryId, authorOpt, stockOpt, false);
    }

    public static Map<String, Object> saveUserDraft(
            String username, String title, String body, long categoryId) {
        return addUserPost(username, title, body, categoryId, null, null, true);
    }

    /** 更新本人草稿（自动保存 / 再存草稿）。 */
    public static Map<String, Object> updateUserDraft(
            long id, String username, String title, String body, long categoryId) {
        if (!userPublishEnabled) {
            throw new IllegalStateException("当前领域未开放用户发帖");
        }
        String uid = username == null ? "" : username.trim();
        if (uid.isBlank()) throw new IllegalArgumentException("未登录");
        Map<String, Object> raw = getItemRaw(id);
        if (raw == null) throw new IllegalArgumentException("草稿不存在");
        if (!"draft".equals(str(raw.get("status")).trim())) {
            throw new IllegalStateException("仅草稿可更新");
        }
        String owner = str(raw.get("ownerUsername"));
        if (owner.isBlank()) owner = str(raw.get("author"));
        if (!uid.equals(owner)) throw new IllegalStateException("无权修改该草稿");
        String t = title == null ? "" : title.trim();
        if (t.isBlank()) throw new IllegalArgumentException("标题不能为空");
        String content = body == null ? "" : body;
        com.thesis.service.SensitiveWordGate.assertClean(t);
        com.thesis.service.SensitiveWordGate.assertClean(content);
        Map<String, Object> patch = new LinkedHashMap<>();
        patch.put("title", t);
        patch.put("isbn", content);
        if (categoryId > 0) patch.put("categoryId", categoryId);
        return updateItem(id, patch);
    }

    public static Map<String, Object> addUserPost(
            String username,
            String title,
            String body,
            long categoryId,
            String authorOpt,
            Integer stockOpt,
            boolean asDraft) {
        if (!userPublishEnabled) {
            throw new IllegalStateException("当前领域未开放用户发帖");
        }
        String uid = username == null ? "" : username.trim();
        if (uid.isBlank()) throw new IllegalArgumentException("未登录");
        com.thesis.service.UserStore.assertNotPostMuted(uid);
        String t = title == null ? "" : title.trim();
        if (t.isBlank()) throw new IllegalArgumentException("标题不能为空");
        String content = body == null ? "" : body;
        com.thesis.service.SensitiveWordGate.assertClean(t);
        com.thesis.service.SensitiveWordGate.assertClean(content);
        if (!asDraft) {
            assertForumDailyPostLimit(uid);
        }
        long cat = categoryId > 0 ? categoryId : 1L;
        String author = authorOpt == null ? "" : authorOpt.trim();
        if (author.isBlank()) author = uid;
        if (author.length() > 100) author = author.substring(0, 100);
        int stock = 1;
        if (stockOpt != null && stockOpt > 0) {
            stock = Math.min(99, stockOpt);
        }
        Map<String, Object> extra = new LinkedHashMap<>();
        extra.put("ownerUsername", uid);
        if (asDraft) {
            extra.put("status", "draft");
        } else if (publishReviewEnabled) {
            extra.put("status", "pending_review");
        }
        Map<String, Object> item = addItem(t, author, content, cat, stock, "", extra);
        if (item != null) return item;
        if (asDraft) {
            Map<String, Object> mine = pageMine(uid, 1, 1, "draft");
            Object list = mine.get("list");
            if (list instanceof List<?> rows && !rows.isEmpty() && rows.get(0) instanceof Map<?, ?> row) {
                @SuppressWarnings("unchecked")
                Map<String, Object> cast = (Map<String, Object>) row;
                return cast;
            }
        }
        return null;
    }

    private static void assertForumDailyPostLimit(String uid) {
        if (forumDailyPostLimit <= 0 || uid == null || uid.isBlank()) return;
        String ownerCol = hasOwnerUsername() ? "owner_username" : authorColumn();
        Integer n = db().queryForObject(
                "SELECT COUNT(*) FROM " + ITEM + " WHERE " + ownerCol
                        + "=? AND DATE(created_at)=CURDATE() AND IFNULL(status,'')<>'draft'",
                Integer.class,
                uid);
        if (n != null && n >= forumDailyPostLimit) {
            throw new IllegalStateException("今天发帖已达上限");
        }
    }

    /** 草稿发布：pending_review（审后可见）或 available。 */
    public static Map<String, Object> publishDraft(long id, String username) {
        if (!userPublishEnabled) {
            throw new IllegalStateException("当前领域未开放用户发帖");
        }
        String uid = username == null ? "" : username.trim();
        if (uid.isBlank()) throw new IllegalArgumentException("未登录");
        Map<String, Object> raw = getItemRaw(id);
        if (raw == null) throw new IllegalArgumentException("草稿不存在");
        String st = str(raw.get("status")).trim();
        if (!"draft".equals(st)) throw new IllegalStateException("仅草稿可发布");
        String owner = str(raw.get("ownerUsername"));
        if (owner.isBlank()) owner = str(raw.get("author"));
        if (!uid.equals(owner)) throw new IllegalStateException("无权发布该草稿");
        assertForumDailyPostLimit(uid);
        Map<String, Object> patch = new LinkedHashMap<>();
        patch.put("status", publishReviewEnabled ? "pending_review" : "available");
        Map<String, Object> updated = updateItem(id, patch);
        if (updated != null && "available".equals(str(updated.get("status")))) {
            notifyCategoryFollowersIfPublic(id);
        }
        return updated;
    }

    /** 本人发布（含站长下架）：优先按 owner_username，否则按作者列=登录名 */
    public static Map<String, Object> pageMine(String username, int page, int size) {
        return pageMine(username, page, size, null);
    }

    public static Map<String, Object> pageMine(String username, int page, int size, String statusFilter) {
        if (!userPublishEnabled) {
            throw new IllegalStateException("当前领域未开放用户发帖");
        }
        String uid = username == null ? "" : username.trim();
        if (uid.isBlank()) throw new IllegalArgumentException("未登录");
        if (page < 1) page = 1;
        if (size < 1) size = 10;
        String where = hasOwnerUsername()
                ? " WHERE owner_username=?"
                : (" WHERE " + authorColumn() + "=?");
        List<Object> args = new ArrayList<>();
        args.add(uid);
        String sf = statusFilter == null ? "" : statusFilter.trim();
        if (!sf.isBlank()) {
            where += " AND status=?";
            args.add(sf);
        }
        Integer total = db().queryForObject("SELECT COUNT(*) FROM " + ITEM + where, Integer.class, args.toArray());
        int t = total == null ? 0 : total;
        args.add(size);
        args.add((page - 1) * size);
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
                (rs, i) -> enrichItem(mapItemRow(rs)),
                args.toArray());
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("list", list);
        out.put("total", t);
        out.put("page", page);
        out.put("size", size);
        return out;
    }

    public static Map<String, Object> updateItem(long id, Map<String, Object> patch) {
        Map<String, Object> m = getItemRaw(id);
        if (m == null) return null;
        String title = patch.containsKey("title") && patch.get("title") != null
                ? String.valueOf(patch.get("title")) : String.valueOf(m.get("title"));
        String author = patch.containsKey("author") && patch.get("author") != null
                ? String.valueOf(patch.get("author")) : String.valueOf(m.get("author"));
        String isbn = patch.containsKey("isbn") && patch.get("isbn") != null
                ? String.valueOf(patch.get("isbn")) : String.valueOf(m.get("isbn"));
        String cover = patch.containsKey("coverUrl") && patch.get("coverUrl") != null
                ? String.valueOf(patch.get("coverUrl")) : String.valueOf(m.get("coverUrl"));
        long categoryId = patch.get("categoryId") != null
                ? toLong(patch.get("categoryId")) : toLong(m.get("categoryId"));
        if (patch.containsKey("categoryIds") && multiCategoryActive()) {
            List<Long> catIds = parseIdList(patch.get("categoryIds"));
            syncItemCategories(id, catIds);
            categoryId = catIds.isEmpty() ? 0L : catIds.get(0);
        }
        int stock = patch.get("stock") != null ? toInt(patch.get("stock")) : toInt(m.get("stock"));
        Object startRaw = patch.containsKey("startAt") ? patch.get("startAt") : m.get("startAt");
        Object endRaw = patch.containsKey("endAt") ? patch.get("endAt") : m.get("endAt");
        String status = availStatus(stock, startRaw, endRaw);
        if (shopMarketplaceEnabled || publishReviewEnabled || "draft".equals(str(m.get("status")).trim())) {
            String cur = str(m.get("status")).trim();
            // 待审/驳回只能走 approve/reject，禁止 update 改写为 available 进公开目录
            if ("pending_review".equals(cur) || "rejected".equals(cur)) {
                status = cur;
            } else if ("draft".equals(cur)) {
                // 草稿：显式 status 才改（发布草稿→available/pending_review）
                if (patch.containsKey("status") && patch.get("status") != null) {
                    String st = String.valueOf(patch.get("status")).trim();
                    if (!st.isBlank()) status = st;
                    else status = cur;
                } else {
                    status = cur;
                }
            } else if (patch.containsKey("status") && patch.get("status") != null) {
                String st = String.valueOf(patch.get("status")).trim();
                if (!st.isBlank() && !"pending_review".equals(st) && !"rejected".equals(st)) {
                    status = st;
                }
            }
        }
        int prevStock = toInt(m.get("stock"));
        db().update(
                "UPDATE " + ITEM + " SET title=?, " + authorColumn() + "=?, " + isbnColumn()
                        + "=?, category_id=?, stock=?, status=?, cover_url=? WHERE id=?",
                title, author, isbn, categoryId, stock, status, cover, id);
        if (stock > prevStock && prevStock <= 0) {
            try {
                StockNotifyStore.notifyRestock(id);
            } catch (Exception ignored) {
            }
        }
        if (hasStartAt()) {
            Timestamp ts = parseTs(startRaw);
            db().update("UPDATE " + ITEM + " SET start_at=? WHERE id=?", ts, id);
        }
        if (hasEndAt()) {
            Timestamp ts = parseTs(patch.containsKey("endAt") ? patch.get("endAt") : m.get("endAt"));
            db().update("UPDATE " + ITEM + " SET end_at=? WHERE id=?", ts, id);
        }
        if (hasApplyDeadline()) {
            Timestamp ts = parseTs(
                    patch.containsKey("applyDeadlineAt") ? patch.get("applyDeadlineAt") : m.get("applyDeadlineAt"),
                    true);
            db().update("UPDATE " + ITEM + " SET apply_deadline_at=? WHERE id=?", ts, id);
        }
        if (hasMutexCode()) {
            String code = patch.containsKey("mutexCode")
                    ? str(patch.get("mutexCode")).trim()
                    : str(m.get("mutexCode")).trim();
            if (code.length() > 32) code = code.substring(0, 32);
            db().update("UPDATE " + ITEM + " SET mutex_code=? WHERE id=?", code, id);
        }
        if (hasCheckinCode()) {
            String code = patch.containsKey("checkinCode")
                    ? str(patch.get("checkinCode")).trim()
                    : str(m.get("checkinCode")).trim();
            if (code.length() > 16) code = code.substring(0, 16);
            db().update("UPDATE " + ITEM + " SET checkin_code=? WHERE id=?", code, id);
        }
        if (galleryEnabled && patch.containsKey("galleryImages")) {
            if (!hasGalleryJson()) {
                throw new IllegalStateException("系统未配置图集字段，无法保存");
            }
            db().update(
                    "UPDATE " + ITEM + " SET gallery_json=? WHERE id=?",
                    toGalleryJson(patch.get("galleryImages")), id);
            // 改相册后进入待审
            if (hasItemColumn("album_audit_status")) {
                db().update("UPDATE " + ITEM + " SET album_audit_status='pending' WHERE id=?", id);
            }
        }
        patchOptStr(id, patch, "rejectReason", "reject_reason", 255);
        patchOptInt(id, patch, "ageYears", "age_years");
        patchOptStr(id, patch, "idealCity", "ideal_city", 64);
        patchOptInt(id, patch, "idealAgeMin", "ideal_age_min");
        patchOptInt(id, patch, "idealAgeMax", "ideal_age_max");
        patchOptStr(id, patch, "albumAuditStatus", "album_audit_status", 16);
        patchOptStr(id, patch, "introPackUrl", "intro_pack_url", 255);
        patchOptStr(id, patch, "skillTags", "skill_tags", 255);
        patchOptInt(id, patch, "quotaCap", "quota_cap");
        // 首次写入名额时若未填上限，用当前 stock 作为上限
        if (hasItemColumn("quota_cap") && patch.containsKey("stock") && !patch.containsKey("quotaCap")) {
            Map<String, Object> cur = getItemRaw(id);
            if (cur != null && (cur.get("quotaCap") == null || toInt(cur.get("quotaCap")) <= 0)) {
                int st = toInt(patch.get("stock"));
                if (st > 0) {
                    db().update("UPDATE " + ITEM + " SET quota_cap=? WHERE id=?", st, id);
                }
            }
        }
        // 行程加厚字段
        patchOptStr(id, patch, "startCampus", "start_campus", 64);
        patchOptStr(id, patch, "endCampus", "end_campus", 64);
        patchOptStr(id, patch, "viaPoints", "via_points", 512);
        patchOptStr(id, patch, "shareNote", "share_note", 255);
        patchOptStr(id, patch, "prefNote", "pref_note", 255);
        patchOptInt(id, patch, "luggageCount", "luggage_count");
        patchOptNum(id, patch, "fareTotalYuan", "fare_total_yuan");
        patchOptInt(id, patch, "remindBeforeMinutes", "remind_before_minutes");
        if (hasItemColumn("start_at") && hasItemColumn("start_campus")
                && (patch.containsKey("startAt") || patch.containsKey("startCampus")
                || patch.containsKey("endCampus"))) {
            assertNoDuplicateCarpoolTrip(id);
        }
        writeDetailAttrs(id, patch, m);
        if (roomEquipmentEnabled && patch.containsKey("equipmentNames")) {
            replaceItemEquipment(id, patch.get("equipmentNames"));
        }
        patchOptStr(id, patch, "publisher", "publisher", 100);
        patchOptStr(id, patch, "callNo", "call_no", 64);
        patchOptStr(id, patch, "conditionGrade", "condition_grade", 16);
        patchOptStr(id, patch, "sellerNote", "seller_note", 255);
        patchOptStr(id, patch, "buyNotice", "buy_notice", 2000);
        patchOptInt(id, patch, "needPermit", "need_permit");
        patchOptInt(id, patch, "monthLimit", "month_limit");
        patchOptInt(id, patch, "pityN", "pity_n");
        patchOptNum(id, patch, "depositYuan", "deposit_yuan");
        patchOptStr(id, patch, "rentStage", "rent_stage", 16);
        patchOptStr(id, patch, "digitalKind", "digital_kind", 16);
        patchOptInt(id, patch, "sellByWeight", "sell_by_weight");
        patchOptStr(id, patch, "weightUnit", "weight_unit", 8);
        patchOptStr(id, patch, "spicyLevel", "spicy_level", 16);
        patchOptInt(id, patch, "isVegetarian", "is_vegetarian");
        patchOptInt(id, patch, "requiresTraining", "requires_training");
        patchOptStr(id, patch, "ownerName", "owner_name", 64);
        patchOptStr(id, patch, "ownerUsername", "owner_username", 64);
        patchOptStr(id, patch, "stage", "stage", 32);
        if (hasItemColumn("stage") && patch.containsKey("stage")) {
            syncSignupStageAvailability(id, stock);
        }
        patchOptNum(id, patch, "credit", "credit");
        patchOptNum(id, patch, "serviceHours", "service_hours");
        patchOptInt(id, patch, "seatCapacity", "seat_capacity");
        patchOptInt(id, patch, "seatRows", "seat_rows");
        patchOptInt(id, patch, "seatCols", "seat_cols");
        patchOptStr(id, patch, "feeRule", "fee_rule", 64);
        patchOptStr(id, patch, "stylistName", "stylist_name", 32);
        patchOptInt(id, patch, "durationSec", "duration_sec");
        patchOptInt(id, patch, "releaseYear", "release_year");
        patchOptStr(id, patch, "region", "region", 64);
        patchOptStr(id, patch, "summary", "summary", 512);
        patchOptStr(id, patch, "harvestOn", "harvest_on", 32);
        if (flashPriceEnabled && (patch.containsKey("promoPrice")
                || patch.containsKey("promoStart") || patch.containsKey("promoEnd"))) {
            if (!hasPromoPrice()) {
                throw new IllegalStateException("系统未配置秒杀价字段，无法保存");
            }
            if (patch.containsKey("promoPrice")) {
                Object pr = patch.get("promoPrice");
                if (pr == null || String.valueOf(pr).isBlank()) {
                    db().update("UPDATE " + ITEM + " SET promo_price=NULL WHERE id=?", id);
                } else {
                    db().update("UPDATE " + ITEM + " SET promo_price=? WHERE id=?", parseMoney(pr), id);
                }
            }
            if (patch.containsKey("promoStart")) {
                db().update("UPDATE " + ITEM + " SET promo_start=? WHERE id=?", parseTs(patch.get("promoStart")), id);
            }
            if (patch.containsKey("promoEnd")) {
                db().update("UPDATE " + ITEM + " SET promo_end=? WHERE id=?", parseTs(patch.get("promoEnd")), id);
            }
        }
        if (usesDedicatedSpecNote() && patch.containsKey("specNote")) {
            patchOptStr(id, patch, "specNote", "spec_note", 128);
        }
        patchOptStr(id, patch, "itemKind", "item_kind", 16);
        patchOptStr(id, patch, "holdingLoc", "holding_loc", 128);
        patchOptStr(id, patch, "campusZone", "campus_zone", 64);
        patchOptStr(id, patch, "shelfNo", "shelf_no", 64);
        patchOptStr(id, patch, "batchNo", "batch_no", 64);
        patchOptStr(id, patch, "expireOn", "expire_on", 32);
        patchOptStr(id, patch, "evalOpenOn", "eval_open_on", 32);
        patchOptStr(id, patch, "evalCloseOn", "eval_close_on", 32);
        patchOptStr(id, patch, "promoSize", "promo_size", 64);
        patchOptStr(id, patch, "hangPlace", "hang_place", 128);
        patchOptStr(id, patch, "quietStart", "quiet_start", 8);
        patchOptStr(id, patch, "quietEnd", "quiet_end", 8);
        patchOptNum(id, patch, "maxIssueCopies", "max_issue_copies");
        patchOptNum(id, patch, "trainHoursTotal", "train_hours_total");
        patchOptStr(id, patch, "inspectExpireOn", "inspect_expire_on", 32);
        patchOptNum(id, patch, "budgetTotal", "budget_total");
        patchOptInt(id, patch, "visitSlotCap", "visit_slot_cap");
        patchOptInt(id, patch, "absentWarnN", "absent_warn_n");
        patchOptInt(id, patch, "hideEvalResult", "hide_eval_result");
        patchOptInt(id, patch, "signRemarkVisible", "sign_remark_visible");
        patchOptInt(id, patch, "parkingMutex", "parking_mutex");
        patchOptInt(id, patch, "examPassMin", "exam_pass_min");
        patchOptNum(id, patch, "teachingWeight", "teaching_weight");
        patchOptNum(id, patch, "attitudeWeight", "attitude_weight");
        patchOptNum(id, patch, "contentWeight", "content_weight");
        patchOptStr(id, patch, "midDueOn", "mid_due_on", 32);
        patchOptStr(id, patch, "finalDueOn", "final_due_on", 32);
        patchOptStr(id, patch, "meetingOn", "meeting_on", 32);
        patchOptStr(id, patch, "resolutionNote", "resolution_note", 512);
        patchOptStr(id, patch, "supplierContact", "supplier_contact", 64);
        patchOptStr(id, patch, "allowedGender", "allowed_gender", 16);
        patchOptStr(id, patch, "allowedGrades", "allowed_grades", 64);
        patchOptStr(id, patch, "maintainDue", "maintain_due", 32);
        patchOptStr(id, patch, "loanOrg", "loan_org", 128);
        patchOptStr(id, patch, "clcCode", "clc_code", 32);
        patchOptStr(id, patch, "calibCertUrl", "calib_cert_url", 255);
        patchOptStr(id, patch, "calibDue", "calib_due", 32);
        patchOptStr(id, patch, "repairTicketNo", "repair_ticket_no", 64);
        patchOptStr(id, patch, "slotStatus", "slot_status", 16);
        patchOptStr(id, patch, "buildingZone", "building_zone", 64);
        patchOptStr(id, patch, "bountyNote", "bounty_note", 128);
        patchOptStr(id, patch, "textbook", "textbook", 255);
        patchOptStr(id, patch, "dayItinerary", "day_itinerary", 2000);
        patchOptStr(id, patch, "leaderContact", "leader_contact", 128);
        patchOptStr(id, patch, "meetingPoint", "meeting_point", 128);
        patchOptStr(id, patch, "checkinPlace", "checkin_place", 128);
        patchOptStr(id, patch, "maintainFrom", "maintain_from", 32);
        patchOptStr(id, patch, "maintainTo", "maintain_to", 32);
        patchOptStr(id, patch, "adminNote", "admin_note", 255);
        patchOptStr(id, patch, "deptIntro", "dept_intro", 512);
        patchOptStr(id, patch, "slotKind", "slot_kind", 16);
        patchOptStr(id, patch, "queueEstimateHint", "queue_estimate_hint", 255);
        patchOptStr(id, patch, "passHint", "pass_hint", 255);
        patchOptInt(id, patch, "minDurationMinutes", "min_duration_minutes");
        patchOptInt(id, patch, "serviceMinutes", "service_minutes");
        patchOptStr(id, patch, "tabooNote", "taboo_note", 255);
        patchOptStr(id, patch, "roomKind", "room_kind", 16);
        patchOptStr(id, patch, "pickupNavUrl", "pickup_nav_url", 255);
        patchOptStr(id, patch, "returnNavUrl", "return_nav_url", 255);

        patchOptStr(id, patch, "courseKind", "course_kind", 16);
        patchOptStr(id, patch, "prereqCode", "prereq_code", 64);
        patchOptInt(id, patch, "minGroupSize", "min_group_size");
        patchOptStr(id, patch, "sessionGroup", "session_group", 64);
        patchOptStr(id, patch, "applyInviteCode", "apply_invite_code", 64);
        patchOptStr(id, patch, "sponsorNote", "sponsor_note", 255);
        patchOptStr(id, patch, "groupPriceNote", "group_price_note", 2000);
        patchOptNum(id, patch, "feeYuan", "fee_yuan");
        patchOptNum(id, patch, "freeShipYuan", "free_ship_yuan");
        patchOptStr(id, patch, "openHours", "open_hours", 32);
        patchOptStr(id, patch, "presaleNote", "presale_note", 255);
        if (patch.containsKey("shelfOn") && hasItemColumn("shelf_on")) {
            db().update("UPDATE " + ITEM + " SET shelf_on=? WHERE id=?", parseTs(patch.get("shelfOn")), id);
        }
        if (patch.containsKey("shelfOff") && hasItemColumn("shelf_off")) {
            db().update("UPDATE " + ITEM + " SET shelf_off=? WHERE id=?", parseTs(patch.get("shelfOff")), id);
        }
        if (patch.containsKey("publishAt") && hasItemColumn("publish_at")) {
            db().update("UPDATE " + ITEM + " SET publish_at=? WHERE id=?", parseTs(patch.get("publishAt")), id);
        }
        if (patch.containsKey("unpublishAt") && hasItemColumn("unpublish_at")) {
            db().update("UPDATE " + ITEM + " SET unpublish_at=? WHERE id=?", parseTs(patch.get("unpublishAt")), id);
        }
        patchOptInt(id, patch, "seriesId", "series_id");
        patchOptInt(id, patch, "seriesOrd", "series_ord");
        patchOptStr(id, patch, "originKind", "origin_kind", 16);
        patchOptStr(id, patch, "accessPassword", "access_password", 64);
        patchOptInt(id, patch, "playCount", "play_count");
        patchOptStr(id, patch, "offShelfReason", "off_shelf_reason", 255);
        patchOptStr(id, patch, "shareCode", "share_code", 32);
        patchOptStr(id, patch, "artist", "artist", 100);
        patchOptStr(id, patch, "album", "album", 128);
        patchOptStr(id, patch, "lyrics", "lyrics", 8000);
        patchOptInt(id, patch, "isCover", "is_cover");
        patchOptNum(id, patch, "stallScore", "stall_score");
        patchOptNum(id, patch, "minAge", "min_age");
        patchOptNum(id, patch, "maxAge", "max_age");
        patchOptStr(id, patch, "lostCategory", "lost_category", 32);
        patchOptInt(id, patch, "viewCount", "view_count");
        patchOptInt(id, patch, "pinTop", "pin_top");
        int prevEssence = 0;
        if (patch.containsKey("essence") && hasItemColumn("essence")) {
            Map<String, Object> before = getItemRaw(id);
            prevEssence = before == null ? 0 : toInt(before.get("essence"));
        }
        patchOptInt(id, patch, "essence", "essence");
        if (essencePointsRewardOn
                && essencePointsRewardAmount > 0
                && patch.containsKey("essence")
                && hasItemColumn("essence")) {
            int next = toInt(patch.get("essence"));
            if (prevEssence <= 0 && next > 0) {
                Map<String, Object> after = getItemRaw(id);
                String essenceAuthor = after == null ? "" : str(after.get("ownerUsername"));
                if (essenceAuthor.isBlank() && after != null) {
                    essenceAuthor = str(after.get("author"));
                }
                if (!essenceAuthor.isBlank()) {
                    try {
                        LoyaltyStore.awardPoints(
                                essenceAuthor,
                                essencePointsRewardAmount,
                                "精华奖励 +" + essencePointsRewardAmount,
                                "archive",
                                id);
                    } catch (Exception ignored) {
                    }
                }
            }
        }
        patchOptInt(id, patch, "locked", "locked");
        patchOptStr(id, patch, "college", "college", 64);
        patchOptStr(id, patch, "planUrl", "plan_url", 255);
        patchOptStr(id, patch, "volunteerRole", "volunteer_role", 64);
        patchOptStr(id, patch, "admitMode", "admit_mode", 32);
        patchOptStr(id, patch, "seatZones", "seat_zones", 255);
        patchOptInt(id, patch, "surveyFormId", "survey_form_id");
        patchOptStr(id, patch, "weatherNote", "weather_note", 2000);
        patchOptStr(id, patch, "singleRoomNote", "single_room_note", 2000);
        patchOptStr(id, patch, "tags", "tags", 255);
        patchOptStr(id, patch, "leadSource", "lead_source", 64);
        patchOptStr(id, patch, "paymentPlan", "payment_plan", 255);
        patchOptStr(id, patch, "locationDesc", "location_desc", 255);
        patchOptStr(id, patch, "fundForm", "fund_form", 32);
        patchOptStr(id, patch, "hireDept", "hire_dept", 64);
        patchOptStr(id, patch, "priceHistory", "price_history", 255);
        patchOptNum(id, patch, "priceYuan", "price");
        patchOptStr(id, patch, "priceUnit", "price_unit", 16);
        patchOptStr(id, patch, "vrUrl", "vr_url", 255);
        if (patch.containsKey("foundAt") && hasItemColumn("found_at")) {
            Timestamp ts = parseTs(patch.get("foundAt"));
            try {
                db().update("UPDATE " + ITEM + " SET found_at=? WHERE id=?", ts, id);
            } catch (Exception e) {
                throw new IllegalStateException("保存字段失败: foundAt", e);
            }
        }
        if (patch.containsKey("tagIds") && tagsEnabled()) {
            syncItemTags(id, patch.get("tagIds"));
        }
        if (patch.containsKey("seatRows") || patch.containsKey("seatCols")) {
            try {
                com.thesis.service.SeatStore.syncLayout(id);
            } catch (RuntimeException e) {
                throw e;
            } catch (Exception e) {
                throw new IllegalStateException("同步选座布局失败", e);
            }
        }
        notifyScheduleChangeIfNeeded(id, m, patch);
        return getItemAdmin(id);
    }

    /** 调课站内信：上课起止或课号/教室变更时通知已选同学。 */
    private static void notifyScheduleChangeIfNeeded(
            long id, Map<String, Object> before, Map<String, Object> patch) {
        if (!TicketStore.scheduleChangeNotify || before == null || patch == null) return;
        boolean changed = patch.containsKey("startAt") || patch.containsKey("endAt") || patch.containsKey("isbn");
        if (!changed) return;
        String oldStart = str(before.get("startAt"));
        String oldEnd = str(before.get("endAt"));
        String oldIsbn = str(before.get("isbn"));
        String newStart = patch.containsKey("startAt") ? str(patch.get("startAt")) : oldStart;
        String newEnd = patch.containsKey("endAt") ? str(patch.get("endAt")) : oldEnd;
        String newIsbn = patch.containsKey("isbn") ? str(patch.get("isbn")) : oldIsbn;
        if (oldStart.equals(newStart) && oldEnd.equals(newEnd) && oldIsbn.equals(newIsbn)) return;
        String subject = str(before.get("title"));
        if (subject.isBlank()) subject = "课程";
        String body = "「" + subject + "」上课时间或地点已调整，请查看最新安排。";
        try {
            String ticketTable = TicketStore.TICKET;
            String fk = TicketStore.itemFkColumn();
            List<String> users = db().query(
                    "SELECT DISTINCT username FROM " + ticketTable
                            + " WHERE " + fk + "=? AND status IN ('pending','approved','lottery','waitlisted')",
                    (rs, i) -> rs.getString("username"),
                    id);
            for (String u : users) {
                if (u == null || u.isBlank()) continue;
                try {
                    com.thesis.service.MessageStore.send(u, "调课通知", body, "archive", id);
                } catch (Exception ignored) {
                }
            }
        } catch (Exception ignored) {
        }
    }

    private static void patchOptStr(long id, Map<String, Object> patch, String key, String col, int max) {
        if (!patch.containsKey(key)) return;
        // 管理端常整表提交；本域未开的列直接忽略，禁止「系统未配置该字段」打断保存
        if (!hasItemColumn(col)) return;
        String v = str(patch.get(key)).trim();
        if (max > 0 && v.length() > max) v = v.substring(0, max);
        try {
            db().update("UPDATE " + ITEM + " SET `" + col + "`=? WHERE id=?", v, id);
        } catch (Exception e) {
            throw new IllegalStateException("保存字段失败: " + key, e);
        }
    }

    private static void patchOptInt(long id, Map<String, Object> patch, String key, String col) {
        if (!patch.containsKey(key)) return;
        if (!hasItemColumn(col)) return;
        try {
            db().update("UPDATE " + ITEM + " SET `" + col + "`=? WHERE id=?", toInt(patch.get(key)), id);
        } catch (Exception e) {
            throw new IllegalStateException("保存字段失败: " + key, e);
        }
    }

    private static void patchOptNum(long id, Map<String, Object> patch, String key, String col) {
        if (!patch.containsKey(key)) return;
        if (!hasItemColumn(col)) return;
        try {
            double v = 0;
            Object raw = patch.get(key);
            if (raw instanceof Number n) v = n.doubleValue();
            else if (raw != null && !String.valueOf(raw).isBlank()) v = Double.parseDouble(String.valueOf(raw).trim());
            db().update("UPDATE " + ITEM + " SET `" + col + "`=? WHERE id=?", v, id);
        } catch (IllegalStateException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("保存字段失败: " + key, e);
        }
    }

    public static boolean deleteItem(long id) {
        if (softDeleteEnabled) {
            if (!hasDeletedAt()) {
                throw new IllegalStateException("系统未配置下架字段，无法软删除");
            }
            // 手动下架同时记下 shelf_off，便于列表/编辑看到实际下架时刻
            if (hasItemColumn("shelf_off")) {
                return db().update(
                                "UPDATE " + ITEM + " SET deleted_at=NOW(), shelf_off=NOW() WHERE id=? AND deleted_at IS NULL",
                                id)
                        > 0;
            }
            return db().update("UPDATE " + ITEM + " SET deleted_at=NOW() WHERE id=? AND deleted_at IS NULL", id) > 0;
        }
        if (tagsEnabled()) {
            try {
                db().update("DELETE FROM " + ITEM_TAG + " WHERE " + itemTagFk + "=?", id);
            } catch (Exception ignored) {
            }
        }
        if (multiCategoryActive()) {
            try {
                db().update("DELETE FROM " + ITEM_CAT + " WHERE item_id=?", id);
            } catch (Exception ignored) {
            }
        }
        return db().update("DELETE FROM " + ITEM + " WHERE id=?", id) > 0;
    }

    public static boolean restoreItem(long id) {
        if (!hasDeletedAt()) return false;
        // 重新上架：清软删；有定时列则记上架时刻并清已到期的下架预约，避免立刻再被扫下架
        if (hasItemColumn("shelf_on") && hasItemColumn("shelf_off")) {
            return db().update(
                            "UPDATE " + ITEM
                                    + " SET deleted_at=NULL, shelf_on=NOW(), shelf_off=NULL WHERE id=?",
                            id)
                    > 0;
        }
        if (hasItemColumn("shelf_on")) {
            return db().update(
                            "UPDATE " + ITEM + " SET deleted_at=NULL, shelf_on=NOW() WHERE id=?", id)
                    > 0;
        }
        return db().update("UPDATE " + ITEM + " SET deleted_at=NULL WHERE id=?", id) > 0;
    }

    /** 多店商品 / 投稿先审：超管将待审设为上架（有库存）或不可用（无库存）。 */
    public static Map<String, Object> approveMarketplaceItem(long id) {
        Map<String, Object> m = getItemRaw(id);
        if (m == null) return null;
        String cur = str(m.get("status")).trim();
        if (!"pending_review".equals(cur)) {
            throw new IllegalStateException("仅待审核条目可通过审核上架");
        }
        int stock = m.get("stock") instanceof Number n ? n.intValue() : 0;
        String status = stock > 0 ? "available" : "unavailable";
        db().update("UPDATE " + ITEM + " SET status=? WHERE id=?", status, id);
        Map<String, Object> done = getItemAdmin(id);
        if (publishApproveNotifyOn && done != null) {
            String to = str(done.get("ownerUsername"));
            if (to.isBlank()) to = str(done.get("author"));
            if (!to.isBlank()) {
                try {
                    com.thesis.service.MessageStore.send(
                            to,
                            "投稿已通过",
                            "你的投稿「" + str(done.get("title")) + "」已审核通过并上架，可在列表中查看。",
                            "archive",
                            id);
                } catch (Exception ignored) {
                }
            }
        }
        return done;
    }

    /** 多店商品 / 投稿先审：超管驳回，不进公开目录。 */
    public static Map<String, Object> rejectPublishItem(long id) {
        return rejectPublishItem(id, "");
    }

    /** 婚恋/投稿审驳可写 reject_reason，供用户端回读。 */
    public static Map<String, Object> rejectPublishItem(long id, String reason) {
        Map<String, Object> m = getItemRaw(id);
        if (m == null) return null;
        String cur = str(m.get("status")).trim();
        if (!"pending_review".equals(cur)) {
            throw new IllegalStateException("仅待审核条目可驳回");
        }
        String r = reason == null ? "" : reason.trim();
        if (r.length() > 255) r = r.substring(0, 255);
        if (hasItemColumn("reject_reason")) {
            db().update("UPDATE " + ITEM + " SET status='rejected', reject_reason=? WHERE id=?", r, id);
        } else {
            db().update("UPDATE " + ITEM + " SET status='rejected' WHERE id=?", id);
        }
        return getItemAdmin(id);
    }

    /** 资料相册审核状态（none/pending/approved/rejected）。 */
    public static Map<String, Object> setAlbumAuditStatus(long id, String status) {
        if (!hasItemColumn("album_audit_status")) {
            throw new IllegalStateException("系统未配置相册审核");
        }
        Map<String, Object> m = getItemRaw(id);
        if (m == null) return null;
        String st = status == null ? "" : status.trim().toLowerCase();
        if (!"pending".equals(st) && !"approved".equals(st) && !"rejected".equals(st) && !"none".equals(st)) {
            throw new IllegalArgumentException("相册审核状态无效");
        }
        db().update("UPDATE " + ITEM + " SET album_audit_status=? WHERE id=?", st, id);
        return getItemAdmin(id);
    }

    /** 库存预警：stock &lt; below；可选按店主过滤。 */
    public static int countLowStock(int below, String ownerUsername) {
        if (ITEM.isBlank() || below < 1) return 0;
        try {
            StringBuilder sql = new StringBuilder("SELECT COUNT(*) FROM " + ITEM + " WHERE stock < ?");
            List<Object> args = new ArrayList<>();
            args.add(below);
            if (hasDeletedAt()) sql.append(" AND deleted_at IS NULL");
            if (ownerUsername != null && !ownerUsername.isBlank() && hasOwnerUsername()) {
                sql.append(" AND owner_username=?");
                args.add(ownerUsername.trim());
            }
            Integer n = db().queryForObject(sql.toString(), Integer.class, args.toArray());
            return n == null ? 0 : n;
        } catch (Exception e) {
            return 0;
        }
    }

    public static Map<String, Object> getItemRaw(long id) {
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + " WHERE id=?",
                (rs, i) -> mapItemRow(rs), id);
        return list.isEmpty() ? null : list.get(0);
    }

    /** 用户侧：已下架视为不存在 */
    public static Map<String, Object> getItem(long id) {
        expirePastStarts();
        Map<String, Object> m = getItemRaw(id);
        if (m == null) return null;
        if (isSoftDeleted(m)) return null;
        String stHide = str(m.get("status")).trim();
        if ("draft".equals(stHide) || "pending_review".equals(stHide) || "rejected".equals(stHide)) {
            return null;
        }
        Map<String, Object> out = enrichItem(m);
        try {
            List<Map<String, Object>> sibs = listSiblingSpecStock(id);
            if (sibs != null && !sibs.isEmpty()) out.put("siblingSpecStock", sibs);
        } catch (Exception ignored) {
        }
        return out;
    }

    /** 管理侧：含已下架 */
    public static Map<String, Object> getItemAdmin(long id) {
        Map<String, Object> m = getItemRaw(id);
        return m == null ? null : enrichItem(m);
    }

    /** 启事浏览计数 +1（无 view_count 列时 no-op）。 */
    public static void bumpViewCount(long id) {
        if (id <= 0 || !hasItemColumn("view_count")) return;
        try {
            db().update("UPDATE " + ITEM + " SET view_count=IFNULL(view_count,0)+1 WHERE id=?", id);
        } catch (Exception ignored) {
        }
    }

    /**
     * 内容组热门排行：按 view_count / download_count / play_count 降序。
     * sortBy=downloadCount|playCount 且有对应列时走该榜；否则走阅读榜。
     */
    public static Map<String, Object> pageHot(String sortBy, int page, int size) {
        if (page < 1) page = 1;
        if (size < 1) size = 10;
        String want = sortBy == null ? "" : sortBy.trim();
        String col = "view_count";
        String sortKey = "viewCount";
        if ("downloadCount".equalsIgnoreCase(want) && hasItemColumn("download_count")) {
            col = "download_count";
            sortKey = "downloadCount";
        } else if ("playCount".equalsIgnoreCase(want) && hasItemColumn("play_count")) {
            col = "play_count";
            sortKey = "playCount";
        } else if (!hasItemColumn("view_count")) {
            if (hasItemColumn("play_count")) {
                col = "play_count";
                sortKey = "playCount";
            } else {
                return pageItems(null, null, null, null, false, page, size, true, null);
            }
        }
        StringBuilder where = new StringBuilder(" WHERE 1=1");
        if (hasDeletedAt() && softDeleteEnabled) {
            where.append(" AND deleted_at IS NULL");
        }
        if (publishReviewEnabled || shopMarketplaceEnabled) {
            where.append(" AND status='available'");
        }
        Integer total = db().queryForObject("SELECT COUNT(*) FROM " + ITEM + where, Integer.class);
        int t = total == null ? 0 : total;
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + where
                        + " ORDER BY IFNULL(" + col + ",0) DESC, id DESC LIMIT ? OFFSET ?",
                (rs, i) -> enrichItem(mapItemRow(rs)),
                size,
                (page - 1) * size);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("list", list);
        out.put("total", t);
        out.put("page", page);
        out.put("size", size);
        out.put("sortBy", sortKey);
        return out;
    }

    /** 媒资播放次数 +1（无 play_count 列时 no-op）。 */
    public static void bumpPlayCount(long id) {
        if (id <= 0 || !hasItemColumn("play_count")) return;
        try {
            db().update("UPDATE " + ITEM + " SET play_count=IFNULL(play_count,0)+1 WHERE id=?", id);
        } catch (Exception ignored) {
        }
    }

    /** 凭分享码取片单（只读链。 */
    public static Map<String, Object> getByShareCode(String code) {
        String c = code == null ? "" : code.trim();
        if (c.isBlank() || !hasItemColumn("share_code")) return null;
        List<Map<String, Object>> rows = db().query(
                "SELECT * FROM " + ITEM + " WHERE share_code=? LIMIT 1",
                (rs, i) -> enrichItem(mapItemRow(rs)),
                c);
        if (rows == null || rows.isEmpty()) return null;
        Map<String, Object> item = rows.get(0);
        if (softDeleteEnabled && hasDeletedAt() && item.get("deletedAt") != null) return null;
        return item;
    }

    public static boolean deleteItem(long id, String offShelfReason) {
        if (softDeleteEnabled && hasItemColumn("off_shelf_reason")) {
            String r = offShelfReason == null ? "" : offShelfReason.trim();
            if (r.length() > 255) r = r.substring(0, 255);
            try {
                db().update("UPDATE " + ITEM + " SET off_shelf_reason=? WHERE id=?", r, id);
            } catch (Exception ignored) {
            }
        }
        return deleteItem(id);
    }

    public static Map<String, Object> pageItems(String keyword, Long categoryId, int page, int size) {
        return pageItems(keyword, categoryId, null, null, false, page, size, false, null);
    }

    public static Map<String, Object> pageItems(
            String keyword, Long categoryId, List<Long> tagIds, boolean includeDeleted, int page, int size) {
        return pageItems(keyword, categoryId, null, tagIds, includeDeleted, page, size, false, null);
    }

    /**
     * @param openCatalogOnly 用户目录：有 start_at 时只列未开场且可售（管理端传 false）
     */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly) {
        return pageItems(keyword, categoryId, null, tagIds, includeDeleted, page, size, openCatalogOnly, null);
    }

    /** 多维分类筛选：categoryIds 非空时走关联表；未开岛时忽略 categoryIds。 */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly) {
        return pageItems(keyword, categoryId, categoryIds, tagIds, includeDeleted, page, size, openCatalogOnly, null);
    }

    /**
     * @param ownerUsernameFilter 非空且有 owner_username 列时按店主过滤；null/空白 = 不过滤
     */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly,
            String ownerUsernameFilter) {
        return pageItems(
                keyword, categoryId, categoryIds, tagIds, includeDeleted, page, size,
                openCatalogOnly, ownerUsernameFilter, null, null, null, null, null);
    }

    /**
     * @param artist 非空且有 artist 列时按歌手模糊筛
     * @param album 非空且有 album 列时按专辑模糊筛
     */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly,
            String ownerUsernameFilter,
            String artist,
            String album) {
        return pageItems(
                keyword, categoryId, categoryIds, tagIds, includeDeleted, page, size,
                openCatalogOnly, ownerUsernameFilter, artist, album, null, null, null);
    }

    /**
     * 婚恋城市/年龄筛选（city→author 列；age→age_years）。
     */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly,
            String ownerUsernameFilter,
            String artist,
            String album,
            String city,
            Integer ageMin,
            Integer ageMax) {
        return pageItems(
                keyword, categoryId, categoryIds, tagIds, includeDeleted, page, size,
                openCatalogOnly, ownerUsernameFilter, artist, album, city, ageMin, ageMax,
                null, null, null, false, null, null);
    }

    /** 列表组合筛选：状态与创建日起止；空串忽略。价区间仅金额列（price_yuan 等）生效。 */
    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly,
            String ownerUsernameFilter,
            String artist,
            String album,
            String city,
            Integer ageMin,
            Integer ageMax,
            String listStatus,
            String createdFrom,
            String createdTo,
            boolean deletedOnly) {
        return pageItems(
                keyword, categoryId, categoryIds, tagIds, includeDeleted, page, size,
                openCatalogOnly, ownerUsernameFilter, artist, album, city, ageMin, ageMax,
                listStatus, createdFrom, createdTo, deletedOnly, null, null);
    }

    public static Map<String, Object> pageItems(
            String keyword,
            Long categoryId,
            List<Long> categoryIds,
            List<Long> tagIds,
            boolean includeDeleted,
            int page,
            int size,
            boolean openCatalogOnly,
            String ownerUsernameFilter,
            String artist,
            String album,
            String city,
            Integer ageMin,
            Integer ageMax,
            String listStatus,
            String createdFrom,
            String createdTo,
            boolean deletedOnly,
            BigDecimal priceMin,
            BigDecimal priceMax) {
        expirePastStarts();
        if (page < 1) page = 1;
        if (size < 1) size = 10;
        StringBuilder where = new StringBuilder(" WHERE 1=1");
        List<Object> args = new ArrayList<>();
        if (deletedOnly && hasDeletedAt()) {
            where.append(" AND deleted_at IS NOT NULL");
        } else if (hasDeletedAt() && !(includeDeleted && softDeleteEnabled)) {
            where.append(" AND deleted_at IS NULL");
        }
        if (openCatalogOnly && (hasStartAt() || hasEndAt())) {
            where.append(" AND status='available'");
            if (hasEndAt()) {
                // 查寝窗等：结束前仍可浏览/登记
                where.append(" AND (end_at IS NULL OR end_at > NOW())");
            } else {
                // 仅出发/开场：开始后下架
                where.append(" AND (start_at IS NULL OR start_at > NOW())");
            }
        }
        if (openCatalogOnly && shopMarketplaceEnabled) {
            where.append(" AND status='available'");
        }
        if (openCatalogOnly && publishReviewEnabled) {
            where.append(" AND status='available'");
        }
        if (ownerUsernameFilter != null && !ownerUsernameFilter.isBlank() && hasOwnerUsername()) {
            where.append(" AND owner_username=?");
            args.add(ownerUsernameFilter.trim());
        }
        if (multiCategoryActive()) {
            List<Long> cids = categoryIds;
            if ((cids == null || cids.isEmpty()) && categoryId != null && categoryId > 0) {
                cids = List.of(categoryId);
            }
            if (cids != null && !cids.isEmpty()) {
                appendMultiCategoryFilter(where, args, cids);
            }
        } else if (categoryId != null && categoryId > 0) {
            where.append(" AND category_id=?");
            args.add(categoryId);
        }
        appendKeywordSearch(where, args, keyword);
        if (artist != null && !artist.isBlank() && hasItemColumn("artist")) {
            where.append(" AND artist LIKE ?");
            args.add("%" + artist.trim() + "%");
        }
        if (album != null && !album.isBlank() && hasItemColumn("album")) {
            where.append(" AND album LIKE ?");
            args.add("%" + album.trim() + "%");
        }
        if (city != null && !city.isBlank()) {
            where.append(" AND " + authorColumn() + " LIKE ?");
            args.add("%" + city.trim() + "%");
        }
        if (ageMin != null && ageMin > 0 && hasItemColumn("age_years")) {
            where.append(" AND age_years >= ?");
            args.add(ageMin);
        }
        if (ageMax != null && ageMax > 0 && hasItemColumn("age_years")) {
            where.append(" AND age_years <= ?");
            args.add(ageMax);
        }
        appendPriceRangeFilter(where, args, priceMin, priceMax);
        if (listStatus != null && !listStatus.isBlank() && hasItemColumn("status")) {
            where.append(" AND status=?");
            args.add(listStatus.trim());
        }
        if (createdFrom != null && !createdFrom.isBlank() && hasItemColumn("created_at")) {
            String from = createdFrom.trim();
            where.append(" AND created_at >= ?");
            args.add(from.length() <= 10 ? from + " 00:00:00" : from);
        }
        if (createdTo != null && !createdTo.isBlank() && hasItemColumn("created_at")) {
            String to = createdTo.trim();
            where.append(" AND created_at <= ?");
            args.add(to.length() <= 10 ? to + " 23:59:59" : to);
        }
        if (tagIds != null && !tagIds.isEmpty() && tagsEnabled()) {
            for (Long tid : tagIds) {
                if (tid == null || tid <= 0) continue;
                where.append(" AND EXISTS (SELECT 1 FROM ").append(ITEM_TAG)
                        .append(" it WHERE it.").append(itemTagFk).append("=").append(ITEM)
                        .append(".id AND it.tag_id=?)");
                args.add(tid);
            }
        }
        Integer total = db().queryForObject("SELECT COUNT(*) FROM " + ITEM + where, Integer.class, args.toArray());
        int t = total == null ? 0 : total;
        args.add(size);
        args.add((page - 1) * size);
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + where
                        + catalogOrderBy()
                        + " LIMIT ? OFFSET ?",
                (rs, i) -> enrichItem(mapItemRow(rs)), args.toArray());
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("list", list);
        out.put("total", t);
        out.put("page", page);
        out.put("size", size);
        return out;
    }

    /**
     * 窗内活动价货架：仅 flash_price 开启且有 promo_* 列时有数据。
     * 条件与 {@link ArchivePriceOps#isPromoActive} 一致，供门户限时特价区服务端筛选。
     */
    public static Map<String, Object> pagePromoActive(int page, int size) {
        if (page < 1) page = 1;
        if (size < 1) size = 10;
        Map<String, Object> empty = new LinkedHashMap<>();
        empty.put("list", List.of());
        empty.put("total", 0);
        empty.put("page", page);
        empty.put("size", size);
        if (!flashPriceEnabled || !hasPromoPrice()) {
            return empty;
        }
        StringBuilder where = new StringBuilder(" WHERE 1=1");
        List<Object> args = new ArrayList<>();
        if (hasDeletedAt()) {
            where.append(" AND deleted_at IS NULL");
        }
        where.append(" AND status='available'");
        where.append(" AND promo_price IS NOT NULL AND promo_price > 0");
        where.append(" AND (promo_start IS NULL OR promo_start <= NOW())");
        where.append(" AND (promo_end IS NULL OR promo_end >= NOW())");
        Integer total = db().queryForObject(
                "SELECT COUNT(*) FROM " + ITEM + where, Integer.class, args.toArray());
        int t = total == null ? 0 : total;
        args.add(size);
        args.add((page - 1) * size);
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + where
                        + " ORDER BY promo_end ASC, id ASC"
                        + " LIMIT ? OFFSET ?",
                (rs, i) -> enrichItem(mapItemRow(rs)), args.toArray());
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("list", list);
        out.put("total", t);
        out.put("page", page);
        out.put("size", size);
        return out;
    }

    /** 目录排序：置顶 > 精华 > id（有列才用）。 */
    private static String catalogOrderBy() {
        if (hasItemColumn("stall_score")) return " ORDER BY stall_score DESC, id DESC";
        boolean pin = hasItemColumn("pin_top");
        boolean ess = hasItemColumn("essence");
        if (pin && ess) return " ORDER BY pin_top DESC, essence DESC, id DESC";
        if (pin) return " ORDER BY pin_top DESC, id DESC";
        if (ess) return " ORDER BY essence DESC, id DESC";
        return " ORDER BY id";
    }

    /** 商家后台：仅本店商品（含待审）。 */
    public static Map<String, Object> pageItemsForMerchant(
            String ownerUsername, String keyword, Long categoryId, int page, int size) {
        return pageItems(keyword, categoryId, null, null, false, page, size, false, ownerUsername);
    }

    /** 同名在售商品（换规格：有则列出，无则空列表）。 */
    @SuppressWarnings("unchecked")
    public static List<Map<String, Object>> listAvailableByTitle(String title, long exceptId) {
        String t = title == null ? "" : title.trim();
        if (t.isBlank()) return List.of();
        Map<String, Object> page = pageItems(t, null, 1, 40);
        Object raw = page.get("list");
        if (!(raw instanceof List<?> rows)) return List.of();
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object o : rows) {
            if (!(o instanceof Map<?, ?> mm)) continue;
            Map<String, Object> item = (Map<String, Object>) mm;
            long id = item.get("id") instanceof Number n ? n.longValue() : 0L;
            if (id <= 0 || id == exceptId) continue;
            if (!t.equals(String.valueOf(item.getOrDefault("title", "")).trim())) continue;
            if (!"available".equals(String.valueOf(item.getOrDefault("status", "")).trim())) continue;
            int stock = item.get("stock") instanceof Number n ? n.intValue() : 0;
            if (stock <= 0) continue;
            Map<String, Object> alt = new LinkedHashMap<>();
            alt.put("itemId", id);
            String spec = String.valueOf(item.getOrDefault("specNote", "")).trim();
            if (spec.isBlank()) spec = String.valueOf(item.getOrDefault("isbn", "")).trim();
            alt.put("specLabel", spec.isBlank() ? ("商品 #" + id) : spec);
            alt.put("priceYuan", item.get("priceYuan") != null ? item.get("priceYuan") : item.get("author"));
            alt.put("stock", stock);
            out.add(alt);
        }
        return out;
    }

    private static Map<String, Object> mapItemRow(java.sql.ResultSet rs) throws java.sql.SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("title", rs.getString("title"));
        m.put("author", safeStr(rs, authorColumn()));
        m.put("isbn", safeStr(rs, isbnColumn()));
        m.put("categoryId", rs.getLong("category_id"));
        m.put("stock", rs.getInt("stock"));
        m.put("status", rs.getString("status"));
        try {
            m.put("likeCount", rs.getInt("like_count"));
        } catch (Exception ignored) {
            // 未挂 post_like 时无列
        }
        if (flashPriceEnabled && hasPromoPrice()) {
            try {
                double promo = rs.getDouble("promo_price");
                if (!rs.wasNull()) m.put("promoPrice", promo);
            } catch (Exception ignored) {
            }
            try {
                m.put("promoStart", fmt(rs.getTimestamp("promo_start")));
            } catch (Exception ignored) {
            }
            try {
                m.put("promoEnd", fmt(rs.getTimestamp("promo_end")));
            } catch (Exception ignored) {
            }
            double list = parseMoneySoft(m.get("author"));
            m.put("listPriceYuan", list);
            boolean active = isPromoActive(m);
            m.put("promoActive", active);
            if (active) {
                double promo = parseMoneySoft(m.get("promoPrice"));
                m.put("priceYuan", promo > 0 ? promo : list);
            } else {
                m.put("priceYuan", list);
            }
        }
        if (usesDedicatedSpecNote()) {
            try {
                m.put("specNote", safeStr(rs, "spec_note"));
            } catch (Exception ignored) {
                m.put("specNote", "");
            }
        }
        if (hasItemColumn("price")) {
            try {
                double p = rs.getDouble("price");
                if (!rs.wasNull()) m.put("priceYuan", p);
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("price_unit")) {
            try {
                m.put("priceUnit", safeStr(rs, "price_unit"));
            } catch (Exception ignored) {
                m.put("priceUnit", "");
            }
        }
        if (hasItemColumn("free_ship_yuan")) {
            try {
                double v = rs.getDouble("free_ship_yuan");
                if (!rs.wasNull()) m.put("freeShipYuan", v);
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("open_hours")) {
            try {
                m.put("openHours", safeStr(rs, "open_hours"));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("presale_note")) {
            try {
                m.put("presaleNote", safeStr(rs, "presale_note"));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("shelf_on")) {
            try {
                m.put("shelfOn", fmt(rs.getTimestamp("shelf_on")));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("shelf_off")) {
            try {
                m.put("shelfOff", fmt(rs.getTimestamp("shelf_off")));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("publish_at")) {
            try {
                m.put("publishAt", fmt(rs.getTimestamp("publish_at")));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("unpublish_at")) {
            try {
                m.put("unpublishAt", fmt(rs.getTimestamp("unpublish_at")));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("series_id")) {
            try {
                long sid = rs.getLong("series_id");
                if (!rs.wasNull()) m.put("seriesId", sid);
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("series_ord")) {
            try {
                m.put("seriesOrd", rs.getInt("series_ord"));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("origin_kind")) {
            try {
                m.put("originKind", safeStr(rs, "origin_kind"));
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("access_password")) {
            try {
                String pw = safeStr(rs, "access_password");
                m.put("accessPasswordSet", pw != null && !pw.isBlank());
                // 管理端可带回明文以便改口令；公开路径 redact 会剥掉
                if (pw != null && !pw.isBlank()) m.put("accessPassword", pw);
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("stall_score")) {
            try {
                double v = rs.getDouble("stall_score");
                if (!rs.wasNull()) m.put("stallScore", v);
            } catch (Exception ignored) {
            }
        }
        m.put("coverUrl", rs.getString("cover_url"));
        m.put("createdAt", fmt(rs.getTimestamp("created_at")));
        if (galleryEnabled && hasGalleryJson()) {
            try {
                String raw = rs.getString("gallery_json");
                m.put("galleryImages", parseGallery(raw));
            } catch (Exception e) {
                m.put("galleryImages", List.of());
            }
        }
        putDetailAttrs(m, rs);
        if (roomEquipmentEnabled) {
            try {
                m.put("equipmentNames", listItemEquipmentNames(rs.getLong("id")));
            } catch (Exception e) {
                m.put("equipmentNames", List.of());
            }
        }
        if (hasStartAt()) m.put("startAt", fmt(rs.getTimestamp("start_at")));
        if (hasEndAt()) m.put("endAt", fmt(rs.getTimestamp("end_at")));
        if (hasApplyDeadline()) m.put("applyDeadlineAt", fmt(rs.getTimestamp("apply_deadline_at")));
        if (hasMutexCode()) {
            try {
                m.put("mutexCode", rs.getString("mutex_code") == null ? "" : rs.getString("mutex_code"));
            } catch (Exception ignored) {
                m.put("mutexCode", "");
            }
        }
        if (hasDeletedAt()) {
            try {
                m.put("deletedAt", fmt(rs.getTimestamp("deleted_at")));
            } catch (Exception ignored) {
                m.put("deletedAt", null);
            }
        }
        if (hasCheckinCode()) {
            try {
                m.put("checkinCode", rs.getString("checkin_code") == null ? "" : rs.getString("checkin_code"));
            } catch (Exception ignored) {
                m.put("checkinCode", "");
            }
        }
        putOptStr(m, rs, "publisher", "publisher");
        putOptStr(m, rs, "call_no", "callNo");
        putOptStr(m, rs, "condition_grade", "conditionGrade");
        putOptStr(m, rs, "seller_note", "sellerNote");
        putOptStr(m, rs, "buy_notice", "buyNotice");
        putOptInt(m, rs, "need_permit", "needPermit");
        putOptInt(m, rs, "month_limit", "monthLimit");
        putOptInt(m, rs, "pity_n", "pityN");
        putOptNum(m, rs, "deposit_yuan", "depositYuan");
        putOptStr(m, rs, "rent_stage", "rentStage");
        putOptStr(m, rs, "digital_kind", "digitalKind");
        putOptInt(m, rs, "sell_by_weight", "sellByWeight");
        putOptStr(m, rs, "weight_unit", "weightUnit");
        putOptStr(m, rs, "spicy_level", "spicyLevel");
        putOptInt(m, rs, "is_vegetarian", "isVegetarian");
        putOptInt(m, rs, "requires_training", "requiresTraining");
        putOptStr(m, rs, "owner_name", "ownerName");
        putOptStr(m, rs, "owner_username", "ownerUsername");
        putOptStr(m, rs, "stage", "stage");
        putOptNum(m, rs, "credit", "credit");
        putOptNum(m, rs, "service_hours", "serviceHours");
        putOptInt(m, rs, "seat_capacity", "seatCapacity");
        putOptInt(m, rs, "seat_rows", "seatRows");
        putOptInt(m, rs, "seat_cols", "seatCols");
        putOptStr(m, rs, "fee_rule", "feeRule");
        putOptStr(m, rs, "stylist_name", "stylistName");
        putOptInt(m, rs, "duration_sec", "durationSec");
        putOptInt(m, rs, "release_year", "releaseYear");
        putOptStr(m, rs, "region", "region");
        putOptStr(m, rs, "summary", "summary");
        putOptStr(m, rs, "harvest_on", "harvestOn");
        putOptStr(m, rs, "item_kind", "itemKind");
        putOptStr(m, rs, "holding_loc", "holdingLoc");
        putOptStr(m, rs, "campus_zone", "campusZone");
        putOptStr(m, rs, "shelf_no", "shelfNo");
        putOptStr(m, rs, "batch_no", "batchNo");
        putOptStr(m, rs, "expire_on", "expireOn");
        putOptStr(m, rs, "eval_open_on", "evalOpenOn");
        putOptStr(m, rs, "eval_close_on", "evalCloseOn");
        putOptStr(m, rs, "promo_size", "promoSize");
        putOptStr(m, rs, "hang_place", "hangPlace");
        putOptStr(m, rs, "meeting_on", "meetingOn");
        putOptStr(m, rs, "resolution_note", "resolutionNote");
        putOptStr(m, rs, "supplier_contact", "supplierContact");
        putOptStr(m, rs, "allowed_gender", "allowedGender");
        putOptStr(m, rs, "allowed_grades", "allowedGrades");
        putOptStr(m, rs, "maintain_due", "maintainDue");
        putOptStr(m, rs, "loan_org", "loanOrg");
        putOptStr(m, rs, "clc_code", "clcCode");
        putOptStr(m, rs, "calib_cert_url", "calibCertUrl");
        putOptStr(m, rs, "calib_due", "calibDue");
        putOptStr(m, rs, "repair_ticket_no", "repairTicketNo");
        putOptStr(m, rs, "slot_status", "slotStatus");
        putOptStr(m, rs, "building_zone", "buildingZone");
        putOptStr(m, rs, "bounty_note", "bountyNote");
        putOptStr(m, rs, "textbook", "textbook");
        putOptStr(m, rs, "day_itinerary", "dayItinerary");
        putOptStr(m, rs, "leader_contact", "leaderContact");
        putOptStr(m, rs, "meeting_point", "meetingPoint");
        putOptStr(m, rs, "checkin_place", "checkinPlace");
        putOptStr(m, rs, "maintain_from", "maintainFrom");
        putOptStr(m, rs, "maintain_to", "maintainTo");
        putOptStr(m, rs, "admin_note", "adminNote");
        putOptStr(m, rs, "dept_intro", "deptIntro");
        putOptStr(m, rs, "slot_kind", "slotKind");
        putOptStr(m, rs, "queue_estimate_hint", "queueEstimateHint");
        putOptStr(m, rs, "pass_hint", "passHint");
        putOptInt(m, rs, "min_duration_minutes", "minDurationMinutes");
        putOptInt(m, rs, "service_minutes", "serviceMinutes");
        putOptStr(m, rs, "taboo_note", "tabooNote");
        putOptStr(m, rs, "room_kind", "roomKind");
        putOptStr(m, rs, "pickup_nav_url", "pickupNavUrl");
        putOptStr(m, rs, "return_nav_url", "returnNavUrl");

        putOptStr(m, rs, "course_kind", "courseKind");
        putOptStr(m, rs, "prereq_code", "prereqCode");
        putOptInt(m, rs, "min_group_size", "minGroupSize");
        putOptStr(m, rs, "session_group", "sessionGroup");
        putOptStr(m, rs, "apply_invite_code", "applyInviteCode");
        putOptStr(m, rs, "quiet_start", "quietStart");
        putOptStr(m, rs, "quiet_end", "quietEnd");
        putOptNum(m, rs, "max_issue_copies", "maxIssueCopies");
        putOptNum(m, rs, "train_hours_total", "trainHoursTotal");
        putOptStr(m, rs, "inspect_expire_on", "inspectExpireOn");
        putOptNum(m, rs, "budget_total", "budgetTotal");
        putOptInt(m, rs, "visit_slot_cap", "visitSlotCap");
        putOptInt(m, rs, "absent_warn_n", "absentWarnN");
        putOptInt(m, rs, "hide_eval_result", "hideEvalResult");
        putOptInt(m, rs, "sign_remark_visible", "signRemarkVisible");
        putOptInt(m, rs, "parking_mutex", "parkingMutex");
        putOptInt(m, rs, "exam_pass_min", "examPassMin");
        putOptNum(m, rs, "teaching_weight", "teachingWeight");
        putOptNum(m, rs, "attitude_weight", "attitudeWeight");
        putOptNum(m, rs, "content_weight", "contentWeight");
        putOptStr(m, rs, "mid_due_on", "midDueOn");
        putOptStr(m, rs, "final_due_on", "finalDueOn");
        putOptStr(m, rs, "sponsor_note", "sponsorNote");
        putOptStr(m, rs, "group_price_note", "groupPriceNote");
        putOptNum(m, rs, "fee_yuan", "feeYuan");
        putOptNum(m, rs, "min_age", "minAge");
        putOptNum(m, rs, "max_age", "maxAge");
        putOptStr(m, rs, "lost_category", "lostCategory");
        putOptInt(m, rs, "view_count", "viewCount");
        putOptInt(m, rs, "play_count", "playCount");
        putOptStr(m, rs, "off_shelf_reason", "offShelfReason");
        putOptStr(m, rs, "reject_reason", "rejectReason");
        putOptInt(m, rs, "age_years", "ageYears");
        putOptStr(m, rs, "ideal_city", "idealCity");
        putOptInt(m, rs, "ideal_age_min", "idealAgeMin");
        putOptInt(m, rs, "ideal_age_max", "idealAgeMax");
        putOptStr(m, rs, "album_audit_status", "albumAuditStatus");
        putOptStr(m, rs, "intro_pack_url", "introPackUrl");
        putOptStr(m, rs, "skill_tags", "skillTags");
        putOptInt(m, rs, "quota_cap", "quotaCap");
        putOptStr(m, rs, "start_campus", "startCampus");
        putOptStr(m, rs, "end_campus", "endCampus");
        putOptStr(m, rs, "via_points", "viaPoints");
        putOptStr(m, rs, "share_note", "shareNote");
        putOptStr(m, rs, "pref_note", "prefNote");
        putOptInt(m, rs, "luggage_count", "luggageCount");
        putOptNum(m, rs, "fare_total_yuan", "fareTotalYuan");
        putOptInt(m, rs, "remind_before_minutes", "remindBeforeMinutes");
        putOptStr(m, rs, "share_code", "shareCode");
        putOptStr(m, rs, "artist", "artist");
        putOptStr(m, rs, "album", "album");
        putOptStr(m, rs, "lyrics", "lyrics");
        putOptInt(m, rs, "is_cover", "isCover");
        putOptInt(m, rs, "download_count", "downloadCount");
        putOptInt(m, rs, "pin_top", "pinTop");
        putOptInt(m, rs, "essence", "essence");
        putOptInt(m, rs, "locked", "locked");
        putOptStr(m, rs, "college", "college");
        putOptStr(m, rs, "plan_url", "planUrl");
        putOptStr(m, rs, "volunteer_role", "volunteerRole");
        putOptStr(m, rs, "admit_mode", "admitMode");
        putOptStr(m, rs, "seat_zones", "seatZones");
        putOptInt(m, rs, "survey_form_id", "surveyFormId");
        putOptStr(m, rs, "weather_note", "weatherNote");
        putOptStr(m, rs, "single_room_note", "singleRoomNote");
        putOptStr(m, rs, "tags", "tags");
        putOptStr(m, rs, "lead_source", "leadSource");
        putOptStr(m, rs, "payment_plan", "paymentPlan");
        putOptStr(m, rs, "location_desc", "locationDesc");
        putOptStr(m, rs, "fund_form", "fundForm");
        putOptStr(m, rs, "hire_dept", "hireDept");
        putOptStr(m, rs, "price_history", "priceHistory");
        putOptStr(m, rs, "vr_url", "vrUrl");
        try {
            m.put("foundAt", fmt(rs.getTimestamp("found_at")));
        } catch (Exception ignored) {
        }
        try {
            m.put("publishedAt", fmt(rs.getTimestamp("published_at")));
        } catch (Exception ignored) {
        }
        return m;
    }

    private static void putOptStr(Map<String, Object> m, java.sql.ResultSet rs, String col, String key) {
        try {
            String v = rs.getString(col);
            if (v != null) m.put(key, v);
        } catch (Exception ignored) {
        }
    }

    private static void putOptInt(Map<String, Object> m, java.sql.ResultSet rs, String col, String key) {
        try {
            int v = rs.getInt(col);
            if (!rs.wasNull()) m.put(key, v);
        } catch (Exception ignored) {
        }
    }

    private static void putOptNum(Map<String, Object> m, java.sql.ResultSet rs, String col, String key) {
        try {
            double v = rs.getDouble(col);
            if (!rs.wasNull()) m.put(key, v);
        } catch (Exception ignored) {
        }
    }

    private static boolean isSoftDeleted(Map<String, Object> m) {
        if (!softDeleteEnabled || !hasDeletedAt()) return false;
        Object d = m.get("deletedAt");
        return d != null && !String.valueOf(d).isBlank() && !"null".equalsIgnoreCase(String.valueOf(d));
    }

    private static Map<String, Object> enrichItem(Map<String, Object> b) {
        Map<String, Object> m = new LinkedHashMap<>(b);
        if (multiCategoryActive()) {
            long id = toLong(b.get("id"));
            String dimSel = hasDimensionColumn() ? ", c.dimension" : "";
            List<Map<String, Object>> cats = db().query(
                    "SELECT c.id, c.name" + dimSel + " FROM " + CAT + " c JOIN " + ITEM_CAT
                            + " ic ON ic.category_id=c.id WHERE ic.item_id=? ORDER BY c.id",
                    (rs, i) -> {
                        Map<String, Object> row = new LinkedHashMap<>();
                        row.put("id", rs.getLong("id"));
                        row.put("name", rs.getString("name"));
                        if (hasDimensionColumn()) {
                            try {
                                row.put("dimension", rs.getString("dimension"));
                            } catch (Exception ignored) {
                            }
                        }
                        return row;
                    },
                    id);
            List<Long> ids = new ArrayList<>();
            List<String> names = new ArrayList<>();
            for (Map<String, Object> c : cats) {
                ids.add(toLong(c.get("id")));
                names.add(str(c.get("name")));
            }
            m.put("categoryIds", ids);
            m.put("categoryNames", names);
            m.put("categories", cats);
            m.put("categoryName", String.join("、", names));
            if (!ids.isEmpty()) {
                m.put("categoryId", ids.get(0));
            }
        } else {
            long cid = toLong(b.get("categoryId"));
            List<String> names = db().query(
                    "SELECT name FROM " + CAT + " WHERE id=?", (rs, i) -> rs.getString(1), cid);
            m.put("categoryName", names.isEmpty() ? "" : names.get(0));
        }
        m.put("deleted", isSoftDeleted(m));
        if (shopMarketplaceEnabled && hasOwnerUsername()) {
            String owner = str(b.get("ownerUsername"));
            if (!owner.isBlank()) {
                m.put("shopName", resolveShopName(owner));
            }
        }
        if (tagsEnabled()) {
            long id = toLong(b.get("id"));
            List<Map<String, Object>> tags = db().query(
                    "SELECT t.id, t.name FROM " + TAG + " t JOIN " + ITEM_TAG + " it ON it.tag_id=t.id "
                            + "WHERE it." + itemTagFk + "=? ORDER BY t.id",
                    (rs, i) -> {
                        Map<String, Object> row = new LinkedHashMap<>();
                        row.put("id", rs.getLong("id"));
                        row.put("name", rs.getString("name"));
                        return row;
                    }, id);
            List<Long> ids = new ArrayList<>();
            List<String> tnames = new ArrayList<>();
            for (Map<String, Object> t : tags) {
                ids.add(toLong(t.get("id")));
                tnames.add(str(t.get("name")));
            }
            m.put("tagIds", ids);
            m.put("tagNames", tnames);
            m.put("tags", tags);
        }
        return m;
    }

    /** 多店展示名：优先店铺名称，否则昵称（供 SeatStore 等横切复用）。 */
    public static String shopDisplayName(String ownerUsername) {
        return resolveShopName(ownerUsername);
    }

    /** 多店：优先店铺名称，否则昵称。 */
    private static String resolveShopName(String ownerUsername) {
        try {
            com.thesis.service.UserStore.Profile p = com.thesis.service.UserStore.get(ownerUsername);
            if (p == null) return ownerUsername;
            if (p.extras != null) {
                String shop = p.extras.get("shopName");
                if (shop != null && !shop.isBlank()) return shop.trim();
            }
            if (p.nickname != null && !p.nickname.isBlank()) return p.nickname.trim();
            return ownerUsername;
        } catch (Exception e) {
            return ownerUsername;
        }
    }

    /** 门户/推荐等非管理端：去掉签到码等口令字段；有访问口令时隐藏正文。 */
    public static void redactSensitiveForPublic(Map<String, Object> item) {
        if (item == null) return;
        item.remove("checkinCode");
        item.remove("adminNote");
        item.remove("accessPassword");
        if (Boolean.TRUE.equals(item.get("accessPasswordSet")) || "1".equals(String.valueOf(item.get("accessPasswordSet")))) {
            item.put("contentLocked", true);
            item.put("isbn", "");
            item.put("content", "");
            item.put("body", "");
        }
        // 相册未通过前不对公开侧展示图集
        if (hasItemColumn("album_audit_status")) {
            String st = str(item.get("albumAuditStatus")).trim().toLowerCase();
            if ("pending".equals(st) || "rejected".equals(st)) {
                item.put("galleryImages", List.of());
                item.put("albumHidden", true);
            }
        }
    }

    /** 会话已解锁口令时恢复正文（详情接口用）。 */
    public static void restoreContentIfUnlocked(Map<String, Object> item, boolean unlocked) {
        if (item == null || !unlocked) return;
        item.put("contentLocked", false);
        Map<String, Object> raw = getItemAdmin(toLong(item.get("id")));
        if (raw == null) return;
        if (raw.get("isbn") != null) item.put("isbn", raw.get("isbn"));
        if (raw.get("content") != null) item.put("content", raw.get("content"));
        item.remove("accessPassword");
    }

    public static boolean checkAccessPassword(long id, String password) {
        if (id <= 0 || !hasItemColumn("access_password")) return true;
        try {
            String expect = db().queryForObject(
                    "SELECT access_password FROM " + ITEM + " WHERE id=?", String.class, id);
            if (expect == null || expect.isBlank()) return true;
            String got = password == null ? "" : password.trim();
            return expect.equals(got);
        } catch (Exception e) {
            return false;
        }
    }

    /** 文章公开时通知专栏订阅者。 */
    public static void notifyCategoryFollowersIfPublic(long id) {
        Map<String, Object> raw = getItemRaw(id);
        if (raw == null) return;
        if (!"available".equals(str(raw.get("status")))) return;
        long cat = toLong(raw.get("categoryId"));
        String owner = str(raw.get("ownerUsername"));
        if (owner.isBlank()) owner = str(raw.get("author"));
        try {
            com.thesis.service.CategoryFollowStore.notifyFollowers(
                    cat, owner, id, str(raw.get("title")));
        } catch (Exception ignored) {
        }
    }

    /** 作者主页：有 owner_username 按归属，否则关键词=作者登录名。 */
    public static Map<String, Object> pageByAuthor(String authorUsername, int page, int size) {
        String u = authorUsername == null ? "" : authorUsername.trim();
        if (u.isBlank()) {
            Map<String, Object> empty = new LinkedHashMap<>();
            empty.put("list", List.of());
            empty.put("total", 0);
            empty.put("page", page < 1 ? 1 : page);
            empty.put("size", size < 1 ? 10 : size);
            return empty;
        }
        if (hasOwnerUsername()) {
            return pageItems(null, null, null, null, false, page, size, true, u);
        }
        return pageItems(u, null, null, null, false, page, size, true, null);
    }

    /** 年月归档（created_at）。 */
    public static Map<String, Object> pageByYearMonth(
            Integer year, Integer month, String keyword, Long categoryId, int page, int size) {
        expirePastStarts();
        if (page < 1) page = 1;
        if (size < 1) size = 10;
        StringBuilder where = new StringBuilder(" WHERE status='available'");
        List<Object> args = new ArrayList<>();
        if (hasDeletedAt()) where.append(" AND deleted_at IS NULL");
        if (year != null && year > 0) {
            where.append(" AND YEAR(created_at)=?");
            args.add(year);
            if (month != null && month >= 1 && month <= 12) {
                where.append(" AND MONTH(created_at)=?");
                args.add(month);
            }
        }
        if (categoryId != null && categoryId > 0) {
            where.append(" AND category_id=?");
            args.add(categoryId);
        }
        appendKeywordSearch(where, args, keyword);
        Integer total = db().queryForObject(
                "SELECT COUNT(*) FROM " + ITEM + where, Integer.class, args.toArray());
        int t = total == null ? 0 : total;
        List<Object> pageArgs = new ArrayList<>(args);
        pageArgs.add(size);
        pageArgs.add((page - 1L) * size);
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM " + ITEM + where + catalogOrderBy() + " LIMIT ? OFFSET ?",
                (rs, i) -> mapItemRow(rs),
                pageArgs.toArray());
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("list", list);
        out.put("total", t);
        out.put("page", page);
        out.put("size", size);
        return out;
    }

    /** 系列文上一篇/下一篇。 */
    public static Map<String, Object> seriesNeighbors(long id) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("prev", null);
        out.put("next", null);
        if (id <= 0 || !hasItemColumn("series_id")) return out;
        Map<String, Object> raw = getItemRaw(id);
        if (raw == null) return out;
        long seriesId = toLong(raw.get("seriesId"));
        if (seriesId <= 0) return out;
        int ord = 0;
        try {
            ord = Integer.parseInt(str(raw.get("seriesOrd")));
        } catch (Exception ignored) {
        }
        String ordCol = hasItemColumn("series_ord") ? "series_ord" : "id";
        try {
            List<Map<String, Object>> prev = db().query(
                    "SELECT id, title FROM " + ITEM
                            + " WHERE series_id=? AND status='available' AND id<>?"
                            + " AND (" + ordCol + "<? OR (" + ordCol + "=? AND id<?))"
                            + " ORDER BY " + ordCol + " DESC, id DESC LIMIT 1",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("id", rs.getLong("id"));
                        m.put("title", rs.getString("title"));
                        return m;
                    },
                    seriesId, id, ord, ord, id);
            if (!prev.isEmpty()) out.put("prev", prev.get(0));
            List<Map<String, Object>> next = db().query(
                    "SELECT id, title FROM " + ITEM
                            + " WHERE series_id=? AND status='available' AND id<>?"
                            + " AND (" + ordCol + ">? OR (" + ordCol + "=? AND id>?))"
                            + " ORDER BY " + ordCol + " ASC, id ASC LIMIT 1",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("id", rs.getLong("id"));
                        m.put("title", rs.getString("title"));
                        return m;
                    },
                    seriesId, id, ord, ord, id);
            if (!next.isEmpty()) out.put("next", next.get(0));
        } catch (Exception ignored) {
        }
        return out;
    }

    @SuppressWarnings("unchecked")
    public static void redactSensitiveListForPublic(Object listOrPage) {
        if (listOrPage instanceof Map<?, ?> page) {
            Object list = page.get("list");
            if (list instanceof List<?> rows) {
                for (Object row : rows) {
                    if (row instanceof Map<?, ?> m) {
                        redactSensitiveForPublic((Map<String, Object>) m);
                    }
                }
            }
            return;
        }
        if (listOrPage instanceof List<?> rows) {
            for (Object row : rows) {
                if (row instanceof Map<?, ?> m) {
                    redactSensitiveForPublic((Map<String, Object>) m);
                }
            }
        }
    }

    public static boolean hasScheduleColumns() {
        return hasStartAt() && hasEndAt();
    }

    public static boolean hasStartAt() {
        if (hasStartAt == null) hasStartAt = hasItemColumn("start_at");
        return hasStartAt;
    }

    /** 过档期：仅 start→过开始下架；有 end（查寝窗等）→过结束下架；另叠 expire_on 日期下架。 */
    public static int expirePastStarts() {
        int n = 0;
        if (hasEndAt()) {
            try {
                n += db().update(
                        "UPDATE " + ITEM + " SET status='unavailable' "
                                + "WHERE status='available' AND end_at IS NOT NULL AND end_at <= NOW()");
            } catch (Exception ignored) {
            }
        } else if (hasStartAt()) {
            try {
                n += db().update(
                        "UPDATE " + ITEM + " SET status='unavailable' "
                                + "WHERE status='available' AND start_at IS NOT NULL AND start_at <= NOW()");
            } catch (Exception ignored) {
            }
        }
        n += expirePastExpireOn();
        n += applyShelfSchedule();
        n += applyPublishSchedule();
        return n;
    }

    /** 定时发布 / 定时撤回（publish_at / unpublish_at）。 */
    public static int applyPublishSchedule() {
        int n = 0;
        if (hasItemColumn("unpublish_at")) {
            try {
                n += db().update(
                        "UPDATE " + ITEM + " SET status='unavailable' "
                                + "WHERE status='available' AND unpublish_at IS NOT NULL AND unpublish_at <= NOW()");
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("publish_at")) {
            try {
                n += db().update(
                        "UPDATE " + ITEM + " SET status='available' "
                                + "WHERE status IN ('unavailable','pending_publish') AND publish_at IS NOT NULL AND publish_at <= NOW()"
                                + " AND (unpublish_at IS NULL OR unpublish_at > NOW())");
            } catch (Exception ignored) {
            }
        }
        return n;
    }

    /** 到点上架 / 下架（shelf_on / shelf_off）。 */
    public static int applyShelfSchedule() {
        int n = 0;
        if (hasItemColumn("shelf_off")) {
            try {
                n += db().update(
                        "UPDATE " + ITEM + " SET status='unavailable' "
                                + "WHERE status='available' AND shelf_off IS NOT NULL AND shelf_off <= NOW()");
            } catch (Exception ignored) {
            }
        }
        if (hasItemColumn("shelf_on")) {
            try {
                String stockOk = hasItemColumn("stock") ? " AND IFNULL(stock,0)>0" : "";
                n += db().update(
                        "UPDATE " + ITEM + " SET status='available' "
                                + "WHERE status='unavailable' AND shelf_on IS NOT NULL AND shelf_on <= NOW()"
                                + " AND (shelf_off IS NULL OR shelf_off > NOW())" + stockOk);
            } catch (Exception ignored) {
            }
        }
        return n;
    }

    /** 规格库存：同名在售兄弟行库存一览。 */
    public static List<Map<String, Object>> listSiblingSpecStock(long itemId) {
        Map<String, Object> self = getItemRaw(itemId);
        if (self == null) return List.of();
        String title = str(self.get("title")).trim();
        if (title.isBlank()) return List.of();
        String specExpr = hasItemColumn("spec_note") ? "IFNULL(spec_note,'')" : "''";
        try {
            return db().query(
                    "SELECT id, title, stock, status, " + specExpr + " AS spec_note FROM " + ITEM
                            + " WHERE title=? AND id<>? AND status<>'pending_review' AND status<>'rejected'"
                            + " ORDER BY id ASC LIMIT 20",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("id", rs.getLong("id"));
                        m.put("title", rs.getString("title"));
                        m.put("stock", rs.getInt("stock"));
                        m.put("status", rs.getString("status"));
                        m.put("specNote", rs.getString("spec_note") == null ? "" : rs.getString("spec_note"));
                        return m;
                    },
                    title, itemId);
        } catch (Exception e) {
            return List.of();
        }
    }

    /**
     * 招聘岗位等：expire_on（yyyy-MM-dd）到期自动下架。
     * 列表/详情入口会顺带跑，答辩可演示「过期岗位不再出现」。
     */
    public static int expirePastExpireOn() {
        if (!hasItemColumn("expire_on")) return 0;
        try {
            if (hasItemColumn("stage")) {
                // 失物等：到期同时把「招领中」标为已下架；其它 stage 语义不动
                db().update(
                        "UPDATE " + ITEM + " SET stage='已下架' "
                                + "WHERE status='available' AND stage IN ('招领中','招领','') "
                                + "AND expire_on IS NOT NULL AND TRIM(expire_on)<>'' "
                                + "AND LEFT(TRIM(expire_on),10) <= DATE_FORMAT(CURDATE(),'%Y-%m-%d')");
            }
            return db().update(
                    "UPDATE " + ITEM + " SET status='unavailable' "
                            + "WHERE status='available' AND expire_on IS NOT NULL AND TRIM(expire_on)<>'' "
                            + "AND LEFT(TRIM(expire_on),10) <= DATE_FORMAT(CURDATE(),'%Y-%m-%d')");
        } catch (Exception e) {
            return 0;
        }
    }

    /**
     * 合同/许可/年检：日期列临近到期前 N 天站内信提醒管理端（每档一次）。
     * N 来自 TicketStore.notifyArchiveExpireDays；缺列或未开则 no-op。
     */
    public static void addTrainHours(long id, double hours) {
        if (id <= 0 || !(hours > 0)) return;
        if (!hasItemColumn("train_hours_total")) {
            throw new IllegalStateException("系统未配置累计培训学时字段");
        }
        try {
            int n = db().update(
                    "UPDATE " + ITEM + " SET train_hours_total=IFNULL(train_hours_total,0)+? WHERE id=?",
                    hours, id);
            if (n <= 0) {
                throw new IllegalStateException("累计培训学时写入失败");
            }
        } catch (IllegalStateException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("累计培训学时写入失败", e);
        }
    }

    public static int maybeNotifyExpireSoon() {
        return notifyExpireSoonOn("expire_on")
                + notifyExpireSoonOn("inspect_expire_on")
                + notifyExpireSoonOn("mid_due_on")
                + notifyExpireSoonOn("final_due_on");
    }

    private static int notifyExpireSoonOn(String dateCol) {
        if (!Set.of("expire_on", "inspect_expire_on", "mid_due_on", "final_due_on").contains(dateCol)) return 0;
        int days = TicketStore.notifyArchiveExpireDays;
        if (days <= 0) return 0;
        if (!hasItemColumn(dateCol) || !hasItemColumn("expire_soon_notified_at")) return 0;
        List<Map<String, Object>> rows;
        try {
            rows = db().queryForList(
                    "SELECT id, title, " + dateCol + " AS expire_on FROM " + ITEM
                            + " WHERE status='available' "
                            + "AND " + dateCol + " IS NOT NULL AND TRIM(" + dateCol + ")<>'' "
                            + "AND LEFT(TRIM(" + dateCol + "),10) > DATE_FORMAT(CURDATE(),'%Y-%m-%d') "
                            + "AND LEFT(TRIM(" + dateCol + "),10) <= DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL ? DAY),'%Y-%m-%d') "
                            + "AND expire_soon_notified_at IS NULL "
                            + "LIMIT 50",
                    days);
        } catch (Exception e) {
            return 0;
        }
        if (rows == null || rows.isEmpty()) return 0;
        List<Map<String, Object>> admins;
        try {
            admins = UserStore.listManaged("admin", "subadmins", null);
        } catch (Exception e) {
            admins = List.of();
        }
        if (admins == null || admins.isEmpty()) return 0;
        int notified = 0;
        Timestamp ts = Timestamp.valueOf(LocalDateTime.now());
        for (Map<String, Object> row : rows) {
            long id = 0L;
            Object idObj = row.get("id");
            if (idObj instanceof Number n) id = n.longValue();
            else {
                try { id = Long.parseLong(String.valueOf(idObj)); } catch (Exception ignored) {}
            }
            if (id <= 0) continue;
            String title = row.get("title") == null ? "" : String.valueOf(row.get("title")).trim();
            if (title.isBlank()) title = "档案#" + id;
            String expireOn = row.get("expire_on") == null ? "" : String.valueOf(row.get("expire_on")).trim();
            if (expireOn.length() > 10) expireOn = expireOn.substring(0, 10);
            String body = "inspect_expire_on".equals(dateCol)
                    ? "「" + title + "」年检将于 " + expireOn + " 到期，请及时办理。"
                    : "mid_due_on".equals(dateCol)
                    ? "「" + title + "」中期材料节点为 " + expireOn + "，请及时提交。"
                    : "final_due_on".equals(dateCol)
                    ? "「" + title + "」结题材料节点为 " + expireOn + "，请及时提交。"
                    : "「" + title + "」将于 " + expireOn + " 到期，请及时办理续签或延期。";
            String msgTitle = TicketStore.allowContractExpireRemind && "expire_on".equals(dateCol)
                    ? "合同续签提醒"
                    : "即将到期提醒";
            int sent = 0;
            for (Map<String, Object> admin : admins) {
                String un = admin.get("username") == null ? "" : String.valueOf(admin.get("username")).trim();
                if (un.isBlank()) continue;
                try {
                    com.thesis.service.MessageStore.send(un, msgTitle, body, "archive", id);
                    sent++;
                } catch (Exception ignored) {
                }
            }
            if (TicketStore.allowContractExpireRemind && "expire_on".equals(dateCol)) {
                try {
                    List<String> owners = com.thesis.capability.TicketSql.db().query(
                            "SELECT DISTINCT username FROM " + TicketStore.TICKET
                                    + " WHERE " + TicketStore.itemFkColumn()
                                    + "=? AND status IN ('approved','returned')",
                            (rs, i) -> TicketSql.str(rs.getString("username")),
                            id);
                    if (owners != null) {
                        for (String un : owners) {
                            if (un == null || un.isBlank()) continue;
                            try {
                                com.thesis.service.MessageStore.send(un.trim(), msgTitle, body, "archive", id);
                                sent++;
                            } catch (Exception ignored) {
                            }
                        }
                    }
                } catch (Exception ignored) {
                }
            }
            if (sent <= 0) continue;
            try {
                db().update(
                        "UPDATE " + ITEM + " SET expire_soon_notified_at=? WHERE id=?",
                        ts, id);
                notified++;
            } catch (Exception ignored) {
            }
        }
        return notified;
    }

    /** 档期已关闭：有结束时间看 end；否则看 start（出发/开场）。 */
    static boolean isScheduleClosed(Map<String, Object> item) {
        if (item == null) return false;
        if (hasEndAt()) return isPastEndValue(item.get("endAt"));
        if (hasStartAt()) return isPastStartValue(item.get("startAt"));
        return false;
    }

    static boolean isPastStart(Map<String, Object> item) {
        return isPastStartValue(item == null ? null : item.get("startAt"));
    }

    private static boolean isPastStartValue(Object raw) {
        return isPastTs(raw);
    }

    private static boolean isPastEndValue(Object raw) {
        return isPastTs(raw);
    }

    private static boolean isPastTs(Object raw) {
        if (raw == null) return false;
        String sa = String.valueOf(raw).trim();
        if (sa.isBlank() || "null".equalsIgnoreCase(sa)) return false;
        try {
            String norm = sa.length() >= 19 ? sa.substring(0, 19) : sa;
            LocalDateTime t = LocalDateTime.parse(norm.replace(' ', 'T'));
            return !t.isAfter(LocalDateTime.now());
        } catch (Exception e) {
            try {
                LocalDateTime t = LocalDateTime.parse(sa, FMT);
                return !t.isAfter(LocalDateTime.now());
            } catch (Exception ignored) {
                // 脏时间：视为已过，标为不可用
                return true;
            }
        }
    }

    private static String availStatus(int stock, Object startAt, Object endAt) {
        if (stock <= 0) return "unavailable";
        if (hasEndAt() && isPastEndValue(endAt)) return "unavailable";
        if (!hasEndAt() && hasStartAt() && isPastStartValue(startAt)) return "unavailable";
        return "available";
    }

    public static boolean hasEndAt() {
        if (hasEndAt == null) hasEndAt = hasItemColumn("end_at");
        return hasEndAt;
    }

    public static boolean hasApplyDeadline() {
        if (hasApplyDeadline == null) hasApplyDeadline = hasItemColumn("apply_deadline_at");
        return hasApplyDeadline;
    }

    public static boolean hasMutexCode() {
        if (hasMutexCode == null) hasMutexCode = hasItemColumn("mutex_code");
        return hasMutexCode;
    }

    public static boolean hasDeletedAt() {
        if (hasDeletedAt == null) hasDeletedAt = hasItemColumn("deleted_at");
        return hasDeletedAt;
    }

    public static boolean hasCheckinCode() {
        if (hasCheckinCode == null) hasCheckinCode = hasItemColumn("checkin_code");
        return hasCheckinCode;
    }

    public static boolean hasOwnerUsername() {
        if (hasOwnerUsername == null) hasOwnerUsername = hasItemColumn("owner_username");
        return hasOwnerUsername;
    }

    public static boolean hasGalleryJson() {
        if (hasGalleryJson == null) hasGalleryJson = hasItemColumn("gallery_json");
        return hasGalleryJson;
    }

    public static void ensureGalleryColumn() {
        if (hasGalleryJson()) return;
        try {
            db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `gallery_json` TEXT NULL");
            hasGalleryJson = true;
        } catch (Exception ignored) {
            hasGalleryJson = hasItemColumn("gallery_json");
        }
    }

    public static boolean hasDetailJson() {
        if (hasDetailJson == null) hasDetailJson = hasItemColumn("detail_json");
        return hasDetailJson;
    }

    /** 扩展属性写入真实列；旧包仍可能只有 detail_json。 */
    public static void ensureDetailAttrColumns() {
        for (String key : detailAttrKeys) {
            String col = detailAttrColumn(key);
            if (col.isBlank() || hasItemColumn(col)) continue;
            String ddl = detailAttrSqlDdl(detailAttrTypes.getOrDefault(key, "string"));
            try {
                db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `" + col + "` " + ddl);
            } catch (Exception ignored) {
                // 并发或已存在：再探测一次
            }
        }
    }

    /** @deprecated 旧包回退探测；请勿再补 detail_json 列 */
    public static void ensureDetailColumn() {
        hasDetailJson = hasItemColumn("detail_json");
    }

    private static List<String> parseDetailKeys(String keysCsv, Map<String, String> typesOut) {
        if (keysCsv == null || keysCsv.isBlank()) return List.of();
        List<String> keys = new ArrayList<>();
        for (String part : keysCsv.split(",")) {
            String raw = part == null ? "" : part.trim();
            if (raw.isBlank()) continue;
            String key = raw;
            String type = "string";
            int colon = raw.indexOf(':');
            if (colon > 0) {
                key = raw.substring(0, colon).trim();
                String t = raw.substring(colon + 1).trim().toLowerCase();
                if ("number".equals(t) || "date".equals(t) || "string".equals(t)) type = t;
            }
            if (!key.matches("[A-Za-z][A-Za-z0-9]{0,31}") || keys.contains(key)) continue;
            keys.add(key);
            if (typesOut != null) typesOut.put(key, type);
        }
        return List.copyOf(keys);
    }

    private static String detailAttrColumn(String key) {
        if (key == null || key.isBlank()) return "";
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < key.length(); i++) {
            char c = key.charAt(i);
            if (Character.isUpperCase(c) && i > 0) sb.append('_');
            sb.append(Character.toLowerCase(c));
        }
        String col = sb.toString();
        return col.matches("[a-z][a-z0-9_]{0,47}") ? col : "";
    }

    private static String detailAttrSqlDdl(String fieldType) {
        if ("date".equals(fieldType)) return "DATE NULL";
        if ("number".equals(fieldType)) return "DECIMAL(10,2) NULL";
        return "VARCHAR(80) DEFAULT ''";
    }

    private static Object detailAttrSqlValue(String key, String value) {
        String type = detailAttrTypes.getOrDefault(key, "string");
        if ("number".equals(type)) {
            if (value == null || value.isBlank()) return null;
            try {
                return new java.math.BigDecimal(value);
            } catch (Exception e) {
                throw new IllegalStateException("详情属性数值格式不正确");
            }
        }
        if ("date".equals(type)) {
            if (value == null || value.isBlank()) return null;
            String s = value.trim();
            if (s.length() >= 10) s = s.substring(0, 10);
            try {
                return java.sql.Date.valueOf(s);
            } catch (Exception e) {
                throw new IllegalStateException("详情属性日期格式不正确");
            }
        }
        if (value == null) return "";
        return value.length() > 80 ? value.substring(0, 80) : value;
    }

    private static void writeDetailAttrs(long id, Map<String, Object> patch, Map<String, Object> current) {
        if (!detailAttrsEnabled || detailAttrKeys.isEmpty() || patch == null) return;
        boolean hit = false;
        for (String key : detailAttrKeys) {
            if (patch.containsKey(key)) {
                hit = true;
                break;
            }
        }
        if (!hit) return;
        boolean wroteCol = false;
        boolean needJsonFallback = false;
        Map<String, String> bag = new LinkedHashMap<>();
        for (String key : detailAttrKeys) {
            String col = detailAttrColumn(key);
            Object prev = current == null ? null : current.get(key);
            if (prev != null) bag.put(key, String.valueOf(prev));
            if (!patch.containsKey(key) || patch.get(key) == null) {
                if (col.isBlank() || !hasItemColumn(col)) needJsonFallback = true;
                continue;
            }
            String value = String.valueOf(patch.get(key)).trim();
            bag.put(key, value);
            if (!col.isBlank() && hasItemColumn(col)) {
                try {
                    db().update("UPDATE " + ITEM + " SET `" + col + "`=? WHERE id=?", detailAttrSqlValue(key, value), id);
                    wroteCol = true;
                } catch (IllegalStateException e) {
                    throw e;
                } catch (Exception e) {
                    throw new IllegalStateException("详情属性保存失败");
                }
            } else {
                needJsonFallback = true;
            }
        }
        if (wroteCol && !needJsonFallback) return;
        if (!hasDetailJson()) {
            if (!wroteCol) {
                throw new IllegalStateException("系统未配置详情属性字段，无法保存");
            }
            return;
        }
        try {
            db().update(
                    "UPDATE " + ITEM + " SET detail_json=? WHERE id=?",
                    new ObjectMapper().writeValueAsString(bag), id);
        } catch (Exception e) {
            throw new IllegalStateException("详情属性保存失败");
        }
    }

    private static void putDetailAttrs(Map<String, Object> row, java.sql.ResultSet rs) {
        if (!detailAttrsEnabled || detailAttrKeys.isEmpty()) return;
        for (String key : detailAttrKeys) {
            String col = detailAttrColumn(key);
            if (col.isBlank()) continue;
            try {
                String v = rs.getString(col);
                if (v != null && !v.isBlank()) row.put(key, v);
            } catch (Exception ignored) {
            }
        }
        if (!hasDetailJson()) return;
        try {
            String raw = rs.getString("detail_json");
            if (raw == null || raw.isBlank()) return;
            Map<String, Object> bag = new ObjectMapper().readValue(raw, new TypeReference<>() {});
            for (String key : detailAttrKeys) {
                if (row.containsKey(key)) continue;
                Object value = bag.get(key);
                if (value != null) row.put(key, String.valueOf(value));
            }
        } catch (Exception ignored) {
        }
    }

    public static boolean hasEquipmentJson() {
        return hasItemEquipmentTable();
    }

    public static void ensureEquipmentColumn() {
        /* 关联表已在建表脚本中提供，请勿再 ALTER 补 equipment_json */
    }

    private static boolean hasItemEquipmentTable() {
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.tables "
                            + "WHERE table_schema=DATABASE() AND table_name='item_equipment'",
                    Integer.class);
            return n != null && n > 0;
        } catch (Exception e) {
            return false;
        }
    }

    private static void replaceItemEquipment(long itemId, Object raw) {
        if (!hasItemEquipmentTable()) {
            throw new IllegalStateException("系统未配置配套设施表，无法保存");
        }
        List<String> names = equipmentNamesOf(raw);
        db().update("DELETE FROM item_equipment WHERE item_id=?", itemId);
        for (String name : names) {
            Long eid = db().queryForObject(
                    "SELECT id FROM sys_equipment_dict WHERE name=? AND enabled=1 LIMIT 1",
                    Long.class, name);
            if (eid != null) {
                db().update(
                        "INSERT IGNORE INTO item_equipment (item_id, equipment_id) VALUES (?,?)",
                        itemId, eid);
            }
        }
    }

    private static List<String> listItemEquipmentNames(long itemId) {
        if (!hasItemEquipmentTable()) return List.of();
        try {
            return db().query(
                    "SELECT d.name FROM item_equipment ie "
                            + "JOIN sys_equipment_dict d ON d.id=ie.equipment_id "
                            + "WHERE ie.item_id=? ORDER BY d.sort_order, d.id",
                    (rs, i) -> rs.getString("name"),
                    itemId);
        } catch (Exception e) {
            return List.of();
        }
    }

    private static List<String> equipmentNamesOf(Object raw) {
        List<String> names = new ArrayList<>();
        if (raw instanceof List<?> list) {
            for (Object o : list) {
                if (o == null) continue;
                String u = String.valueOf(o).trim();
                if (!u.isBlank()) names.add(u);
                if (names.size() >= 20) break;
            }
            return names;
        }
        if (raw != null) {
            String s = String.valueOf(raw).trim();
            if (s.startsWith("[")) names.addAll(parseEquipment(s));
        }
        return names;
    }

    /** 标题前缀联想（搜索辅助）。 */
    public static List<Map<String, Object>> suggestTitles(String q, int limit) {
        if (limit < 1) limit = 8;
        if (limit > 20) limit = 20;
        String prefix = q == null ? "" : q.trim();
        if (prefix.isBlank()) return List.of();
        if (prefix.length() > 64) prefix = prefix.substring(0, 64);
        String where = " WHERE title LIKE ?";
        List<Object> args = new ArrayList<>();
        args.add(prefix + "%");
        if (hasDeletedAt() && softDeleteEnabled) {
            where += " AND deleted_at IS NULL";
        }
        if (publishReviewEnabled || shopMarketplaceEnabled) {
            where += " AND status='available'";
        }
        args.add(limit);
        try {
            return db().query(
                    "SELECT id, title, cover_url FROM " + ITEM + where + " ORDER BY id DESC LIMIT ?",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("id", rs.getLong("id"));
                        m.put("title", rs.getString("title"));
                        m.put("coverUrl", rs.getString("cover_url"));
                        m.put("value", rs.getString("title"));
                        return m;
                    },
                    args.toArray());
        } catch (Exception e) {
            return List.of();
        }
    }

    private static List<String> parseGallery(String raw) {
        if (raw == null || raw.isBlank()) return List.of();
        try {
            List<String> list = new ObjectMapper().readValue(raw, new TypeReference<>() {});
            if (list == null) return List.of();
            List<String> out = new ArrayList<>();
            for (String s : list) {
                if (s == null) continue;
                String u = s.trim();
                if (!u.isBlank()) out.add(u);
                if (out.size() >= 9) break;
            }
            return out;
        } catch (Exception e) {
            return List.of();
        }
    }

    private static List<String> parseEquipment(String raw) {
        if (raw == null || raw.isBlank()) return List.of();
        try {
            List<String> list = new ObjectMapper().readValue(raw, new TypeReference<>() {});
            if (list == null) return List.of();
            List<String> out = new ArrayList<>();
            for (String s : list) {
                if (s == null) continue;
                String u = s.trim();
                if (!u.isBlank()) out.add(u);
                if (out.size() >= 20) break;
            }
            return out;
        } catch (Exception e) {
            return List.of();
        }
    }

    private static String toGalleryJson(Object raw) {
        List<String> urls = new ArrayList<>();
        if (raw instanceof List<?> list) {
            for (Object o : list) {
                if (o == null) continue;
                String u = String.valueOf(o).trim();
                if (!u.isBlank()) urls.add(u);
                if (urls.size() >= 9) break;
            }
        } else if (raw != null) {
            String s = String.valueOf(raw).trim();
            if (!s.isBlank()) {
                try {
                    urls.addAll(parseGallery(s.startsWith("[") ? s : "[]"));
                } catch (Exception ignored) {
                }
            }
        }
        try {
            return new ObjectMapper().writeValueAsString(urls);
        } catch (Exception e) {
            return "[]";
        }
    }

    /** 互斥码：缺列时补上（选课等场景 schema 也应带此列） */
    public static void ensureMutexColumn() {
        if (hasMutexCode()) return;
        try {
            db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `mutex_code` VARCHAR(32) NOT NULL DEFAULT ''");
            hasMutexCode = true;
        } catch (Exception ignored) {
            hasMutexCode = hasItemColumn("mutex_code");
        }
    }

    public static void ensureSoftDeleteColumn() {
        if (hasDeletedAt()) return;
        try {
            db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `deleted_at` DATETIME NULL");
            hasDeletedAt = true;
        } catch (Exception ignored) {
            hasDeletedAt = hasItemColumn("deleted_at");
        }
    }

    public static void ensureCheckinCodeColumn() {
        if (hasCheckinCode()) return;
        try {
            db().execute("ALTER TABLE `" + ITEM + "` ADD COLUMN `checkin_code` VARCHAR(16) NOT NULL DEFAULT ''");
            hasCheckinCode = true;
        } catch (Exception ignored) {
            hasCheckinCode = hasItemColumn("checkin_code");
        }
    }

    public static List<Map<String, Object>> listTags() {
        if (!tagsEnabled()) return List.of();
        return db().query(
                "SELECT id, name FROM " + TAG + " ORDER BY id",
                (rs, i) -> {
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("id", rs.getLong("id"));
                    row.put("name", rs.getString("name"));
                    return row;
                });
    }

    @SuppressWarnings("unchecked")
    private static void syncItemTags(long itemId, Object raw) {
        if (!tagsEnabled()) return;
        syncJunctionIds(itemId, parseIdList(raw), ITEM_TAG, itemTagFk, "tag_id");
    }

    private static void syncItemCategories(long itemId, Object raw) {
        if (!multiCategoryActive()) return;
        syncJunctionIds(itemId, parseIdList(raw), ITEM_CAT, "item_id", "category_id");
    }

    private static void syncJunctionIds(
            long itemId, List<Long> ids, String junction, String itemFk, String catFk) {
        db().update("DELETE FROM " + junction + " WHERE " + itemFk + "=?", itemId);
        for (Long cid : ids) {
            try {
                db().update(
                        "INSERT INTO " + junction + " (" + itemFk + ", " + catFk + ") VALUES (?,?)",
                        itemId, cid);
            } catch (Exception ignored) {
            }
        }
    }

    @SuppressWarnings("unchecked")
    private static List<Long> parseIdList(Object raw) {
        List<Long> ids = new ArrayList<>();
        if (raw instanceof List<?> list) {
            for (Object o : list) {
                long id = toLong(o);
                if (id > 0) ids.add(id);
            }
        } else if (raw instanceof String s && !s.isBlank()) {
            for (String part : s.split("[,\\s]+")) {
                try {
                    long id = Long.parseLong(part.trim());
                    if (id > 0) ids.add(id);
                } catch (Exception ignored) {
                }
            }
        }
        return ids;
    }

    private static boolean hasCategoryColumn(String col) {
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=? AND COLUMN_NAME=?",
                    Integer.class, CAT, col);
            return n != null && n > 0;
        } catch (Exception e) {
            return false;
        }
    }

    /** 标价物理列：走区间筛，禁止塞进关键词 LIKE（商城单价糊弄成搜框）。 */
    private static boolean authorColumnIsMoney() {
        String c = authorColumn();
        if (c == null || c.isBlank()) return false;
        String n = c.trim().toLowerCase(Locale.ROOT);
        return "price_yuan".equals(n) || "fee_yuan".equals(n);
    }

    private static void appendPriceRangeFilter(
            StringBuilder where, List<Object> args, BigDecimal priceMin, BigDecimal priceMax) {
        if (!authorColumnIsMoney()) return;
        String col = authorColumn();
        if (priceMin != null && priceMin.compareTo(BigDecimal.ZERO) >= 0) {
            where.append(" AND ").append(col).append(" >= ?");
            args.add(priceMin);
        }
        if (priceMax != null && priceMax.compareTo(BigDecimal.ZERO) >= 0) {
            where.append(" AND ").append(col).append(" <= ?");
            args.add(priceMax);
        }
    }

    /** 关键词：名称/作者列/编号列；金额列不进 LIKE，改走价区间。 */
    private static void appendKeywordSearch(StringBuilder where, List<Object> args, String keyword) {
        if (keyword == null || keyword.isBlank()) return;
        String like = "%" + keyword.trim() + "%";
        List<String> cols = new ArrayList<>();
        cols.add("title");
        if (!authorColumnIsMoney()) {
            cols.add(authorColumn());
        }
        cols.add(isbnColumn());
        if (hasItemColumn("region")) cols.add("region");
        if (hasItemColumn("harvest_on")) cols.add("CAST(harvest_on AS CHAR)");
        StringBuilder or = new StringBuilder();
        for (String c : cols) {
            if (or.length() > 0) or.append(" OR ");
            or.append(c).append(" LIKE ?");
            args.add(like);
        }
        where.append(" AND (").append(or).append(")");
    }

    private static boolean hasItemColumn(String col) {
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=? AND COLUMN_NAME=?",
                    Integer.class, ITEM, col);
            return n != null && n > 0;
        } catch (Exception e) {
            return false;
        }
    }

    private static Timestamp parseTs(Object o) {
        return parseTs(o, false);
    }

    /** @param endOfDay 纯日期（YYYY-MM-DD）时取当日 23:59:59（报名截止） */
    private static Timestamp parseTs(Object o, boolean endOfDay) {
        if (o == null) return null;
        String s = String.valueOf(o).trim();
        if (s.isBlank() || "null".equalsIgnoreCase(s)) return null;
        try {
            if (s.contains("T")) s = s.replace('T', ' ');
            if (s.length() == 10) {
                s = s + (endOfDay ? " 23:59:59" : " 00:00:00");
            } else if (s.length() == 16) {
                s = s + ":00";
            }
            return Timestamp.valueOf(LocalDateTime.parse(s.substring(0, Math.min(19, s.length())), FMT));
        } catch (Exception e) {
            try {
                return Timestamp.valueOf(s.substring(0, Math.min(19, s.length())));
            } catch (Exception e2) {
                throw new IllegalStateException("时间格式无效", e2);
            }
        }
    }

    public static void adjustStock(long itemId, int delta) {
        Map<String, Object> book = getItemRaw(itemId);
        if (book == null || isSoftDeleted(book)) throw new IllegalStateException("对象不存在");
        if (delta == 0) return;
        // 条件更新：MySQL 同句内后写 status 读到已更新的 stock；扣减要求 stock 够
        int n;
        if (delta < 0) {
            n = db().update(
                    "UPDATE " + ITEM
                            + " SET stock=stock+?, status=IF(stock>0,'available','unavailable') WHERE id=? AND stock>=?",
                    delta, itemId, -delta);
        } else {
            n = db().update(
                    "UPDATE " + ITEM + " SET stock=stock+?, status='available' WHERE id=?",
                    delta, itemId);
        }
        if (n <= 0) throw new IllegalStateException(stockShortage(0));
        syncOccupyStageWithStock(itemId, delta);
        try {
            com.thesis.service.SeatStore.syncShowSaleStatus(itemId);
        } catch (Exception ignored) {
        }
        if (delta < 0 && stockWarnNotify) {
            maybeNotifyLowStock(itemId);
        }
        if (delta > 0) {
            try {
                StockNotifyStore.notifyRestock(itemId);
            } catch (Exception ignored) {
            }
        }
    }

    /** 扣减后库存低于预警值 → 站内信提醒总管（启用库存预警通知）。 */
    private static void maybeNotifyLowStock(long itemId) {
        Map<String, Object> book = getItemRaw(itemId);
        if (book == null) return;
        int stock = toInt(book.get("stock"));
        if (stock >= stockWarnBelow) return;
        String title = str(book.get("title")).trim();
        if (title.isBlank()) title = "档案#" + itemId;
        try {
            com.thesis.service.MessageStore.notifyAdmins(
                    "库存预警",
                    "「" + title + "」当前库存 " + stock + "，已低于预警值 " + stockWarnBelow + "，请及时补货。",
                    "archive",
                    itemId);
        } catch (Exception ignored) {
        }
    }

    /**
     * 发布前预检（Controller 调用）。同日同标题已有行程则视为重复；
     * 写入起终点后由 {@link #assertNoDuplicateCarpoolTrip(long)} 再精检。
     */
    public static boolean isDuplicateTrip(String username, String title, String startAt) {
        if (!hasItemColumn("start_at") || !hasOwnerUsername()) return false;
        String owner = username == null ? "" : username.trim();
        String start = startAt == null ? "" : startAt.trim();
        String t = title == null ? "" : title.trim();
        if (owner.isBlank() || start.isBlank()) return false;
        String day = start.length() >= 10 ? start.substring(0, 10) : start;
        try {
            if (!t.isBlank()) {
                Integer n = db().queryForObject(
                        "SELECT COUNT(*) FROM " + ITEM
                                + " WHERE owner_username=? AND status IN ('available','pending_review')"
                                + " AND DATE(start_at)=DATE(?) AND title=?",
                        Integer.class, owner, day, t);
                return n != null && n > 0;
            }
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM " + ITEM
                            + " WHERE owner_username=? AND status IN ('available','pending_review')"
                            + " AND DATE(start_at)=DATE(?)",
                    Integer.class, owner, day);
            return n != null && n > 0;
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * 同一车主相近出发时间的行程不可重复发布（同日 + 起终点一致）。
     */
    private static void assertNoDuplicateCarpoolTrip(long itemId) {
        if (!hasItemColumn("start_at") || !hasOwnerUsername()) return;
        Map<String, Object> cur = getItemRaw(itemId);
        if (cur == null) return;
        String owner = str(cur.get("ownerUsername")).trim();
        String startAt = str(cur.get("startAt")).trim();
        if (owner.isBlank() || startAt.isBlank()) return;
        String day = startAt.length() >= 10 ? startAt.substring(0, 10) : startAt;
        String startCampus = hasItemColumn("start_campus") ? str(cur.get("startCampus")).trim() : "";
        String endCampus = hasItemColumn("end_campus") ? str(cur.get("endCampus")).trim() : "";
        try {
            String sql = "SELECT COUNT(*) FROM " + ITEM
                    + " WHERE owner_username=? AND id<>? AND status IN ('available','pending_review')"
                    + " AND DATE(start_at)=DATE(?)";
            Integer n;
            if (!startCampus.isBlank() && !endCampus.isBlank()
                    && hasItemColumn("start_campus") && hasItemColumn("end_campus")) {
                n = db().queryForObject(
                        sql + " AND start_campus=? AND end_campus=?",
                        Integer.class, owner, itemId, day, startCampus, endCampus);
            } else {
                n = db().queryForObject(sql, Integer.class, owner, itemId, day);
            }
            if (n != null && n > 0) {
                throw new IllegalStateException("你已发布相近出发时间的同行行程，请勿重复发布。");
            }
        } catch (IllegalStateException e) {
            throw e;
        } catch (Exception ignored) {
            // 列缺失或日期解析失败时不拦发布
        }
    }

    /**
     * 出发前提醒扫——按 remind_before_minutes 通知车主与已确认乘客（站内信）。
     */
    public static int remindDepartSweep() {
        if (!hasStartAt() || !hasItemColumn("remind_before_minutes")
                || !hasItemColumn("depart_reminded_at")) {
            return 0;
        }
        List<Map<String, Object>> rows;
        try {
            rows = db().query(
                    "SELECT id, title, owner_username, start_at, remind_before_minutes FROM " + ITEM
                            + " WHERE status='available' AND remind_before_minutes>0"
                            + " AND depart_reminded_at IS NULL"
                            + " AND start_at > NOW()"
                            + " AND start_at <= DATE_ADD(NOW(), INTERVAL remind_before_minutes MINUTE)",
                    (rs, i) -> {
                        Map<String, Object> row = new LinkedHashMap<>();
                        row.put("id", rs.getLong("id"));
                        row.put("title", rs.getString("title"));
                        row.put("owner", rs.getString("owner_username"));
                        row.put("startAt", fmt(rs.getTimestamp("start_at")));
                        return row;
                    });
        } catch (Exception e) {
            return 0;
        }
        int n = 0;
        for (Map<String, Object> row : rows) {
            long id = ((Number) row.get("id")).longValue();
            String title = str(row.get("title")).trim();
            if (title.isBlank()) title = "行程#" + id;
            String body = "「" + title + "」将于 " + row.get("startAt") + " 出发，请按时到达约定地点。";
            try {
                String owner = str(row.get("owner")).trim();
                if (!owner.isBlank()) {
                    com.thesis.service.MessageStore.send(owner, "出发提醒", body, "archive", id);
                }
                try {
                    List<String> riders = TicketStore.listApprovedUsernamesForItem(id);
                    for (String u : riders) {
                        if (u == null || u.isBlank() || u.equals(owner)) continue;
                        com.thesis.service.MessageStore.send(u, "出发提醒", body, "archive", id);
                    }
                } catch (Exception ignored) {
                }
                db().update("UPDATE " + ITEM + " SET depart_reminded_at=NOW() WHERE id=?", id);
                n++;
            } catch (Exception ignored) {
            }
        }
        return n;
    }

    /**
     * 床位占用皮：stock 扣至 0 且 stage 为「空闲」→「已分配」；回补且为「已分配」→「空闲」。
     * 线路报名皮：stock 扣至 0 且 stage 为「开放报名」→「满员」；回补且为「满员」→「开放报名」。
     * 已出团/下架/维修中等其它 stage 语义不动。
     */
    private static void syncOccupyStageWithStock(long itemId, int delta) {
        if (!hasItemColumn("stage")) return;
        Map<String, Object> book = getItemRaw(itemId);
        if (book == null || !book.containsKey("stage")) return;
        String stage = str(book.get("stage")).trim();
        int stock = toInt(book.get("stock"));
        try {
            if (delta < 0 && stock <= 0 && (stage.isEmpty() || "空闲".equals(stage))) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "已分配", itemId);
            } else if (delta > 0 && stock > 0 && "已分配".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "空闲", itemId);
            } else if (delta < 0 && stock <= 0 && ("在库".equals(stage) || stage.isEmpty())) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "借出", itemId);
            } else if (delta > 0 && stock > 0 && "借出".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "在库", itemId);
            } else if (delta < 0 && stock <= 0 && "开放报名".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "满员", itemId);
            } else if (delta > 0 && stock > 0 && "满员".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "开放报名", itemId);
            } else if (delta < 0 && stock <= 0 && "开放".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "已满", itemId);
            } else if (delta > 0 && stock > 0 && "已满".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "开放", itemId);
            } else if (delta < 0 && stock <= 0 && "招募中".equals(stage)) {
                // 满员自动关招募
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "已满员", itemId);
            } else if (delta > 0 && stock > 0 && "已满员".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "招募中", itemId);
            } else if (delta < 0 && stock <= 0
                    && ("招领中".equals(stage) || "招领".equals(stage) || stage.isEmpty())) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "已认领", itemId);
            } else if (delta > 0 && stock > 0 && "已认领".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET stage=? WHERE id=?", "招领中", itemId);
            }
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("同步档案阶段失败", e);
        }
    }

    /** 线路报名：手改 stage 为满员/已出团/下架时同步 status=unavailable；改回开放报名且有余位则 available。 */
    private static void syncSignupStageAvailability(long id, int stock) {
        Map<String, Object> book = getItemRaw(id);
        if (book == null || !book.containsKey("stage")) return;
        String audit = str(book.get("status")).trim();
        if ("pending_review".equals(audit) || "rejected".equals(audit)) {
            return;
        }
        String stage = str(book.get("stage")).trim();
        try {
            if ("满员".equals(stage) || "已出团".equals(stage) || "下架".equals(stage)
                    || "已满员".equals(stage) || "已满".equals(stage)) {
                db().update("UPDATE " + ITEM + " SET status='unavailable' WHERE id=?", id);
            } else if (("开放报名".equals(stage) || "招募中".equals(stage) || "开放".equals(stage))
                    && stock > 0) {
                db().update("UPDATE " + ITEM + " SET status='available' WHERE id=?", id);
            }
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("同步报名状态失败", e);
        }
    }

    public static long countItems() {
        return countItems(null);
    }

    /** @param ownerUsername 多店商家只计本店商品；超管/单店传 null */
    public static long countItems(String ownerUsername) {
        String owner = ownerUsername == null ? "" : ownerUsername.trim();
        boolean byOwner = !owner.isBlank() && hasOwnerUsername();
        if (softDeleteEnabled && hasDeletedAt()) {
            if (byOwner) {
                Long n = db().queryForObject(
                        "SELECT COUNT(*) FROM " + ITEM + " WHERE deleted_at IS NULL AND owner_username=?",
                        Long.class,
                        owner);
                return n == null ? 0 : n;
            }
            Long n = db().queryForObject(
                    "SELECT COUNT(*) FROM " + ITEM + " WHERE deleted_at IS NULL", Long.class);
            return n == null ? 0 : n;
        }
        if (byOwner) {
            Long n = db().queryForObject(
                    "SELECT COUNT(*) FROM " + ITEM + " WHERE owner_username=?", Long.class, owner);
            return n == null ? 0 : n;
        }
        Long n = db().queryForObject("SELECT COUNT(*) FROM " + ITEM, Long.class);
        return n == null ? 0 : n;
    }

    public static long sumStock() {
        if (softDeleteEnabled && hasDeletedAt()) {
            Long n = db().queryForObject(
                    "SELECT COALESCE(SUM(stock),0) FROM " + ITEM + " WHERE deleted_at IS NULL", Long.class);
            return n == null ? 0 : n;
        }
        Long n = db().queryForObject("SELECT COALESCE(SUM(stock),0) FROM " + ITEM, Long.class);
        return n == null ? 0 : n;
    }

    public static long countCategories() {
        Long n = db().queryForObject("SELECT COUNT(*) FROM " + CAT, Long.class);
        return n == null ? 0 : n;
    }

    /** 分类库存柱状图：名称 + 库存合计。 */
    public static List<Map<String, Object>> stockByCategory(int limit) {
        return stockByCategory(limit, null);
    }

    /** @param ownerUsername 非空且有 owner_username 列时只合计该店主商品 */
    public static List<Map<String, Object>> stockByCategory(int limit, String ownerUsername) {
        int lim = Math.max(1, Math.min(limit, 20));
        try {
            boolean byOwner = ownerUsername != null && !ownerUsername.isBlank() && hasOwnerUsername();
            String sql = "SELECT c.name AS name, COALESCE(SUM(i.stock),0) AS value FROM " + CAT + " c"
                    + " LEFT JOIN " + ITEM + " i ON i.category_id=c.id"
                    + (byOwner ? " AND i.owner_username=?" : "")
                    + " GROUP BY c.id, c.name ORDER BY value DESC LIMIT " + lim;
            if (byOwner) {
                return db().query(
                        sql,
                        (rs, i) -> {
                            Map<String, Object> row = new LinkedHashMap<>();
                            row.put("name", rs.getString("name"));
                            row.put("value", rs.getLong("value"));
                            return row;
                        },
                        ownerUsername.trim());
            }
            return db().query(
                    sql,
                    (rs, i) -> {
                        Map<String, Object> row = new LinkedHashMap<>();
                        row.put("name", rs.getString("name"));
                        row.put("value", rs.getLong("value"));
                        return row;
                    });
        } catch (Exception e) {
            return List.of();
        }
    }

    /**
     * 档案字段分组计数（工作台饼图/漏斗：stage、lead_source、rent_stage 等）。
     * 列不存在或查询失败时返回空列表，不炸工作台。
     */
    public static List<Map<String, Object>> countByItemColumn(String column, int limit) {
        if (column == null || column.isBlank() || !hasItemColumn(column.trim())) {
            return List.of();
        }
        String col = column.trim().replaceAll("[^a-zA-Z0-9_]", "");
        if (col.isEmpty() || !hasItemColumn(col)) return List.of();
        int lim = Math.max(1, Math.min(limit, 20));
        try {
            return db().query(
                    "SELECT COALESCE(NULLIF(TRIM(" + col + "),''),'未填') AS name, COUNT(*) AS value FROM " + ITEM
                            + " GROUP BY COALESCE(NULLIF(TRIM(" + col + "),''),'未填')"
                            + " ORDER BY value DESC LIMIT " + lim,
                    (rs, i) -> {
                        Map<String, Object> row = new LinkedHashMap<>();
                        row.put("name", rs.getString("name"));
                        row.put("value", rs.getLong("value"));
                        return row;
                    });
        } catch (Exception ignored) {
            return List.of();
        }
    }

    public static Long findCategoryIdByName(String name) {
        if (name == null || name.isBlank()) return null;
        List<Long> ids = db().query(
                "SELECT id FROM " + CAT + " WHERE name=? LIMIT 1",
                (rs, i) -> rs.getLong(1),
                name.trim());
        return ids.isEmpty() ? null : ids.get(0);
    }

    private static final Set<String> IMPORT_CORE_KEYS = Set.of(
            "title", "author", "isbn", "category", "stock");

    /**
     * CSV 行导入：核心列 title/author/isbn/category/stock，其余列（时段、签到码、扩展字段等）写入 extra。
     * category 按名称匹配，不存在则新建；tags 按标签名解析（找不到则跳过）。
     */
    public static Map<String, Object> importRows(List<Map<String, String>> rows) {
        int ok = 0;
        List<Map<String, Object>> errors = new ArrayList<>();
        if (rows == null) rows = List.of();
        for (int i = 0; i < rows.size(); i++) {
            Map<String, String> row = rows.get(i);
            int lineNo = i + 2;
            String marked = str(row.get("__line")).trim();
            if (!marked.isBlank()) {
                try {
                    lineNo = Integer.parseInt(marked);
                } catch (NumberFormatException ignored) {
                }
            }
            row.remove("__line");
            try {
                String title = str(row.get("title")).trim();
                if (title.isBlank()) throw new IllegalArgumentException("名称不能为空");
                String author = str(row.get("author")).trim();
                String isbn = str(row.get("isbn")).trim();
                String catName = str(row.get("category")).trim();
                if (catName.isBlank()) catName = "未分类";
                Long catId = findCategoryIdByName(catName);
                if (catId == null) {
                    catId = addCategory(catName);
                }
                int stock = 1;
                String stockRaw = str(row.get("stock")).trim();
                if (!stockRaw.isBlank()) {
                    stock = Integer.parseInt(stockRaw.replaceAll("[^0-9\\-]", ""));
                    if (stock < 0) stock = 0;
                }
                Map<String, Object> extra = new LinkedHashMap<>();
                for (Map.Entry<String, String> e : row.entrySet()) {
                    String k = e.getKey();
                    if (k == null || k.startsWith("__") || IMPORT_CORE_KEYS.contains(k)) continue;
                    String v = e.getValue() == null ? "" : e.getValue().trim();
                    if (v.isBlank()) continue;
                    if ("tags".equals(k) || "tag".equals(k) || "tagNames".equals(k)) {
                        List<Long> tagIds = resolveTagIdsByCsv(v);
                        if (!tagIds.isEmpty()) extra.put("tagIds", tagIds);
                        continue;
                    }
                    extra.put(k, v);
                }
                addItem(title, author, isbn, catId, stock, "", extra.isEmpty() ? null : extra);
                ok++;
            } catch (Exception ex) {
                Map<String, Object> err = new LinkedHashMap<>();
                err.put("line", lineNo);
                err.put("message", ex.getMessage() == null ? "导入失败" : ex.getMessage());
                errors.add(err);
                if (errors.size() >= 50) break;
            }
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("ok", ok);
        result.put("fail", errors.size());
        result.put("errors", errors);
        return result;
    }

    /** 标签列：支持 id 或名称（逗号/顿号分隔）；名称未命中则跳过。 */
    private static List<Long> resolveTagIdsByCsv(String raw) {
        List<Long> ids = new ArrayList<>();
        if (raw == null || raw.isBlank() || !tagsEnabled()) return ids;
        for (String part : raw.split("[,，、\\s]+")) {
            String p = part.trim();
            if (p.isEmpty()) continue;
            try {
                long id = Long.parseLong(p);
                if (id > 0) ids.add(id);
                continue;
            } catch (Exception ignored) {
            }
            Long id = findTagIdByName(p);
            if (id != null) ids.add(id);
        }
        return ids;
    }

    private static Long findTagIdByName(String name) {
        if (name == null || name.isBlank() || !tagsEnabled()) return null;
        try {
            List<Long> ids = db().query(
                    "SELECT id FROM " + TAG + " WHERE name=? LIMIT 1",
                    (rs, i) -> rs.getLong(1),
                    name.trim());
            return ids.isEmpty() ? null : ids.get(0);
        } catch (Exception e) {
            return null;
        }
    }

    static String str(Object o) {
        return o == null ? "" : String.valueOf(o);
    }

    private static String safeStr(java.sql.ResultSet rs, String col) {
        try {
            String v = rs.getString(col);
            return v == null ? "" : v;
        } catch (Exception e) {
            return "";
        }
    }
}
