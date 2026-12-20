"""论文「类图」排版入口。

实现分三处，这里只转发，旧的 import 不用改：
- class_layout_geom：几何与碰撞
- class_layout_place：摆框与 attach_layout
- class_layout_route：走线与零交叉
"""

from __future__ import annotations

import sys

from app.bake.schema import class_layout_geom as _g
from app.bake.schema import class_layout_place as _p
from app.bake.schema import class_layout_route as _r
from app.bake.schema.layout_elk import ElkLayoutError, layout_graph

_this = sys.modules[__name__]
for _part in (_g, _p, _r):
    for _key, _val in vars(_part).items():
        if _key.startswith("__"):
            continue
        setattr(_this, _key, _val)
# 单测 patch 点：保留在本模块命名空间
_this.layout_graph = layout_graph
_this.ElkLayoutError = ElkLayoutError
del _key, _val, _part, _this
