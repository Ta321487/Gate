"""皮 kind 分支禁止留在 builders_*：须进 kind_label_packs。"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1] / "app" / "bake" / "schema"
_FILES = (
    "builders_slot.py",
    "builders_archive.py",
    "builders_ticket.py",
    "builders_content.py",
)
# if/elif kind == … 与三元/赋值里的 kind ==
_KIND_EQ = re.compile(r"\bkind\s*==")


class BuildersNoProductKindBranchesTests(unittest.TestCase):
    def test_no_kind_eq_in_skin_builders(self) -> None:
        hits: list[str] = []
        for name in _FILES:
            text = (_ROOT / name).read_text(encoding="utf-8")
            for i, line in enumerate(text.splitlines(), 1):
                if _KIND_EQ.search(line):
                    hits.append(f"{name}:{i}: {line.strip()}")
        self.assertEqual(
            hits,
            [],
            msg="皮分支须进 kind_label_packs，禁止在 builders 写 kind ==：\n"
            + "\n".join(hits),
        )


if __name__ == "__main__":
    unittest.main()
