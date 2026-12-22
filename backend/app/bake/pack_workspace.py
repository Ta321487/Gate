"""学生包工作区路径解析：frontend/src 与 Java 包根。

出包裁剪 / 注记 / lean 共用；禁止各分册再抄一份。
"""

from __future__ import annotations

from pathlib import Path


def java_root(dest: Path) -> Path | None:
    base = dest / "backend" / "src" / "main" / "java"
    if not base.is_dir():
        return None
    hits = list(base.glob("com/*/*"))
    for h in hits:
        if h.is_dir() and (h / "config").is_dir():
            return h
    for h in hits:
        if h.is_dir() and (
            (h / "capability").is_dir()
            or (h / "service").is_dir()
            or (h / "controller").is_dir()
        ):
            return h
    for p in base.rglob("capability"):
        if p.is_dir():
            return p.parent
    for p in base.rglob("service"):
        if p.is_dir():
            return p.parent
    return None


def fe_src(dest: Path) -> Path | None:
    p = dest / "frontend" / "src"
    return p if p.is_dir() else None


# 兼容旧私名
_java_root = java_root
_fe_src = fe_src
