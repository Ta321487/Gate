"""论文用例图入口。

实现分三处，这里只转发，旧的 import 不用改：
- usecase_build：菜单归桶、洗名字
- usecase_from_list：按功能清单收成椭圆
- usecase_draw：排版并画出
"""

from __future__ import annotations

import sys

from app.bake.schema import usecase_build as _p0
from app.bake.schema import usecase_from_list as _p1
from app.bake.schema import usecase_draw as _p2

_this = sys.modules[__name__]
for _part in (_p0, _p1, _p2):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
