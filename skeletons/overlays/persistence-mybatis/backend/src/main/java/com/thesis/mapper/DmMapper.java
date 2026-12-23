package com.thesis.mapper;

import org.apache.ibatis.annotations.*;

import java.util.List;
import java.util.Map;

import java.sql.Timestamp;
@Mapper
public interface DmMapper {

    @Select("SELECT COUNT(*) FROM information_schema.tables "
            + "WHERE table_schema=DATABASE() AND table_name='sys_dm_message'")
    Integer countTable();

    Map<String, Object> selectById(@Param("id") long id);

    List<Map<String, Object>> selectPeers(@Param("me") String me, @Param("limit") int limit);

    List<Map<String, Object>> selectMerchantPeers(@Param("me") String me, @Param("limit") int limit);

    List<Map<String, Object>> selectBuyerPeers(@Param("me") String me, @Param("limit") int limit);

    /** 店铺客服·总管：买家 + 入驻商家 */
    List<Map<String, Object>> selectShopCsAdminPeers(@Param("me") String me, @Param("limit") int limit);

    List<Map<String, Object>> selectConversationPeers(@Param("me") String me);

    List<Map<String, Object>> selectMessages(
            @Param("me") String me, @Param("peer") String peer, @Param("sinceId") long sinceId);

    @Insert("INSERT INTO sys_dm_message (from_username, to_username, body) "
            + "VALUES (#{fromUsername}, #{toUsername}, #{body})")
    @Options(useGeneratedKeys = true, keyProperty = "id", keyColumn = "id")
    int insert(Map<String, Object> row);

    @Update("UPDATE sys_dm_message SET read_at=#{readAt} "
            + "WHERE to_username=#{me} AND from_username=#{peer} AND read_at IS NULL")
    int markRead(
            @Param("me") String me, @Param("peer") String peer, @Param("readAt") Timestamp readAt);

    @Select("SELECT COUNT(*) FROM sys_dm_message WHERE to_username=#{me} AND read_at IS NULL")
    Integer unreadCount(@Param("me") String me);

    @Select("SELECT COUNT(*) FROM sys_dm_message WHERE to_username=#{me} AND from_username=#{peer} AND read_at IS NULL")
    Integer unreadWithPeer(@Param("me") String me, @Param("peer") String peer);

    @Select("SELECT COUNT(*) FROM sys_user WHERE username=#{username} AND (enabled IS NULL OR enabled=1)")
    Integer userEnabled(@Param("username") String username);

    @Select("SELECT nickname FROM sys_user WHERE username=#{username}")
    String nicknameOf(@Param("username") String username);

    @Select("SELECT IFNULL(avatar_url,'') FROM sys_user WHERE username=#{username}")
    String avatarUrlOf(@Param("username") String username);

    @Delete("DELETE FROM sys_dm_message WHERE "
            + "(from_username=#{me} AND to_username=#{peer}) "
            + "OR (from_username=#{peer} AND to_username=#{me})")
    int deleteConversation(@Param("me") String me, @Param("peer") String peer);
}
