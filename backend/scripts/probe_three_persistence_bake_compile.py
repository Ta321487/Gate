"""探针：DOMAIN_GROUPS 全部域 × jdbc/mybatis/jpa bake + mvn compile。

使用独立 GF_DATA_DIR（data/probe_run），避开工厂孤儿清理误删 workspace。
默认扫全族全域；传 --canary 仅各族代表。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

# 必须在 import app.* 之前切换数据目录
_ROOT = Path(__file__).resolve().parents[2]
_PROBE_DATA = _ROOT / "data" / "probe_run"
_PROBE_DATA.mkdir(parents=True, exist_ok=True)
os.environ["GF_DATA_DIR"] = str(_PROBE_DATA)
MVN = r"D:\apache-maven-3.8.6\bin\mvn.cmd"

from app.bake.catalog import _DOMAIN_DEFAULT_ARCH, build_spec, default_theme, themes_for_domain  # noqa: E402
from app.bake.domains import AUDIT_GROUP_CANARIES, DOMAIN_GROUPS, DOMAINS  # noqa: E402
from app.bake.engine import bake_project  # noqa: E402
from app.core.config import get_settings  # noqa: E402

# 探针跑矩阵时不要联网抓氛围图：外网 404 会按「8s × 3 次重试 × 每张图」把单个包拖到 2 分钟以上，
# 这里只验出包与编译，图不是被测对象。
import app.bake.portal_banners as _pb  # noqa: E402
import app.bake.unsplash_fetch as _uf  # noqa: E402

_uf.download_image = lambda *a, **k: False  # noqa: ARG005
_pb._search_photo_urls = lambda *a, **k: []  # noqa: ARG005
# 每个包要生成 116 张示例上传图（约 80s，占单包时间七成）；编译矩阵不验图，跳过。
import app.bake.demo_covers as _dc  # noqa: E402

_dc.materialize_demo_uploads = lambda *a, **k: []  # noqa: ARG005

# 各族代表（--canary）：与交付审计 AUDIT_GROUP_CANARIES 同表
FAMILY_CANARIES: list[tuple[str, str, str, str]] = [
    (
        gid,
        dom,
        title,
        _DOMAIN_DEFAULT_ARCH.get(dom, "ARCH-CRUD"),
    )
    for gid, dom, title in AUDIT_GROUP_CANARIES
]


def _all_cases() -> list[tuple[str, str, str, str]]:
    out: list[tuple[str, str, str, str]] = []
    for family, _label, domains in DOMAIN_GROUPS:
        for domain in domains:
            meta = DOMAINS.get(domain) or {}
            title = str(meta.get("label") or domain)
            # 题名补「管理系统」便于匹配，避免过短
            if "管理" not in title:
                title = f"{title}管理系统"
            arch = _DOMAIN_DEFAULT_ARCH.get(domain, "ARCH-CRUD")
            out.append((family, domain, title, arch))
    return out


def _theme_cases() -> list[tuple[str, str, str, str, str]]:
    """68 域 × 各自全部主题皮：皮只影响前端与洁净门禁，编译与它无关，跑 jdbc 一遍即可。"""
    out: list[tuple[str, str, str, str, str]] = []
    for family, domain, title, arch in _all_cases():
        for t in themes_for_domain(domain):
            out.append((family, domain, title, arch, str(t.get("id") or "")))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--canary", action="store_true", help="仅各族代表域")
    ap.add_argument(
        "--family",
        action="append",
        default=[],
        help="只跑指定族（可重复），如 reserve approve",
    )
    ap.add_argument(
        "--theme",
        default="",
        help="强制主题；默认用该域自己的默认皮（曾硬写 gen-ink，导致无此皮的门域假红）",
    )
    ap.add_argument("--shard", default="", help="分片 k/n，按域轮转切分，便于并行")
    ap.add_argument("--domain", action="append", default=[], help="只跑指定域（可重复）")
    ap.add_argument("--skip-compile", action="store_true", help="只出包不编译")
    ap.add_argument(
        "--theme-sweep",
        action="store_true",
        help="改为扫「域 × 各自每套皮」（jdbc 一遍，只出包）",
    )
    args = ap.parse_args()

    get_settings.cache_clear()
    settings = get_settings()
    if args.theme_sweep:
        rows = [(f, d, t, a, th) for f, d, t, a, th in _theme_cases()]
        if args.family:
            want = {f.strip() for f in args.family}
            rows = [r for r in rows if r[0] in want]
        if args.shard:
            k, n = (int(x) for x in args.shard.split("/"))
            rows = [r for i, r in enumerate(rows) if i % n == k]
        return _run_theme_sweep(rows)

    cases = FAMILY_CANARIES if args.canary else _all_cases()
    if args.family:
        want = {f.strip() for f in args.family}
        cases = [c for c in cases if c[0] in want]
    if args.shard:
        k, n = (int(x) for x in args.shard.split("/"))
        cases = [c for i, c in enumerate(cases) if i % n == k]
    if args.domain:
        want = {d.strip().upper() for d in args.domain}
        cases = [c for c in cases if c[1].upper() in want]

    results: list[dict[str, str]] = []
    total = len(cases) * 3
    idx = 0
    for family, domain, title, arch in cases:
        for pers in ("jdbc", "mybatis", "jpa"):
            idx += 1
            short = domain.replace("DOM-", "").lower().replace("_", "")
            pid = f"gf-ut-{short}-{pers}-{uuid.uuid4().hex[:6]}"
            dest = settings.workspace_dir / pid
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            spec = build_spec(
                title=title,
                archetype=arch,
                domain=domain,
                theme=args.theme or default_theme(domain),
                llm_enabled=False,
                match_mode="recommended",
                confidence=0.9,
                persistence=pers,
            )
            keep = False
            row = {
                "family": family,
                "domain": domain,
                "pers": pers,
                "bake": "",
                "mvn": "",
                "log": "",
            }
            try:
                ws = bake_project(pid, spec, f"{domain}_{pers}")
                pom = ws / "backend" / "pom.xml"
                if not pom.is_file():
                    found = sorted(ws.rglob("pom.xml"))
                    pom = found[0] if found else pom
                if not pom.is_file():
                    row.update(bake="BAKE_OK", mvn="NO_POM", log=str(ws))
                    keep = True
                elif args.skip_compile:
                    row.update(bake="BAKE_OK", mvn="SKIP", log="")
                else:
                    # 必须 -o：不带离线开关时每次 mvn 都去远端探元数据，一条链能慢十倍
                    r = subprocess.run(
                        [MVN, "-o", "-q", "-B", "-DskipTests", "compile"],
                        cwd=str(pom.parent),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=360,
                    )
                    out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
                    ok = r.returncode == 0
                    row.update(
                        bake="BAKE_OK",
                        mvn="MVN_OK" if ok else "MVN_FAIL",
                        log=out[-2500:],
                    )
                    keep = not ok
                if not keep:
                    shutil.rmtree(dest, ignore_errors=True)
            except Exception as e:  # noqa: BLE001
                row.update(bake="BAKE_FAIL", mvn="", log=str(e)[:2500])
            results.append(row)
            ok = row["bake"] == "BAKE_OK" and row["mvn"] == "MVN_OK"
            print(
                f"{'OK' if ok else 'FAIL':4} [{idx}/{total}] "
                f"{family:8} {domain:20} {pers:7} {row['bake']} {row['mvn']}",
                flush=True,
            )
            if not ok and row["log"]:
                print(row["log"][-1600:], flush=True)
                print("---", flush=True)

    fail = sum(1 for r in results if not (r["bake"] == "BAKE_OK" and r["mvn"] in ("MVN_OK", "SKIP")))
    tag = args.shard.replace("/", "-") or "all"
    out_path = _PROBE_DATA / f"probe_all_domains_result_{tag}.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY fail=", fail, "total=", len(results), flush=True)
    print("probe_data=", settings.workspace_dir, flush=True)
    print("result_json=", out_path, flush=True)
    return 1 if fail else 0


def _run_theme_sweep(rows: list[tuple[str, str, str, str, str]]) -> int:
    """域 × 皮：只出包，不编译（皮不影响后端编译，只影响洁净检查与前端肤）。"""
    settings = get_settings()
    results: list[dict[str, str]] = []
    total = len(rows)
    for idx, (family, domain, title, arch, theme) in enumerate(rows, start=1):
        short = domain.replace("DOM-", "").lower().replace("-", "").replace("_", "")
        pid = f"gf-th-{short}-{theme}-{uuid.uuid4().hex[:6]}"
        dest = settings.workspace_dir / pid
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        spec = build_spec(
            title=title,
            archetype=arch,
            domain=domain,
            theme=theme,
            llm_enabled=False,
            match_mode="recommended",
            confidence=0.9,
            persistence="jdbc",
        )
        row = {"family": family, "domain": domain, "theme": theme, "bake": "", "log": ""}
        try:
            ws = bake_project(pid, spec, f"{domain}_{theme}")
            row.update(bake="BAKE_OK")
            shutil.rmtree(dest, ignore_errors=True)
            if not (ws / "backend").is_dir():
                row.update(bake="BAKE_OK_NO_TREE")
        except Exception as e:  # noqa: BLE001
            row.update(bake="BAKE_FAIL", log=str(e)[:800])
        results.append(row)
        bad = row["bake"] != "BAKE_OK"
        print(
            f"{'FAIL' if bad else 'OK':4} [{idx}/{total}] {family:8} {domain:20} {theme:16} {row['bake']}",
            flush=True,
        )
        if bad and row["log"]:
            print("   ", row["log"][:400], flush=True)

    fail = sum(1 for r in results if r["bake"] != "BAKE_OK")
    out_path = _PROBE_DATA / "probe_theme_sweep_result.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY theme_fail=", fail, "total=", len(results), flush=True)
    print("result_json=", out_path, flush=True)
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
