"""论文 E-R 图入口。

实现分两处，这里只转发，旧的 import 不用改：
- er_layout：排实体位置
- er_paint：画出来
"""

from __future__ import annotations

import sys

from app.bake.schema import er_layout as _p0
from app.bake.schema import er_paint as _p1

_this = sys.modules[__name__]
for _part in (_p0, _p1):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
