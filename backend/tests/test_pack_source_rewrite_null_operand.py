"""删岛后剩裸 null 当 &&/|| 操作数，必须换成 false；但 `== null` 是合法比较，不能动。

事故：DOM-LOST 包 `ItemCommentStore` 原句 `(v.equals(author) || UserFollowStore.isFollowing(...))`，
没挂关注岛 → 调用被抹成 null → `boolean || null`，javac 直接拒，整包失败（三端同炸）。
"""

from app.bake.pack_source_rewrite import _null_operand_to_false


def test_logical_operand_null_becomes_false():
    assert (
        _null_operand_to_false("if (!v.isBlank() && (v.equals(a) || null)) {")
        == "if (!v.isBlank() && (v.equals(a) || false)) {"
    )
    assert _null_operand_to_false("if (null || q) {") == "if (false || q) {"
    assert _null_operand_to_false("boolean b = a && null;") == "boolean b = a && false;"


def test_comparison_with_null_is_untouched():
    for src in (
        "if (x == null || y) {",
        "if (s != null && z) {",
        "if (o.getX() == null || o.getX().isEmpty()) {",
        'String t = box.get(k) == null ? "" : box.get(k);',
    ):
        assert _null_operand_to_false(src) == src
