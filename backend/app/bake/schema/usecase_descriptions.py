"""论文用例描述表入口。

实现分两处，这里只转发，旧的 import 不用改：
- usecase_desc_cases：决定写哪几个用例
- usecase_desc_text：写成表
"""

from __future__ import annotations

import sys

from app.bake.schema import usecase_desc_cases as _p0
from app.bake.schema import usecase_desc_text as _p1

_this = sys.modules[__name__]
for _part in (_p0, _p1):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
