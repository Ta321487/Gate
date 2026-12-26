"""binder 瘦身：带 @Value 注入、无初始值的字段也要能被识别。

背景：`private int ticketRefundCutoffMinutes;`（只有注解、没有 `= 0`）曾逃过 _FIELD_DECL，
导致无单据域的 DomainRuntimeBinder 留一个 ticket 死字段，整包被洁净检查拒
（DOM-MEETING / DOM-SURVEY / DOM-GENERIC × jdbc/mybatis/jpa 六个包全红）。
"""

from app.bake.policy_lean import slim_domain_runtime_binder_text

BINDER = '''package com.campus.meeting.config;

import org.springframework.beans.factory.annotation.Value;

public class DomainRuntimeBinder {
    @Value("${thesis.ticket-refund-cutoff-minutes:0}")
    private int ticketRefundCutoffMinutes;

    @Value("${thesis.seat-hold-timeout-minutes:0}")
    private int seatHoldTimeoutMinutes = 0;

    private String siteName = "会议室预约";

    public void configure() {
        bind(seatHoldTimeoutMinutes, siteName);
    }
}
'''


def test_value_field_without_initializer_is_dropped_when_no_ticket():
    out = slim_domain_runtime_binder_text(BINDER, keep_consts=set(), keep_ticket=False)
    assert "ticketRefundCutoffMinutes" not in out
    # 非 ticket 字段照旧保留
    assert "seatHoldTimeoutMinutes" in out
    assert "siteName" in out


def test_removed_field_is_not_rewritten_into_other_names():
    src = BINDER.replace(
        "public void configure() {\n        bind(seatHoldTimeoutMinutes, siteName);\n    }",
        "public void configure() {\n"
        "        int ticketRefundCutoffMinutesExtra = 1;\n"
        "        bind(ticketRefundCutoffMinutes);\n"
        "        bind(seatHoldTimeoutMinutes, siteName);\n"
        "    }",
    )
    out = slim_domain_runtime_binder_text(src, keep_consts=set(), keep_ticket=False)
    assert "ticketRefundCutoffMinutesExtra" in out
    assert "bind(ticketRefundCutoffMinutes)" not in out
    assert "seatHoldTimeoutMinutes" in out
    assert "false" not in out
