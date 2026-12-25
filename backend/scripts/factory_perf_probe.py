"""工厂控制台墙钟探针（只读 GET）。

对着已启动的工厂后端量两件事：
1. 常用页面单次要多久。
2. 一段重计算进行时，健康检查和列表还会不会被拖住。

不生成、不写库、不启预览。用法（在 backend 目录）：

    .\\.venv\\Scripts\\python.exe scripts\\factory_perf_probe.py
    .\\.venv\\Scripts\\python.exe scripts\\factory_perf_probe.py --base http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Hit:
    name: str
    path: str
    ms: float
    status: int
    nbytes: int
    error: str = ""


def _get(base: str, path: str, timeout: float) -> Hit:
    url = base.rstrip("/") + path
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            code = int(resp.status)
        return Hit(path, path, (time.perf_counter() - t0) * 1000.0, code, len(body))
    except urllib.error.HTTPError as exc:
        raw = exc.read() if exc.fp else b""
        return Hit(
            path,
            path,
            (time.perf_counter() - t0) * 1000.0,
            int(exc.code),
            len(raw),
            error=(raw[:180].decode("utf-8", "replace") or exc.reason),
        )
    except Exception as exc:  # noqa: BLE001
        return Hit(path, path, (time.perf_counter() - t0) * 1000.0, 0, 0, error=str(exc)[:180])


def _fmt(hit: Hit) -> str:
    flag = ""
    if hit.error:
        flag = f"  {hit.error}"
    elif hit.ms >= 3000:
        flag = "  慢"
    elif hit.ms >= 800:
        flag = "  偏慢"
    return f"{hit.ms:8.0f} ms  HTTP {hit.status or '-':>3}  {hit.nbytes:7d} B  {hit.name}{flag}"


def _pick_project(base: str) -> tuple[dict | None, Hit]:
    hit = _get(base, "/api/projects", 60)
    hit.name = "项目列表"
    if hit.status != 200 or hit.error:
        return None, hit
    # 重新取 JSON（上面的 body 没留）。列表再打一次会污染计时，这里用同一次不行。
    # 计时已完成，补一次解析请求不计入表。
    url = base.rstrip("/") + "/api/projects"
    with urllib.request.urlopen(url, timeout=60) as resp:
        rows = json.loads(resp.read().decode("utf-8"))
    if not isinstance(rows, list) or not rows:
        return None, hit
    rank = {"generated": 0, "running": 1, "failed": 2, "ready": 3}
    rows.sort(key=lambda r: rank.get(str(r.get("status") or ""), 9))
    return rows[0], hit


def _overlap(base: str, heavy_path: str, heavy_timeout: float) -> tuple[Hit, list[Hit]]:
    """重请求进行时，连打健康检查。健康检查若要等重请求结束，就是整站被拖住。"""
    box: dict[str, Hit] = {}

    def _heavy() -> None:
        box["heavy"] = _get(base, heavy_path, heavy_timeout)
        box["heavy"].name = "重请求 " + heavy_path

    th = threading.Thread(target=_heavy, daemon=True)
    t_start = time.perf_counter()
    th.start()
    time.sleep(0.4)
    samples: list[Hit] = []
    while th.is_alive() and len(samples) < 6:
        samples.append(_get(base, "/api/health", 30))
        samples[-1].name = f"重叠中的健康检查 #{len(samples)}"
        if not th.is_alive():
            break
        time.sleep(0.3)
    th.join(timeout=heavy_timeout + 5)
    heavy = box.get("heavy") or Hit(heavy_path, heavy_path, (time.perf_counter() - t_start) * 1000.0, 0, 0, error="重请求没有返回")
    return heavy, samples


def main() -> None:
    parser = argparse.ArgumentParser(description="工厂控制台只读墙钟探针")
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    base = args.base

    print(f"目标 {base}")
    print("只读。单位是毫秒，含排队。")
    print()

    light = [
        ("健康检查", "/api/health", 15),
        ("健康检查 第二次", "/api/health", 15),
        ("统计", "/api/projects/stats", 30),
    ]
    rows: list[Hit] = []
    for name, path, timeout in light:
        hit = _get(base, path, timeout)
        hit.name = name
        rows.append(hit)
        print(_fmt(hit))

    project, list_hit = _pick_project(base)
    list_hit.name = "项目列表"
    rows.append(list_hit)
    print(_fmt(list_hit))

    if project:
        pid = str(project.get("id") or "")
        title = str(project.get("title") or "")
        status = str(project.get("status") or "")
        print()
        print(f"抽样项目 {pid}  {status}  {title}")
        for name, path, timeout in (
            ("项目轮询", f"/api/projects/{pid}/poll", 30),
            ("项目详情", f"/api/projects/{pid}", 60),
            ("库表", f"/api/projects/{pid}/schema", 90),
            ("功能模块图", f"/api/projects/{pid}/schema/modules", 120),
            ("E-R 图", f"/api/projects/{pid}/schema/er", 120),
            ("类图", f"/api/projects/{pid}/schema/classes", 180),
            ("用例图", f"/api/projects/{pid}/schema/usecases?actor=user", 120),
        ):
            hit = _get(base, path, timeout)
            hit.name = name
            rows.append(hit)
            print(_fmt(hit))
    heavy_path = "/api/system/layout-gate"
    print()
    print(f"重叠：一边请求 {heavy_path}（布局闸，刚才没打过），一边打健康检查")
    heavy, samples = _overlap(base, heavy_path, 180)
    print(_fmt(heavy))
    for sample in samples:
        print(_fmt(sample))
    if samples and heavy.ms > 0:
        slow = [s for s in samples if s.ms >= 800]
        waited = [s for s in samples if s.ms > heavy.ms * 0.8 and heavy.ms >= 1000]
        if heavy.ms < 1000:
            verdict = "布局闸本身不到 1 秒，这次看不出会不会拖死整站"
        elif waited or slow:
            verdict = "健康检查被布局闸拖慢：整站仍会一起卡"
        else:
            verdict = "布局闸进行时健康检查仍快：整站没有被这一下拖死"
        print()
        print(verdict)


if __name__ == "__main__":
    main()
