"""学生包注释/品牌卫生：工厂注记改写、异域注释抹除、骨架品牌名替换。

从 pack_prune 拆出；对外 API 仍经 pack_prune 再导出，行为不变。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.bake.pack_workspace import _fe_src, _java_root



def scan_baseline_factory_notes(fe_src: Path) -> list[str]:
    """基线 frontend/src 注释仍含工厂注记 → 相对路径（骨架禁脏，不靠出包才抹）。"""
    root = Path(fe_src)
    if not root.is_dir():
        return []
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".css", ".ts"}:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            try:
                hits.append(path.relative_to(root).as_posix())
            except ValueError:
                hits.append(path.name)
    return sorted(set(hits))


def scan_skeleton_factory_notes(root: Path, suffixes: set[str]) -> list[str]:
    """任意骨架树注释仍含工厂注记 → 相对路径。"""
    root = Path(root)
    if not root.is_dir():
        return []
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            try:
                hits.append(path.relative_to(root).as_posix())
            except ValueError:
                hits.append(path.name)
    return sorted(set(hits))

# 学生包注释禁工厂注记（骨架可留；bake 后改写成学生腔或抹掉）。代码标识符不在此列。
_FACTORY_NOTE_MARKERS = re.compile(
    r"(?:开题|§\s*\d|\bbake\b|工厂|AOCI|aoci|能力岛|扫词|软皮|领域皮|域组|"
    r"门禁|pack_prune|GROUP_PRIMARY|schemaMenus|毕设工厂|说明书腔|"
    r"对标站|本期不做|不在本期|DOM-[A-Z]{2,}|\.md\]|"
    r"domain-group-ui|opening-feature|crosscut-delivery|"
    r"工厂口径|graduate_factory|TEMP_LIVELY|app\.llm|毕设港|只缓解|修工厂|"
    r"学生包|填岛|同真源|为真源|备选真源|双源|编号合同|工程生成|叠层|"
    r"档案/单据|vue-split-batch|基线\s*Vite|"
    r"招聘/房源|市面不摆|一个包|双通道|"
    # 架构说明书腔（类头 / 段落 JavaDoc 高发）
    r"能力\s+[a-z_][a-z0-9_]*|能力开关|未开能力|按课题需要|"
    r"交易壳|报修壳|预约壳|兼容\s*LIBRARY|LIBRARY（|bind\s*换表|其它领域可|"
    r"出包\s*prune|prune\s*掉|称重岛|domain-archive-columns|DomainRuntimeBinder|"
    r"薄落地|换表（|逻辑键|物理列（见|挂\s*flash_price|未挂\s*flash|"
    r"TicketCopy|市面多维|feat\+rail|分栏|addressBook\s*特征|"
    r"未接微信|商户接口|没写死|Store\.enabled|±quota|±deadline|"
    r"standalone\s*模式|archive\s*模式|"
    r"交付配置|交付氛围|交付菜单|交付标题|应用交付|appDelivered|"
    r"VITE_AUTH_TEMPLATE|课题注入|能力时挂|能力才挂|能力补|"
    r"有对应能力|按能力补|能力与整页|"
    # 策略类头腔（AppPolicy / TicketPolicy）
    r"按本课题需求生成|需要调整业务口径|本课题业务规则|"
    r"功能开关（按本课题启用）|扩展能力开关（按开题启用）|"
    # 工程说明书 / 工厂黑话（老师翻 ZIP 一眼假）
    r"串台|旧包兜底|旧皮|激活闸|半残|硬分支|业务域名|"
    r"禁止运行时补|跨域超集|物流超集|审级超集|"
    r"\bno-op\b|标签缺省见|缺省\s*false|缺省\s*\d|空/缺省|须\s*schema\s*/\s*yml|"
    r"物理抹掉|空串表示未启用|空串表示通过|预约表位|数值阈值|"
    r"thesis\s*配置|挂\s*product_spec|矩阵给管理端|seatRows\s*/\s*seatCols|"
    r"拼车扩展|构图键|种子日与|与配色\s*/\s*质感\s*/\s*布局正交|"
    r"null=非空但无法解析)",
    re.I,
)

# 命中工厂注记时优先改写成学生可写注释（保留说明）；无匹配则整段删除。
# 模式对「去界符后的正文」；替换文不得再触发 _FACTORY_NOTE_MARKERS。
_STUDENT_COMMENT_REWRITES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"默认借期.*thesis\s*配置|thesis\s*配置[，,]\s*缺省\s*LOAN_DAYS", re.I | re.S),
        "默认借期（天）；未配置时用 LOAN_DAYS。",
    ),
    (
        re.compile(r"在途单据上限.*thesis\s*配置|thesis\s*配置[，,]\s*缺省\s*MAX_ACTIVE", re.I | re.S),
        "每人在途单据上限；未配置时用 MAX_ACTIVE。",
    ),
    (
        re.compile(r"逾期预估单价.*thesis\s*配置|thesis\s*配置[，,]\s*缺省\s*FINE_PER_DAY", re.I | re.S),
        "逾期预估单价；未配置时用 FINE_PER_DAY。",
    ),
    (
        re.compile(r"thesis\s*配置", re.I | re.S),
        "未配置时用默认常量。",
    ),
    (
        re.compile(r"本课题业务规则与功能开关|按本课题需求生成", re.I | re.S),
        "表名、数量上限和功能开关。要改规则就改这里的常量。",
    ),
    (
        re.compile(r"按本课题开关绑定运行时|需要调整业务口径", re.I | re.S),
        "启动时挂上表名和开关。",
    ),
    (
        re.compile(r"no-op：.*STOCK_LABEL|标签缺省见", re.I | re.S),
        "库存标签走配置。",
    ),
    (
        re.compile(r"view_count.*no-op|启事浏览计数", re.I | re.S),
        "启事浏览次数加一；没有该列就跳过。",
    ),
    (
        re.compile(r"play_count.*no-op|媒资播放次数", re.I | re.S),
        "播放次数加一；没有该列就跳过。",
    ),
    (
        re.compile(r"notifyArchiveExpireDays|缺列或未开则\s*no-op", re.I | re.S),
        "到期前提醒天数；缺列或未开则跳过。",
    ),
    (
        re.compile(r"空列表为\s*no-op|snacks\s*项", re.I | re.S),
        "加购小食列表；空列表不处理。",
    ),
    (
        re.compile(r"未开时为\s*no-op|成绩异议", re.I | re.S),
        "成绩异议入口按时限关闭；未开则跳过。",
    ),
    (
        re.compile(r"禁止运行时补.*超集|履约列随本系统", re.I | re.S),
        "履约相关列建表时带上，运行中不再补列。",
    ),
    (
        re.compile(
            r"门户业务用户可否任命|缺省\s*false.*application\.yml|缺省\s*false.*schema",
            re.I | re.S,
        ),
        "是否允许把业务用户升为岗位。",
    ),
    (
        re.compile(r"旧包兜底|构图键|业务域名硬分支", re.I | re.S),
        "按页面构图选导航，不按业务名硬分。",
    ),
    (
        re.compile(r"旧皮|采摘只挂鲜品", re.I | re.S),
        "农产：采摘只挂鲜品和粮食类。",
    ),
    (
        re.compile(r"激活闸|待审核」吞掉激活", re.I | re.S),
        "需要激活时先走激活页。",
    ),
    (
        re.compile(r"售后弹窗不得半残|影票退票可纯手填", re.I | re.S),
        "影票退票可手填原因；商城售后要用完整原因选项。",
    ),
    (
        re.compile(r"忌与忌口串台|下单备注偏好", re.I | re.S),
        "资料里的默认备注填到结算备注，可改。",
    ),
    (
        re.compile(r"不得残留「预约」串台|预约」串台", re.I | re.S),
        "新订单、售后与系统通知。",
    ),
    (
        re.compile(r"避免与商家.*留言串台|商品详情问答", re.I | re.S),
        "商品详情问答；多店时只显示买家提问。",
    ),
    (
        re.compile(r"null=非空但无法解析|0=空/缺省", re.I | re.S),
        "解析不到返回 null；空值当 0。",
    ),
    (
        re.compile(r"seatRows\s*/\s*seatCols|缺省\s*6", re.I | re.S),
        "座位行列，默认 6×8，最多 15×16。",
    ),
    (
        re.compile(r"禁止写死买家商家|跟域角色名", re.I | re.S),
        "多店登录副标题跟角色名走。",
    ),
    (
        re.compile(r"与配色\s*/\s*质感\s*/\s*布局正交|VITE_TYPEFACE", re.I | re.S),
        "字体与配色、布局分开配置。",
    ),
    (
        re.compile(r"挂\s*product_spec|规格进短签", re.I | re.S),
        "有规格时用短标签展示，避免和字段列表重复。",
    ),
    (
        re.compile(r"拼车扩展", re.I | re.S),
        "拼车相关扩展字段。",
    ),
    (
        re.compile(r"空串表示通过", re.I | re.S),
        "校验错误文案；空表示通过。",
    ),
    (
        re.compile(r"能力\s+archive\b.*分类", re.I | re.S),
        "分类、业务资料与库存的查询和维护。",
    ),
    (
        re.compile(r"默认表名兼容\s*LIBRARY|bind\s*换表", re.I | re.S),
        "分类、业务资料与库存的查询和维护。",
    ),
    (
        re.compile(r"收货地址簿.*(?:交易壳|商城\s*/\s*点餐)", re.I | re.S),
        "收货地址，下单时选用。",
    ),
    (
        re.compile(r"收货地址簿.*addressBook|交易壳.*勿挂", re.I | re.S),
        "收货地址页：仅电商、点餐等需要地址簿的课题挂载。",
    ),
    (
        re.compile(r"能力\s+archive_log\b", re.I | re.S),
        "挂在业务资料上的打卡、随访或评估记录。",
    ),
    (
        re.compile(r"能力\s+audit_log\b", re.I | re.S),
        "系统操作审计日志。",
    ),
    (
        re.compile(r"能力\s+browse_history\b", re.I | re.S),
        "用户最近浏览记录。",
    ),
    (
        re.compile(r"能力\s+room_equipment\b", re.I | re.S),
        "会议室配套设备字典。",
    ),
    (
        re.compile(r"忠诚度.*(?:能力开关|未接微信)|优惠券开关仅作标志", re.I | re.S),
        "账户余额、积分、满减与会员成长；优惠券算价与生命周期见 CouponStore。",
    ),
    (
        re.compile(r"能力\s+order_lines\b", re.I | re.S),
        "购物车与多明细订单。",
    ),
    (
        re.compile(r"能力\s+parcel_shelf\b", re.I | re.S),
        "驿站货架与柜格编码维护。",
    ),
    (
        re.compile(r"能力\s+parcel_ship\b", re.I | re.S),
        "用户寄件登记、店员受理与寄出。",
    ),
    (
        re.compile(r"能力\s+slot_reserve\b", re.I | re.S),
        "资源可预约时段与名额占用。",
    ),
    (
        re.compile(r"能力\s+staff_roster\b", re.I | re.S),
        "按员工与日期维护班次。",
    ),
    (
        re.compile(r"standalone\s*报修壳|DomainRuntimeBinder", re.I | re.S),
        "报修等场景的楼栋、房间与类型下拉数据；表名由启动配置注入，空表名表示未启用。",
    ),
    (
        re.compile(r"能力\s+ticket_flow\b", re.I | re.S),
        "单据的申请、审核与完结；可关联资料占库存，或自由填写报修类标题地点。",
    ),
    (
        re.compile(r"AI\s*助手只读|Store\.enabled|没写死", re.I | re.S),
        "根据提问摘录只读业务数据供助手回答；不另写 SQL、不改订单状态。",
    ),
    (
        re.compile(r"进销存.*按课题需要|即时调整档案\s*stock", re.I | re.S),
        "管理端入库、出库登记，调整库存并写流水；可含报废与盘点。",
    ),
    (
        re.compile(r"逻辑键.*物理列|domain-archive-columns", re.I | re.S),
        "作者、书号等字段对应的数据库列名。",
    ),
    (
        re.compile(r"换表（新领域|薄落地时调用", re.I | re.S),
        "切换分类表与资料表（换业务时调用一次）。",
    ),
    (
        re.compile(r"物理列名（SQL）|API\s*JSON\s*仍用逻辑键", re.I | re.S),
        "数据库列名；接口 JSON 仍用 author / isbn。",
    ),
    (
        re.compile(r"挂\s*flash_price|未挂\s*flash", re.I | re.S),
        "有限时价时用活动价，否则用原价。",
    ),
    (
        re.compile(r"称重岛|出包\s*prune|prune\s*掉称重", re.I | re.S),
        "启用称重时按称重计价；否则按件数×单价，行金额不能丢。",
    ),
    (
        re.compile(r"TicketCopy\s*覆盖|库存口径默认", re.I | re.S),
        "库存展示默认叫「库存」，有借还单据时用单据文案覆盖。",
    ),
    (
        re.compile(r"市面多维筛|禁止对每个\s*id\s*一律", re.I | re.S),
        "多维筛选：同一维度内任选其一即可，不同维度要同时满足。",
    ),
    (
        re.compile(r"窗内活动价商品|门户限时特价", re.I | re.S),
        "为 true 时只返回限时特价商品，门户特价区用。",
    ),
    (
        re.compile(r"便于分栏", re.I | re.S),
        "注册字段较多时加宽面板，方便左右排开。",
    ),
    (
        re.compile(r"分栏货架|分类\s*\+\s*分栏|分类分栏|feat\+rail", re.I | re.S),
        "按分类分块展示海报列表。",
    ),
    (
        re.compile(r"仅供模型上下文|禁止原样进用户气泡", re.I | re.S),
        "供助手整理回答的只读摘录；不要原样显示给用户。",
    ),
    (
        re.compile(r"isbn\s*逻辑键|richtext\s*可为", re.I | re.S),
        "正文存在内容字段中；站长下架为软删除。",
    ),
    (
        re.compile(r"VITE_AUTH_TEMPLATE|appDelivered\.authHero|交付配置决定", re.I | re.S),
        "登录与注册页外壳：版式与背景图由课题配置决定。",
    ),
    (
        re.compile(r"交付氛围图|系统外观可配登录背景", re.I | re.S),
        "可单独指定登录背景图。",
    ),
    (
        re.compile(r"有\s+\w+\s+能力时挂", re.I | re.S),
        "本功能启用时挂门户与管理端入口。",
    ),
    (
        re.compile(r"有对应能力才挂|能力补路由|按能力补", re.I | re.S),
        "本功能启用时补上对应路由。",
    ),
    (
        re.compile(r"课题注入的\s*Domain\s*Schema|文案\s*/\s*菜单\s*/\s*能力", re.I | re.S),
        "读取文案、菜单与功能开关。",
    ),
    (
        re.compile(r"入口模式与身份控件读应用交付|交付标题", re.I | re.S),
        "登录页：入口模式与身份控件读配置。",
    ),
    (
        re.compile(r"交付菜单挂了才出|从交付菜单抽出", re.I | re.S),
        "账户相关入口：菜单里配置了才显示。",
    ),
    (
        re.compile(r"能力与整页一致|形态跟市面客服", re.I | re.S),
        "门户右下角 AI 助手悬浮窗。",
    ),
)


# 未开对应能力时，注释里的异域话术也须抹（共享 Store 关岛后仍可能留选座/借阅注记）
_FOREIGN_COMMENT_RULES: tuple[tuple[frozenset[str], re.Pattern[str]], ...] = (
    (
        frozenset({"seat_select"}),
        re.compile(
            r"选座|购票须知|观演须知|观影须知|影院选座|占座释放|cinema\b|SeatStore",
            re.I,
        ),
    ),
    (
        frozenset({"slot_reserve"}),
        re.compile(r"预约须知|号源|挂号须知|SlotBook", re.I),
    ),
)


def _comment_is_factory_note(comment: str) -> bool:
    return bool(_FACTORY_NOTE_MARKERS.search(comment or ""))


def _comment_inner_text(block: str) -> str:
    s = (block or "").strip()
    if s.startswith("<!--") and s.endswith("-->"):
        return s[4:-3].strip()
    if s.startswith("/**") and s.endswith("*/"):
        body = s[3:-2]
    elif s.startswith("/*") and s.endswith("*/"):
        body = s[2:-2]
    elif s.startswith("//"):
        return s[2:].strip()
    else:
        return s
    lines: list[str] = []
    for line in body.splitlines():
        t = line.strip()
        if t.startswith("*"):
            t = t[1:].strip()
        lines.append(t)
    return "\n".join(x for x in lines if x).strip()


def _rebuild_comment(block: str, inner: str) -> str:
    """按原注释形态包一层学生腔正文。"""
    s = (block or "").strip()
    inner = (inner or "").strip()
    if s.startswith("<!--"):
        return f"<!-- {inner} -->"
    if s.startswith("//"):
        return f"// {inner}"
    if s.startswith("/**"):
        if "\n" in inner or len(inner) > 40:
            parts = [f" * {ln}" if ln else " *" for ln in inner.splitlines()]
            return "/**\n" + "\n".join(parts) + "\n */"
        return f"/** {inner} */"
    if s.startswith("/*"):
        return f"/* {inner} */"
    return inner


def _studentize_factory_comment(block: str) -> str | None:
    """工厂注记 → 学生腔注释；无合适改写则返回 None（整段删除）。"""
    inner = _comment_inner_text(block)
    if not inner:
        return None
    for pat, student in _STUDENT_COMMENT_REWRITES:
        if pat.search(inner):
            rebuilt = _rebuild_comment(block, student)
            if _comment_is_factory_note(rebuilt):
                return None
            return rebuilt
    # 通用：能力 xxx：后半句若已是业务话，剥掉能力 id 前缀
    m = re.match(
        r"能力\s+[a-z_][a-z0-9_]*\s*[：:]\s*(.+)$",
        inner,
        flags=re.I | re.S,
    )
    if m:
        rest = re.sub(r"\s+", " ", m.group(1)).strip()
        rest = re.sub(r"（[^）]*能力[^）]*）", "", rest).strip(" ；;")
        if rest and not _FACTORY_NOTE_MARKERS.search(rest):
            rebuilt = _rebuild_comment(block, rest)
            if not _comment_is_factory_note(rebuilt):
                return rebuilt
    return None


def _emit_comment_after_factory_scrub(block: str) -> str | None:
    """非工厂注记原样保留；工厂注记改写或删除。"""
    if not _comment_is_factory_note(block):
        return block
    return _studentize_factory_comment(block)


def scrub_factory_notes_from_source(text: str) -> str:
    """含工厂注记的 //、/* */、<!-- --> 改写成学生腔或删除；保留其余注释与全部代码。"""
    if not text:
        return text
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        # 字符串：原样拷贝，避免误伤 URL / 正则
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(text[i + 1])
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                i += 1
            continue

        # HTML 注释
        if ch == "<" and text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 3]
            kept = _emit_comment_after_factory_scrub(block)
            if kept:
                out.append(kept)
            i = end + 3
            continue

        # 块注释
        if ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 2]
            kept = _emit_comment_after_factory_scrub(block)
            if kept:
                out.append(kept)
            i = end + 2
            continue

        # 行注释
        if ch == "/" and nxt == "/":
            end = text.find("\n", i)
            if end < 0:
                block = text[i:]
                kept = _emit_comment_after_factory_scrub(block)
                if kept:
                    out.append(kept)
                break
            block = text[i:end]
            kept = _emit_comment_after_factory_scrub(block)
            if kept:
                out.append(kept)
            i = end
            continue

        out.append(ch)
        i += 1
    return "".join(out)


def _write_text_utf8_nobom(path: Path, text: str) -> None:
    """写盘 UTF-8 无 BOM；只读文件先放行（当面擦包常见）。"""
    import os
    import stat
    import tempfile

    data = text.encode("utf-8")
    try:
        if path.exists():
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _scrub_tree_factory_notes(root: Path, suffixes: set[str]) -> list[str]:
    """遍历目录抹/改写工厂注释；返回改写过的相对路径。"""
    if not root or not root.is_dir():
        return []
    skip_parts = {".vite", "node_modules", "dist", "target", ".git"}
    touched: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        if any(part in skip_parts for part in path.parts):
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if raw.startswith("\ufeff"):
            raw = raw.lstrip("\ufeff")
        new = scrub_factory_notes_from_source(raw)
        if new != raw:
            _write_text_utf8_nobom(path, new)
            try:
                touched.append(path.relative_to(root).as_posix())
            except ValueError:
                touched.append(path.name)
    return touched


def _frontend_root_note_files(workspace: Path) -> list[Path]:
    """frontend/src 之外仍进包、须抹注记的根级脚本（如 Vite 插件）。"""
    fe_root = Path(workspace) / "frontend"
    if not fe_root.is_dir():
        return []
    out: list[Path] = []
    for name in ("vue-script-setup-src.js",):
        p = fe_root / name
        if p.is_file():
            out.append(p)
    return out


def scrub_factory_notes_in_workspace(workspace: Path) -> list[str]:
    """抹学生包前端/Java 源码里的工厂注记注释；返回 ``fe:…`` / ``java:…`` 路径。

    bake 裁剪末尾会调；「工厂清洗文案」覆写基线 Vue 后也必须再调，
    否则骨架注释（开题/§3/软皮）会重新进包，p3lean 再红。
    """
    workspace = Path(workspace)
    touched: list[str] = []
    fe = _fe_src(workspace)
    if fe:
        for rel in _scrub_tree_factory_notes(fe, {".vue", ".js", ".css", ".ts"}):
            touched.append(f"fe:{rel}")
    for path in _frontend_root_note_files(workspace):
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if raw.startswith("\ufeff"):
            raw = raw.lstrip("\ufeff")
        new = scrub_factory_notes_from_source(raw)
        if new != raw:
            _write_text_utf8_nobom(path, new)
            touched.append(f"fe:{path.name}")
    java_root = _java_root(workspace)
    if java_root:
        for rel in _scrub_tree_factory_notes(java_root, {".java"}):
            touched.append(f"java:{rel}")
    return touched


def _pack_caps(spec: dict[str, Any] | None) -> set[str]:
    if not isinstance(spec, dict):
        return set()
    return {str(c).strip() for c in (spec.get("capabilities") or []) if str(c).strip()}


def _foreign_comment_patterns(spec: dict[str, Any] | None) -> list[re.Pattern[str]]:
    caps = _pack_caps(spec)
    out: list[re.Pattern[str]] = []
    for need, pat in _FOREIGN_COMMENT_RULES:
        if caps.isdisjoint(need):
            out.append(pat)
    # 非图书域：注释勿留馆员/借阅须知（ticket_flow 农产售后仍可有「单据」）
    domain = str((spec or {}).get("domain") or "").strip().upper()
    if domain and domain not in {"DOM-LIBRARY", "DOM-ARCHIVES"}:
        out.append(re.compile(r"馆员|图书借阅|借阅须知|还书逾期", re.I))
    return out


def _comment_is_foreign_note(comment: str, patterns: list[re.Pattern[str]]) -> bool:
    if not comment or not patterns:
        return False
    return any(p.search(comment) for p in patterns)


def scrub_foreign_domain_comments_from_source(
    text: str, patterns: list[re.Pattern[str]]
) -> str:
    """按能力删异域注释；逻辑同工厂注记抹除，谓词换成异域词。"""
    if not text or not patterns:
        return text

    def hit(block: str) -> bool:
        return _comment_is_foreign_note(block, patterns)

    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(text[i + 1])
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                i += 1
            continue
        if ch == "<" and text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 3]
            if not hit(block):
                out.append(block)
            i = end + 3
            continue
        if ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 2]
            if not hit(block):
                out.append(block)
            i = end + 2
            continue
        if ch == "/" and nxt == "/":
            end = text.find("\n", i)
            if end < 0:
                block = text[i:]
                if not hit(block):
                    out.append(block)
                break
            block = text[i:end]
            if not hit(block):
                out.append(block)
            i = end
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def scrub_foreign_domain_comments_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """未开选座等能力时，抹共享源码注释里的异域话术。"""
    patterns = _foreign_comment_patterns(spec)
    if not patterns:
        return []
    workspace = Path(workspace)
    touched: list[str] = []

    def walk(root: Path, suffixes: set[str], prefix: str) -> None:
        if not root or not root.is_dir():
            return
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            new = scrub_foreign_domain_comments_from_source(raw, patterns)
            if new != raw:
                path.write_text(new, encoding="utf-8")
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                touched.append(f"{prefix}:{rel}")

    walk(_fe_src(workspace), {".vue", ".js", ".css", ".ts"}, "fe")
    walk(_java_root(workspace), {".java"}, "java")
    return touched


def _pom_artifact_id(workspace: Path) -> str:
    pom = Path(workspace) / "backend" / "pom.xml"
    if not pom.is_file():
        return ""
    try:
        text = pom.read_text(encoding="utf-8")
    except OSError:
        return ""
    # 跳过 parent 的 artifactId，取项目自身（通常在 </parent> 后）
    parts = re.split(r"</parent>", text, maxsplit=1)
    chunk = parts[1] if len(parts) > 1 else text
    m = re.search(r"<artifactId>\s*([A-Za-z0-9._-]+)\s*</artifactId>", chunk)
    return (m.group(1) if m else "").strip()


def _pack_npm_name(workspace: Path, spec: dict[str, Any] | None = None) -> str:
    art = _pom_artifact_id(workspace)
    if art:
        if art.endswith("-app"):
            return art[: -len("-app")] + "-frontend"
        if art.endswith("-backend"):
            return art[: -len("-backend")] + "-frontend"
        return f"{art}-frontend"
    title = str((spec or {}).get("title") or "").strip()
    if title:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", title).strip("-").lower()
        if slug:
            return f"{slug[:32]}-frontend"
    return "student-frontend"


def _pack_ai_open_event(workspace: Path, spec: dict[str, Any] | None = None) -> str:
    art = _pom_artifact_id(workspace)
    stem = art[: -len("-app")] if art.endswith("-app") else (art or "app")
    stem = re.sub(r"[^a-zA-Z0-9-]+", "-", stem).strip("-").lower() or "app"
    return f"{stem}-open-ai-assistant"


def scrub_pack_branding(workspace: Path, spec: dict[str, Any] | None = None) -> list[str]:
    """抹骨架通用品牌：thesis-frontend、thesis-open-ai-assistant → 本题 artifact 名。"""
    workspace = Path(workspace)
    touched: list[str] = []
    npm = _pack_npm_name(workspace, spec)
    event = _pack_ai_open_event(workspace, spec)

    for rel in ("frontend/package.json", "frontend/package-lock.json"):
        path = workspace / rel
        if not path.is_file():
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        new = raw.replace('"name": "thesis-frontend"', f'"name": "{npm}"')
        if new != raw:
            path.write_text(new, encoding="utf-8")
            touched.append(rel)

    fe = _fe_src(workspace)
    if fe and fe.is_dir():
        for path in fe.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".ts"}:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            new = raw.replace("thesis-open-ai-assistant", event)
            if new != raw:
                path.write_text(new, encoding="utf-8")
                try:
                    touched.append("fe:" + path.relative_to(fe).as_posix())
                except ValueError:
                    touched.append(f"fe:{path.name}")
    return touched


def scrub_pack_hygiene(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """出包加严：工厂注记 + 异域注释 + 骨架品牌名 + JDK/Jakarta 全类名。"""
    from app.bake.pack_source_rewrite import scrub_java_fqcn_in_workspace

    touched = scrub_factory_notes_in_workspace(workspace)
    touched.extend(scrub_foreign_domain_comments_in_workspace(workspace, spec))
    touched.extend(scrub_pack_branding(workspace, spec))
    touched.extend(scrub_java_fqcn_in_workspace(workspace))
    return touched


def scan_foreign_domain_comment_leaks(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    patterns = _foreign_comment_patterns(spec)
    if not patterns:
        return []
    workspace = Path(workspace)
    hits: list[str] = []

    def walk(root: Path | None, suffixes: set[str], prefix: str) -> None:
        if not root or not root.is_dir():
            return
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if scrub_foreign_domain_comments_from_source(raw, patterns) != raw:
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                hits.append(f"{prefix}:{rel}")

    walk(_fe_src(workspace), {".vue", ".js", ".css", ".ts"}, "fe")
    walk(_java_root(workspace), {".java"}, "java")
    return sorted(set(hits))


def scan_pack_branding_leaks(workspace: Path) -> list[str]:
    """骨架通用品牌残留：npm 名 thesis-frontend、事件名 thesis-open-ai-assistant。

    不含 Java 包名 ``com.thesis``（基线交付身份，改包名另有通道）。
    """
    workspace = Path(workspace)
    hits: list[str] = []
    for rel in ("frontend/package.json", "frontend/package-lock.json"):
        path = workspace / rel
        if path.is_file():
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if '"name": "thesis-frontend"' in raw:
                hits.append(rel)
    fe = _fe_src(workspace)
    if fe and fe.is_dir():
        for path in fe.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".ts"}:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if "thesis-open-ai-assistant" in raw:
                try:
                    hits.append("fe:" + path.relative_to(fe).as_posix())
                except ValueError:
                    hits.append(f"fe:{path.name}")
    return sorted(set(hits))

def scan_factory_notes_leaks(workspace: Path) -> list[str]:
    """学生包源码注释里仍含工厂注记 → 路径列表（ZIP 最终确认用）。"""
    workspace = Path(workspace)
    hits: list[str] = []
    fe = _fe_src(workspace)
    java_root = _java_root(workspace)
    scans: list[tuple[str, Path, set[str]]] = []
    if fe and fe.is_dir():
        scans.append(("fe", fe, {".vue", ".js", ".css", ".ts"}))
    if java_root and java_root.is_dir():
        scans.append(("java", java_root, {".java"}))
    for prefix, root, suffixes in scans:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if scrub_factory_notes_from_source(raw) != raw:
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                hits.append(f"{prefix}:{rel}")
    for path in _frontend_root_note_files(workspace):
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            hits.append(f"fe:{path.name}")
    return sorted(set(hits))
