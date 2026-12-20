"""演艺/影院论文样例材料体检：英文、壳列、物流串台、糊标签。"""

from __future__ import annotations

import re
import unittest

from app.bake.engine_sql import domain_sql
from app.bake.schema.er_model import (
    apply_er_display_mode,
    sample_omit_columns_from_schema,
    sample_omit_tables_from_schema,
    schema_model,
)
from app.bake.schema.schema_thesis_export import (
    render_conceptual_design,
    render_logical_design,
)
from app.services import zh_lexicon as zl
from app.services.zh_lexicon import column_zh_overrides_from_labels


class CinemaThesisSampleAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        zl.invalidate_cache()
        zl.bootstrap_from_seed()

    def test_performance_sample_materials_clean(self) -> None:
        sql = domain_sql(
            "DOM-CINEMA",
            "audit_yanyi",
            title="潮汐演艺票务选座系统",
            proposal_text="剧场演出场次选座购票，柜台取票，电子票码入场，无物流发货。",
        )
        domain = {
            "domain": "DOM-CINEMA",
            "cinemaSkin": "performance",
            "title": "潮汐演艺票务选座系统",
            "entities": {"order": {"fulfillMode": "cinema"}},
            "labels": {
                "seatHallNoun": "场馆",
                "seatOrgNoun": "主办方",
                "pickupCodeLabel": "电子票码",
                "orderFulfillHint": "柜台取票，无物流发货。",
                "cinemaSkin": "performance",
            },
            "menus": {
                "user": [
                    {"key": "my_orders"},
                    {"key": "seat_select"},
                    {"key": "shows"},
                    {"key": "notices"},
                    {"key": "balance_mine"},
                ],
                "admin": [
                    {"key": "orders"},
                    {"key": "shows"},
                    {"key": "users"},
                    {"key": "notices"},
                    {"key": "category"},
                ],
            },
        }
        model = schema_model(sql)
        model["title"] = domain["title"]
        model["sample_omit_tables"] = sample_omit_tables_from_schema(domain)
        model["sample_omit_columns"] = sample_omit_columns_from_schema(domain)
        ov = column_zh_overrides_from_labels(domain["labels"])
        for t in model.get("tables") or []:
            for b in ("columns", "core_columns", "own_columns"):
                for c in t.get(b) or []:
                    if isinstance(c, dict) and c.get("name") in ov:
                        c["label"] = ov[c["name"]]

        m = re.search(
            r"CREATE TABLE IF NOT EXISTS biz_order \((.*?)\);", sql, re.S | re.I
        )
        obody = m.group(1) if m else ""
        for bad in (
            "receiver_name",
            "tracking_no",
            "shipped_at",
            "refund_tracking_no",
            "refund_type",
            "address_line",
            "delivery_type",
        ):
            self.assertNotIn(bad, obody, f"SQL biz_order still has {bad}")

        sample = apply_er_display_mode(model, "sample")
        forbid_names = {
            "super_admin",
            "profile_editable",
            "enabled",
            "profile_json",
            "failed_login_count",
            "lock_until",
            "must_change_password",
            "password_changed_at",
            "security_question",
            "security_answer_hash",
            "email_activated",
            "activation_code",
            "real_name_acked",
            "admin_tags",
            "receiver_name",
            "receiver_phone",
            "address_line",
            "delivery_type",
            "tracking_no",
            "shipped_at",
            "refund_type",
            "refund_tracking_no",
        }
        forbid_zh = {
            "总管",
            "可改资料",
            "取件码/柜号",
            "物流单号",
            "收货人",
            "收货地址",
            "退款物流单号",
            "退款类型",
        }
        latin_re = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
        vague = {"编码", "时间", "链接", "资料"}
        for t in sample.get("tables") or []:
            tname = t.get("name")
            for c in t.get("own_columns") or []:
                if not isinstance(c, dict):
                    continue
                cn = str(c.get("name") or "")
                lab = str(c.get("label") or "")
                self.assertNotIn(cn, forbid_names, f"sample {tname}.{cn}")
                self.assertNotIn(lab, forbid_zh, f"sample {tname}.{cn}={lab}")
                self.assertFalse(
                    bool(lab and latin_re.match(lab)),
                    f"sample {tname}.{cn} ENGLISH={lab}",
                )
                self.assertNotIn(lab, vague, f"sample {tname}.{cn} vague={lab}")

        concept = render_conceptual_design(model)
        logical = render_logical_design(model)
        for name, blob in (("concept", concept), ("logical", logical)):
            plain = re.sub(r"<[^>]+>", "", blob)
            for bad in (
                "pinned",
                "tracking_no",
                "取件码/柜号",
                "总管",
                "可改资料",
                "物流单号",
                "收货人",
                "退款物流",
                "退款类型",
            ):
                self.assertNotIn(bad, plain, f"{name} contains {bad!r}")
            hits = sorted(set(re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]{2,}\b", plain)))
            ok = {"DBMS", "MySQL", "HTTPS", "Vue", "SpringBoot"}
            bad_hits = [h for h in hits if h not in ok]
            self.assertEqual(bad_hits, [], f"{name} latin {bad_hits}")


if __name__ == "__main__":
    unittest.main()
