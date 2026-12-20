package com.thesis.service;

import com.thesis.config.JdbcSupport;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.jdbc.support.KeyHolder;

import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 站内一对一会话（sys_dm_message）。
 * 前端定时拉取新消息；不做第三方 IM。
 * 店铺客服开启时：买家只联系入驻商家，商家只回复买家；关闭则任意启用用户可互聊。
 */
public class DmStore {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
    private static final int BODY_MAX = 500;
    private static Boolean tableReady;
    /** true=店铺客服选人；false=全站互聊 */
    private static boolean shopCustomerService = false;

    private static JdbcTemplate db() {
        return JdbcSupport.jdbc();
    }

    public static boolean ready() {
        if (tableReady != null) return tableReady;
        try {
            Integer n = db().queryForObject(
                    "SELECT COUNT(*) FROM information_schema.tables "
                            + "WHERE table_schema=DATABASE() AND table_name='sys_dm_message'",
                    Integer.class);
            tableReady = n != null && n > 0;
        } catch (Exception e) {
            tableReady = false;
        }
        return tableReady;
    }

    private static String fmt(Timestamp ts) {
        return ts == null ? null : ts.toLocalDateTime().format(FMT);
    }

    private static String clip(String s, int max) {
        if (s == null) return "";
        String t = s.trim();
        return t.length() <= max ? t : t.substring(0, max);
    }

    private static Map<String, Object> row(ResultSet rs) throws SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("fromUsername", rs.getString("from_username"));
        m.put("toUsername", rs.getString("to_username"));
        m.put("body", rs.getString("body"));
        m.put("readAt", fmt(rs.getTimestamp("read_at")));
        m.put("createdAt", fmt(rs.getTimestamp("created_at")));
        m.put("read", rs.getTimestamp("read_at") != null);
        return m;
    }

    public static void configureShopCustomerService(boolean enabled) {
        shopCustomerService = enabled;
    }

    public static boolean shopCustomerService() {
        return shopCustomerService;
    }

    private static boolean isMerchant(UserStore.Profile p) {
        if (p == null || p.superAdmin) return false;
        if (!"admin".equals(p.role)) return false;
        String post = p.staffPost == null ? "" : p.staffPost.trim();
        return "shop_merchant".equals(post);
    }

    private static boolean isBuyer(UserStore.Profile p) {
        if (p == null || p.superAdmin) return false;
        return !"admin".equals(p.role);
    }

    /** 双方是否允许互发。 */
    public static boolean canMessage(String from, String to) {
        if (from == null || to == null) return false;
        String f = from.trim();
        String t = to.trim();
        if (f.isBlank() || t.isBlank() || f.equals(t)) return false;
        if (!shopCustomerService) return true;
        UserStore.Profile a = UserStore.get(f);
        UserStore.Profile b = UserStore.get(t);
        if (a == null || b == null || !b.enabled) return false;
        if (a.superAdmin || b.superAdmin) return true;
        if (isBuyer(a) && isMerchant(b)) return true;
        if (isMerchant(a) && isBuyer(b)) return true;
        return false;
    }

    public static Map<String, Object> get(long id) {
        if (!ready()) return null;
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM sys_dm_message WHERE id=?", (rs, i) -> row(rs), id);
        return list.isEmpty() ? null : list.get(0);
    }

    /** 新建会话时可选的对方账号。 */
    public static List<Map<String, Object>> peers(String me, int limit) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (!ready() || me == null || me.isBlank()) return out;
        int lim = limit < 1 ? 50 : Math.min(limit, 100);
        String u = me.trim();
        UserStore.ensureStaffColumns();
        if (shopCustomerService) {
            UserStore.Profile self = UserStore.get(u);
            if (self == null) return out;
            String sql;
            if (self.superAdmin) {
                // 总管：买家 + 入驻商家（禁止无过滤全站，否则用户端「联系商家」会列出买家）
                sql = "SELECT username, nickname, role, avatar_url, staff_post, super_admin FROM sys_user "
                        + "WHERE username<>? AND (enabled IS NULL OR enabled=1) "
                        + "AND IFNULL(super_admin,0)=0 "
                        + "AND (role<>'admin' OR (role='admin' AND IFNULL(staff_post,'')='shop_merchant')) "
                        + "ORDER BY role DESC, id ASC LIMIT ?";
                return db().query(sql, (rs, i) -> mapPeer(rs), u, lim);
            }
            if (isMerchant(self)) {
                sql = "SELECT username, nickname, role, avatar_url, staff_post, super_admin FROM sys_user "
                        + "WHERE username<>? AND (enabled IS NULL OR enabled=1) "
                        + "AND role<>'admin' "
                        + "ORDER BY id ASC LIMIT ?";
                return db().query(sql, (rs, i) -> mapPeer(rs), u, lim);
            }
            // 买家：只能选入驻商家
            sql = "SELECT username, nickname, role, avatar_url, staff_post, super_admin FROM sys_user "
                    + "WHERE username<>? AND (enabled IS NULL OR enabled=1) "
                    + "AND role='admin' AND IFNULL(super_admin,0)=0 "
                    + "AND IFNULL(staff_post,'')='shop_merchant' "
                    + "ORDER BY id ASC LIMIT ?";
            return db().query(sql, (rs, i) -> mapPeer(rs), u, lim);
        }
        return db().query(
                "SELECT username, nickname, role, avatar_url, staff_post, super_admin FROM sys_user "
                        + "WHERE username<>? AND (enabled IS NULL OR enabled=1) "
                        + "ORDER BY role DESC, id ASC LIMIT ?",
                (rs, i) -> mapPeer(rs),
                u,
                lim);
    }

    private static Map<String, Object> mapPeer(ResultSet rs) throws SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("username", rs.getString("username"));
        m.put("nickname", rs.getString("nickname"));
        m.put("role", rs.getString("role"));
        String av = rs.getString("avatar_url");
        m.put("avatarUrl", av == null ? "" : av.trim());
        String post = rs.getString("staff_post");
        m.put("staffPost", post == null ? "" : post.trim());
        Object sa = rs.getObject("super_admin");
        boolean superAdmin = false;
        if (sa instanceof Number) {
            superAdmin = ((Number) sa).intValue() != 0;
        } else if (sa instanceof Boolean) {
            superAdmin = (Boolean) sa;
        }
        m.put("superAdmin", superAdmin);
        return m;
    }

    public static List<Map<String, Object>> conversations(String me) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (!ready() || me == null || me.isBlank()) return out;
        String u = me.trim();
        // 每个 peer 取最新一条 + 未读数
        List<Map<String, Object>> peers = db().query(
                "SELECT peer_user, MAX(id) AS last_id FROM ("
                        + "  SELECT CASE WHEN from_username=? THEN to_username ELSE from_username END AS peer_user, id"
                        + "  FROM sys_dm_message WHERE from_username=? OR to_username=?"
                        + ") t GROUP BY peer_user ORDER BY last_id DESC",
                (rs, i) -> {
                    Map<String, Object> m = new LinkedHashMap<>();
                    m.put("peer", rs.getString("peer_user"));
                    m.put("lastId", rs.getLong("last_id"));
                    return m;
                },
                u, u, u);
        for (Map<String, Object> p : peers) {
            String peer = String.valueOf(p.get("peer"));
            long lastId = ((Number) p.get("lastId")).longValue();
            Map<String, Object> last = get(lastId);
            Integer unread = db().queryForObject(
                    "SELECT COUNT(*) FROM sys_dm_message WHERE to_username=? AND from_username=? AND read_at IS NULL",
                    Integer.class, u, peer);
            String nick = null;
            String avatar = "";
            try {
                List<Map<String, Object>> urow = db().query(
                        "SELECT nickname, avatar_url FROM sys_user WHERE username=?",
                        (rs, i) -> {
                            Map<String, Object> x = new LinkedHashMap<>();
                            x.put("nickname", rs.getString("nickname"));
                            String av = rs.getString("avatar_url");
                            x.put("avatarUrl", av == null ? "" : av.trim());
                            return x;
                        },
                        peer);
                if (!urow.isEmpty()) {
                    Object n = urow.get(0).get("nickname");
                    nick = n == null ? null : String.valueOf(n);
                    Object a = urow.get(0).get("avatarUrl");
                    avatar = a == null ? "" : String.valueOf(a);
                }
            } catch (Exception ignored) {
            }
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("peer", peer);
            row.put("peerNickname", nick == null || nick.isBlank() ? peer : nick);
            row.put("peerAvatarUrl", avatar);
            row.put("unread", unread == null ? 0 : unread);
            row.put("lastMessage", last);
            out.add(row);
        }
        return out;
    }

    public static List<Map<String, Object>> messages(String me, String peer, long sinceId) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (!ready() || me == null || peer == null) return out;
        String u = me.trim();
        String p = peer.trim();
        if (u.isBlank() || p.isBlank()) return out;
        long since = Math.max(0L, sinceId);
        List<Map<String, Object>> list = db().query(
                "SELECT * FROM sys_dm_message WHERE "
                        + "((from_username=? AND to_username=?) OR (from_username=? AND to_username=?)) "
                        + "AND id>? ORDER BY id ASC LIMIT 200",
                (rs, i) -> row(rs),
                u, p, p, u, since);
        // 气泡头像：按发送方档案补全（会话量小，按用户缓存）
        Map<String, String> avatarCache = new LinkedHashMap<>();
        for (Map<String, Object> m : list) {
            String from = String.valueOf(m.getOrDefault("fromUsername", ""));
            if (!avatarCache.containsKey(from)) {
                String av = "";
                UserStore.Profile prof = UserStore.get(from);
                if (prof != null && prof.avatarUrl != null) {
                    av = prof.avatarUrl.trim();
                }
                avatarCache.put(from, av);
            }
            m.put("fromAvatarUrl", avatarCache.get(from));
        }
        return list;
    }

    public static Map<String, Object> send(String from, String to, String body) {
        if (!ready()) return null;
        String f = from == null ? "" : from.trim();
        String t = to == null ? "" : to.trim();
        String b = clip(body, BODY_MAX);
        if (f.isBlank() || t.isBlank() || b.isBlank() || f.equals(t)) return null;
        Integer exists = db().queryForObject(
                "SELECT COUNT(*) FROM sys_user WHERE username=? AND (enabled IS NULL OR enabled=1)",
                Integer.class, t);
        if (exists == null || exists == 0) return null;
        if (!canMessage(f, t)) return null;
        KeyHolder kh = new GeneratedKeyHolder();
        db().update(con -> {
            PreparedStatement ps = con.prepareStatement(
                    "INSERT INTO sys_dm_message (from_username, to_username, body) VALUES (?,?,?)",
                    Statement.RETURN_GENERATED_KEYS);
            ps.setString(1, f);
            ps.setString(2, t);
            ps.setString(3, b);
            return ps;
        }, kh);
        Number key = kh.getKey();
        return get(key == null ? 0L : key.longValue());
    }

    public static int markRead(String me, String peer) {
        if (!ready() || me == null || peer == null) return 0;
        return db().update(
                "UPDATE sys_dm_message SET read_at=? WHERE to_username=? AND from_username=? AND read_at IS NULL",
                Timestamp.valueOf(LocalDateTime.now()),
                me.trim(),
                peer.trim());
    }

    public static int unreadCount(String me) {
        if (!ready() || me == null || me.isBlank()) return 0;
        Integer n = db().queryForObject(
                "SELECT COUNT(*) FROM sys_dm_message WHERE to_username=? AND read_at IS NULL",
                Integer.class, me.trim());
        return n == null ? 0 : n;
    }

    /** 删除双方之间的全部消息（会话从列表消失；可再新建联系）。 */
    public static int deleteConversation(String me, String peer) {
        if (!ready() || me == null || peer == null) return 0;
        String u = me.trim();
        String p = peer.trim();
        if (u.isBlank() || p.isBlank() || u.equals(p)) return 0;
        return db().update(
                "DELETE FROM sys_dm_message WHERE "
                        + "(from_username=? AND to_username=?) OR (from_username=? AND to_username=?)",
                u, p, p, u);
    }
}
