"""论文数据库设计正文入口。

实现分两处，这里只转发，旧的 import 不用改：
- thesis_concept：概念设计
- thesis_tables：逻辑设计和物理设计
"""

from __future__ import annotations

import sys

from app.bake.schema import thesis_concept as _p0
from app.bake.schema import thesis_tables as _p1

_this = sys.modules[__name__]
for _part in (_p0, _p1):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
