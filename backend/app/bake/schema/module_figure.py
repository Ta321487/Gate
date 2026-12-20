"""功能图·出框入口。

实现分三处，这里只转发，旧的 import 不用改：
- module_figure_match：洗名字、对上菜单
- module_figure_tree：收成身份、模块和操作
- module_figure_api：组模型，并给序列图挑三张
"""

from __future__ import annotations

import sys

from app.bake.schema import module_figure_match as _p0
from app.bake.schema import module_figure_tree as _p1
from app.bake.schema import module_figure_api as _p2

_this = sys.modules[__name__]
for _part in (_p0, _p1, _p2):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
del _key, _val, _part, _this
