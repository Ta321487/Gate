from __future__ import annotations

import re
from pathlib import Path

from app.bake.proposal_lexicon import (
    FEATURE_HEAD_TERMS,
    FEATURE_HEAD_RE as _FEATURE_HEAD,
    OUT_HEAD_RE as _OUT_HEAD,
    RESEARCH_WITH_IMPL_RE as _RESEARCH_WITH_IMPL,
    dedupe_out_scope_vs_features,
)

_SECTION = re.compile(r"^[一二三四五六七八九十百]+[、．.]|^第[一二三四五六七八九十\d]+[章节部分]")
_BULLET = re.compile(r"^(\d+[\.、\)）]|[（(]\d+[)）]|[-•·▪])\s*")
# 参考文献 / 进度 / 致谢：对开发匹配是噪声
_NOISE_SECTION = re.compile(
    r"(?:^|\n)\s*(?:#{1,6}\s*)?(?:[七八九十百零〇\d]+[、．.]|[（(]?\d+[)）.、]|第[一二三四五六七八九十\d]+[章节部分])?\s*"
    r"(?:主要参考文献|参考文献|参考资料|主要参考资料|进度安排|研究进度|时间安排|致谢|附录)\b"
)
_TITLE_EXPLICIT = re.compile(
    r"(?:题目|课题|课题名称|论文题目|毕业设计题目)\s*[：:\s]\s*(.+)$"
)
_TITLE_HEADING = re.compile(
    r"^(?:[一二三四五六七八九十百]+[、．.]|[（(]?\d+[)）.、])?\s*"
    r"(?:毕业设计题目|论文题目|课题名称|题目)\s*$"
)
_TITLE_TABLE = re.compile(
    r"\|\s*(?:课题名称|题目|毕业设计题目)\s*\|\s*([^|]+?)\s*\|"
)
# 「设计并实现了XXX」：了是助词，不能进题名；文献句后常跟 [6] 应跳过
_TITLE_PHRASE = re.compile(
    r"(?:设计并实现|实现)了?"
    r"(?:一个|一套)?"
    r"(?:基于[\w\-＋+、/]{2,30}的)?"
    r"([\u4e00-\u9fffA-Za-z0-9]{4,36}(?:管理系统|交易平台|信息平台|服务平台|预约系统|申报系统|系统|平台|网站))"
)
_TITLE_PHRASE_CITE_TAIL = re.compile(r"\s*[\[［]\d+[\]］]")
# 短语/引号题名只在「选题意义」段捞；研究现状里的别人系统名不当本课题
_TITLE_LIT_CUT = re.compile(
    r"(?:^|\n)\s*(?:\d+(?:\.\d+)*\s*)?(?:[一二三四五六七八九十]+[、．.\s]+)?"
    r"(?:国内外)?(?:本课题所涉及问题在)?(?:国内外)?(?:设计或)?研究(?:的)?现状|"
    r"(?:^|\n)\s*(?:\d+(?:\.\d+)*\s*)?(?:[一二三四五六七八九十]+[、．.\s]+)?"
    r"(?:文献综述|研究综述|国内外研究)"
)
_TITLE_QUOTED = re.compile(
    r"[「“\"『]([\u4e00-\u9fffA-Za-z0-9]{4,40}"
    r"(?:管理系统|交易平台|信息平台|服务平台|预约系统|申报系统|系统|平台|网站))[」”\"』]"
)
_TITLE_FULL_LINE = re.compile(
    r"^([\u4e00-\u9fffA-Za-z0-9]{4,48}的设计与(?:实现|开发))$"
)


def title_search_body(text: str) -> str:
    """题名弱线索（短语/引号）用：裁掉研究现状及以后，避免文献系统名串题。"""
    body = text or ""
    m = _TITLE_LIT_CUT.search(body)
    if m and m.start() > 80:
        return body[: m.start()]
    return body
_MODULE_LINE = re.compile(
    r"^[\s\d\.、)）（]*([\u4e00-\u9fffA-Za-z0-9、/与及]{4,40}模块)(?:[（(].*[)）])?$"
)
_TABLE_FEAT = re.compile(
    r"^\|\s*(?:F?\d+|编号)?\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|"
)
_SKIP_TITLE_LINE = re.compile(
    r"^(?:[一二三四五六七八九十]+[、．.]|第[一二三四五六七八九十\d]+|"
    r"学院|专业|学生|学号|指导|开题|选题背景|研究意义|国内外|任务书|"
    r"一是|二是|三是|随着|目前|近年来|\|)"
)
_LEAVE_FEAT = re.compile(
    r"^(?:\d+\.\d+\s*)?(?:拟解决|关键问题|系统测试|测试计划|进度|预期成果|"
    r"研究方法|技术路线|重点研究|非功能)"
)
# 开题功能行上限：身份划分清单常超过 20；与吸收 finalize 32 对齐
FEATURE_LINE_LIMIT = 32
_INLINE_MODULE = re.compile(r"([\u4e00-\u9fffA-Za-z0-9/与及]{2,12}模块)")
_SKIP_MODULE_NAMES = frozenset(
    {
        "功能模块",
        "系统模块",
        "业务模块",
        "各个模块",
        "相关模块",
        "主要模块",
        "以下模块",
        "上述模块",
        "本模块",
        "子模块",
        "各模块",
        "等模块",
        "模块",
        "关键模块",
        "核心模块",
    }
)
_PROSE_FEAT_LEAD = re.compile(
    r"(?:本系统|本课题|系统)?"
    r"(?:将)?(?:主要)?"
    r"(?:实现了|拟实现(?:以下|下列)?功能|实现下列功能|实现以下功能|"
    r"功能包括|主要包括|主要功能包括)"
    r"(?:的)?(?:功能)?[：:]?"
    r"([^\n。；;]{6,240})"
)
_FEAT_LEAD_STRIP = re.compile(
    r"^(?:本系统|本课题|系统)?(?:将)?(?:主要)?"
    r"(?:实现了|拟实现|实现下列功能|实现以下功能|功能包括|主要包括)(?:的)?(?:功能)?[：:]?"
)
_OPENING_FEAT_JUNK = re.compile(
    r"(?:研究|本文|本系统|本课题|采用|使得|进行|可以|设计并|"
    r"Spring|Vue|MySQL|基于)"
)


def _read_docx(path: Path) -> str:
    """抽 docx 纯文本：段落 + 表格（任务书常用表格式，只读段落会几乎空）。

    用 BytesIO 打开，避免 python-docx 长时间占着磁盘路径；
    Windows 上随后 shutil.move 会 WinError 32。
    """
    try:
        from io import BytesIO

        from docx import Document

        doc = Document(BytesIO(path.read_bytes()))
        parts: list[str] = []
        for p in doc.paragraphs:
            t = (p.text or "").strip()
            if t:
                parts.append(t)
        # 合并单元格在 python-docx 里会按格重复，按底层 tc 去重
        seen_tc: set[int] = set()
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    tc_id = id(cell._tc)
                    if tc_id in seen_tc:
                        continue
                    seen_tc.add(tc_id)
                    t = (cell.text or "").strip()
                    if t:
                        parts.append(t)
        return "\n".join(parts)
    except Exception as e:  # noqa: BLE001
        return f"[docx 解析失败: {e}]\n文件名: {path.name}"


def _read_doc_via_word_com(path: Path) -> str | None:
    """Windows + 已装 Microsoft Word：用 COM 抽纯文本。"""
    import sys

    if sys.platform != "win32":
        return None
    src = str(path.resolve())
    # PowerShell 单引号路径，避免空格问题
    ps = (
        "$ErrorActionPreference='Stop'; "
        f"$src = '{src.replace(chr(39), chr(39)+chr(39))}'; "
        "$word = New-Object -ComObject Word.Application; "
        "$word.Visible = $false; "
        "try { "
        "$doc = $word.Documents.Open($src, $false, $true); "
        "$t = $doc.Content.Text; "
        "$doc.Close($false); "
        "$t "
        "} finally { $word.Quit() | Out-Null; "
        "[System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null }"
    )
    try:
        import subprocess

        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=120,
            encoding="utf-8",
            errors="ignore",
        )
        if r.returncode != 0:
            return None
        out = (r.stdout or "").strip()
        return out or None
    except Exception:  # noqa: BLE001
        return None


def _read_doc_via_soffice(path: Path) -> str | None:
    """本机有 LibreOffice/OpenOffice 时：转 txt 再读。"""
    import os
    import shutil
    import subprocess
    import tempfile

    bin_name = None
    for cand in ("soffice", "libreoffice"):
        if shutil.which(cand):
            bin_name = cand
            break
    # Windows 常见安装路径
    if not bin_name:
        for p in (
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        ):
            if Path(p).exists():
                bin_name = p
                break
    if not bin_name:
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="gf_doc_") as td:
            out_dir = Path(td)
            r = subprocess.run(
                [
                    bin_name,
                    "--headless",
                    "--convert-to",
                    "txt:Text",
                    "--outdir",
                    str(out_dir),
                    str(path.resolve()),
                ],
                capture_output=True,
                text=True,
                timeout=120,
                encoding="utf-8",
                errors="ignore",
                env={**os.environ, "SAL_USE_VCLPLUGIN": "svp"},
            )
            if r.returncode != 0:
                return None
            # 输出文件名与源同 stem
            txt = out_dir / f"{path.stem}.txt"
            if not txt.exists():
                found = list(out_dir.glob("*.txt"))
                txt = found[0] if found else None
            if not txt or not txt.exists():
                return None
            return txt.read_text(encoding="utf-8", errors="ignore").strip() or None
    except Exception:  # noqa: BLE001
        return None


def _read_doc(path: Path) -> str:
    """旧版 .doc：优先 Word COM，其次 LibreOffice；都没有则提示另存 docx。"""
    text = _read_doc_via_word_com(path)
    if text:
        return text
    text = _read_doc_via_soffice(path)
    if text:
        return text
    return (
        f"[.doc 未能解析] 未检测到可用的 Microsoft Word 或 LibreOffice。\n"
        f"请将「{path.name}」另存为 .docx 后重新上传（.docx 可直接解析）。"
    )


def read_proposal(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".docx":
        return _read_docx(path)
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            parts = []
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    parts.append(t)
            return "\n".join(parts) or f"PDF 无可提取文本 · {path.name}"
        except Exception as e:  # noqa: BLE001
            return f"[pdf 解析失败: {e}]\n文件名: {path.name}"
    if suffix == ".doc":
        return _read_doc(path)
    return path.read_text(encoding="utf-8", errors="ignore")


_TOC_DOTTY = re.compile(r"[\.·．…‥]{3,}")


def _noise_hit_is_toc(raw: str, m: re.Match[str]) -> bool:
    """目录「参考文献........39」：正则只吃到词本身，点线在后面。"""
    window = raw[m.start() : m.end() + 48]
    if _TOC_DOTTY.search(window):
        return True
    # 点线被换行拆开时：下一行几乎全是点/页码
    rest = raw[m.end() : m.end() + 24]
    if re.match(r"[\s\.·．…‥\d]{4,}$", rest.split("\n", 1)[0]):
        return True
    return False


def strip_non_dev_sections(text: str) -> str:
    """去掉参考文献/进度/致谢等对匹配无帮助的后半段。

    若整篇从文首就是「参考文献」，返回空串（纯文献材料不计业务）。
    目录行「参考文献........39」不是裁切点——终稿 PDF 目录在正文前，
    误裁会砍掉需求/设计/实现整章（开题/终稿共用本函数）。
    正文后的真「参考文献」取最后一次非目录命中。
    """
    raw = text or ""
    cut: int | None = None
    for m in _NOISE_SECTION.finditer(raw):
        if _noise_hit_is_toc(raw, m):
            continue
        hit = m.group(0)
        # 文首即参考文献/进度 → 无业务正文
        if m.start() <= 40:
            return raw[: m.start()].rstrip()
        hard = any(k in hit for k in ("参考文献", "参考资料", "致谢", "附录"))
        if hard:
            # 多段终稿：目录已跳过，正文末参考文献可能出现多次——取最后一次
            cut = m.start()
            continue
        # 进度等弱噪声：命中点偏后半才裁切，避免正文误伤
        if cut is None and m.start() >= max(200, len(raw) // 5):
            cut = m.start()
    if cut is not None:
        return raw[:cut].rstrip()
    return raw


def extract_module_lines(text: str, limit: int = FEATURE_LINE_LIMIT) -> list[str]:
    """捞「XXX模块」行——不依赖固定章节标题。"""
    body = strip_non_dev_sections(text)
    out: list[str] = []
    seen: set[str] = set()
    for raw_ln in body.splitlines():
        ln = raw_ln.strip()
        if not ln or len(ln) > 80:
            continue
        m = _MODULE_LINE.match(ln)
        if not m:
            continue
        name = m.group(1).strip()
        if name not in seen:
            seen.add(name)
            out.append(name)
        if len(out) >= limit:
            break
    return out[:limit]


# 开题 / 终稿共用：从材料正文结构抠端角色（禁止行业私榜穷举）
_ROLE_ENUM_CHUNK = re.compile(
    # 优先：…角色：A、B、C（含「划分为四类核心角色：…」）
    r"(?:系统)?(?:主要)?(?:核心|端|用户)?角色(?:类型)?(?:包括|有|为|如下|：|:)\s*"
    r"([^\n。；;]{4,100})"
    r"|(?:分为|划分[为成])[^\n。；]{0,24}?角色[：:]\s*([^\n。；;]{4,100})"
    # 「分为三种角色」无冒号列表时才吃中间词，避免「四类核心」
    r"|(?:分为|划分[为成])\s*([^\n。；;]{2,40}?)\s*(?:[两三四2-4]种)(?:不同)?角色(?!\s*[：:])"
    r"|系统面向\s*([^\n。；;]{4,48})"
)
_ROLE_SPLIT = re.compile(r"[、，,/]|以及|与|及|和")
# 只认「××端功能/模块」；裸「…登录」易从「用户在材料商城登录」抽成碎句，另行收紧
_ACTOR_CUE = re.compile(
    r"([\u4e00-\u9fff]{2,8})端(?:功能|模块|用户|界面)"
)
_ACTOR_LOGIN = re.compile(
    r"(?:^|[\n\r、，,。．：:；;])([\u4e00-\u9fff]{2,6})(?:登录|注册与登录)"
)
# 叙述虚词/介词 → 句子碎片，不是岗名
# 句首/句尾虚词，或明显叙述碎片（勿用「用/就」单字，免误杀「就餐用户」）
_ROLE_FRAG = re.compile(
    r"^[在并从向对把将被的了着过且而则先]"
    r"|[在并从向对把将被的了着过且而则先]$"
    r"|提交|展示|着重|前后|分明|便于|下次|验证|密码|修改|"
    r"页面|向后|向前|渲染|交互|分离|架构|浏览器|入口|"
    r"协议|传递|充当|返回|数据|控制器|反馈|标准化"
)
_SKIP_ROLE_STEM = frozenset(
    {
        "功能",
        "系统",
        "业务",
        "各个",
        "相关",
        "主要",
        "以下",
        "上述",
        "本",
        "子",
        "各",
        "等",
        "核心",
        "管理",
        "个人中心",
        "系统功能",
        "操作",
        "测试",
        "首页",
        "登录",
        "注册",
        "普通",
        "四种",
        "三类",
        "本系统",
        "本课题",
        "实现了前",
        "实现了前后",
        "前后",
        "前端",
        "后端",
        "成功",
        "下次",
        "失败",
        "首先",
        "然后",
        "页面",
        "页面向后",
        "向后",
        "向前",
        "即可",
        "涵盖",
        "无需",
        "轻松",
        "常用",
    }
)
_SHELL_ROLES = frozenset({"用户", "管理员", "超级管理员"})


def _normalize_role_stem(raw: str) -> str | None:
    s = re.sub(r"\s+", "", (raw or "").strip())
    s = re.sub(r"^(?:以及|与|及|和)", "", s)
    if s in _SHELL_ROLES:
        return s
    if s.startswith("普通") and s.endswith("用户") and len(s) >= 4:
        return "用户"
    # 「涵盖管理员登录」→ 归一管理员；勿把「涵盖管理员」当岗名
    if re.match(r"^涵盖?管理员", s) or s in ("系统管理员", "后台管理员"):
        return "管理员"
    # 勿把光杆「用户」剥空；只剥复合尾缀
    s = re.sub(r"(?:角色|端|模块|管理)$", "", s).strip()
    if not s or len(s) < 2 or len(s) > 12:
        return None
    if s in _SKIP_ROLE_STEM or s in ("角色",):
        return None
    # 「划分为四类核心角色」「管理员端分为十二大定制」不是角色名
    if re.fullmatch(r"[两三四2-4]类核心", s) or "类核心" in s:
        return None
    if re.search(r"(?:分为|包含|其中|定制|实现|设计|完成|开发|进行|根据|基于|涵盖)", s):
        return None
    # 「在材料商城」「用户在」「并提交」「着重展示前后」——叙述碎片
    if _ROLE_FRAG.search(s):
        return None
    # 序列图/架构叙述粘连（协议传递至前、数据返回至经销商、材销售系统的用户）
    if re.search(r"(?:传递|返回|充当|协议|系统的)", s):
        return None
    # 「经销商成功」「注册成功」「即可」——结果/语气，不是岗名
    if re.search(r"(?:成功|失败|完成|之后|然后|即可)$", s):
        return None
    if len(s) >= 6 and not re.search(
        r"(?:管理员|用户|厂商|经销商|商家|买家|卖家|馆员|读者|租客|房东)$",
        s,
    ):
        return None
    return s


def extract_role_labels(
    text: str,
    *,
    module_names: list[str] | None = None,
    limit: int = 8,
) -> list[str]:
    """从开题/终稿正文抠端角色名（结构线索，不靠 DOM/行业词表）。

    证据优先级：
    1. 角色列举句（角色包括… / 核心角色：… / 系统面向…）
    2. 「××模块」词干（与 extract_module_lines / 行内模块同源）
    3. 「××端功能」；行首/顿号后的「××登录」（禁句中「在…登录」）
    """
    out: list[str] = []
    seen: set[str] = set()

    def _add(stem: str | None) -> None:
        if not stem or stem in seen:
            return
        seen.add(stem)
        out.append(stem)

    body = strip_non_dev_sections(text or "")
    # 1) 列举句优先（真源）
    for m in _ROLE_ENUM_CHUNK.finditer(body):
        chunk = next((g for g in m.groups() if g), "") or ""
        chunk = re.sub(
            r"(?:等)?(?:[两三四2-4]种)?(?:不同)?角色$",
            "",
            chunk.strip(),
        )
        for part in _ROLE_SPLIT.split(chunk):
            part = re.sub(r"(?:[两三四2-4]种)$", "", (part or "").strip())
            _add(_normalize_role_stem(part))

    # 2) 模块词干
    for raw_mod in module_names or []:
        name = re.sub(r"\s+", "", str(raw_mod or "").strip())
        if name.endswith("模块"):
            _add(_normalize_role_stem(name[: -len("模块")]))
    for mod in extract_module_lines(body, limit=limit * 2):
        if mod.endswith("模块"):
            _add(_normalize_role_stem(mod[: -len("模块")]))

    # 3) 端功能 / 收紧后的登录壳
    for m in _ACTOR_CUE.finditer(body):
        _add(_normalize_role_stem(m.group(1)))
    for m in _ACTOR_LOGIN.finditer(body):
        _add(_normalize_role_stem(m.group(1)))

    # 短前缀被长岗名覆盖时丢掉（仓管 ⊂ 仓库管理员）
    trimmed = [
        r
        for r in out
        if not any(
            r != other and (other.startswith(r) or r.startswith(other)) and len(other) > len(r)
            for other in out
        )
    ]
    return trimmed[:limit]


def extract_inline_modules(text: str, limit: int = FEATURE_LINE_LIMIT) -> list[str]:
    """全文找「××模块」，不要求独占一行（开题划分句 / 终稿吸收共用）。"""
    body = re.sub(r"\s+", "", strip_non_dev_sections(text or ""))
    out: list[str] = []
    seen: set[str] = set()
    for m in _INLINE_MODULE.finditer(body):
        name = (m.group(1) or "").strip()
        name = re.sub(r"^[\d\.、)）（\s]+", "", name)
        if not name or name in _SKIP_MODULE_NAMES or len(name) < 4:
            continue
        if name[0] in "各等其该本每此0123456789":
            continue
        if re.search(
            r"(?:分为|包含|其中|以及|定制|使得|采用|集成|自身|代码|更加|便于|分明)",
            name,
        ):
            continue
        if re.search(r"[在的上等]|各类|[a-z]", name):
            continue
        if re.search(r"(?:核心)?功能模块$", name):
            continue
        if "、" in name or "，" in name or len(name) > 14:
            continue
        if name not in seen:
            seen.add(name)
            out.append(name)
        if len(out) >= limit:
            break
    return out[:limit]


def extract_identity_feature_lines(
    text: str, *, limit: int = FEATURE_LINE_LIMIT
) -> list[str]:
    """身份「功能模块划分为」清单——与功能图 parse_identity_modules 同一真源。"""
    from app.bake.schema.module_materials import parse_identity_modules

    out: list[str] = []
    seen: set[str] = set()
    for sec in parse_identity_modules(text or "", allow_colon=False):
        for mod in sec.get("modules") or []:
            name = str(mod.get("label") or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            out.append(name)
            if len(out) >= limit:
                return out
    return out


def _split_opening_enum_chunk(chunk: str) -> list[str]:
    s = (chunk or "").strip()
    if not s:
        return []
    s = re.sub(r"等(?:核心)?(?:功能|模块)?.*$", "", s)
    s = re.sub(r"以及", "、", s)
    s = re.sub(r"(?<=管理)(?:及|和)(?=[\u4e00-\u9fff]{2,12}管理)", "、", s)
    out: list[str] = []
    for part in re.split(r"[、，,/]", s):
        item = re.sub(r"^等+|等+$", "", (part or "").strip()).strip()
        item = re.sub(r"^(?:以及|及|和)", "", item).strip()
        if item:
            out.append(item)
    return out


def _accept_opening_feat_item(item: str) -> str | None:
    s = re.sub(r"\s+", "", (item or "").strip()).rstrip("。；;")
    s = re.sub(r"^(?:包括|包含|有)", "", s)
    if not s or s in _SKIP_MODULE_NAMES or s in ("功能", "系统", "管理"):
        return None
    if re.search(r"\d", s) and len(re.sub(r"[\d年月日周]", "", s)) < 2:
        return None
    if len(s) < 2 or len(s) > 16:
        return None
    if _OPENING_FEAT_JUNK.search(s):
        return None
    if re.search(r"(?:其中|分为|划分|本文|进行)", s):
        return None
    return s


def extract_prose_feature_items(
    text: str, *, limit: int = FEATURE_LINE_LIMIT
) -> list[str]:
    """散文「实现了 A、B、C」——至少两项顿号枚举才收，避免题名句。"""
    body = strip_non_dev_sections(text or "")
    out: list[str] = []
    seen: set[str] = set()
    for m in _PROSE_FEAT_LEAD.finditer(body):
        parts = _split_opening_enum_chunk(m.group(1) or "")
        if len(parts) < 2:
            continue
        for part in parts:
            item = _accept_opening_feat_item(part)
            if not item or item in seen:
                continue
            seen.add(item)
            out.append(item)
            if len(out) >= limit:
                return out
    return out


def _merge_feature_sources(*groups: list[str], limit: int = FEATURE_LINE_LIMIT) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for group in groups:
        for raw in group or []:
            s = re.sub(r"\s+", "", str(raw or "").strip())
            if not s or s in seen:
                continue
            seen.add(s)
            out.append(s)
            if len(out) >= limit:
                return out
    return out


def extract_table_features(text: str, limit: int = FEATURE_LINE_LIMIT) -> list[str]:
    """Markdown/Wiki 表格式功能清单：| F1 | 交易 | 购物车下单 |"""
    out: list[str] = []
    seen: set[str] = set()
    for raw_ln in (text or "").splitlines():
        ln = raw_ln.strip()
        if not ln.startswith("|") or re.search(r"\|\s*-+\s*\|", ln):
            continue
        if re.search(r"编号|功能|说明|项目\s*\|", ln) and "注册" not in ln:
            # 表头
            if re.search(r"\|\s*(编号|功能|说明|项目)\s*\|", ln):
                continue
        m = _TABLE_FEAT.match(ln)
        if not m:
            continue
        a, b = m.group(1).strip(), m.group(2).strip()
        if a in ("功能", "编号", "项目", "---", "-"):
            continue
        # 合成短句：账号：注册登录 / 或只用说明列
        if b and b not in ("说明", "内容", "---"):
            item = f"{a}：{b}" if a and a not in ("内容",) else b
        else:
            item = a
        item = re.sub(r"\s+", "", item)
        if 2 <= len(item) <= 60 and item not in seen:
            seen.add(item)
            out.append(item)
        if len(out) >= limit:
            break
    return out[:limit]


def _is_feature_heading(ln: str) -> bool:
    if _FEATURE_HEAD.search(ln):
        return True
    return bool(_RESEARCH_WITH_IMPL.search(ln))


def business_signal_score(text: str) -> int:
    """材料里「对开发有用」的信号强度；综述/进度/纯参考文献会很低。"""
    body = strip_non_dev_sections(text or "")
    if len(body.strip()) < 20:
        return 0
    score = 0
    mods = extract_module_lines(body)
    tabs = extract_table_features(body)
    score += min(12, len(mods) * 3)
    score += min(10, len(tabs) * 2)
    if _FEATURE_HEAD.search(body) or _RESEARCH_WITH_IMPL.search(body):
        score += 3
    if _TITLE_EXPLICIT.search(body) or _TITLE_HEADING.search(body) or _TITLE_PHRASE.search(body):
        score += 2
    for kw in (
        "订单", "购物车", "预约", "挂号", "报修", "借阅", "申领", "审核", "下单",
        "功能清单", "任务书", "用例", "实体", "数据库", "角色",
    ):
        if kw in body:
            score += 1
    return score


def merge_proposal_documents(
    docs: list[tuple[str, str]],
) -> tuple[str, str, list[dict], list[str]]:
    """合并多份材料。

    返回 (匹配用加权正文, 摘要用全文, 分档信息, 提示)。
    业务信号强的材料加权，避免只传文献综述时把匹配带偏；信号全弱时仍合并但给出提示。
    """
    if not docs:
        return "", "", [], ["提示：未读到任何材料正文"]

    scored: list[tuple[str, str, int]] = []
    for name, raw in docs:
        score = business_signal_score(raw or "")
        body = strip_non_dev_sections(raw or "")
        # 纯参考文献等裁空后：匹配侧不再灌回原文噪声
        use_text = body if body.strip() else ("" if score < 3 else (raw or ""))
        if not use_text.strip() and (raw or "").strip():
            # 摘要里仍留一行说明，避免「材料消失」
            use_text = f"（{name}：无有效业务正文，已忽略噪声段）"
        scored.append((name, use_text, score))

    scored.sort(key=lambda t: (-t[2], -len(t[1])))
    info = [
        {"name": n, "score": s, "chars": len(t)}
        for n, t, s in scored
    ]
    tips: list[str] = []
    best = scored[0][2]
    if best < 3:
        tips.append(
            "提示：上传材料业务信号偏弱（偏综述/进度/参考文献），"
            "匹配可能落合成壳；建议补充任务书或带功能清单的开题后再确认。"
        )
    elif len(scored) > 1 and scored[-1][2] == 0 and best >= 5:
        tips.append("提示：部分材料几乎无业务内容，已降低其在匹配中的权重。")

    # 摘要：全量拼接（带材料名），供 Agent / 展示
    summary_parts = [f"【材料：{n}】\n{t}" for n, t, _ in scored if t.strip()]
    summary_text = "\n\n".join(summary_parts)

    # 匹配：按信号加权复制（强×3 / 中×2 / 弱×1）
    match_parts: list[str] = []
    for n, t, s in scored:
        if not t.strip():
            continue
        block = f"【材料：{n}】\n{t}"
        weight = 3 if s >= 8 else 2 if s >= 3 else 1
        match_parts.extend([block] * weight)
    match_text_body = "\n\n".join(match_parts) or summary_text
    return match_text_body, summary_text, info, tips


def read_proposal_documents(paths: list[tuple[Path, str]]) -> tuple[str, str, list[dict], list[str]]:
    """paths: (path, display_name)"""
    docs: list[tuple[str, str]] = []
    for path, name in paths:
        docs.append((name or path.name, read_proposal(path)))
    return merge_proposal_documents(docs)


def load_source_documents(source_path: str | Path | None) -> list[tuple[str, str]]:
    """兼容单文件与多文件 manifest.json。"""
    if not source_path:
        return []
    path = Path(source_path)
    if not path.exists():
        return []
    if path.name == "manifest.json":
        import json

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
        root = path.parent
        out: list[tuple[str, str]] = []
        for item in data.get("files") or []:
            rel = item.get("path") or item.get("name")
            if not rel:
                continue
            fp = root / rel
            if fp.exists():
                out.append((item.get("name") or fp.name, read_proposal(fp)))
        return out
    return [(path.name, read_proposal(path))]


def load_merged_proposal_text(source_path: str | Path | None) -> str:
    docs = load_source_documents(source_path)
    if not docs:
        return ""
    _match, summary, _info, _tips = merge_proposal_documents(docs)
    return summary


def summarize_proposal(text: str, hits: list[str] | None = None) -> dict:
    """从开题/任务书等正文抽可读摘要（确定性规则，不调 LLM）。"""
    from app.bake.catalog import extract_title

    raw = (text or "").strip()
    body = strip_non_dev_sections(raw)
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    title = extract_title(raw)

    feature_lines: list[str] = []
    out_lines: list[str] = []
    sections: list[dict] = []
    mode: str | None = None
    current_heading: str | None = None
    current_body: list[str] = []

    def flush_section():
        nonlocal current_heading, current_body
        if current_heading and current_body:
            sections.append({"heading": current_heading, "lines": current_body[:12]})
        current_heading = None
        current_body = []

    for ln in lines:
        is_heading = bool(_SECTION.match(ln)) or (
            len(ln) <= 28 and bool(_is_feature_heading(ln) or _OUT_HEAD.search(ln))
        )
        # 「3. 实现下列功能：」等功能头（词表见 FEATURE_HEAD_TERMS）
        if not is_heading and re.match(
            rf"^[（(]?\d*[)）.、]?\s*(?:{FEATURE_HEAD_TERMS})",
            ln,
        ):
            is_heading = True
            ln = ln.split("。")[0].strip().rstrip("：:")

        if mode == "feat" and _LEAVE_FEAT.match(ln):
            mode = "sec"
            flush_section()
            current_heading = ln
            continue

        if is_heading:
            flush_section()
            current_heading = ln
            if _is_feature_heading(ln):
                mode = "feat"
            elif _OUT_HEAD.search(ln):
                mode = "out"
            else:
                mode = "sec"
            continue

        if mode == "feat":
            cleaned = _BULLET.sub("", ln).strip()
            cleaned = re.sub(r"[。；;]+$", "", cleaned)
            if cleaned in ("系统设计", "系统测试", "需求分析") or cleaned.endswith("。"):
                continue
            if "：" in cleaned and len(cleaned) > 40:
                continue
            enum_src = _FEAT_LEAD_STRIP.sub("", cleaned).strip()
            enum_src = re.sub(r"[（(【].*?[）)】]", "", enum_src)
            parts = _split_opening_enum_chunk(enum_src)
            # 编号条目常是一条功能里带顿号细节，不拆；「实现了 A、B」或全是模块/管理才拆
            lead_enum = bool(_FEAT_LEAD_STRIP.search(cleaned))
            module_enum = bool(parts) and all(
                p.endswith("模块") or p.endswith("管理") for p in parts
            )
            if "、" in enum_src and len(parts) >= 2 and (lead_enum or module_enum):
                for part in parts:
                    item = _accept_opening_feat_item(part)
                    if item:
                        feature_lines.append(item)
                continue
            if cleaned and 4 <= len(cleaned) <= 80:
                if re.match(r"^[（(][一二三四五六七八九十\d]+[)）]", cleaned) and len(cleaned) <= 12:
                    continue
                feature_lines.append(cleaned)
        elif mode == "out":
            cleaned = _BULLET.sub("", ln).strip()
            if cleaned:
                parts = [p.strip() for p in re.split(r"[、；;]", cleaned) if p.strip()]
                out_lines.extend(parts if len(parts) > 1 else [cleaned])
        elif mode == "sec" and current_heading:
            current_body.append(ln)

    flush_section()

    identity = extract_identity_feature_lines(body)
    inline = extract_inline_modules(body)
    modules = extract_module_lines(body)
    table_feats = extract_table_features(body)
    prose = extract_prose_feature_items(body)
    # 结构化清单优先：身份划分 / 功能段条目 / 表 / 行内模块；散文只补缺
    if len(identity) >= 3:
        feature_lines = _merge_feature_sources(
            identity, feature_lines, inline, modules, table_feats
        )
    elif len(feature_lines) >= 3:
        feature_lines = _merge_feature_sources(
            feature_lines, identity, table_feats, inline, modules
        )
    elif len(table_feats) >= 3:
        feature_lines = _merge_feature_sources(
            table_feats, identity, inline, modules, feature_lines, prose
        )
    else:
        feature_lines = _merge_feature_sources(
            identity, inline, modules, table_feats, feature_lines, prose
        )

    background = ""
    for sec in sections:
        if any(k in sec["heading"] for k in ("背景", "意义", "概述", "简介", "重点研究")):
            background = " ".join(sec["lines"][:3])
            break
    if not background:
        for ln in lines[1:8]:
            if len(ln) >= 12 and not _SECTION.match(ln) and not _SKIP_TITLE_LINE.match(ln):
                background = ln
                break

    return {
        "title": title,
        "background": background[:240],
        "feature_lines": feature_lines[:FEATURE_LINE_LIMIT],
        "out_scope_lines": dedupe_out_scope_vs_features(
            feature_lines[:FEATURE_LINE_LIMIT], out_lines, limit=12
        ),
        "sections": sections[:8],
        "hits": list(hits or []),
        "excerpt": raw[:2000],
        "char_count": len(raw),
        # 与终稿吸收共用：结构扫角色（模块词干 / 列举句 / 端·登录壳）
        "role_hints": extract_role_labels(
            body, module_names=identity + modules + inline
        ),
    }
