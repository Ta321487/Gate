"""出包源码改写：Java 类型剥离、路由 enricher/壳引用抹除。

schema_gate / lean / prune 共用；禁止回指 pack_prune。
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from app.bake.pack_islands import _is_workbench_keep
from app.bake.pack_workspace import _java_root

# 正文写全类名交源码一眼穿帮。
# 范围 = 工厂会写进学生包的栈：JDK/Jakarta + Spring 系 + MyBatis/PageHelper + Jackson。
# Map.of 只是例子——开了 Security / mybatis 也不许正文甩全类名。
_FQCN_ROOTS: tuple[str, ...] = (
    "java",
    "javax",
    "jakarta",
    "org.springframework",
    "org.apache.ibatis",
    "com.baomidou",
    "com.github.pagehelper",
    "com.fasterxml.jackson",
    "com.mysql",  # 驱动类只许留在 yml；Java 正文不许甩
)
_JAVA_FQCN = re.compile(
    r"(?<![\w.])((?:"
    + "|".join(re.escape(r) for r in _FQCN_ROOTS)
    + r")(?:\.[a-z]\w*)+)\.([A-Z]\w*)\b"
)
_FQCN_NEEDLE_HINTS: tuple[str, ...] = tuple(
    r + "." for r in _FQCN_ROOTS
)  # 快筛：正文里是否可能含此类全类名


def _ensure_java_import(text: str, fqn: str) -> str:
    """缺则在 package / 已有 import 后插入 ``import fqn;``；已有同名或同包 ``.*`` 则跳过。"""
    fqn = str(fqn or "").strip()
    if not fqn:
        return text
    if re.search(rf"(?m)^\s*import\s+{re.escape(fqn)}\s*;", text):
        return text
    pkg, _, _name = fqn.rpartition(".")
    if pkg and re.search(rf"(?m)^\s*import\s+{re.escape(pkg)}\.\*\s*;", text):
        return text
    line = f"import {fqn};\n"
    imports = list(re.finditer(r"(?m)^\s*import\s+[\w.*]+\s*;\s*\n", text))
    if imports:
        pos = imports[-1].end()
        return text[:pos] + line + text[pos:]
    m = re.search(r"(?m)^\s*package\s+[\w.]+\s*;\s*\n", text)
    if m:
        pos = m.end()
        if pos < len(text) and text[pos] == "\n":
            return text[: pos + 1] + line + text[pos + 1 :]
        return text[:pos] + "\n" + line + text[pos:]
    return line + text


def _narrow_awt_star_for_list_clash(text: str) -> str:
    """``import java.awt.*`` 会与 ``java.util.List`` 短名打架（验证码图常见）。

    收成验证码实际用到的 Color/Font/Graphics2D，避免 List.of / List<> 编红。
    """
    if not re.search(r"(?m)^\s*import\s+java\.awt\.\*\s*;", text):
        return text
    uses_util_list = bool(
        re.search(r"(?m)^\s*import\s+java\.util\.(List|\*)\s*;", text)
        or "List.of(" in text
        or re.search(r"\bList\s*<", text)
    )
    if not uses_util_list:
        return text
    repl = (
        "import java.awt.Color;\n"
        "import java.awt.Font;\n"
        "import java.awt.Graphics2D;\n"
    )
    return re.sub(r"(?m)^\s*import\s+java\.awt\.\*\s*;\s*\n", repl, text, count=1)


def scrub_java_fqcn_from_source(text: str) -> str:
    """把正文 JDK/Jakarta 全类名收成短名并补 import；不动 import/package 行。"""
    if not any(h in text for h in _FQCN_NEEDLE_HINTS):
        # 仍可能只有短名 List + awt.* 歧义（strip 占位后）
        return _narrow_awt_star_for_list_clash(text)
    needed: set[str] = set()
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith("import ") or stripped.startswith("package "):
            out.append(line)
            continue

        def _repl(m: re.Match[str]) -> str:
            needed.add(f"{m.group(1)}.{m.group(2)}")
            return m.group(2)

        out.append(_JAVA_FQCN.sub(_repl, line))
    new = "".join(out)
    for fqn in sorted(needed):
        new = _ensure_java_import(new, fqn)
    # Collections.emptyList 等占位也要能补到
    if "Collections." in new:
        new = _ensure_java_import(new, "java.util.Collections")
    return _narrow_awt_star_for_list_clash(new)


def scrub_java_fqcn_in_workspace(workspace: Path) -> list[str]:
    """工作区全部 .java：抹正文 JDK/Jakarta 全类名。"""
    java_root = _java_root(Path(workspace))
    if not java_root or not java_root.is_dir():
        return []
    touched: list[str] = []
    for path in java_root.rglob("*.java"):
        if "target" in path.parts:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        new = scrub_java_fqcn_from_source(raw)
        if new == raw:
            continue
        path.write_text(new, encoding="utf-8")
        try:
            touched.append("java:" + path.relative_to(java_root).as_posix())
        except ValueError:
            touched.append(f"java:{path.name}")
    return touched


def scan_java_fqcn_leaks(workspace: Path) -> list[str]:
    """p3lean：正文仍含工厂栈全类名（JDK/Jakarta/Spring/MyBatis/Jackson…，非 import）。"""
    java_root = _java_root(Path(workspace))
    if not java_root or not java_root.is_dir():
        return []
    hits: list[str] = []
    for path in java_root.rglob("*.java"):
        if "target" in path.parts:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for i, line in enumerate(raw.splitlines(), 1):
            stripped = line.lstrip()
            if stripped.startswith("import ") or stripped.startswith("package "):
                continue
            m = _JAVA_FQCN.search(line)
            if not m:
                continue
            try:
                rel = path.relative_to(java_root).as_posix()
            except ValueError:
                rel = path.name
            snippet = line.strip()
            if len(snippet) > 100:
                snippet = snippet[:97] + "..."
            fqn = f"{m.group(1)}.{m.group(2)}"
            hits.append(f"java:{rel}:{i}:{fqn}:{snippet}")
    return hits


# 旧名兼容（曾误收窄到 util）
scrub_java_util_fqcn_from_source = scrub_java_fqcn_from_source
scrub_java_util_fqcn_in_workspace = scrub_java_fqcn_in_workspace
scan_java_util_fqcn_leaks = scan_java_fqcn_leaks


def _skip_balanced(text: str, open_idx: int, open_ch: str = "(", close_ch: str = ")") -> int:
    """open_idx 指向开括号，返回匹配闭括号之后的下标；失败返回 -1。"""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != open_ch:
        return -1
    depth = 0
    j = open_idx
    while j < len(text):
        ch = text[j]
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return -1


@lru_cache(maxsize=8192)
def _type_call_pat(type_name: str, method: str) -> re.Pattern[str]:
    """Type.method( 的匹配式按 (类型, 方法) 缓存。

    以前每次调用都 re.compile：一个包 5000+ 次、单次出包 30 万次 re.compile，
    re 的 512 条内部缓存被打穿，光编译正则就吃掉一半时间。
    """
    t = re.escape(type_name)
    return re.compile(rf"(?:[\w.]+\.)?{t}\.{re.escape(method)}\s*\(")


def _replace_type_calls(text: str, type_name: str, method: str, replacement: str) -> str:
    """替换 Type.method(...)（支持嵌套括号）为 replacement。"""
    pat = _type_call_pat(type_name, method)
    while True:
        m = pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        text = text[: m.start()] + replacement + text[end:]
    return text


def _collapse_and_false_guards(text: str) -> str:
    """``if (wantX(q) && false)`` / ``if (false && …)`` → ``if (false)``，交给删块。"""
    for _ in range(12):
        nxt = re.sub(
            r"\bif\s*\(\s*((?:[^()]|\([^()]*\))+?)\s*&&\s*false\s*\)",
            "if (false)",
            text,
        )
        nxt = re.sub(
            r"\bif\s*\(\s*false\s*&&\s*((?:[^()]|\([^()]*\))+?)\s*\)",
            "if (false)",
            nxt,
        )
        if nxt == text:
            break
        text = nxt
    return text


def _remove_unreferenced_private_static_methods(text: str) -> str:
    """删掉正文里已无引用的 private static 方法（AiBizContext 死岛 want*/append*）。"""
    # method sig … name( … ) {
    sig = re.compile(
        r"(?m)^([ \t]*)private static [^\n]*?\b([A-Za-z_]\w*)\s*\([^;]*?\)\s*\{"
    )
    changed = True
    while changed:
        changed = False
        for m in list(sig.finditer(text)):
            name = m.group(2)
            # 定义处 + 可能的调用；仅定义则删
            if len(re.findall(rf"\b{re.escape(name)}\b", text)) > 1:
                continue
            end = _skip_balanced(text, m.end() - 1, "{", "}")
            if end < 0:
                continue
            # 吃掉方法前空行
            start = m.start()
            while start > 0 and text[start - 1] in " \t":
                start -= 1
            if start > 0 and text[start - 1] == "\n":
                start -= 1
            text = text[:start] + text[end:]
            changed = True
            break
    return text


def _remove_balanced_if_false(text: str) -> str:
    """删掉 if (false …) 整块；else { body } 保留 body；else if 降级为 if。

    未挂岛时 Store.enabled() → false，常见形态是
    ``if (false) { 岛路径 } else { 主路径 }``——必须留下 else 体，
    否则会留下未赋值局部变量（如 ``Map slot;``）和后续「不是语句」。
    """
    # if (false) / if (false && …) / if(false||…)
    pattern = re.compile(r"\bif\s*\(\s*false\b")
    while True:
        m = pattern.search(text)
        if not m:
            break
        paren = text.find("(", m.start())
        after_cond = _skip_balanced(text, paren, "(", ")")
        if after_cond < 0:
            break
        rest = text[after_cond:]
        brace = re.match(r"\s*\{", rest)
        if not brace:
            # if (false) stmt;
            semi = rest.find(";")
            if semi < 0:
                break
            text = text[: m.start()] + text[after_cond + semi + 1 :]
            continue
        end_if = _skip_balanced(text, after_cond + brace.end() - 1, "{", "}")
        if end_if < 0:
            break
        j = end_if
        rest2 = text[j:]
        else_if = re.match(r"\s*else\s+(if\b)", rest2)
        if else_if:
            j += else_if.start(1)
            text = text[: m.start()] + text[j:]
            continue
        else_m = re.match(r"\s*else\s*\{", rest2)
        if else_m:
            end_else = _skip_balanced(rest2, else_m.end() - 1, "{", "}")
            if end_else < 0:
                break
            body = rest2[else_m.end() : end_else - 1]
            text = text[: m.start()] + body + text[j + end_else :]
            continue
        text = text[: m.start()] + text[j:]
    return text


def _skip_stmt_end(text: str, start: int) -> int:
    """从语句起点扫到分号后（支持嵌套 () / {}），失败返回 -1。"""
    i = start
    n = len(text)
    while i < n and text[i] in " \t\n\r":
        i += 1
    if i >= n:
        return -1
    depth_paren = depth_brace = 0
    while i < n:
        ch = text[i]
        if ch == "(":
            depth_paren += 1
        elif ch == ")":
            depth_paren -= 1
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace -= 1
        elif ch == ";" and depth_paren == 0 and depth_brace == 0:
            return i + 1
        i += 1
    return -1


def _remove_if_null_stmts(text: str) -> str:
    """处理 ``if (cond) null;``（void 调用抹成 null）。

    - 无 else：整句删（避免 javac「不是语句」）
    - ``else if``：升格为 if
    - ``else { body }`` / ``else stmt;``：变成 ``if (!(cond)) …``（寄养裁掉后
      ``if (rangeHeld) release; else 回滚名额`` 必须留下回滚，不能剩悬空 else）
    """
    pattern = re.compile(r"\bif\s*\(")
    pos = 0
    while True:
        m = pattern.search(text, pos)
        if not m:
            break
        open_paren = m.end() - 1
        after_cond = _skip_balanced(text, open_paren, "(", ")")
        if after_cond < 0:
            pos = m.end()
            continue
        null_m = re.match(r"\s*null\s*;", text[after_cond:])
        if not null_m:
            pos = after_cond
            continue
        cond = text[open_paren + 1 : after_cond - 1].strip()
        after_null = after_cond + null_m.end()
        rest = text[after_null:]

        else_if = re.match(r"\s*else\s+(if\b)", rest)
        if else_if:
            j = after_null + else_if.start(1)
            text = text[: m.start()] + text[j:]
            pos = m.start()
            continue

        else_brace = re.match(r"\s*else\s*\{", rest)
        if else_brace:
            end_else = _skip_balanced(rest, else_brace.end() - 1, "{", "}")
            if end_else < 0:
                pos = after_null
                continue
            body = rest[else_brace.end() : end_else - 1]
            repl = f"if (!({cond})) {{{body}}}"
            text = text[: m.start()] + repl + text[after_null + end_else :]
            pos = m.start() + len(repl)
            continue

        else_kw = re.match(r"\s*else\b", rest)
        if else_kw:
            stmt_start = after_null + else_kw.end()
            stmt_end = _skip_stmt_end(text, stmt_start)
            if stmt_end < 0:
                pos = after_null
                continue
            while stmt_start < len(text) and text[stmt_start] in " \t\n\r":
                stmt_start += 1
            stmt = text[stmt_start:stmt_end].strip()
            repl = f"if (!({cond})) {stmt}"
            text = text[: m.start()] + repl + text[stmt_end:]
            pos = m.start() + len(repl)
            continue

        text = text[: m.start()] + text[after_null:]
        pos = m.start()
    return text


def _strip_ticket_policy(text: str) -> str:
    """按左侧声明类型替换 TicketPolicy.CONST，避免 int/boolean/String 互串。"""
    fqn = r"(?:[\w.]+\.)?TicketPolicy"
    text = re.sub(rf"(?m)^\s*import\s+[\w.]+\.TicketPolicy\s*;\s*\n", "", text)

    def _lit(java_type: str) -> str:
        t = java_type.strip()
        if t in {"boolean", "Boolean"}:
            return "false"
        if t in {"String"}:
            return '""'
        if t in {"double", "Double", "float", "Float"}:
            return "0"
        return "0"

    text = re.sub(
        rf"(?m)^(\s*(?:private|protected|public)\s+(?:final\s+)?)(boolean|Boolean|int|Integer|long|Long|double|Double|float|Float|String)\s+(\w+)\s*=\s*{fqn}\.\w+\s*;",
        lambda m: f"{m.group(1)}{m.group(2)} {m.group(3)} = {_lit(m.group(2))};",
        text,
    )
    # 表达式里残留：布尔语境占多数；字符串拼接极少
    text = re.sub(rf"{fqn}\.\w+\b", "false", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _null_operand_to_false(text: str) -> str:
    """把真正当 &&/|| 操作数的裸 null 换成 false。

    删岛后 `(a || Type.foo())` 会剩 `a || null`（JLS 不允许 boolean || null）；
    但 `x == null || y` 里的 null 是 == 的操作数，必须原样保留，所以按相邻符号判定。
    """

    def _after_op(m: re.Match[str]) -> str:
        return f"{m.group('op')}{m.group('sp')}false"

    def _before_op(m: re.Match[str]) -> str:
        if m.group("lead"):
            return m.group(0)  # x == null || y：null 是 == 的操作数，别动
        return f"false{m.group('sp')}{m.group('op')}"

    # `|| null` / `&& null`：null 紧跟 &&/|| 之后
    text = re.sub(
        r"(?P<op>\|\||&&)(?P<sp>\s*)\bnull\b(?!\s*[=!<>])", _after_op, text
    )
    # `null ||` / `null &&`：null 在 &&/|| 之前，且前面不是比较运算符
    text = re.sub(
        r"(?P<lead>[=!<>])?\s*\bnull\b(?P<sp>\s*)(?P<op>\|\||&&)", _before_op, text
    )
    return text


def _strip_type_usages(text: str, type_name: str) -> str:
    """从残留 Java 中抹掉对已删类型的引用，换成可编译的空操作。"""
    text = re.sub(
        rf"(?m)^\s*import\s+[\w.]+\.{re.escape(type_name)}\s*;\s*\n",
        "",
        text,
    )
    text = re.sub(rf"\{{@link\s+{re.escape(type_name)}\}}", type_name, text)
    fqn = rf"(?:[\w.]+\.)?{re.escape(type_name)}"

    if type_name == "TicketPolicy":
        return _strip_ticket_policy(text)

    # 岗位菜单未扫词：登录仍要菜单包，不能 putAll(null)
    if type_name == "RoleMenuStore":
        text = _replace_type_calls(
            text,
            type_name,
            "loginMenuPayload",
            # 空 List 用 Collections，避免 AuthController 等文件 import java.awt.* 时 List 歧义
            'Map.of("menuUsePacks", Boolean.TRUE, "menuKeys", Collections.emptyList())',
        )
    if type_name == "OrgStore":
        text = _replace_type_calls(text, type_name, "subtreeIds", "Set.of()")
    # 佣金未开：订单支付回调整句删掉，禁止留 null; 诱使 Fix Agent 回拷 CommissionStore
    if type_name == "CommissionStore":
        text = _replace_type_calls(text, type_name, "onOrderPaid", "")
        text = re.sub(r"(?m)^\s*;\s*\n", "", text)
        text = re.sub(r"(?<=\{)\s*;", "", text)

    if type_name == "TicketStore":
        # 工作台：无单据包仍会 putAll(dashboard)；抹成空 Map，禁止 putAll(null) 把 KPI 锁死成 0
        text = _replace_type_calls(text, type_name, "dashboard", "Map.of()")
        text = _replace_type_calls(text, type_name, "chartStats", "Map.of()")
        # Map.of() 空图无歧义；若后改 List.of 须走 Collections.emptyList
        text = re.sub(rf"{fqn}\.scheduleChangeNotify\b", "false", text)
        text = re.sub(rf"{fqn}\.allowContractExpireRemind\b", "false", text)
        text = _replace_type_calls(text, type_name, "notifyArchiveExpireDays", "0")
        text = _replace_type_calls(text, type_name, "approveAutoPassHours", "0")
        text = _replace_type_calls(text, type_name, "peerTimeoutRejectHours", "0")
        text = re.sub(rf"{fqn}\.notifyArchiveExpireDays\b(?!\s*\()", "0", text)
        # 占位表名仅出现在 if(false) 死分支；用普通标识避免交源码穿帮
        text = re.sub(rf"{fqn}\.TICKET\b", '"ticket"', text)
        text = re.sub(rf"{fqn}\.PROGRESS\b", '""', text)
        text = re.sub(
            rf"{fqn}\.mode\s*\(\s*\)\s*\.\s*name\s*\(\s*\)\s*\.\s*toLowerCase\s*\(\s*\)",
            '"off"',
            text,
        )
        text = re.sub(rf"{fqn}\.mode\s*\(\s*\)\s*==\s*{fqn}\.Mode\.\w+", "false", text)
        text = re.sub(rf"{fqn}\.mode\s*\(\s*\)\s*!=\s*{fqn}\.Mode\.\w+", "true", text)
        text = re.sub(rf"{fqn}\.Mode\.\w+", "null", text)
        text = re.sub(rf"{fqn}\.get\s*\([^)]*\)\s*==\s*null", "true", text)
        text = re.sub(rf"{fqn}\.get\s*\([^)]*\)\s*!=\s*null", "false", text)
        text = _replace_type_calls(text, type_name, "itemFkColumn", '"item_id"')
        text = _replace_type_calls(
            text, type_name, "listApprovedUsernamesForItem", "Collections.emptyList()"
        )
        text = _replace_type_calls(text, type_name, "autoPassStalePending", "0")
        text = _replace_type_calls(text, type_name, "autoRejectStalePeerPending", "0")
        text = _replace_type_calls(text, type_name, "runMainPathSelfCheck", "true")
        text = _replace_type_calls(text, type_name, "isArchiveMode", "false")
        text = re.sub(rf"{fqn}\.is[A-Z]\w*\s*\(\s*\)", "false", text)
        text = re.sub(rf"{fqn}\.ratingDimsRequiredOnApply\s*\(\s*\)", "false", text)
        text = re.sub(rf"{fqn}\.hasColumn\s*\([^)]*\)", "false", text)

    if type_name == "TicketLookupStore":
        text = _replace_type_calls(text, type_name, "meta", "Map.of()")
        for meth in (
            "listSites",
            "listSitesAdmin",
            "listUnits",
            "listUnitsAdmin",
            "listTypes",
            "listTypesAdmin",
        ):
            text = _replace_type_calls(text, type_name, meth, "Collections.emptyList()")

    # 反向布尔谓词先收整句：`!ExamStore.ready()` 抹成 false；
    # 若先抹成 `!false`，`if (true) { throw }` 会把后面的语句判成 javac「不可达」
    text = re.sub(rf"!\s*{fqn}\.\w+\s*\([^()]*\)", "false", text)

    # 无参 / 简单布尔（含 TicketStore.enabled 字段与 enabled() 方法）
    text = re.sub(rf"{fqn}\.(?:enabled|snackReady|ready)\s*\(\s*\)", "false", text)
    text = re.sub(rf"{fqn}\.(?:enabled|snackReady|ready|useDeadline|noShowAfterEnd|approveEndsFlow|allowRating|repairThicken)\b(?!\s*\()", "false", text)
    text = re.sub(rf"{fqn}\.(?:userRole|MODE)\b(?!\s*\()", "null", text)
    text = _replace_type_calls(text, type_name, "isBox", "false")
    text = _replace_type_calls(text, type_name, "pityText", '""')
    # 字符串辅助：抹成空串，避免 String x = null; x.isBlank() 运行期 NPE
    for meth in ("careIds", "careLabels", "stayLabel"):
        text = _replace_type_calls(text, type_name, meth, '""')
    for meth in (
        "drawAll",
        "listOpenShows",
        "listPublishedPapers",
        "listOnSale",
        "listActiveTemplates",
    ):
        text = _replace_type_calls(text, type_name, meth, "Collections.emptyList()")
    text = _replace_type_calls(text, type_name, "onDutyUsernames", "Set.of()")
    for meth in (
        "remindAheadMinutes",
        "expireSweep",
        "expirePastShows",
        "releaseExpiredHolds",
        "remindDueSweep",
        "scheduleOpenCloseSweep",
        "remindCloseSweep",
        "expireSoonNotify",
    ):
        text = _replace_type_calls(text, type_name, meth, "0")
    for meth in (
        "getSnack",
        "progressForOrder",
        "pageMyAttempts",
        "getAccount",
        "matchForCheckout",
        "matchCoupon",
    ):
        text = _replace_type_calls(text, type_name, meth, "null")
    # 布尔谓词：抹成 false，避免 if (!null) → javac「一元运算符 ! 的操作数类型错误」
    for meth in (
        "releaseStay",
        "isStayReservation",
        "holdActive",
        "hasHold",
    ):
        text = _replace_type_calls(text, type_name, meth, "false")

    # WeighSaleStore.priceLine：禁止抹成「priced = item」（档案无 lineYuan，下单 NPE）。
    # OrderStore 已用 priceLineOf：enabled()→false 后死分支 return priceLine 再被换成 null。
    text = _replace_type_calls(text, type_name, "priceLine", "null")

    # 三元：false ? … : fallback → fallback
    text = re.sub(r"\bfalse\s*\?\s*[^;]*?:\s*", "", text)

    # return Type.foo(...);
    ret_pat = re.compile(rf"return\s+{fqn}\.\w+\s*\(")
    while True:
        m = ret_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        k = end
        while k < len(text) and text[k] in " \t":
            k += 1
        if k < len(text) and text[k] == ";":
            k += 1
        text = text[: m.start()] + "return null;" + text[k:]

    # 整行 void 调用 Type.foo(...);
    call_pat = re.compile(rf"(?m)^\s*{fqn}\.\w+\s*\(")
    while True:
        m = call_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        k = end
        while k < len(text) and text[k] in " \t":
            k += 1
        if k < len(text) and text[k] == ";":
            k += 1
        if k < len(text) and text[k] == "\n":
            k += 1
        text = text[: m.start()] + text[k:]

    # 残留 Type.foo(...) → null（断言类变空串再清分号行）
    for meth in (
        "assertCanBuy",
        "assertPurchasable",
        "assertOnSale",
        "assertListed",
        "assertJoin",
        "assertOrderRefundOpen",
        "configure",
        "bind",
        "unbind",
        "deliverOnPay",
        "quote",
    ):
        text = _replace_type_calls(text, type_name, meth, "null")

    gen_pat = re.compile(rf"{fqn}\.\w+\s*\(")
    for _ in range(40):
        m = gen_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        text = text[: m.start()] + "null" + text[end:]

    # 清掉变成「null;」的空语句（含同行块内 `{ null; }`，否则 javac「不是语句」→ Fix 回拷已删岛）
    text = re.sub(r"(?m)^\s*null\s*;\s*\n", "", text)
    text = re.sub(r"\{\s*null\s*;\s*\}", "{}", text)
    text = re.sub(r"(?<=[{;])\s*null\s*;", "", text)
    # int n = Type.foo() → int n = null 会炸编译；数值原语改 0，布尔改 false
    text = re.sub(
        r"\b(int|long|short|byte|float|double)\s+(\w+)\s*=\s*null\b",
        r"\1 \2 = 0",
        text,
    )
    text = re.sub(r"\bboolean\s+(\w+)\s*=\s*null\b", r"boolean \1 = false", text)
    # if (cond) Type.foo(); → if (cond) null; → 整句删（含 rangeHeld / false）
    text = _remove_if_null_stmts(text)
    # 条件里残留裸 null（谓词漏网）：!null ≈ 恒真，null ≈ 恒假
    text = re.sub(r"\bif\s*\(\s*!\s*\(\s*null\s*\)\s*\)", "if (!false)", text)
    text = re.sub(r"\bif\s*\(\s*!\s*null\s*\)", "if (!false)", text)
    text = re.sub(r"\bif\s*\(\s*null\s*\)", "if (false)", text)
    text = re.sub(r"\bif\s*\(\s*false\s*\)\s*[^;{\n]+;", "", text)
    # 谓词里的 null 操作数：删岛后 `(v.equals(a) || Type.foo())` 会剩 `|| null`，
    # JLS 里 boolean || null 直接编译不过（DOM-LOST 的 ItemCommentStore 就这么炸过）。
    # 只换真正当 &&/|| 操作数的 null；`x == null || y` 里的 null 是 == 的操作数，不能动。
    text = _null_operand_to_false(text)

    # AiBizContext：Store.enabled()→false 后常见 if (wantX(q) && false) —— 须收成 if (false) 再删块
    text = _collapse_and_false_guards(text)
    text = _remove_balanced_if_false(text)
    # if(false) 体删完后，残留的 if (x) null; 再清一轮
    text = _remove_if_null_stmts(text)
    text = re.sub(
        r"\bif\s*\(\s*!\s*false\s*\)\s*\{([^{}]*)\}",
        r"\1",
        text,
    )
    text = re.sub(r"\bif\s*\(\s*!\s*false\s*\)\s*", "", text)
    # if (!enabled) / if (!snackReady) 展开后：return X; return null; 或 throw 后死代码
    text = re.sub(
        r"return\s+([a-zA-Z_][\w]*)\s*;\s*return\s+null\s*;",
        r"return \1;",
        text,
    )
    # snackReady：if (!false) { throw ... } 后整段卖品逻辑不可达 — 保留 throw，砍掉后面到方法级需人工；
    # 这里把「throw ...;」紧随的「return;」清掉
    text = re.sub(r"(throw\s+[^;]+;)\s*return\s*;", r"\1", text)
    # 抹引用可能把方法体尾巴一起删掉（如整块委托被删），补一句默认 return，避免 javac「缺少返回语句」
    text = _ensure_method_returns(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # 短名占位后补 import，禁止正文残留 JDK/Jakarta 全类名
    return scrub_java_fqcn_from_source(text)


_RET_DECL = re.compile(
    r"(?m)^[ \t]*(?:public|protected|private)\s+(?:static\s+)?(?:final\s+)?"
    r"([\w.$]+(?:\s*<[^;{}()]*>)?(?:\s*\[\s*\])*)\s+(\w+)\s*\("
)


def _default_return_literal(java_type: str) -> str | None:
    t = " ".join(java_type.split())
    if t == "void":
        return None
    if t in {"boolean", "Boolean"}:
        return "false"
    if t in {"int", "short", "byte", "Integer", "Short", "Byte"}:
        return "0"
    if t in {"long", "Long"}:
        return "0L"
    if t in {"double", "Double"}:
        return "0d"
    if t in {"float", "Float"}:
        return "0f"
    if t == "char":
        return "'\\0'"
    if t == "String":
        return '""'
    return "null"


def _scan_bounds(body: str) -> tuple[list[int], int]:
    """返回 (顶层语句边界列表, 最后一个顶层分号位置)。忽略嵌套括号与字符串。"""
    depth = 0
    depth_p = 0
    bounds: list[int] = []
    last_semi = -1
    i = 0
    in_str = False
    in_chr = False
    while i < len(body):
        ch = body[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                in_str = False
        elif in_chr:
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                in_chr = False
        elif ch == '"':
            in_str = True
        elif ch == "'":
            in_chr = True
        elif ch == "{":
            if depth == 0 and depth_p == 0:
                bounds.append(i + 1)
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and depth_p == 0:
                bounds.append(i + 1)
        elif ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p -= 1
        elif ch == ";" and depth == 0 and depth_p == 0:
            last_semi = i
            bounds.append(i + 1)
        i += 1
    return bounds, last_semi


def _needs_return(body: str) -> bool:
    """方法体是否可能「正常走完」（javac 会报缺少返回语句）。

    只在能确定的情况下返回 True：
      - 末尾没有悬空的块语句（try/if 等），否则交给 javac 的完整流分析，宁可不补；
      - 最后一个顶层语句以 `;` 收尾且不是 return/throw。
    """
    bounds, last_semi = _scan_bounds(body)
    if last_semi < 0:
        return False
    start = 0
    for b in bounds:
        if b <= last_semi:
            start = b
    if bounds and bounds[-1] > last_semi + 1:
        return False           # 最后一个顶层分号之后还有块语句（try/if 等），不猜
    stmt = body[start : last_semi + 1].strip()
    if not stmt:
        return False
    if re.match(r"^(return|throw)\b", stmt):
        return False
    if "{" in stmt:
        # 带块体的 if/try 等：是否覆盖所有路径交给 javac 流分析，不盲补（盲补会「无法访问的语句」）
        return False
    return True


def _ensure_method_returns(text: str) -> str:
    """方法体末尾若不是 return/throw，就补一个与返回类型匹配的默认 return。"""
    edits: list[tuple[int, str]] = []
    for m in _RET_DECL.finditer(text):
        lit = _default_return_literal(m.group(1))
        if lit is None:
            continue
        brace = text.find("{", m.end())
        if brace < 0:
            continue
        semi = text.find(";", m.end())
        if 0 <= semi < brace:      # 接口/抽象方法声明
            continue
        depth = 0
        i = brace
        close = -1
        in_str = in_chr = False
        while i < len(text):
            ch = text[i]
            if in_str:
                if ch == "\\":
                    i += 2
                    continue
                if ch == '"':
                    in_str = False
            elif in_chr:
                if ch == "\\":
                    i += 2
                    continue
                if ch == "'":
                    in_chr = False
            elif ch == '"':
                in_str = True
            elif ch == "'":
                in_chr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    close = i
                    break
            i += 1
        if close < 0:
            continue
        body = text[brace + 1 : close]
        if not _needs_return(body):
            continue
        edits.append((close, f"        return {lit};\n"))
    for pos, snippet in sorted(edits, reverse=True):
        text = text[:pos] + snippet + text[pos:]
    return text



def _passthrough_enricher(name: str) -> str:
    return (
        f"function {name}(baseRoutes) {{\n"
        f"  return baseRoutes\n"
        f"}}\n"
    )



def _strip_router_enrichers(router_text: str, enrichers: set[str]) -> str:
    if not enrichers:
        return router_text
    text = router_text
    # remove from enrichers array entries
    for name in enrichers:
        text = re.sub(rf"(?m)^\s*{re.escape(name)}\s*,\s*\n", "", text)
        text = re.sub(rf",\s*{re.escape(name)}\b", "", text)
        # replace function body with passthrough (keep name for any residual refs)
        text = re.sub(
            rf"function\s+{re.escape(name)}\s*\(\s*baseRoutes\s*\)\s*\{{.*?\n\}}",
            _passthrough_enricher(name).rstrip(),
            text,
            flags=re.S,
        )
    return text



@lru_cache(maxsize=8192)
def _RX_IMPORT_FROM(name: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(
        rf"(?m)^\s*import\s+.+\s+from\s+['\"][^'\"]*{re.escape(name)}['\"]\s*;?\s*\n"
    )


@lru_cache(maxsize=8192)
def _RX_DYN_IMPORT(name: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(
        rf"(?m)^\s*const\s+\w+\s*=\s*\(\)\s*=>\s*import\(['\"][^'\"]*{re.escape(name)}['\"]\)\s*;?\s*\n"
    )


@lru_cache(maxsize=8192)
def _RX_TAG_SELF(stem: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(rf"<{re.escape(stem)}\b[^>]*/>\s*")


@lru_cache(maxsize=8192)
def _RX_TAG_PAIR(stem: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(rf"(?s)<{re.escape(stem)}\b[^>]*>.*?</{re.escape(stem)}\s*>")


@lru_cache(maxsize=8192)
def _RX_COMP_TAIL(stem: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(rf"\b{re.escape(stem)}\s*,\s*")


@lru_cache(maxsize=8192)
def _RX_COMP_HEAD(stem: str) -> re.Pattern[str]:  # noqa: N802
    return re.compile(rf",\s*\b{re.escape(stem)}\b")


def _scrub_killed_imports_in_text(text: str, killed: set[str]) -> str:
    """删掉指向已裁文件的 import / 组件注册行。"""
    if not killed:
        return text
    names = {Path(k).name for k in killed}
    stems = {Path(k).stem for k in killed}
    for name in names:
        text = _RX_IMPORT_FROM(name).sub("", text)
        text = _RX_DYN_IMPORT(name).sub("", text)
    for stem in stems:
        # <AiAssistantFloat .../>（可嵌在 <template> 同行，不要求行首）
        text = _RX_TAG_SELF(stem).sub("", text)
        # <AiAssistantFloat>...</AiAssistantFloat>
        text = _RX_TAG_PAIR(stem).sub("", text)
        # components: { AiAssistantFloat }
        text = _RX_COMP_TAIL(stem).sub("", text)
        text = _RX_COMP_HEAD(stem).sub("", text)
    return text



def _scrub_frontend_killed_refs(fe: Path, killed: set[str]) -> None:
    """布局/残留页里抹掉已删组件的 import 与标签。"""
    if not killed:
        return
    for path in list(fe.rglob("*.vue")) + list(fe.rglob("*.js")):
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        new = _scrub_killed_imports_in_text(raw, killed)
        if new != raw:
            path.write_text(new, encoding="utf-8")



def _skip_js_braces(text: str, open_idx: int) -> int:
    """open_idx 指向 ``{``，返回匹配 ``}`` 之后下标；失败 -1。"""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != "{":
        return -1
    depth = 0
    i = open_idx
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        elif ch in ("'", '"', "`"):
            quote = ch
            i += 1
            while i < len(text):
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote:
                    break
                i += 1
        i += 1
    return -1


def _remove_getschema_if_blocks(text: str, attr: str) -> str:
    """按花括号配对删除 ``if (getSchema().attr …) { … }`` 整块。"""
    needle = re.compile(rf"if\s*\(\s*getSchema\(\)\.{re.escape(attr)}\b")
    while True:
        m = needle.search(text)
        if not m:
            break
        # 吃到条件闭括号后的 {
        j = m.end()
        while j < len(text) and text[j] != "{":
            j += 1
        if j >= len(text):
            break
        end = _skip_js_braces(text, j)
        if end < 0:
            break
        # 吃掉块后换行
        while end < len(text) and text[end] in " \t":
            end += 1
        if end < len(text) and text[end] == "\n":
            end += 1
        start = m.start()
        # 若 if 前有缩进，从行首删
        line_start = text.rfind("\n", 0, start) + 1
        text = text[:line_start] + text[end:]
    return text


def _cleanup_router_holes(text: str) -> str:
    """掏空路由对象后清掉空 if / 空 push·splice，避免 Vite 语法红。"""
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"(?ms)^\s*if\s*\([^;{]*\)\s*\{\s*\}\s*\n", "", text)
        text = re.sub(
            r"(?m)^\s*[^\n]*\.(?:push|splice)\(\s*\)\s*;?\s*\n",
            "",
            text,
        )
        text = re.sub(
            r"(?m)^\s*[^\n]*\.splice\s*\(\s*[^,]+,\s*0\s*,\s*\)\s*;?\s*\n",
            "",
            text,
        )
        text = re.sub(r",\s*\)", ")", text)
        text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _scrub_router_vue_imports(router_text: str, vue_rels: set[str]) -> str:
    """删掉指向已裁 Vue 的路由对象字面量，避免 Vite 解析缺失文件。"""
    if not vue_rels:
        return _cleanup_router_holes(router_text)
    text = router_text
    for rel in sorted(vue_rels, key=len, reverse=True):
        rel_n = rel.replace("\\", "/")
        if _is_workbench_keep(rel_n, kind="vue"):
            continue
        # { path: '...', component: () => import('../views/...') }
        text = re.sub(
            rf"\{{[^{{}}]*import\(\s*['\"]\.\./{re.escape(rel_n)}['\"]\s*\)[^{{}}]*\}}\s*,?",
            "",
            text,
        )
        # 残留的单行 import 引用（防御）
        text = re.sub(
            rf"[^\n]*import\(\s*['\"]\.\./{re.escape(rel_n)}['\"]\s*\)[^\n]*\n?",
            "",
            text,
        )
    text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"\[\s*,", "[", text)
    text = re.sub(r",\s*\]", "]", text)
    return _cleanup_router_holes(text)


_ROUTE_SHELL_CONST = {
    "ticket": "ticketRoutes",
    "archive_ticket": "archiveTicketRoutes",
    "archive_ticket_multi": "archiveTicketRoutes",
    "order": "orderRoutes",
    "slot": "slotRoutes",
    "archive_only": "archiveOnlyRoutes",
    "baseline": "baselineRoutes",
}
_ROUTE_SHELL_FNS = (
    "useTicketShell",
    "useArchiveTicketShell",
    "useOrderShell",
    "useSlotShell",
    "useArchiveOnlyShell",
)
_PICK_ROUTES_HEAD = """function pickRoutes() {
  const ticket = hasCap('ticket_flow') && hasCap('archive')
  const order = hasCap('order_lines') && hasCap('archive')
  const slot = hasCap('slot_reserve') && hasCap('archive')
  // 多主路径：单据壳 + 预约/订单（复用 archiveTicketRoutes，不另写三套）
  let routes
  if (ticket && (order || slot)) {
    routes = withPortalHub(withExtraBizRoutes(archiveTicketRoutes, { order, slot }))
  } else if (useArchiveTicketShell()) routes = withPortalHub(archiveTicketRoutes)
  else if (useTicketShell()) routes = withPortalHub(ticketRoutes)
  else if (useOrderShell()) routes = withPortalHub(orderRoutes)
  else if (useSlotShell()) routes = withPortalHub(slotRoutes)
  else if (useArchiveOnlyShell()) routes = withPortalHub(archiveOnlyRoutes)
  else routes = baselineRoutes
"""
_PICK_ROUTES_BY_SHELL = {
    "ticket": """function pickRoutes() {
  let routes = withPortalHub(ticketRoutes)
""",
    "archive_ticket": """function pickRoutes() {
  let routes = withPortalHub(archiveTicketRoutes)
""",
    "archive_ticket_multi": """function pickRoutes() {
  const order = hasCap('order_lines') && hasCap('archive')
  const slot = hasCap('slot_reserve') && hasCap('archive')
  let routes = withPortalHub(withExtraBizRoutes(archiveTicketRoutes, { order, slot }))
""",
    "order": """function pickRoutes() {
  let routes = withPortalHub(orderRoutes)
""",
    "slot": """function pickRoutes() {
  let routes = withPortalHub(slotRoutes)
""",
    "archive_only": """function pickRoutes() {
  let routes = withPortalHub(archiveOnlyRoutes)
""",
    "baseline": """function pickRoutes() {
  let routes = baselineRoutes
""",
}


def _js_skip(text: str, i: int) -> int:
    """从字符串或注释的起点跳到其后。"""
    if i >= len(text):
        return i
    c = text[i]
    if c in "\"'`":
        i += 1
        while i < len(text):
            if text[i] == "\\":
                i += 2
                continue
            if text[i] == c:
                return i + 1
            i += 1
        return i
    if text.startswith("//", i):
        nxt = text.find("\n", i)
        return len(text) if nxt < 0 else nxt + 1
    if text.startswith("/*", i):
        nxt = text.find("*/", i + 2)
        return len(text) if nxt < 0 else nxt + 2
    return i + 1


def _match_js_bracket(text: str, open_at: int) -> int:
    """open_at 指在 [ 或 { 上，返回配对闭括号下标；配不上返回 -1。"""
    if open_at < 0 or open_at >= len(text):
        return -1
    open_ch = text[open_at]
    close_ch = "]" if open_ch == "[" else "}" if open_ch == "{" else ""
    if not close_ch:
        return -1
    depth = 0
    i = open_at
    while i < len(text):
        if text[i] in "\"'`" or text.startswith("//", i) or text.startswith("/*", i):
            i = _js_skip(text, i)
            continue
        if text[i] == open_ch:
            depth += 1
        elif text[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _drop_js_span(text: str, start: int, end: int) -> str:
    """删掉 [start, end)，并吃掉紧随的空白行。"""
    while end < len(text) and text[end] in " \t\r":
        end += 1
    if end < len(text) and text[end] == "\n":
        end += 1
    return text[:start] + text[end:]


def _drop_const_array(text: str, name: str) -> str:
    marker = f"const {name} = ["
    start = text.find(marker)
    if start < 0:
        return text
    line = text.rfind("\n", 0, start)
    start = 0 if line < 0 else line + 1
    open_at = text.find("[", start)
    close_at = _match_js_bracket(text, open_at)
    if close_at < 0:
        return text
    return _drop_js_span(text, start, close_at + 1)


def _drop_function(text: str, name: str) -> str:
    marker = f"function {name}("
    start = text.find(marker)
    if start < 0:
        return text
    line = text.rfind("\n", 0, start)
    start = 0 if line < 0 else line + 1
    brace = text.find("{", start)
    close_at = _match_js_bracket(text, brace)
    if close_at < 0:
        return text
    return _drop_js_span(text, start, close_at + 1)


def collapse_unused_route_shells(text: str, shell: str) -> str:
    """出包只留本题壳的那一张路由表。

    基线路由文件同时放着单据/档案单据/订单/预约/纯档案/兜底六张表，
    运行时只走一张。剪枝若只抹掉已删页面的 import，空表和 PortalLayout
    挂载还在，三包看起来一样。
    """
    head = _PICK_ROUTES_BY_SHELL.get(shell or "")
    keep = _ROUTE_SHELL_CONST.get(shell or "")
    if not head or not keep or _PICK_ROUTES_HEAD not in text:
        return text
    text = text.replace(_PICK_ROUTES_HEAD, head, 1)
    for name in _ROUTE_SHELL_FNS:
        if name not in text[text.find("function pickRoutes()") :]:
            text = _drop_function(text, name)
    for name in _ROUTE_SHELL_CONST.values():
        if name != keep:
            text = _drop_const_array(text, name)
    return text


_ARCHIVE_ITEM_ROUTE_INJECT = """
    if (has('archive') && !has('archive/item/:id')) {
      const archIdx = kids.findIndex((c) => c.path === 'archive')
      kids.splice(archIdx >= 0 ? archIdx + 1 : kids.length, 0, {
        path: 'archive/item/:id',
        component: () => import('../views/user/ArchiveItemDetail.vue'),
      })
    }
"""



