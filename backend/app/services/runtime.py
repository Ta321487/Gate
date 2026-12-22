"""学生项目前后端进程启停（本机）。"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from shutil import which
from typing import Optional, TextIO

from app.core.config import get_settings

# Vite / chalk 等彩色日志；纯文本 UI 需剥掉，否则显示成 [32m 乱码
_ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


@dataclass
class ProcHandle:
    pid: int
    log_path: Path
    process: subprocess.Popen


@dataclass
class RuntimeStore:
    backends: dict[str, ProcHandle] = field(default_factory=dict)
    frontends: dict[str, ProcHandle] = field(default_factory=dict)


STORE = RuntimeStore()

# 残缺 node_modules 的典型症状：目录在但关键包缺失（快速探针）
_FE_REQUIRED_PKG_MARKERS = (
    "node_modules/vue/package.json",
    "node_modules/element-plus/package.json",
    "node_modules/@element-plus/icons-vue/package.json",
    "node_modules/vite/package.json",
    "node_modules/qrcode/package.json",
)


def _strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text or "")


def _tail(path: Path, n: int = 40) -> str:
    if not path.exists():
        return "等待启动…"
    raw = path.read_text(encoding="utf-8", errors="ignore")
    lines = _strip_ansi(raw).splitlines()
    return "\n".join(lines[-n:]) or "（空）"


def _kill(handle: ProcHandle) -> None:
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/PID", str(handle.pid), "/T", "/F"],
                capture_output=True,
                check=False,
            )
        else:
            os.killpg(os.getpgid(handle.pid), signal.SIGTERM)
    except Exception:  # noqa: BLE001
        try:
            handle.process.kill()
        except Exception:  # noqa: BLE001
            pass
    # 等句柄退出，避免随后 rmtree 撞上未释放的文件锁（尤其 Windows）
    try:
        handle.process.wait(timeout=3)
    except Exception:  # noqa: BLE001
        pass


def _listening_ports_win() -> dict[int, set[int]]:
    """一次 netstat：port -> pids（仅 LISTENING）。"""
    out_map: dict[int, set[int]] = {}
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "TCP"],
            text=True,
            errors="ignore",
        )
    except Exception:  # noqa: BLE001
        return out_map
    for line in out.splitlines():
        if "LISTENING" not in line.upper():
            continue
        parts = line.split()
        if len(parts) < 4:
            continue
        local = parts[1] if parts[0].upper().startswith("TCP") else parts[0]
        if ":" not in local:
            continue
        try:
            port = int(local.rsplit(":", 1)[-1])
            pid = int(parts[-1])
        except ValueError:
            continue
        if port > 0 and pid > 0:
            out_map.setdefault(port, set()).add(pid)
    return out_map


def listening_tcp_ports() -> set[int]:
    """当前本机 TCP LISTENING 端口集合（供系统页/批量清理，避免逐端口探测）。"""
    if sys.platform == "win32":
        return set(_listening_ports_win())
    ports: set[int] = set()
    try:
        out = subprocess.check_output(
            ["ss", "-lntH"],
            text=True,
            errors="ignore",
        )
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            local = parts[3]
            if ":" not in local:
                continue
            try:
                ports.add(int(local.rsplit(":", 1)[-1]))
            except ValueError:
                continue
    except Exception:  # noqa: BLE001
        pass
    return ports


def listening_ports_with_pids() -> dict[int, set[int]]:
    """一次 netstat 的 port→pids 快照（批量停止复用，避免逐端口重复探测）。"""
    if sys.platform == "win32":
        return _listening_ports_win()
    out: dict[int, set[int]] = {}
    for port in listening_tcp_ports():
        out[port] = set(_pids_on_port(port))
    return out


def available_memory_mb() -> int | None:
    """可用物理内存 MB（批量启动前预检用）；探测失败返回 None。"""
    if sys.platform == "win32":
        try:
            import ctypes

            class _MemStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            st = _MemStatusEx()
            st.dwLength = ctypes.sizeof(_MemStatusEx)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return int(st.ullAvailPhys // (1024 * 1024))
        except Exception:  # noqa: BLE001
            return None
        return None
    try:
        pages = int(os.sysconf("SC_AVPHYS_PAGES"))
        size = int(os.sysconf("SC_PAGE_SIZE"))
        return pages * size // (1024 * 1024)
    except Exception:  # noqa: BLE001
        return None


def _pids_on_port(port: int) -> list[int]:
    """查出占用端口的 PID（工厂重启后 STORE 会丢，必须按端口杀）。"""
    if sys.platform == "win32":
        return sorted(_listening_ports_win().get(port, ()))
    pids: set[int] = set()
    try:
        out = subprocess.check_output(
            ["lsof", "-ti", f"tcp:{port}"],
            text=True,
            errors="ignore",
        )
        for tok in out.split():
            try:
                pids.add(int(tok))
            except ValueError:
                pass
    except Exception:  # noqa: BLE001
        return []
    return sorted(pids)


def _kill_port(port: int, pids: list[int] | None = None) -> None:
    """按端口清孤儿进程；pids 非 None 时复用整批 netstat 快照（空列表=该端口已没人监听）。"""
    for pid in _pids_on_port(port) if pids is None else pids:
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True,
                    check=False,
                )
            else:
                os.kill(pid, signal.SIGTERM)
        except Exception:  # noqa: BLE001
            pass


# 启停日志头：--- start port=9100 --- 或 --- start port=9200 proxy=9100 ---
_START_PORT_RE = re.compile(r"(?m)^---\s*start\s+port=(\d+)\b")


def _side_log_path(project_id: str, side: str) -> Path:
    settings = get_settings()
    return settings.logs_dir / project_id / f"{side}.log"


def port_from_side_log(project_id: str, side: str) -> int | None:
    """从 backend/frontend.log 解析最近一次启动端口（停启截断前可读）。"""
    path = _side_log_path(project_id, side)
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    matches = _START_PORT_RE.findall(text)
    if not matches:
        return None
    try:
        return int(matches[-1])
    except ValueError:
        return None


def backend_port_healthy(port: int) -> bool:
    if not port or not _tcp_open(port):
        return False
    return bool(
        _http_ok(f"http://127.0.0.1:{port}/actuator/health")
        or _http_ok(f"http://127.0.0.1:{port}/api/meta")
        or _http_ok(f"http://127.0.0.1:{port}/")
    )


def frontend_port_healthy(port: int) -> bool:
    return bool(port and _tcp_open(port) and _http_ok(f"http://127.0.0.1:{port}/"))


# 内部别名（旧调用点）
_backend_http_healthy = backend_port_healthy
_frontend_http_healthy = frontend_port_healthy


def _pid_command_line(pid: int) -> str:
    """读进程命令行（识别工作区孤儿 JVM / Vite）。"""
    if pid <= 0:
        return ""
    if sys.platform == "win32":
        try:
            out = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine",
                ],
                text=True,
                errors="ignore",
                timeout=8,
            )
            return (out or "").strip()
        except Exception:  # noqa: BLE001
            return ""
    try:
        raw = Path(f"/proc/{int(pid)}/cmdline").read_bytes()
        return raw.replace(b"\x00", b" ").decode("utf-8", "ignore").strip()
    except Exception:  # noqa: BLE001
        return ""


def _norm_path_token(p: str | Path) -> str:
    return str(p).replace("/", "\\").lower()


def workspace_pool_listening_port(
    workspace: Path | None,
    *,
    side: str,
) -> int | None:
    """端口池里命令行含本工作区路径、且已可服务的监听端口（登记漂移时用）。"""
    if workspace is None:
        return None
    try:
        ws = workspace.resolve()
    except OSError:
        return None
    if not ws.is_dir():
        return None
    settings = get_settings()
    if side == "backend":
        lo, hi = settings.backend_port_start, settings.backend_port_end
        healthy = _backend_http_healthy
    else:
        lo, hi = settings.frontend_port_start, settings.frontend_port_end
        healthy = _frontend_http_healthy
    marker = _norm_path_token(ws)
    snap = listening_ports_with_pids()
    for port in sorted(p for p in snap if lo <= p <= hi):
        if not healthy(port):
            continue
        for pid in snap.get(port) or ():
            cmd = _norm_path_token(_pid_command_line(pid))
            if marker and marker in cmd:
                return port
    return None


def kill_pool_orphans_for_workspace(workspace: Path | None, *, side: str) -> list[int]:
    """杀掉端口池内命令行指向本工作区的监听进程（Maven fork 遗孤 / 登记端口已换）。"""
    if workspace is None:
        return []
    try:
        ws = workspace.resolve()
    except OSError:
        return []
    if not ws.is_dir():
        return []
    settings = get_settings()
    if side == "backend":
        lo, hi = settings.backend_port_start, settings.backend_port_end
    else:
        lo, hi = settings.frontend_port_start, settings.frontend_port_end
    marker = _norm_path_token(ws)
    snap = listening_ports_with_pids()
    killed: list[int] = []
    for port, pids in snap.items():
        if port < lo or port > hi:
            continue
        hit = False
        for pid in pids:
            cmd = _norm_path_token(_pid_command_line(pid))
            if marker and marker in cmd:
                hit = True
                try:
                    if sys.platform == "win32":
                        subprocess.run(
                            ["taskkill", "/PID", str(pid), "/T", "/F"],
                            capture_output=True,
                            check=False,
                        )
                    else:
                        os.kill(pid, signal.SIGTERM)
                    killed.append(pid)
                except Exception:  # noqa: BLE001
                    pass
        if hit:
            _kill_port(port, sorted(pids))
    return killed


def discover_backend_port(
    project_id: str,
    registered: int | None,
    *,
    workspace: Path | None = None,
) -> int:
    """实占后端端口：登记健康优先 → 日志端口 → 工作区池内孤儿。"""
    reg = int(registered or 0)
    if reg and _backend_http_healthy(reg):
        return reg
    log_p = port_from_side_log(project_id, "backend") or 0
    if log_p and log_p != reg and _backend_http_healthy(log_p):
        return log_p
    orphan = workspace_pool_listening_port(workspace, side="backend") or 0
    if orphan and orphan not in (reg, log_p) and _backend_http_healthy(orphan):
        return orphan
    if reg and _tcp_open(reg):
        return reg
    if log_p and _tcp_open(log_p):
        return log_p
    if orphan and _tcp_open(orphan):
        return orphan
    return reg or log_p or orphan or 0


def discover_frontend_port(
    project_id: str,
    registered: int | None,
    *,
    workspace: Path | None = None,
) -> int:
    reg = int(registered or 0)
    if reg and _frontend_http_healthy(reg):
        return reg
    log_p = port_from_side_log(project_id, "frontend") or 0
    if log_p and log_p != reg and _frontend_http_healthy(log_p):
        return log_p
    orphan = workspace_pool_listening_port(workspace, side="frontend") or 0
    if orphan and orphan not in (reg, log_p) and _frontend_http_healthy(orphan):
        return orphan
    if reg and _tcp_open(reg):
        return reg
    if log_p and _tcp_open(log_p):
        return log_p
    if orphan and _tcp_open(orphan):
        return orphan
    return reg or log_p or orphan or 0


def _resolve_cmd(name: str) -> Optional[str]:
    """Windows 下优先 .cmd/.bat，避免 CreateProcess 找不到无扩展名脚本。"""
    if sys.platform == "win32":
        for cand in (f"{name}.cmd", f"{name}.bat", name):
            found = which(cand)
            if found:
                return found
        return None
    return which(name)


def _creationflags() -> int:
    if sys.platform == "win32":
        return subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    return 0


def _popen(cmd: list[str], *, cwd: Path, log_f, env: Optional[dict] = None) -> subprocess.Popen:
    use_shell = sys.platform == "win32"
    if use_shell:
        from subprocess import list2cmdline

        args: str | list[str] = list2cmdline(cmd)
    else:
        args = cmd
    return subprocess.Popen(
        args,
        cwd=str(cwd),
        stdout=log_f,
        stderr=subprocess.STDOUT,
        env=env,
        creationflags=_creationflags(),
        shell=use_shell,
    )


def apply_local_tmpdir(env: dict, base: Path) -> Path | None:
    """把 TMP/TEMP/TMPDIR 指到可写目录。

    Windows 系统 Temp 偶发 EPERM/AccessDenied（杀软、ACL、残留锁），
    Playwright mkdtemp / Maven 临时文件都会踩。写不通则返回 None，调用方保留系统 Temp。
    """
    try:
        run_tmp = Path(base).resolve()
        run_tmp.mkdir(parents=True, exist_ok=True)
        probe = run_tmp / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except OSError:
        return None
    env["TMP"] = str(run_tmp)
    env["TEMP"] = str(run_tmp)
    env["TMPDIR"] = str(run_tmp)
    return run_tmp


def _tcp_open(port: int, timeout: float = 0.15) -> bool:
    """端口未监听时立刻失败，避免对死端口做 HTTP 探测（每次最多 ~0.8s × 多条 URL）。"""
    if not port:
        return False
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def _http_ok(url: str, timeout: float = 0.8) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return 200 <= getattr(resp, "status", 200) < 500
    except Exception:  # noqa: BLE001
        return False


def _log_has_fe_fatal(text: str) -> bool:
    needles = (
        "Could not resolve",
        "Build failed",
        "npm ERR!",
        "ERESOLVE",
        "ENOENT",
        "ERROR start frontend",
        "deps incomplete",
        "npm install FAILED",
    )
    return any(n in text for n in needles)


def _log_has_be_fatal(text: str) -> bool:
    """Maven/Spring 启动失败痕迹。-q 下未必有 BUILD FAILURE，须认 COMPILATION ERROR 等。"""
    needles = (
        "BUILD FAILURE",
        "COMPILATION ERROR",
        "Failed to execute goal",
        "ERROR start backend",
        "ERROR ensure DB",
        "APPLICATION FAILED TO START",
    )
    return any(n in (text or "") for n in needles)


def _dep_pkg_marker(fe: Path, name: str) -> Path:
    """package.json 依赖名 → node_modules 内 package.json（含 @scope/pkg）。"""
    return fe / "node_modules" / Path(*str(name).split("/")) / "package.json"


def frontend_deps_ok(fe: Path) -> bool:
    """关键探针 + package.json 声明的依赖均须落地，避免旧共享缓存缺 qrcode 等仍 skip install。"""
    if not all((fe / rel).exists() for rel in _FE_REQUIRED_PKG_MARKERS):
        return False
    pkg = fe / "package.json"
    if not pkg.is_file():
        return True
    try:
        data = json.loads(pkg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    names: set[str] = set()
    for key in ("dependencies", "devDependencies"):
        block = data.get(key) or {}
        if isinstance(block, dict):
            names.update(str(n) for n in block)
    return all(_dep_pkg_marker(fe, name).is_file() for name in names)


def detach_frontend_deps(workspace: Path) -> None:
    """删除工作区前先卸掉 node_modules 联接，避免 rmtree 误删共享缓存。"""
    fe = workspace / "frontend"
    if fe.is_dir():
        _remove_node_modules(fe)


def _remove_node_modules(fe: Path) -> None:
    nm = fe / "node_modules"
    if not nm.exists() and not nm.is_symlink():
        try:
            if hasattr(nm, "is_junction") and nm.is_junction():
                pass
            else:
                return
        except OSError:
            return
    try:
        is_link = nm.is_symlink() or (hasattr(nm, "is_junction") and nm.is_junction())
        if is_link:
            # 联接 / 符号链接：只删入口，不动目标
            if sys.platform == "win32":
                subprocess.run(
                    ["cmd", "/c", "rmdir", str(nm)],
                    check=False,
                    capture_output=True,
                )
            nm.unlink(missing_ok=True)
        else:
            shutil.rmtree(nm, ignore_errors=True)
            if nm.exists() and sys.platform == "win32":
                subprocess.run(
                    ["cmd", "/c", "rmdir", "/s", "/q", str(nm)],
                    check=False,
                    capture_output=True,
                )
    except OSError:
        if sys.platform == "win32":
            subprocess.run(
                ["cmd", "/c", "rmdir", str(nm)],
                check=False,
                capture_output=True,
            )
        shutil.rmtree(nm, ignore_errors=True)


def _link_node_modules(cache_nm: Path, fe: Path) -> None:
    """把共享 node_modules 挂到项目 frontend（Windows 目录联接 / 其它系统 symlink）。"""
    _remove_node_modules(fe)
    dest = fe / "node_modules"
    if sys.platform == "win32":
        r = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dest), str(cache_nm)],
            capture_output=True,
            text=True,
        )
        if r.returncode != 0 or not dest.exists():
            raise RuntimeError((r.stderr or r.stdout or "mklink failed").strip())
    else:
        dest.symlink_to(cache_nm, target_is_directory=True)


def _npm_install_env(*, npm_cache: Path) -> dict[str, str]:
    """npm install 用工厂自管 cache，避开用户 AppData\\Local\\npm-cache 的 Windows EPERM。"""
    env = os.environ.copy()
    npm_cache.mkdir(parents=True, exist_ok=True)
    # npm 认 npm_config_*；同时写 cache 兼容旧 CLI
    env["npm_config_cache"] = str(npm_cache)
    env["npm_config_logs_dir"] = str(npm_cache / "_logs")
    env["npm_config_color"] = "false"
    env["NO_COLOR"] = "1"
    env["FORCE_COLOR"] = "0"
    return env


def prepare_frontend_deps(fe: Path, npm: str, log_f: TextIO) -> None:
    """
    确保 frontend 依赖可用。
    首次：在 data/cache/baseline-frontend 里 npm install 一次；
    之后：目录联接/软链到各项目，跳过重复安装（Windows 上可省数分钟）。
    """
    if frontend_deps_ok(fe):
        log_f.write("deps ok · skip npm install\n")
        log_f.flush()
        return

    pkg = fe / "package.json"
    if not pkg.exists():
        raise RuntimeError("frontend/package.json 不存在")

    settings = get_settings()
    cache = settings.cache_dir / "baseline-frontend"
    npm_cache = settings.cache_dir / "npm-cache"
    cache.mkdir(parents=True, exist_ok=True)
    cache_pkg = cache / "package.json"
    pkg_text = pkg.read_text(encoding="utf-8")

    cache_stale = (not frontend_deps_ok(cache)) or (
        not cache_pkg.exists() or cache_pkg.read_text(encoding="utf-8") != pkg_text
    )
    if cache_stale:
        log_f.write("warming shared frontend cache (npm install once) …\n")
        log_f.write(f"npm cache: {npm_cache}\n")
        log_f.flush()
        cache_pkg.write_text(pkg_text, encoding="utf-8")
        lock = fe / "package-lock.json"
        if lock.exists():
            shutil.copy2(lock, cache / "package-lock.json")
        _remove_node_modules(cache)
        r = subprocess.run(
            [npm, "install"],
            cwd=str(cache),
            env=_npm_install_env(npm_cache=npm_cache),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        if r.returncode != 0 or not frontend_deps_ok(cache):
            tail = (r.stderr or r.stdout or "")[-2000:]
            log_f.write(f"npm install FAILED in cache\n{tail}\n")
            log_f.flush()
            # 细节已写在同一份前端启动日志里；勿再说「见 frontend.log」造成套娃
            raise RuntimeError(
                "共享前端依赖安装失败（上方 npm 报错；常见于本机缓存被占用/杀软拦截）"
            )
        log_f.write("shared cache ready\n")
        log_f.flush()
    else:
        log_f.write("shared frontend cache hit\n")
        log_f.flush()

    try:
        _link_node_modules(cache / "node_modules", fe)
        log_f.write("linked node_modules ← data/cache/baseline-frontend\n")
        log_f.flush()
    except Exception as e:  # noqa: BLE001
        log_f.write(f"link failed ({e}); copying node_modules …\n")
        log_f.flush()
        _remove_node_modules(fe)
        shutil.copytree(cache / "node_modules", fe / "node_modules")

    if not frontend_deps_ok(fe):
        raise RuntimeError("前端依赖仍不完整")


def start_backend(project_id: str, workspace: Path, port: int, db_name: str = "") -> str:
    stop_backend(project_id, port, workspace=workspace)
    settings = get_settings()
    log_dir = settings.logs_dir / project_id
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "backend.log"
    be = workspace / "backend"

    # 先落库再启 Spring，避免无库/空库启动失败
    if db_name:
        from app.services.student_db import datasource_env, ensure_student_schema

        try:
            ensure_student_schema(workspace, db_name)
        except RuntimeError as e:
            with open(log_path, "w", encoding="utf-8") as lf:
                lf.write(f"--- start port={port} ---\nERROR ensure DB: {e}\n")
            raise

    mvn = _resolve_cmd("mvn")
    log_f = open(log_path, "w", encoding="utf-8")
    log_f.write(f"--- start port={port} db={db_name or '-'} ---\n")
    log_f.flush()

    env = os.environ.copy()
    # Maven 启动器 JVM 只负责等子进程，默认堆可达 ~378 MB/预览；限堆避免白占
    env.setdefault("MAVEN_OPTS", "-Xmx192m")
    # Windows 系统 Temp 偶发 AccessDenied（杀软/残留 tomcat.*）；改用项目本地临时目录
    run_tmp = apply_local_tmpdir(env, workspace / ".runtime-tmp")
    if run_tmp is not None:
        # 覆盖而非追加，避免叠多层 JAVA_TOOL_OPTIONS
        env["JAVA_TOOL_OPTIONS"] = f"-Djava.io.tmpdir={run_tmp}"
        log_f.write(f"tmpdir: {run_tmp}\n")
        log_f.flush()
    else:
        log_f.write("WARN local tmpdir unavailable; fallback to system TEMP\n")
        log_f.flush()
    if db_name:
        from app.services.student_db import datasource_env

        env.update(datasource_env(db_name))
        log_f.write(f"datasource: {env.get('SPRING_DATASOURCE_URL')}\n")
        log_f.flush()

    try:
        if (be / "pom.xml").exists() and mvn:
            # 包名重映射后 target 可能残留 com.thesis.ThesisApplication.class
            from app.bake.java_package import find_java_package_root, purge_stale_thesis_classes
            from app.bake.persistence import ensure_jpa_application_yml, ensure_mybatis_application_yml

            purge_stale_thesis_classes(be)
            # 旧 bake 可能被 thesis 重写吞掉 persistence 段；启动前按实包补齐
            if any(be.rglob("MybatisSupport.java")) or any(be.rglob("JpaSupport.java")):
                try:
                    java_root = be / "src" / "main" / "java"
                    pkg = (
                        find_java_package_root(workspace)
                        .relative_to(java_root)
                        .as_posix()
                        .replace("/", ".")
                    )
                except Exception:  # noqa: BLE001
                    pkg = "com.thesis"
                if any(be.rglob("MybatisSupport.java")):
                    ensure_mybatis_application_yml(workspace, java_package=pkg)
                if any(be.rglob("JpaSupport.java")):
                    ensure_jpa_application_yml(workspace, java_package=pkg)
            bind = settings.bind_host
            # 本机预览：验证码可回显明文（学生自行 mvn 默认仍关闭）
            args = [
                f"--server.port={port}",
                f"--server.address={bind}",
                "--thesis.local-dev.captcha-plain=true",
            ]
            jvm_bits = [
                "-Xmx320m",
                "-XX:MaxMetaspaceSize=192m",
                "-XX:TieredStopAtLevel=1",
            ]
            if run_tmp is not None:
                jvm_bits.append(f"-Djava.io.tmpdir={run_tmp}")
            cmd = [
                mvn,
                "-q",
                "spring-boot:run",
                f"-Dspring-boot.run.arguments={' '.join(args)}",
                # 应用 JVM 限堆；必须保留 -XX:TieredStopAtLevel=1（不加会显著拖慢启动）
                "-Dspring-boot.run.jvmArguments=" + " ".join(jvm_bits),
            ]
            log_f.write(
                f"cmd: {cmd[0]} spring-boot:run port={port} address={bind} captcha-plain=on\n"
                f"jvm: {' '.join(jvm_bits)} · MAVEN_OPTS={env.get('MAVEN_OPTS')}\n"
            )
            log_f.flush()
            p = _popen(cmd, cwd=be, log_f=log_f, env=env)
        else:
            bind = settings.bind_host
            stub = log_dir / "_be_stub.py"
            stub.write_text(
                f"""
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'OK')
    def log_message(self, *a): pass
print('stub backend on {bind}:{port} (no mvn)')
HTTPServer(('{bind}', {port}), H).serve_forever()
""",
                encoding="utf-8",
            )
            log_f.write("fallback: python stub (mvn not found)\n")
            log_f.flush()
            p = _popen([sys.executable, str(stub)], cwd=log_dir, log_f=log_f, env=env)
    except Exception as e:  # noqa: BLE001
        log_f.write(f"ERROR start backend: {e}\n")
        log_f.flush()
        log_f.close()
        raise RuntimeError(f"后端启动失败: {e}") from e

    STORE.backends[project_id] = ProcHandle(pid=p.pid, log_path=log_path, process=p)
    return _tail(log_path)


def _clear_vite_cache(fe: Path, log_f: TextIO) -> None:
    """清掉 Vite 预构建缓存。共享 node_modules 时默认写在联接目录里，Windows 易 EBUSY。"""
    for rel in (".vite", "node_modules/.vite"):
        target = fe / rel
        if not target.exists():
            continue
        shutil.rmtree(target, ignore_errors=True)
        # Windows 偶发删不净：再清 deps_temp_*
        if target.exists() and target.is_dir():
            for child in target.iterdir():
                if child.name.startswith("deps_temp"):
                    shutil.rmtree(child, ignore_errors=True)
        log_f.write(f"cleared vite cache: {rel}\n")
        log_f.flush()


def start_frontend(project_id: str, workspace: Path, port: int, backend_port: int) -> str:
    stop_frontend(project_id, port, workspace=workspace)
    settings = get_settings()
    log_dir = settings.logs_dir / project_id
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "frontend.log"
    fe = workspace / "frontend"

    # 代理必须打到实占后端口，避免登记 9101、JVM 仍在 9100 时页面空转
    proxy_port = discover_backend_port(
        project_id, backend_port, workspace=workspace
    ) or int(backend_port or 0)

    npm = _resolve_cmd("npm")
    log_f = open(log_path, "w", encoding="utf-8")
    log_f.write(f"--- start port={port} proxy={proxy_port} ---\n")
    if proxy_port and backend_port and proxy_port != int(backend_port):
        log_f.write(
            f"WARN backend port drift: registered={backend_port} effective={proxy_port}\n"
        )
    log_f.flush()

    try:
        if (fe / "package.json").exists() and npm:
            env = os.environ.copy()
            env["VITE_API_PROXY"] = f"http://127.0.0.1:{proxy_port}"
            # 关闭彩色输出，避免前端日志里 ESC 码在运营端显示成乱码
            env["NO_COLOR"] = "1"
            env["FORCE_COLOR"] = "0"
            env["npm_config_color"] = "false"
            bind = settings.bind_host
            # 共享缓存联接 node_modules，避免每题全量 npm install
            prepare_frontend_deps(fe, npm, log_f)
            _clear_vite_cache(fe, log_f)
            if sys.platform == "win32":
                lines = [
                    "@echo off",
                    f'cd /d "{fe}"',
                    "echo deps ready · starting vite",
                    f'call "{npm}" run dev -- --host {bind} --port {port}',
                    "exit /b %ERRORLEVEL%",
                ]
                script = log_dir / "_start_fe.cmd"
                script.write_text("\r\n".join(lines), encoding="utf-8")
                log_f.write(f"cmd: {script.name} host={bind}\n")
                log_f.flush()
                p = subprocess.Popen(
                    ["cmd.exe", "/c", str(script)],
                    cwd=str(fe),
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    env=env,
                    creationflags=_creationflags(),
                )
            else:
                script = log_dir / "_start_fe.sh"
                script.write_text(
                    f"""#!/bin/sh
cd "{fe}" || exit 1
echo "deps ready · starting vite"
exec "{npm}" run dev -- --host {bind} --port {port}
""",
                    encoding="utf-8",
                )
                script.chmod(0o755)
                log_f.write(f"cmd: {script.name} host={bind}\n")
                log_f.flush()
                p = subprocess.Popen(
                    ["/bin/sh", str(script)],
                    cwd=str(fe),
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    env=env,
                )
        else:
            bind = settings.bind_host
            stub = log_dir / "_fe_stub.py"
            stub.write_text(
                f"""
from http.server import BaseHTTPRequestHandler, HTTPServer
html = b'<html><body><h1>Thesis Preview Stub</h1></body></html>'
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers(); self.wfile.write(html)
    def log_message(self, *a): pass
print('stub frontend on {bind}:{port}')
HTTPServer(('{bind}', {port}), H).serve_forever()
""",
                encoding="utf-8",
            )
            log_f.write("fallback: python stub (npm not found)\n")
            log_f.flush()
            p = _popen([sys.executable, str(stub)], cwd=log_dir, log_f=log_f)
    except Exception as e:  # noqa: BLE001
        log_f.write(f"ERROR start frontend: {e}\n")
        log_f.flush()
        log_f.close()
        raise RuntimeError(f"前端启动失败: {e}") from e

    STORE.frontends[project_id] = ProcHandle(pid=p.pid, log_path=log_path, process=p)
    return _tail(log_path)


def _port_pids(
    port: int, listening_pids: dict[int, set[int]] | None
) -> list[int] | None:
    """None = 让 _kill_port 现探；[] = 快照里该端口无人监听，直接跳过。"""
    if listening_pids is None:
        return None
    return sorted(listening_pids.get(port, ()))


def stop_backend(
    project_id: str,
    port: int | None = None,
    *,
    listening_pids: dict[int, set[int]] | None = None,
    workspace: Path | None = None,
) -> None:
    """停后端：STORE 句柄 + 登记端口 + 日志端口 + 工作区池内孤儿。

    Maven fork 出的 JVM 在工厂重启/端口重租后常与登记端口分叉；只杀登记口会假「启动中」。
    """
    log_port = port_from_side_log(project_id, "backend")
    h = STORE.backends.pop(project_id, None)
    if h:
        _kill(h)
    ports = {p for p in (port, log_port) if p}
    for p in sorted(ports):
        _kill_port(p, _port_pids(p, listening_pids))
    if workspace is not None:
        kill_pool_orphans_for_workspace(workspace, side="backend")
    _mark_log_stopped(project_id, "backend")


def stop_frontend(
    project_id: str,
    port: int | None = None,
    *,
    listening_pids: dict[int, set[int]] | None = None,
    workspace: Path | None = None,
) -> None:
    """停前端：STORE 句柄 + 登记端口 + 日志端口 + 工作区池内孤儿。"""
    log_port = port_from_side_log(project_id, "frontend")
    h = STORE.frontends.pop(project_id, None)
    if h:
        _kill(h)
    ports = {p for p in (port, log_port) if p}
    for p in sorted(ports):
        _kill_port(p, _port_pids(p, listening_pids))
    if workspace is not None:
        kill_pool_orphans_for_workspace(workspace, side="frontend")
    _mark_log_stopped(project_id, "frontend")


def _mark_log_stopped(project_id: str, side: str) -> None:
    """停止后截断日志，避免 UI 仍展示上次启动输出造成误导。"""
    settings = get_settings()
    path = settings.logs_dir / project_id / f"{side}.log"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("--- stopped ---\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def stop_all(
    project_id: str,
    backend_port: int | None = None,
    frontend_port: int | None = None,
    *,
    workspace: Path | None = None,
) -> None:
    """停句柄 + 按端口清孤儿进程（工厂 API 重启后 STORE 会丢）。"""
    stop_backend(project_id, backend_port, workspace=workspace)
    stop_frontend(project_id, frontend_port, workspace=workspace)


def backend_running(project_id: str) -> bool:
    h = STORE.backends.get(project_id)
    return bool(h and h.process.poll() is None)


def frontend_running(project_id: str) -> bool:
    h = STORE.frontends.get(project_id)
    return bool(h and h.process.poll() is None)


def backend_status(
    project_id: str,
    port: int,
    *,
    workspace: Path | None = None,
) -> str:
    """stopped | starting | healthy | error —— 认实占端口（含日志/工作区漂移）。"""
    settings = get_settings()
    ws = workspace
    if ws is None:
        cand = settings.workspace_dir / project_id
        if cand.is_dir():
            ws = cand
    eff = discover_backend_port(project_id, port, workspace=ws)
    if eff and _backend_http_healthy(eff):
        return "healthy"
    log = backend_log(project_id)
    if backend_running(project_id) or (eff and _tcp_open(eff)):
        if _log_has_be_fatal(log):
            return "error"
        return "starting"
    # Maven 编译失败后进程已退：须标 error，否则运行页把日志藏成「—」
    if _log_has_be_fatal(log):
        return "error"
    return "stopped"


def frontend_status(
    project_id: str,
    port: int,
    *,
    workspace: Path | None = None,
) -> str:
    """stopped | starting | healthy | error"""
    settings = get_settings()
    ws = workspace
    if ws is None:
        cand = settings.workspace_dir / project_id
        if cand.is_dir():
            ws = cand
    eff = discover_frontend_port(project_id, port, workspace=ws)
    if eff and _frontend_http_healthy(eff):
        return "healthy"
    log = frontend_log(project_id)
    if frontend_running(project_id) or (eff and _tcp_open(eff)):
        if _log_has_fe_fatal(log):
            return "error"
        return "starting"
    if _log_has_fe_fatal(log):
        return "error"
    return "stopped"


def backend_log(project_id: str) -> str:
    h = STORE.backends.get(project_id)
    if h:
        return _tail(h.log_path)
    settings = get_settings()
    return _tail(settings.logs_dir / project_id / "backend.log")


def frontend_log(project_id: str) -> str:
    h = STORE.frontends.get(project_id)
    if h:
        return _tail(h.log_path)
    settings = get_settings()
    return _tail(settings.logs_dir / project_id / "frontend.log")


def job_log(project_id: str) -> str:
    settings = get_settings()
    # 多次出包共用一文件；控制台按 RUN 切段，需留够历史行
    return _tail(settings.logs_dir / project_id / "job.log", 800)


async def allocate_ports(used_be: set[int], used_fe: set[int]) -> tuple[int, int]:
    s = get_settings()
    be_slots = s.backend_port_end - s.backend_port_start + 1
    try:
        be = next(p for p in range(s.backend_port_start, s.backend_port_end + 1) if p not in used_be)
    except StopIteration as e:
        raise RuntimeError(
            f"预览端口池已满（最多同时运行约 {be_slots} 个），请先关闭其他项目的运行"
        ) from e
    try:
        fe = next(p for p in range(s.frontend_port_start, s.frontend_port_end + 1) if p not in used_fe)
    except StopIteration as e:
        raise RuntimeError(
            f"预览端口池已满（最多同时运行约 {be_slots} 个），请先关闭其他项目的运行"
        ) from e
    return be, fe


def side_active(
    project_id: str,
    port: int | None,
    side: str,
    listening: set[int] | None = None,
) -> bool:
    """是否仍占用端口：进程表在跑，或登记/日志端口 LISTENING（不打 HTTP）。"""
    if side == "backend" and backend_running(project_id):
        return True
    if side == "frontend" and frontend_running(project_id):
        return True
    ports = {p for p in (port, port_from_side_log(project_id, side)) if p}
    if not ports:
        return False
    if listening is not None:
        return any(p in listening for p in ports)
    return any(bool(_pids_on_port(p)) for p in ports)


def free_idle_ports(
    project_id: str,
    backend_port: int | None,
    frontend_port: int | None,
    listening: set[int] | None = None,
) -> bool:
    """清理工厂未托管但仍占端口的进程；本进程表仍在跑的跳过。"""
    if backend_running(project_id) or frontend_running(project_id):
        return False
    listen = listening if listening is not None else listening_tcp_ports()
    had = bool(
        STORE.backends.get(project_id)
        or STORE.frontends.get(project_id)
        or (backend_port and backend_port in listen)
        or (frontend_port and frontend_port in listen)
    )
    if not had:
        return False
    stop_all(project_id, backend_port or None, frontend_port or None)
    return True


def runtime_side_busy(project_id: str, port: int | None, side: str) -> bool:
    """进程表或端口仍占用则视为忙（删目录前用）。"""
    if side == "backend" and backend_running(project_id):
        return True
    if side == "frontend" and frontend_running(project_id):
        return True
    if port and port in listening_tcp_ports():
        return True
    return False


def wait_runtime_cleared(
    project_id: str,
    backend_port: int | None,
    frontend_port: int | None,
    *,
    timeout: float = 6.0,
) -> bool:
    """停进程后等到 STORE/端口空闲；超时返回 False（调用方可仍尝试清理）。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        be_busy = runtime_side_busy(project_id, backend_port, "backend")
        fe_busy = runtime_side_busy(project_id, frontend_port, "frontend")
        if not be_busy and not fe_busy:
            time.sleep(0.2)  # Windows 句柄释放缓冲
            return True
        time.sleep(0.2)
    return False
