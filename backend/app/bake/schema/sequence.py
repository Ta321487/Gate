"""论文序列图入口。

实现分三处，这里只转发，旧的 import 不用改：
- sequence_scan：读菜单和页面上的按钮
- sequence_phase：排消息
- sequence_svg：画出来
"""

from __future__ import annotations

import sys

from app.bake.schema import sequence_scan as _p0
from app.bake.schema import sequence_phase as _p1
from app.bake.schema import sequence_svg as _p2

_this = sys.modules[__name__]
for _part in (_p0, _p1, _p2):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
