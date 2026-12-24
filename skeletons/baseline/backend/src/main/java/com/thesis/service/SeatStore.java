package com.thesis.service;

import com.thesis.capability.ArchiveStore;
import com.thesis.capability.OrderStore;
import com.thesis.config.JdbcSupport;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.jdbc.support.KeyHolder;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

import java.sql.PreparedStatement;
import java.sql.Statement;
/**
 * 影院选座：场次座位图（排×列可配）、占座并生成订单。
 */
public class SeatStore {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
    private static final int DEFAULT_ROWS = 6;
    private static final int DEFAULT_COLS = 8;
    private static final int MAX_ROWS = 15;
    private static final int MAX_COLS = 16;
    private static boolean enabled;
    private static Boolean tableReady;
    private static Boolean holdColReady;
    private static Boolean seatAttrColReady;
    private static Boolean snackTableReady;
    private static int holdTimeoutMinutes = 10;
    private static int ticketRefundCutoffMinutes = 30;

    private SeatStore() {}

    public static void configure(boolean on) {
        enabled = on;
        tableReady = null;
        holdColReady = null;
        seatAttrColReady = null;
        snackTableReady = null;
    }

    public static void configureHoldTimeoutMinutes(int minutes) {
        holdTimeoutMinutes = Math.max(0, minutes);
    }

    public static void configureTicketRefundCutoffMinutes(int minutes) {
        ticketRefundCutoffMinutes = Math.max(0, minutes);
    }

    public static boolean enabled() {
        return enabled;
    }

    private static JdbcTemplate db() {
        return JdbcSupport.jdbc();
    }

    public static boolean ready() {
        if (!enabled) return false;
        if (tableReady != null) return tableReady;
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.tables "
                            + "WHERE table_schema=DATABASE() AND table_name='cinema_seat'",
                    Integer.class);
            tableReady = n != null && n > 0;
        } catch (Exception e) {
            tableReady = false;
        }
        return tableReady;
    }

    private static void require() {
        if (!ready()) throw new IllegalStateException("选座功能暂不可用");
    }

    private static String clip(String s, int max) {
        if (s == null) return "";
        String t = s.trim();
        return t.length() <= max ? t : t.substring(0, max);
    }

    private static String str(Object o) {
        return o == null ? "" : String.valueOf(o).trim();
    }

    private static int toInt(Object o, int def) {
        if (o == null) return def;
        if (o instanceof Number n) return n.intValue();
        try {
            String s = String.valueOf(o).trim();
            if (s.isBlank()) return def;
            return Integer.parseInt(s);
        } catch (Exception e) {
            return def;
        }
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    /** 座位行列，默认 6×8，最多 15×16。 */
    public static int rowsOf(Map<String, Object> show) {
        return clamp(toInt(show == null ? null : show.get("seatRows"), DEFAULT_ROWS), 1, MAX_ROWS);
    }

    public static int colsOf(Map<String, Object> show) {
        return clamp(toInt(show == null ? null : show.get("seatCols"), DEFAULT_COLS), 1, MAX_COLS);
    }

    private static Map<String, Object> mapShow(ResultSet rs) throws SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("title", rs.getString("title"));
        m.put("author", rs.getString(ArchiveStore.authorColumn()));
        m.put("isbn", rs.getString(ArchiveStore.isbnColumn()));
        m.put("categoryId", rs.getObject("category_id"));
        m.put("stock", rs.getInt("stock"));
        m.put("status", rs.getString("status"));
        m.put("coverUrl", rs.getString("cover_url"));
        try {
            String note = rs.getString("seller_note");
            if (note != null && !note.isBlank()) {
                m.put("sellerNote", note.trim());
            }
        } catch (SQLException ignored) {
            /* 旧库无介绍列 */
        }
        try {
            Object rows = rs.getObject("seat_rows");
            m.put("seatRows", rows == null ? DEFAULT_ROWS : toInt(rows, DEFAULT_ROWS));
        } catch (SQLException e) {
            m.put("seatRows", DEFAULT_ROWS);
        }
        try {
            Object cols = rs.getObject("seat_cols");
            m.put("seatCols", cols == null ? DEFAULT_COLS : toInt(cols, DEFAULT_COLS));
        } catch (SQLException e) {
            m.put("seatCols", DEFAULT_COLS);
        }
        try {
            Timestamp start = rs.getTimestamp("start_at");
            m.put("startAt", start == null ? null : start.toLocalDateTime().format(FMT));
        } catch (SQLException e) {
            m.put("startAt", null);
        }
        try {
            String owner = rs.getString("owner_username");
            if (owner != null && !owner.isBlank()) {
                m.put("ownerUsername", owner.trim());
            }
        } catch (SQLException ignored) {
            /* 单场馆模板无此列 */
        }
        putShowTiers(m, rs);
        return m;
    }

    private static void enrichShowOwner(Map<String, Object> show) {
        if (show == null) return;
        if (!ArchiveStore.shopMarketplaceEnabled() || !ArchiveStore.hasOwnerUsername()) return;
        String owner = str(show.get("ownerUsername"));
        if (owner.isBlank()) return;
        show.put("shopName", ArchiveStore.shopDisplayName(owner));
    }

    /**
     * 多主办方：非超管只能改本方场次座位属性。
     * 单场馆（旗关）不校验归属。
     */
    public static void assertCanManageShow(long showId, String username, boolean superAdmin) {
        require();
        if (!ArchiveStore.shopMarketplaceEnabled() || superAdmin) return;
        Map<String, Object> show = getShow(showId);
        if (show == null) throw new IllegalArgumentException("场次不存在");
        if (!ArchiveStore.hasOwnerUsername()) return;
        String owner = str(show.get("ownerUsername"));
        String uid = clip(username, 64);
        if (owner.isBlank() || uid.isBlank() || !owner.equals(uid)) {
            throw new IllegalStateException("只能维护本方场次的座位");
        }
    }

    private static void enrichShowCategory(Map<String, Object> show) {
        if (show == null) return;
        Object cid = show.get("categoryId");
        if (!(cid instanceof Number n) || n.longValue() <= 0) {
            show.putIfAbsent("categoryName", "");
            return;
        }
        try {
            String name = db().queryForObject(
                    "SELECT name FROM category WHERE id=?", String.class, n.longValue());
            show.put("categoryName", name == null ? "" : name);
        } catch (Exception e) {
            show.putIfAbsent("categoryName", "");
        }
    }

    private static Map<String, Object> mapSeat(ResultSet rs) throws SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("showId", rs.getLong("show_id"));
        m.put("seatCode", rs.getString("seat_code"));
        m.put("status", rs.getString("status"));
        m.put("username", rs.getString("username"));
        m.put("orderId", rs.getObject("order_id"));
        Timestamp sold = rs.getTimestamp("sold_at");
        m.put("soldAt", sold == null ? null : sold.toLocalDateTime().format(FMT));
        try {
            Timestamp hold = rs.getTimestamp("hold_until");
            m.put("holdUntil", hold == null ? null : hold.toLocalDateTime().format(FMT));
        } catch (SQLException e) {
            m.put("holdUntil", null);
        }
        try {
            m.put("heldBy", rs.getString("held_by"));
        } catch (SQLException e) {
            m.put("heldBy", null);
        }
        try {
            String attr = rs.getString("seat_attr");
            m.put("seatAttr", attr == null ? "" : attr.trim());
        } catch (SQLException e) {
            m.put("seatAttr", "");
        }
        return m;
    }

    private static String normalizeSeatAttr(String raw) {
        String a = raw == null ? "" : raw.trim().toLowerCase(Locale.ROOT);
        if ("couple".equals(a) || "accessible".equals(a)) return a;
        return "";
    }

    private static String seatCode(int row, int col) {
        return String.valueOf((char) ('A' + row)) + (col + 1);
    }

    private static List<String> expectedCodes(int rows, int cols) {
        List<String> codes = new ArrayList<>(rows * cols);
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                codes.add(seatCode(r, c));
            }
        }
        return codes;
    }

    /**
     * 按场次排×列同步座位：补缺空闲座、删掉布局外仍空闲的座；已售保留。
     * 无已售时把档案余座对齐为排×列。
     */
    private static void ensureSeatMap(long showId, Map<String, Object> show) {
        int rows = rowsOf(show);
        int cols = colsOf(show);
        List<String> expected = expectedCodes(rows, cols);
        for (String code : expected) {
            db().update(
                    "INSERT IGNORE INTO cinema_seat (show_id, seat_code, status) VALUES (?,?, 'free')",
                    showId, code);
        }
        if (!expected.isEmpty()) {
            String in = expected.stream().map(c -> "?").collect(Collectors.joining(","));
            List<Object> args = new ArrayList<>();
            args.add(showId);
            args.addAll(expected);
            db().update(
                    "DELETE FROM cinema_seat WHERE show_id=? AND status='free' AND seat_code NOT IN (" + in + ")",
                    args.toArray());
        }
        Integer sold = db().queryForObject(
                "SELECT COUNT(*) FROM cinema_seat WHERE show_id=? AND status IN ('sold','held')",
                Integer.class, showId);
        if (sold != null && sold == 0) {
            int capacity = rows * cols;
            Integer cur = db().queryForObject(
                    "SELECT stock FROM cinema_show WHERE id=?", Integer.class, showId);
            if (cur == null || cur != capacity) {
                db().update("UPDATE cinema_show SET stock=? WHERE id=?", capacity, showId);
                show.put("stock", capacity);
            }
        }
        show.put("seatRows", rows);
        show.put("seatCols", cols);
    }

    /** 过开场时间：可售/售罄场次自动标为不可用。 */
    public static int expirePastShows() {
        if (!enabled) return 0;
        if (!ready()) return 0;
        try {
            return db().update(
                    "UPDATE cinema_show SET status='unavailable' "
                            + "WHERE status IN ('available','sold_out') AND start_at IS NOT NULL AND start_at <= NOW()");
        } catch (Exception e) {
            return 0;
        }
    }

    private static boolean holdColReady() {
        if (!ready()) return false;
        if (holdColReady != null) return holdColReady;
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.columns "
                            + "WHERE table_schema=DATABASE() AND table_name='cinema_seat' AND column_name='hold_until'",
                    Integer.class);
            holdColReady = n != null && n > 0;
        } catch (Exception e) {
            holdColReady = false;
        }
        return holdColReady;
    }

    private static boolean seatAttrColReady() {
        if (!ready()) return false;
        if (seatAttrColReady != null) return seatAttrColReady;
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.columns "
                            + "WHERE table_schema=DATABASE() AND table_name='cinema_seat' AND column_name='seat_attr'",
                    Integer.class);
            seatAttrColReady = n != null && n > 0;
        } catch (Exception e) {
            seatAttrColReady = false;
        }
        return seatAttrColReady;
    }

    public static void updateSeatAttrs(long showId, Map<String, String> attrs) {
        require();
        if (!seatAttrColReady()) {
            throw new IllegalStateException("系统未配置座位属性");
        }
        if (showId <= 0) throw new IllegalArgumentException("场次无效");
        Map<String, Object> show = getShow(showId);
        if (show == null) throw new IllegalArgumentException("场次不存在");
        ensureSeatMap(showId, show);
        if (attrs == null || attrs.isEmpty()) return;
        for (Map.Entry<String, String> e : attrs.entrySet()) {
            String code = clip(e.getKey(), 16);
            if (code.isBlank()) continue;
            String attr = normalizeSeatAttr(e.getValue());
            db().update(
                    "UPDATE cinema_seat SET seat_attr=? WHERE show_id=? AND seat_code=?",
                    attr, showId, code);
        }
    }

    public static int releaseExpiredHolds() {
        if (!enabled || !ready() || !holdColReady()) return 0;
        try {
            List<Long> orderIds = db().query(
                    "SELECT DISTINCT order_id FROM cinema_seat WHERE status='held' AND order_id IS NOT NULL "
                            + "AND (hold_until IS NULL OR hold_until<=NOW())",
                    (rs, i) -> rs.getLong(1));
            if (orderIds != null) {
                for (Long id : orderIds) {
                    if (id == null || id <= 0) continue;
                    try {
                        Map<String, Object> order = OrderStore.getOrder(id);
                        if (order != null && "pending".equals(String.valueOf(order.get("status")))) {
                            OrderStore.advance(id, "cancel", null);
                        }
                    } catch (Exception ignored) {
                    }
                }
            }
            return db().update(
                    "UPDATE cinema_seat SET status='free', username=NULL, held_by=NULL, hold_until=NULL, order_id=NULL "
                            + "WHERE status='held' AND (hold_until IS NULL OR hold_until<=NOW())");
        } catch (Exception e) {
            return 0;
        }
    }

    public static int syncSoldOutShows() {
        if (!enabled || !ready()) return 0;
        int n = 0;
        try {
            n += db().update(
                    "UPDATE cinema_show SET status='sold_out' WHERE stock<=0 "
                            + "AND status IN ('available','unavailable') "
                            + "AND (start_at IS NULL OR start_at > NOW())");
            n += db().update(
                    "UPDATE cinema_show SET status='available' WHERE stock>0 AND status='sold_out' "
                            + "AND (start_at IS NULL OR start_at > NOW())");
        } catch (Exception e) {
            return n;
        }
        return n;
    }

    public static void syncShowSaleStatus(long showId) {
        if (!enabled || !ready() || showId <= 0) return;
        try {
            db().update(
                    "UPDATE cinema_show SET status='sold_out' WHERE id=? AND stock<=0 "
                            + "AND status IN ('available','unavailable') "
                            + "AND (start_at IS NULL OR start_at > NOW())",
                    showId);
            db().update(
                    "UPDATE cinema_show SET status='available' WHERE id=? AND stock>0 AND status='sold_out' "
                            + "AND (start_at IS NULL OR start_at > NOW())",
                    showId);
        } catch (Exception ignored) {
        }
    }

    public static void assertOrderRefundOpen(long orderId) {
        if (!enabled || ticketRefundCutoffMinutes <= 0 || orderId <= 0) return;
        if (!OrderStore.enabled()) return;
        Map<String, Object> order = OrderStore.getOrder(orderId);
        if (order == null) return;
        Object linesObj = order.get("lines");
        if (!(linesObj instanceof List<?> lines) || lines.isEmpty()) return;
        for (Object raw : lines) {
            if (!(raw instanceof Map<?, ?> line)) continue;
            Object iid = line.get("itemId");
            if (!(iid instanceof Number n)) continue;
            Map<String, Object> show = getShow(n.longValue());
            if (show == null) continue;
            if (isPastRefundCutoff(show)) {
                throw new IllegalStateException(
                        "开场前 " + ticketRefundCutoffMinutes + " 分钟内不可退票");
            }
        }
    }

    private static boolean isPastRefundCutoff(Map<String, Object> show) {
        if (ticketRefundCutoffMinutes <= 0) return false;
        LocalDateTime start = parseStart(str(show.get("startAt")));
        if (start == null) return false;
        return !LocalDateTime.now().isBefore(start.minusMinutes(ticketRefundCutoffMinutes));
    }

    private static LocalDateTime parseStart(String sa) {
        if (sa == null || sa.isBlank()) return null;
        try {
            String norm = sa.length() >= 19 ? sa.substring(0, 19) : sa;
            return LocalDateTime.parse(norm.replace(' ', 'T'));
        } catch (Exception e) {
            try {
                return LocalDateTime.parse(sa, FMT);
            } catch (Exception ignored) {
                return null;
            }
        }
    }

    private static boolean isPastStart(Map<String, Object> show) {
        String sa = str(show == null ? null : show.get("startAt"));
        if (sa.isBlank()) return false;
        try {
            String norm = sa.length() >= 19 ? sa.substring(0, 19) : sa;
            LocalDateTime t = LocalDateTime.parse(norm.replace(' ', 'T'));
            return !t.isAfter(LocalDateTime.now());
        } catch (Exception e) {
            try {
                LocalDateTime t = LocalDateTime.parse(sa, FMT);
                return !t.isAfter(LocalDateTime.now());
            } catch (Exception ignored) {
                // 脏 start_at：视为已过，禁止选座
                return true;
            }
        }
    }

    /** 管理端改排×列后可显式同步（getMap/purchase 也会自动同步）。 */
    public static void syncLayout(long showId) {
        if (!enabled || showId <= 0) return;
        if (!ready()) {
            throw new IllegalStateException("选座功能暂不可用，无法同步布局");
        }
        try {
            Map<String, Object> show = getShow(showId);
            if (show == null) {
                throw new IllegalStateException("场次不存在，无法同步选座布局");
            }
            ensureSeatMap(showId, show);
            syncShowSaleStatus(showId);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("同步选座布局失败", e);
        }
    }

    public static List<Map<String, Object>> listOpenShows() {
        require();
        expirePastShows();
        releaseExpiredHolds();
        syncSoldOutShows();
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM cinema_show WHERE status='available' AND stock>0 "
                        + "AND (start_at IS NULL OR start_at > NOW()) ORDER BY id DESC",
                (rs, i) -> mapShow(rs));
        enrichSoldCounts(list);
        for (Map<String, Object> show : list) {
            enrichShowCategory(show);
            enrichShowOwner(show);
        }
        return list;
    }

    /** 已售座位数，供「热卖」头图按真销量取，不是列表第一条。 */
    private static void enrichSoldCounts(List<Map<String, Object>> shows) {
        if (shows == null || shows.isEmpty()) return;
        for (Map<String, Object> show : shows) {
            show.put("soldCount", 0);
        }
        try {
            List<Map<String, Object>> rows = db().query(
                    "SELECT show_id AS showId, COUNT(*) AS soldCount FROM cinema_seat "
                            + "WHERE status='sold' GROUP BY show_id",
                    (rs, i) -> {
                        Map<String, Object> m = new LinkedHashMap<>();
                        m.put("showId", rs.getLong("showId"));
                        m.put("soldCount", rs.getInt("soldCount"));
                        return m;
                    });
            Map<Long, Integer> byId = new HashMap<>();
            for (Map<String, Object> row : rows) {
                byId.put(((Number) row.get("showId")).longValue(), ((Number) row.get("soldCount")).intValue());
            }
            for (Map<String, Object> show : shows) {
                Object id = show.get("id");
                if (id instanceof Number n) {
                    show.put("soldCount", byId.getOrDefault(n.longValue(), 0));
                }
            }
        } catch (Exception ignored) {
            /* 表未就绪时仍返回场次，前端无销量则改文案 */
        }
    }

    public static Map<String, Object> getShow(long id) {
        require();
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM cinema_show WHERE id=?", (rs, i) -> mapShow(rs), id);
        if (list.isEmpty()) return null;
        Map<String, Object> show = list.get(0);
        enrichShowCategory(show);
        enrichShowOwner(show);
        return show;
    }

    public static Map<String, Object> getMap(long showId) {
        return getMap(showId, null);
    }

    public static Map<String, Object> getMap(long showId, String username) {
        require();
        expirePastShows();
        releaseExpiredHolds();
        syncSoldOutShows();
        Map<String, Object> show = getShow(showId);
        if (show == null) throw new IllegalArgumentException("场次不存在");
        String st = str(show.get("status"));
        if ("sold_out".equals(st) || toInt(show.get("stock"), 0) <= 0) {
            throw new IllegalStateException("本场次已售罄");
        }
        if (!"available".equals(st) || isPastStart(show)) {
            throw new IllegalStateException("场次已开场或已下架，不可选座");
        }
        ensureSeatMap(showId, show);
        show = getShow(showId);
        int rows = rowsOf(show);
        int cols = colsOf(show);
        List<Map<String, Object>> seats = db().query(
                "SELECT * FROM cinema_seat WHERE show_id=? ORDER BY seat_code",
                (rs, i) -> mapSeat(rs),
                showId);
        return decorateMap(show, rows, cols, seats, username);
    }

    private static Map<String, Object> decorateMap(
            Map<String, Object> show,
            int rows,
            int cols,
            List<Map<String, Object>> seats,
            String username) {
        String uid = clip(username, 64);
        List<String> adjacent = new ArrayList<>();
        Set<String> open = new HashSet<>();
        String holdUntil = null;
        LocalDateTime now = LocalDateTime.now();
        for (Map<String, Object> s : seats) {
            String code = str(s.get("seatCode"));
            String st = str(s.get("status"));
            boolean mine = "held".equals(st) && !uid.isBlank() && uid.equals(str(s.get("username")));
            // 过期占座不当「我的」：避免前端倒计时结束后仍勾选
            if (mine) {
                String hu = str(s.get("holdUntil"));
                if (!hu.isBlank()) {
                    try {
                        LocalDateTime until = LocalDateTime.parse(hu, FMT);
                        if (!until.isAfter(now)) {
                            mine = false;
                            st = "free";
                            s.put("status", "free");
                        }
                    } catch (Exception ignored) {
                        /* 解析失败仍按 held/mine */
                    }
                }
            }
            s.put("mine", mine);
            s.put("priceYuan", tierPrice(show, code));
            if ("free".equals(st) || mine) open.add(code);
            if (mine) {
                String hu = str(s.get("holdUntil"));
                if (!hu.isBlank() && (holdUntil == null || hu.compareTo(holdUntil) < 0)) holdUntil = hu;
            }
        }
        for (String code : open) {
            String next = nextSeatCode(code);
            if (next != null && open.contains(next) && code.compareTo(next) < 0) {
                adjacent.add(code + "-" + next);
            }
        }
        Collections.sort(adjacent);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("show", show);
        out.put("rows", rows);
        out.put("cols", cols);
        out.put("seats", seats);
        out.put("freeCount", open.size());
        out.put("adjacentPairs", adjacent);
        out.put("adjacentHint", adjacent.isEmpty() ? "" : ("建议连坐：" + String.join("、",
                adjacent.subList(0, Math.min(6, adjacent.size())))));
        out.put("holdUntil", holdUntil);
        out.put("holdTimeoutMinutes", holdTimeoutMinutes);
        return out;
    }

    private static String nextSeatCode(String code) {
        if (code == null || code.length() < 2) return null;
        char row = code.charAt(0);
        try {
            int col = Integer.parseInt(code.substring(1));
            return row + String.valueOf(col + 1);
        } catch (Exception e) {
            return null;
        }
    }

    public static Map<String, Object> holdSeats(String username, long showId, List<String> seatCodes) {
        require();
        String u = clip(username, 64);
        if (u.isBlank()) throw new IllegalArgumentException("未登录");
        releaseExpiredHolds();
        Map<String, Object> show = getShow(showId);
        if (show == null || !"available".equals(str(show.get("status"))) || isPastStart(show)) {
            throw new IllegalStateException("场次已开场或已下架，不可选座");
        }
        ensureSeatMap(showId, show);
        List<String> codes = seatCodes == null ? List.of() : seatCodes.stream()
                .map(s -> clip(s, 16).toUpperCase(Locale.ROOT))
                .filter(s -> !s.isBlank())
                .distinct()
                .collect(Collectors.toList());
        if (codes.size() > 6) throw new IllegalArgumentException("单次最多选 6 个座位");
        if (!holdColReady() || holdTimeoutMinutes <= 0) {
            return getMap(showId, u);
        }
        Timestamp until = liveHoldUntil(showId, u);
        if (until == null) {
            until = Timestamp.valueOf(LocalDateTime.now().plusMinutes(holdTimeoutMinutes));
        }
        if (codes.isEmpty()) {
            db().update(
                    "UPDATE cinema_seat SET status='free', username=NULL, held_by=NULL, hold_until=NULL "
                            + "WHERE show_id=? AND status='held' AND username=?",
                    showId, u);
            return getMap(showId, u);
        }
        String in = codes.stream().map(c -> "?").collect(Collectors.joining(","));
        List<Object> relArgs = new ArrayList<>();
        relArgs.add(showId);
        relArgs.add(u);
        relArgs.addAll(codes);
        db().update(
                "UPDATE cinema_seat SET status='free', username=NULL, held_by=NULL, hold_until=NULL "
                        + "WHERE show_id=? AND status='held' AND username=? AND seat_code NOT IN (" + in + ")",
                relArgs.toArray());
        for (String code : codes) {
            int n = db().update(
                    "UPDATE cinema_seat SET status='held', username=?, held_by=?, hold_until=? "
                            + "WHERE show_id=? AND seat_code=? AND (status='free' OR (status='held' AND username=?))",
                    u, u, until, showId, code, u);
            if (n == 0) {
                throw new IllegalStateException("座位 " + code + " 不可选");
            }
        }
        return getMap(showId, u);
    }

    private static double priceOf(Map<String, Object> show) {
        Object raw = show.get("author");
        if (raw == null) return 0;
        String s = String.valueOf(raw).replace("¥", "").replace("￥", "").trim();
        if (s.isBlank()) return 0;
        try {
            return Double.parseDouble(s);
        } catch (Exception e) {
            throw new IllegalArgumentException("票价无效，请填写数字金额");
        }
    }

    public static boolean snackReady() {
        if (!enabled) return false;
        if (snackTableReady != null) return snackTableReady;
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.tables "
                            + "WHERE table_schema=DATABASE() AND table_name='cinema_snack'",
                    Integer.class);
            snackTableReady = n != null && n > 0;
        } catch (Exception e) {
            snackTableReady = false;
        }
        return snackTableReady;
    }

    public static List<Map<String, Object>> listOpenSnacks() {
        if (!snackReady()) return List.of();
        return db().query(
                "SELECT id, title, price_yuan AS priceYuan, stock, status FROM cinema_snack "
                        + "WHERE status='on' AND stock>0 ORDER BY id",
                (rs, i) -> mapSnack(rs));
    }

    public static List<Map<String, Object>> listAllSnacks() {
        if (!snackReady()) return List.of();
        return db().query(
                "SELECT id, title, price_yuan AS priceYuan, stock, status FROM cinema_snack ORDER BY id",
                (rs, i) -> mapSnack(rs));
    }

    public static Map<String, Object> getSnack(long id) {
        if (!snackReady() || id <= 0) return null;
        List<Map<String, Object>> list = db().query(
                "SELECT id, title, price_yuan AS priceYuan, stock, status FROM cinema_snack WHERE id=?",
                (rs, i) -> mapSnack(rs), id);
        return list.isEmpty() ? null : list.get(0);
    }

    private static Map<String, Object> mapSnack(ResultSet rs) throws SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("title", rs.getString("title"));
        m.put("priceYuan", rs.getDouble("priceYuan"));
        m.put("stock", rs.getInt("stock"));
        m.put("status", rs.getString("status"));
        return m;
    }

    public static Map<String, Object> saveSnack(Map<String, Object> body) {
        require();
        if (!snackReady()) throw new IllegalStateException("卖品功能暂不可用");
        long id = 0;
        Object rawId = body == null ? null : body.get("id");
        if (rawId instanceof Number n) id = n.longValue();
        else if (rawId != null && !String.valueOf(rawId).isBlank()) {
            id = Long.parseLong(String.valueOf(rawId).trim());
        }
        String title = clip(body == null ? null : String.valueOf(body.getOrDefault("title", "")), 80);
        if (title.isBlank()) throw new IllegalArgumentException("请填写卖品名称");
        double price = 0;
        Object pr = body == null ? null : body.get("priceYuan");
        if (pr == null && body != null) pr = body.get("price");
        if (pr instanceof Number n) price = n.doubleValue();
        else if (pr != null && !String.valueOf(pr).isBlank()) {
            price = Double.parseDouble(String.valueOf(pr).trim());
        }
        if (price < 0) throw new IllegalArgumentException("售价不能为负");
        int stock = 0;
        Object st = body == null ? null : body.get("stock");
        if (st instanceof Number n) stock = n.intValue();
        else if (st != null && !String.valueOf(st).isBlank()) {
            stock = Integer.parseInt(String.valueOf(st).trim());
        }
        if (stock < 0) throw new IllegalArgumentException("库存不能为负");
        String status = clip(body == null ? null : String.valueOf(body.getOrDefault("status", "on")), 16);
        if (!"on".equals(status) && !"off".equals(status)) status = "on";
        if (id > 0) {
            int n = db().update(
                    "UPDATE cinema_snack SET title=?, price_yuan=?, stock=?, status=? WHERE id=?",
                    title, price, stock, status, id);
            if (n == 0) throw new IllegalArgumentException("卖品不存在");
            return getSnack(id);
        }
        KeyHolder kh = new GeneratedKeyHolder();
        String fTitle = title;
        double fPrice = price;
        int fStock = stock;
        String fStatus = status;
        db().update(con -> {
            PreparedStatement ps = con.prepareStatement(
                    "INSERT INTO cinema_snack (title, price_yuan, stock, status) VALUES (?,?,?,?)",
                    Statement.RETURN_GENERATED_KEYS);
            ps.setString(1, fTitle);
            ps.setBigDecimal(2, BigDecimal.valueOf(fPrice).setScale(2, RoundingMode.HALF_UP));
            ps.setInt(3, fStock);
            ps.setString(4, fStatus);
            return ps;
        }, kh);
        long newId = kh.getKey() == null ? 0L : kh.getKey().longValue();
        return getSnack(newId);
    }

    /** 管理端删除卖品；历史订单明细已快照名称/价，不联动改单。 */
    public static void deleteSnack(long id) {
        require();
        if (!snackReady()) throw new IllegalStateException("卖品功能暂不可用");
        if (id <= 0) throw new IllegalArgumentException("卖品不存在");
        int n = db().update("DELETE FROM cinema_snack WHERE id=?", id);
        if (n == 0) throw new IllegalArgumentException("卖品不存在");
    }

    public static void adjustSnackStock(long snackId, int delta) {
        if (!snackReady() || snackId <= 0 || delta == 0) return;
        if (delta < 0) {
            int n = db().update(
                    "UPDATE cinema_snack SET stock=stock+? WHERE id=? AND stock>=?",
                    delta, snackId, -delta);
            if (n == 0) throw new IllegalStateException("卖品暂时无货");
        } else {
            db().update("UPDATE cinema_snack SET stock=stock+? WHERE id=?", delta, snackId);
        }
    }

    /** 选座下单：校验须知、占座转已售 + OrderStore.placeSimple；可附带卖品加购。 */
    public static Map<String, Object> purchase(
            String username, long showId, List<String> seatCodes, boolean noticeAgreed) {
        return purchase(username, showId, seatCodes, noticeAgreed, null);
    }

    public static Map<String, Object> purchase(
            String username,
            long showId,
            List<String> seatCodes,
            boolean noticeAgreed,
            List<Map<String, Object>> snacks) {
        require();
        String u = clip(username, 64);
        if (u.isBlank()) throw new IllegalArgumentException("未登录");
        if (!noticeAgreed) throw new IllegalArgumentException("请先确认已阅读观影须知");
        if (seatCodes == null || seatCodes.isEmpty()) {
            throw new IllegalArgumentException("请至少选择一个座位");
        }
        List<String> codes = seatCodes.stream()
                .map(s -> clip(s, 16).toUpperCase(Locale.ROOT))
                .filter(s -> !s.isBlank())
                .distinct()
                .collect(Collectors.toList());
        if (codes.isEmpty()) throw new IllegalArgumentException("请至少选择一个座位");
        if (codes.size() > 6) throw new IllegalArgumentException("单次最多选 6 个座位");

        releaseExpiredHolds();
        Map<String, Object> show = getShow(showId);
        if (show == null || "sold_out".equals(str(show.get("status"))) || toInt(show.get("stock"), 0) <= 0) {
            throw new IllegalStateException("本场次已售罄");
        }
        if (!"available".equals(str(show.get("status"))) || isPastStart(show)) {
            expirePastShows();
            throw new IllegalStateException("场次已开场或已下架，不可购票");
        }
        ensureSeatMap(showId, show);

        for (String code : codes) {
            Integer ok = db().queryForObject(
                    "SELECT COUNT(*) FROM cinema_seat WHERE show_id=? AND seat_code=? "
                            + "AND (status='free' OR (status='held' AND username=?))",
                    Integer.class, showId, code, u);
            if (ok == null || ok == 0) {
                throw new IllegalStateException("座位 " + code + " 不可选");
            }
        }

        if (!OrderStore.enabled()) {
            throw new IllegalStateException("订单功能暂不可用");
        }
        double sum = 0;
        for (String code : codes) sum += tierPrice(show, code);
        double unit = codes.isEmpty() ? 0 : sum / codes.size();
        String seatRemark = "座位 " + String.join(",", codes);
        String title = str(show.get("title"));
        Map<String, Object> order = OrderStore.placeSimple(
                u, showId, title, unit, codes.size(), seatRemark);
        if (order == null) throw new IllegalStateException("下单失败");
        long orderId = order.get("id") instanceof Number n ? n.longValue() : 0L;
        OrderStore.rewriteSeatTotal(orderId, sum);
        OrderStore.markNoticeAgreed(orderId);
        boolean payLater = ArchiveStore.shopMarketplaceEnabled();

        boolean stockAdjusted = false;
        try {
            if (snacks != null && !snacks.isEmpty()) {
                OrderStore.attachCinemaSnacks(orderId, snacks);
            }
            if (payLater) {
                Timestamp until = liveHoldUntil(showId, u);
                if (until == null) {
                    int mins = holdTimeoutMinutes > 0 ? holdTimeoutMinutes : 10;
                    until = Timestamp.valueOf(LocalDateTime.now().plusMinutes(mins));
                }
                for (String code : codes) {
                    int n = db().update(
                            "UPDATE cinema_seat SET status='held', username=?, held_by=?, hold_until=?, order_id=? "
                                    + "WHERE show_id=? AND seat_code=? "
                                    + "AND (status='free' OR (status='held' AND username=?))",
                            u, u, until, orderId, showId, code, u);
                    if (n == 0) throw new IllegalStateException("座位 " + code + " 已被占用");
                }
            } else {
                OrderStore.issueCinemaPickup(orderId);
                Timestamp now = Timestamp.valueOf(LocalDateTime.now());
                for (String code : codes) {
                    int n;
                    if (holdColReady()) {
                        n = db().update(
                                "UPDATE cinema_seat SET status='sold', username=?, order_id=?, sold_at=?, "
                                        + "hold_until=NULL, held_by=NULL "
                                        + "WHERE show_id=? AND seat_code=? "
                                        + "AND (status='free' OR (status='held' AND username=?))",
                                u, orderId, now, showId, code, u);
                    } else {
                        n = db().update(
                                "UPDATE cinema_seat SET status='sold', username=?, order_id=?, sold_at=? "
                                        + "WHERE show_id=? AND seat_code=? AND status='free'",
                                u, orderId, now, showId, code);
                    }
                    if (n == 0) throw new IllegalStateException("座位 " + code + " 已被占用");
                }
                ArchiveStore.adjustStock(showId, -codes.size());
                stockAdjusted = true;
                syncShowSaleStatus(showId);
            }
        } catch (RuntimeException ex) {
            rollbackFailedPurchase(orderId, showId, codes.size(), stockAdjusted);
            throw ex;
        }
        order = OrderStore.getOrder(orderId);
        if (order == null) throw new IllegalStateException("下单失败");

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("order", order);
        out.put("seats", codes);
        out.put("totalYuan", order.get("totalYuan"));
        return out;
    }

    /** 占座/扣库存失败：释放座位、退余额关单；卖品库存由 abortPendingPurchase 回补。 */
    private static void rollbackFailedPurchase(
            long orderId, long showId, int qty, boolean stockAdjusted) {
        RuntimeException first = null;
        try {
            releaseByOrder(orderId);
        } catch (RuntimeException e) {
            first = e;
        }
        if (stockAdjusted) {
            try {
                ArchiveStore.adjustStock(showId, qty);
            } catch (RuntimeException e) {
                if (first == null) first = e;
                else first.addSuppressed(e);
            }
        }
        try {
            OrderStore.abortPendingPurchase(orderId);
        } catch (RuntimeException e) {
            if (first == null) first = e;
            else first.addSuppressed(e);
        }
        if (first != null) throw first;
    }

    /**
     * 购物车结算场次：按数量占用空闲座位（不重复扣库存，由 OrderStore 已调 stock）。
     * 返回已占座位号；失败抛错并由调用方回滚订单。
     */
    public static List<String> occupyFreeSeatsForCartOrder(
            String username, long orderId, long showId, int qty) {
        require();
        if (orderId <= 0 || showId <= 0 || qty < 1) {
            throw new IllegalArgumentException("场次座位参数无效");
        }
        if (qty > 6) throw new IllegalArgumentException("单次最多购 6 张票，请分单或改用选座");
        String u = clip(username, 64);
        if (u.isBlank()) throw new IllegalArgumentException("未登录");
        releaseExpiredHolds();
        Map<String, Object> show = getShow(showId);
        if (show == null || "sold_out".equals(str(show.get("status")))) {
            throw new IllegalStateException("本场次已售罄");
        }
        if (!"available".equals(str(show.get("status"))) || isPastStart(show)) {
            expirePastShows();
            throw new IllegalStateException("场次已开场或已下架，不可购票");
        }
        ensureSeatMap(showId, show);
        List<String> free = db().query(
                "SELECT seat_code FROM cinema_seat WHERE show_id=? AND status='free' ORDER BY seat_code LIMIT ?",
                (rs, i) -> rs.getString("seat_code"),
                showId, qty);
        if (free == null || free.size() < qty) {
            throw new IllegalStateException("空闲座位不足，请减少数量或改用选座购票");
        }
        List<String> codes = new ArrayList<>(free.subList(0, qty));
        Timestamp now = Timestamp.valueOf(LocalDateTime.now());
        for (String code : codes) {
            int n = db().update(
                    "UPDATE cinema_seat SET status='sold', username=?, order_id=?, sold_at=? "
                            + "WHERE show_id=? AND seat_code=? AND status='free'",
                    u, orderId, now, showId, code);
            if (n == 0) {
                releaseByOrder(orderId);
                throw new IllegalStateException("座位 " + code + " 已被占用，请重试");
            }
        }
        syncShowSaleStatus(showId);
        return codes;
    }

    /** 取消订单时释放座位（status→free），与 OrderStore.advance cancel 钩子对齐。 */
    public static void releaseByOrder(long orderId) {
        if (!enabled || orderId <= 0) return;
        if (!ready()) return;
        try {
            if (holdColReady()) {
                db().update(
                        "UPDATE cinema_seat SET status='free', username=NULL, held_by=NULL, hold_until=NULL, "
                                + "order_id=NULL, sold_at=NULL WHERE order_id=? AND status IN ('sold','held')",
                        orderId);
            } else {
                db().update(
                        "UPDATE cinema_seat SET status='free', username=NULL, order_id=NULL, sold_at=NULL "
                                + "WHERE order_id=? AND status='sold'",
                        orderId);
            }
        } catch (Exception e) {
            throw new IllegalStateException("释放座位失败，请重试", e);
        }
    }

    private static void putShowTiers(Map<String, Object> m, ResultSet rs) {
        Double front = readMoney(rs, "price_front");
        Double mid = readMoney(rs, "price_mid");
        Double back = readMoney(rs, "price_back");
        if (front != null) m.put("priceFront", front);
        if (mid != null) m.put("priceMid", mid);
        if (back != null) m.put("priceBack", back);
    }

    private static Double readMoney(ResultSet rs, String col) {
        try {
            double v = rs.getDouble(col);
            if (rs.wasNull() || v <= 0) return null;
            return v;
        } catch (SQLException e) {
            return null;
        }
    }

    /** 前区 0 / 中区 1 / 后区 2。与前端 seatTier.js 同一分排。 */
    static int bandOf(int rowIndex, int rows) {
        if (rows <= 1) return 0;
        if (rows == 2) return rowIndex <= 0 ? 0 : 2;
        int edge = (rows + 2) / 3;
        if (rowIndex < edge) return 0;
        if (rowIndex >= rows - edge) return 2;
        return 1;
    }

    private static double positive(Object raw, double base) {
        if (raw instanceof Number n) {
            double v = n.doubleValue();
            if (v > 0) return v;
        }
        return base;
    }

    static double tierPrice(Map<String, Object> show, String seatCode) {
        double base = priceOf(show);
        double front = positive(show.get("priceFront"), base);
        double mid = positive(show.get("priceMid"), base);
        double back = positive(show.get("priceBack"), base);
        int rows = rowsOf(show);
        int rowIndex = 0;
        if (seatCode != null && !seatCode.isBlank()) {
            rowIndex = Character.toUpperCase(seatCode.charAt(0)) - 'A';
            if (rowIndex < 0) rowIndex = 0;
            if (rows > 0 && rowIndex >= rows) rowIndex = rows - 1;
        }
        int band = bandOf(rowIndex, rows);
        double raw = band == 0 ? front : band == 2 ? back : mid;
        return Math.round(raw * 100.0) / 100.0;
    }

    private static Timestamp liveHoldUntil(long showId, String username) {
        if (!holdColReady()) return null;
        try {
            return db().queryForObject(
                    "SELECT MIN(hold_until) FROM cinema_seat WHERE show_id=? AND status='held' "
                            + "AND username=? AND hold_until>NOW()",
                    Timestamp.class, showId, username);
        } catch (Exception e) {
            return null;
        }
    }

    public static String payDeadlineForOrder(long orderId) {
        if (!enabled || orderId <= 0 || !holdColReady()) return null;
        try {
            Timestamp ts = db().queryForObject(
                    "SELECT MIN(hold_until) FROM cinema_seat WHERE order_id=? AND status='held' "
                            + "AND hold_until IS NOT NULL",
                    Timestamp.class, orderId);
            if (ts == null) return null;
            return ts.toLocalDateTime().format(FMT);
        } catch (Exception e) {
            return null;
        }
    }

    /** 付款成功：占座转已售并扣余座。 */
    public static int settlePaid(long orderId) {
        if (!enabled || orderId <= 0 || !ready()) return 0;
        Timestamp now = Timestamp.valueOf(LocalDateTime.now());
        int n;
        if (holdColReady()) {
            n = db().update(
                    "UPDATE cinema_seat SET status='sold', sold_at=?, hold_until=NULL, held_by=NULL "
                            + "WHERE order_id=? AND status='held'",
                    now, orderId);
        } else {
            n = 0;
        }
        if (n <= 0) return 0;
        try {
            Long showId = db().queryForObject(
                    "SELECT show_id FROM cinema_seat WHERE order_id=? LIMIT 1",
                    Long.class, orderId);
            if (showId != null && showId > 0) {
                ArchiveStore.adjustStock(showId, -n);
                syncShowSaleStatus(showId);
            }
        } catch (RuntimeException e) {
            throw e;
        }
        return n;
    }

}
