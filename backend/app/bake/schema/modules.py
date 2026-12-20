"""论文功能模块图入口。

实现分三处，这里只转发，旧的 import 不用改：
- module_materials：读开题 / 任务书
- module_figure：决定框
- module_svg：画出来
"""

from __future__ import annotations

import sys

from app.bake.schema import module_figure as _figure
from app.bake.schema import module_materials as _materials
from app.bake.schema import module_svg as _svg

_this = sys.modules[__name__]
for _part in (_materials, _figure, _svg):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
