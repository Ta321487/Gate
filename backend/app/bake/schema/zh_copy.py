"""学生可见论文/材料中文句：数字与字母两侧不留空格。

例：表 3.1 → 表3.1；见表 3.1 所示 → 见表3.1所示；共设计 12 张 → 共设计12张；
使用 Vue 框架 → 使用Vue框架。拉丁词之间空格保留（Spring Boot）。
"""

from __future__ import annotations

import re
from typing import Any

_CJK = r"\u4e00-\u9fff"
_ALNUM = r"A-Za-z0-9"


def delivery_system_noun(title: str) -> str:
    """题名里的系统叫法。网站题写网站，平台题写平台，其余仍写系统。"""
    t = title or ""
    if "网站" in t:
        return "网站"
    if "平台" in t:
        return "平台"
    return "系统"


def squeeze_cjk_alnum_spaces(text: str) -> str:
    """去掉汉字与拉丁字母/数字之间的空格（含小数点编号两侧）。

    题注「表4.1 分类表（en）」保留普通空格（勿用不间断空格，Word 会显示°）。
    「见表3.1所示」仍无空格。
    """
    t = text or ""
    t = re.sub(rf"([{_CJK}])[ \t]+(?=[{_ALNUM}])", r"\1", t)
    t = re.sub(rf"([{_ALNUM}.])[ \t]+(?=[{_CJK}])", r"\1", t)
    # 题注样例「表4.1 用户表sys_user」：表号与中文表名之间保留普通空格
    t = re.sub(rf"(表\d+\.\d+)([{_CJK}]+表)", r"\1 \2", t)
    return t


def squeeze_material(value: Any) -> Any:
    """递归：str 贴边；list/tuple/dict 深入；其余原样。用于出稿末段。"""
    if isinstance(value, str):
        return squeeze_cjk_alnum_spaces(value)
    if isinstance(value, list):
        return [squeeze_material(x) for x in value]
    if isinstance(value, tuple):
        return tuple(squeeze_material(x) for x in value)
    if isinstance(value, dict):
        return {k: squeeze_material(v) for k, v in value.items()}
    return value
