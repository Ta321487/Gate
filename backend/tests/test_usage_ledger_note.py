"""调用账本短注：禁止半截长摘要冒充实况。"""

from app.llm.client import ChatResult, format_usage_detail, usage_ledger_note


def test_usage_ledger_note_keeps_short_head():
    assert usage_ledger_note("须改 0", "待核 4") == "须改 0 · 待核 4"


def test_usage_ledger_note_cuts_on_separator_not_mid_glyph():
    long = "甲" * 40 + " · " + "乙" * 80
    out = usage_ledger_note(long, max_chars=48)
    assert out.endswith("…")
    assert "乙" not in out or out.index("…") > 0
    assert "甲" in out


def test_format_usage_detail_uses_ledger_note_not_essay():
    res = ChatResult(
        text="",
        tokens=9,
        ok=True,
        data={},
        prompt_tokens=3,
        completion_tokens=6,
        provider="deepseek",
        model="flash",
    )
    essay = "合法，" + ("未发现交叉问题。" * 20)
    detail = format_usage_detail(res, essay)
    assert "输入=3" in detail
    note = detail.split(" · 输入=")[0]
    assert note.endswith("…")
    assert len(note) <= 97
    # 在句号处收束，不在「未发」半词处砍断
    assert note[:-1].endswith("。")
