"""档案独立详情 ArchiveItemDetail：按能力主脸剪学生包页内死分支。

骨架保留全脸；出包后学生源码不得残留异域 CTA/须知话术。
主脸优先级与页面一致：order_lines > slot_reserve > ticket_flow > content。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

DETAIL_REL = "views/user/ArchiveItemDetail.vue"

Face = str  # order | slot | ticket | content

# 各脸「不得残留」：中文话术 + 标识符（主脸自身不进本集合）
_POISON: dict[Face, tuple[str, ...]] = {
    "order": (
        "立即借阅",
        "申请床位",
        "申请取件",
        "申请借用",
        "预约带看",
        "记录跟进",
        "立即报名",
        "提交意向",
        "申请办理",
        "借阅说明",
        "取件说明",
        "床位说明",
        "借用说明",
        "跟进说明",
        "报名说明",
        "意向说明",
        "办理说明",
        "选择时段",
        "预约说明",
        "阅读说明",
        "我的借阅",
        "我的预约",
        "我的报名",
        "床位安排",
        "slotOn",
        "ticketOn",
        "contentOn",
        "goSlots",
        "goTicketApply",
        "slotCtaLabel",
        "ticketApplyLabel",
        "borrowSurface",
        "applySurfaceOn",
        "interactSurfaceOn",
        "followSurfaceOn",
        "borrowSurfaceOn",
        "aid-content",
    ),
    "slot": (
        "立即借阅",
        "申请床位",
        "申请取件",
        "申请借用",
        "预约带看",
        "记录跟进",
        "立即报名",
        "提交意向",
        "申请办理",
        "借阅说明",
        "取件说明",
        "床位说明",
        "借用说明",
        "跟进说明",
        "报名说明",
        "意向说明",
        "办理说明",
        "购买须知",
        "我的订单",
        "加入购物车",
        "阅读说明",
        "我的借阅",
        "我的报名",
        "床位安排",
        "orderOn",
        "ticketOn",
        "contentOn",
        "buyNow",
        "goTicketApply",
        "ticketApplyLabel",
        "borrowSurface",
        "applySurfaceOn",
        "interactSurfaceOn",
        "followSurfaceOn",
        "borrowSurfaceOn",
        "upsertCart",
        "aid-qty",
        "aid-content",
    ),
    "ticket": (
        "选择时段",
        "预约说明",
        "我的预约",
        "购买须知",
        "我的订单",
        "加入购物车",
        "阅读说明",
        "orderOn",
        "slotOn",
        "contentOn",
        "buyNow",
        "goSlots",
        "slotCtaLabel",
        "upsertCart",
        "aid-qty",
        "aid-content",
    ),
    "content": (
        "立即借阅",
        "申请床位",
        "申请取件",
        "申请借用",
        "预约带看",
        "记录跟进",
        "立即报名",
        "提交意向",
        "申请办理",
        "借阅说明",
        "取件说明",
        "床位说明",
        "借用说明",
        "跟进说明",
        "报名说明",
        "意向说明",
        "办理说明",
        "选择时段",
        "预约说明",
        "购买须知",
        "我的订单",
        "加入购物车",
        "我的借阅",
        "我的预约",
        "我的报名",
        "床位安排",
        "orderOn",
        "slotOn",
        "ticketOn",
        "buyNow",
        "goSlots",
        "goTicketApply",
        "slotCtaLabel",
        "ticketApplyLabel",
        "borrowSurface",
        "applySurfaceOn",
        "interactSurfaceOn",
        "followSurfaceOn",
        "borrowSurfaceOn",
        "upsertCart",
        "aid-qty",
    ),
}

_KEEP: dict[Face, tuple[str, ...]] = {
    "order": ("orderOn", "buyNow", "购买须知", "aid-buybox"),
    "slot": ("slotOn", "goSlots", "slotCtaLabel", "预约说明"),
    "ticket": ("ticketOn", "goTicketApply", "ticketApplyLabel"),
    "content": ("contentOn", "阅读说明", "aid-content"),
}


def resolve_archive_detail_face(caps: set[str] | list[str] | None) -> Face:
    c = {str(x).strip() for x in (caps or []) if str(x).strip()}
    if "order_lines" in c:
        return "order"
    if "slot_reserve" in c:
        return "slot"
    if "ticket_flow" in c:
        return "ticket"
    return "content"


def forbidden_archive_detail_markers(face: Face) -> tuple[str, ...]:
    return _POISON.get(face, _POISON["content"])


def required_archive_detail_markers(face: Face) -> tuple[str, ...]:
    return _KEEP.get(face, _KEEP["content"])


# 订单脸未挂 seat_select 时不得残留选座死分支
_ORDER_NO_SEAT_POISON: tuple[str, ...] = (
    "seatOn",
    "goSeatMap",
    "seatShowFacts",
    "seatCtaLabel",
    "选座购票",
    "返回场次",
    "aid-perf",
)


def scan_archive_detail_face_leaks(
    text: str,
    face: Face,
    caps: set[str] | list[str] | None = None,
) -> list[str]:
    """返回仍残留在详情源码里的异域标记。"""
    if not text:
        return []
    hits: list[str] = []
    for m in forbidden_archive_detail_markers(face):
        if m in text:
            hits.append(m)
    c = {str(x).strip() for x in (caps or []) if str(x).strip()}
    if face == "order" and "seat_select" not in c:
        for m in _ORDER_NO_SEAT_POISON:
            if m in text and m not in hits:
                hits.append(m)
        # 剪 seatOn 后若仍 v-else-if="mallOrderOn" → Vite 编译红
        if 'v-else-if="mallOrderOn"' in text:
            hits.append("orphan_velse_mallOrderOn")
        if 'v-else-if="detailAttrLines.length"' in text:
            hits.append("orphan_velse_detailAttrLines")
    return hits


def _cut_el_button_by_pred(text: str, pred: str) -> str:
    """删掉带给定 v-if / v-else-if 谓词的 el-button 整块（含多行）。"""
    # self-closing unlikely; match opening tag through </el-button>
    pat = re.compile(
        rf"[ \t]*<el-button\b[^>]*(?:v-if|v-else-if)=\"{re.escape(pred)}\"[^>]*>[\s\S]*?</el-button>\s*",
        re.M,
    )
    return pat.sub("", text)


def _cut_div_vif(text: str, pred: str) -> str:
    pat = re.compile(
        rf"[ \t]*<div\b[^>]*v-if=\"{re.escape(pred)}\"[^>]*>[\s\S]*?</div>\s*",
        re.M,
    )
    return pat.sub("", text)


def _replace_between(text: str, start: str, end: str, repl: str) -> str:
    """替换 start 首次出现到 end 首次出现（不含 end）之间的内容。"""
    i = text.find(start)
    if i < 0:
        return text
    j = text.find(end, i + len(start))
    if j < 0:
        return text
    return text[:i] + repl + text[j:]


def _remove_const_block(text: str, name: str) -> str:
    """删除 `const name = ...` 到下一个顶层 const/function/watch/onMounted。"""
    m = re.search(rf"(?m)^const {re.escape(name)} = ", text)
    if not m:
        return text
    start = m.start()
    rest = text[m.end() :]
    # 找到下一个同级声明
    nxt = re.search(
        r"(?m)^(?:const |function |async function |watch\(|onMounted\()",
        rest,
    )
    if not nxt:
        return text[:start] + rest
    return text[:start] + rest[nxt.start() :]


def _remove_function(text: str, name: str) -> str:
    m = re.search(rf"(?m)^(?:async )?function {re.escape(name)}\s*\(", text)
    if not m:
        return text
    start = m.start()
    brace = text.find("{", m.end() - 1)
    if brace < 0:
        return text
    depth = 0
    i = brace
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                while end < len(text) and text[end] in "\r\n":
                    end += 1
                return text[:start] + text[end:]
        i += 1
    return text


def _scrub_api_imports(text: str, *, need_cart: bool) -> str:
    if need_cart:
        return text
    text = re.sub(
        r"import \{([^}]+)\} from '../../utils/apiCalls'",
        lambda m: "import {"
        + ",".join(
            p
            for p in (x.strip() for x in m.group(1).split(","))
            if p and p != "upsertCart"
        )
        + "} from '../../utils/apiCalls'",
        text,
        count=1,
    )
    # 清理可能的多余空格/空 import
    text = re.sub(
        r"import \{\s*\} from '../../utils/apiCalls'\s*\n",
        "",
        text,
    )
    return text


def _face_glue_order(*, keep_seat: bool) -> str:
    # 含选座：order_lines 叠 seat_select（影院/演艺）；无座包剃掉 seatOn 死分支
    if not keep_seat:
        return """const orderOn = computed(() => hasCap('order_lines'))
const mallOrderOn = computed(() => orderOn.value)
const favOn = computed(() => hasCap('favorites'))
const favoritesVerb = computed(() => labels.favoritesVerb || '收藏')
const favoritedVerb = computed(() => labels.favoritedVerb || '已收藏')
const favoritesCancelLabel = computed(() => labels.favoritesCancelLabel || '已取消收藏')
const reviewOn = computed(() => hasCap('order_review'))
const priceOn = computed(() => mallOrderOn.value || authorLooksLikePrice.value)
const introTab = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'sellerNote')
  const lab = String(f?.label || '').trim()
  return lab || '详细介绍'
})
const entityLabel = computed(() => {
  const names = Array.isArray(row.value?.categoryNames)
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : []
  const cat = String(row.value?.categoryName || '').trim() || names.join(' · ')
  if (cat) return cat
  const e = getSchema()?.entities?.archive
  return e?.label || labels.archiveItemLabel || ''
})
const priceLabel = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'author')
  return f?.label || '价格'
})
const showPriceLabel = computed(() => {
  if (mallOrderOn.value) return false
  const lab = String(priceLabel.value || '').trim()
  if (!lab) return false
  if (/单价|价格|售价/.test(lab) && lab.length <= 8) return false
  return true
})
const buyLabel = computed(() => labels.buyNowLabel || '加入购物车')
const backListLabel = computed(() => '返回目录')
const buyNoticeFallback = computed(
  () => labels.archiveBuyNotice || '下单后可在「我的订单」查看进度。',
)
const buyNoticeLive = ref('')
const buyNoticeText = computed(() => buyNoticeLive.value || buyNoticeFallback.value)
const noticeLive = ref('')
const buyNoticeTitle = computed(() => labels.shopBuyNoticeTab || '购买须知')
const noticeTab = computed(() => labels.shopBuyNoticeTab || '购买须知')
const noticeFallback = computed(
  () => labels.archiveBuyNotice || '下单后可在「我的订单」查看进度。',
)
const noticeText = computed(() => {
  if (mallOrderOn.value) {
    const raw = String(row.value?.buyNotice || row.value?.buy_notice || '').trim()
    return raw || noticeFallback.value
  }
  return noticeLive.value || noticeFallback.value
})

"""
    return """const seatOn = computed(() => hasCap('seat_select') || hasTrait('seatSelect'))
const cinemaSkin = computed(() => {
  const s = getSchema() || {}
  return String(s.cinemaSkin || labels.cinemaSkin || 'cinema').trim() || 'cinema'
})
const isPerformance = computed(() => cinemaSkin.value === 'performance')
const orderOn = computed(() => hasCap('order_lines'))
const mallOrderOn = computed(() => orderOn.value && !seatOn.value)
const favOn = computed(() => hasCap('favorites'))
const favoritesVerb = computed(() => labels.favoritesVerb || '收藏')
const favoritedVerb = computed(() => labels.favoritedVerb || '已收藏')
const favoritesCancelLabel = computed(() => labels.favoritesCancelLabel || '已取消收藏')
const reviewOn = computed(() => hasCap('order_review'))
const priceOn = computed(() => mallOrderOn.value || seatOn.value || authorLooksLikePrice.value)
const introTab = computed(() => {
  if (seatOn.value && isPerformance.value) return '项目详情'
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'sellerNote')
  const lab = String(f?.label || '').trim()
  return lab || '详细介绍'
})
const entityLabel = computed(() => {
  const names = Array.isArray(row.value?.categoryNames)
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : []
  const cat = String(row.value?.categoryName || '').trim() || names.join(' · ')
  if (cat) return cat
  const e = getSchema()?.entities?.archive
  return e?.label || labels.archiveItemLabel || ''
})
const priceLabel = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'author')
  return f?.label || '价格'
})
const showPriceLabel = computed(() => {
  if (mallOrderOn.value || seatOn.value) return false
  const lab = String(priceLabel.value || '').trim()
  if (!lab) return false
  if (/单价|价格|售价/.test(lab) && lab.length <= 8) return false
  return true
})
const buyLabel = computed(() => labels.buyNowLabel || '加入购物车')
const seatCtaLabel = computed(() => labels.seatMapCta || labels.seatCtaLabel || '选座购票')
const backListLabel = computed(() => {
  if (seatOn.value) return labels.seatShowsBackLabel || '返回场次'
  return '返回目录'
})
const buyNoticeFallback = computed(
  () =>
    labels.cinemaBuyNoticeBody
    || '进入座位图点选空闲座位后确认购票；开场后该场次不再售票。选座确认后生成订单并占座，可在「我的订单」查看。',
)
const buyNoticeLive = ref('')
const buyNoticeText = computed(() => buyNoticeLive.value || buyNoticeFallback.value)
const noticeLive = ref('')
const buyNoticeTitle = computed(() => labels.cinemaBuyNoticeTitle || '购票须知')
const noticeTab = computed(() => {
  if (seatOn.value) return labels.cinemaNoticeLabel || '购票须知'
  return labels.shopBuyNoticeTab || '购买须知'
})
const noticeFallback = computed(
  () =>
    labels.archiveBuyNotice
    || (seatOn.value
      ? (labels.cinemaNoticeBody || '选座购票后可在「我的订单」查看取票进度。')
      : '下单后可在「我的订单」查看进度。'),
)
const noticeText = computed(() => {
  if (mallOrderOn.value) {
    const raw = String(row.value?.buyNotice || row.value?.buy_notice || '').trim()
    return raw || noticeFallback.value
  }
  return noticeLive.value || noticeFallback.value
})

"""


def _face_glue_slot() -> str:
    return """const slotOn = computed(() => hasCap('slot_reserve'))
const favOn = computed(() => hasCap('favorites'))
const favoritesVerb = computed(() => labels.favoritesVerb || '收藏')
const favoritedVerb = computed(() => labels.favoritedVerb || '已收藏')
const favoritesCancelLabel = computed(() => labels.favoritesCancelLabel || '已取消收藏')
const reviewOn = computed(() => hasCap('order_review'))
const priceOn = computed(() => authorLooksLikePrice.value)
const introTab = computed(() => '详细介绍')
const slotCtaLabel = computed(() => {
  const verb = getSchema()?.entities?.reservation?.verbs?.apply || '预约'
  return labels.slotBookLabel || `选择时段${verb}`
})
const entityLabel = computed(() => {
  const names = Array.isArray(row.value?.categoryNames)
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : []
  const cat = String(row.value?.categoryName || '').trim() || names.join(' · ')
  if (cat) return cat
  const e = getSchema()?.entities?.archive
  return e?.label || labels.archiveItemLabel || ''
})
const priceLabel = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'author')
  return f?.label || '价格'
})
const showPriceLabel = computed(() => {
  const lab = String(priceLabel.value || '').trim()
  if (!lab) return false
  if (/单价|价格|售价/.test(lab) && lab.length <= 8) return false
  return true
})
const noticeTab = computed(() => '预约说明')
const noticeText = computed(
  () =>
    labels.archiveBuyNotice
    || '选定时段后可在「我的预约」查看进度；约满时段不可再约。',
)

"""


def _face_glue_ticket() -> str:
    return """const ticketOn = computed(() => hasCap('ticket_flow'))
const applySurfaceOn = computed(() => !!String(APP_DELIVERED?.applySurfaceStyle || '').trim())
const interactSurfaceOn = computed(() => !!String(APP_DELIVERED?.interactSurfaceStyle || '').trim())
const followSurfaceOn = computed(() => !!String(APP_DELIVERED?.followSurfaceStyle || '').trim())
const borrowSurfaceOn = computed(() => !!String(APP_DELIVERED?.borrowSurfaceStyle || '').trim())
const borrowSurface = computed(() => String(APP_DELIVERED?.borrowSurfaceStyle || '').trim())
const favOn = computed(() => hasCap('favorites'))
const favoritesVerb = computed(() => labels.favoritesVerb || '收藏')
const favoritedVerb = computed(() => labels.favoritedVerb || '已收藏')
const favoritesCancelLabel = computed(() => labels.favoritesCancelLabel || '已取消收藏')
const reviewOn = computed(() => hasCap('order_review'))
const priceOn = computed(() => authorLooksLikePrice.value)
const introTab = computed(() => '详细介绍')
const ticketApplyLabel = computed(() => {
  if (borrowSurfaceOn.value) {
    if (borrowSurface.value === 'bookshelf') {
      return labels.applyLabel || labels.ticketApplyLabel || '立即借阅'
    }
    if (borrowSurface.value === 'bedblocks') {
      return labels.applyLabel || labels.ticketApplyLabel || '申请床位'
    }
    if (borrowSurface.value === 'parcelshelf') {
      return labels.applyLabel || labels.ticketApplyLabel || '申请取件'
    }
    return labels.applyLabel || labels.ticketApplyLabel || '申请借用'
  }
  if (followSurfaceOn.value) {
    if (String(APP_DELIVERED?.followSurfaceStyle || '') === 'listing') {
      return labels.applyLabel || '预约带看'
    }
    return labels.applyLabel || '记录跟进'
  }
  if (applySurfaceOn.value) {
    return labels.applyLabel || labels.ticketApplyLabel || '立即报名'
  }
  if (interactSurfaceOn.value) {
    return labels.applyLabel || labels.ticketApplyLabel || '提交意向'
  }
  return labels.ticketApplyLabel || labels.applyLabel || '申请办理'
})
const entityLabel = computed(() => {
  const names = Array.isArray(row.value?.categoryNames)
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : []
  const cat = String(row.value?.categoryName || '').trim() || names.join(' · ')
  if (cat) return cat
  const e = getSchema()?.entities?.archive
  return e?.label || labels.archiveItemLabel || ''
})
const priceLabel = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'author')
  return f?.label || '价格'
})
const showPriceLabel = computed(() => {
  const lab = String(priceLabel.value || '').trim()
  if (!lab) return false
  if (/单价|价格|售价/.test(lab) && lab.length <= 8) return false
  return true
})
const noticeTab = computed(() => {
  if (borrowSurfaceOn.value) {
    if (borrowSurface.value === 'bookshelf') return '借阅说明'
    if (borrowSurface.value === 'parcelshelf') return '取件说明'
    if (borrowSurface.value === 'bedblocks') return '床位说明'
    return '借用说明'
  }
  if (followSurfaceOn.value) return '跟进说明'
  if (applySurfaceOn.value) return '报名说明'
  if (interactSurfaceOn.value) return '意向说明'
  return '办理说明'
})
const noticeText = computed(
  () =>
    labels.archiveBuyNotice
    || (borrowSurfaceOn.value
      ? (borrowSurface.value === 'bookshelf'
        ? '提交后可在「我的借阅」查看进度与应还日期。'
        : borrowSurface.value === 'parcelshelf'
          ? '提交后可在「我的单据」查看取件进度。'
          : borrowSurface.value === 'bedblocks'
            ? '提交后可在「我的申请」查看床位安排。'
            : '提交后可在「我的借用」查看进度与归还说明。')
      : followSurfaceOn.value
        ? '可在本页查看跟进说明并提交下一步。'
        : applySurfaceOn.value
          ? '提交后可在「我的报名」查看进度；名额满时可能无法再报。'
          : interactSurfaceOn.value
            ? '提交后可在「我的记录」查看意向进度。'
            : ticketOn.value
              ? '提交申请后可在「我的单据」查看进度与续办说明。'
              : '请按页面说明了解办理要求。'),
)

"""


def _face_glue_content() -> str:
    return """const contentOn = computed(() => {
  const s = String(APP_DELIVERED?.contentSurfaceStyle || '').trim()
  return !!s || hasCap('content')
})
const favOn = computed(() => hasCap('favorites'))
const favoritesVerb = computed(() => labels.favoritesVerb || '收藏')
const favoritedVerb = computed(() => labels.favoritedVerb || '已收藏')
const favoritesCancelLabel = computed(() => labels.favoritesCancelLabel || '已取消收藏')
const reviewOn = computed(() => hasCap('order_review'))
const priceOn = computed(() => authorLooksLikePrice.value)
const introTab = computed(() => (contentOn.value ? '正文' : '详细介绍'))
const entityLabel = computed(() => {
  const names = Array.isArray(row.value?.categoryNames)
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : []
  const cat = String(row.value?.categoryName || '').trim() || names.join(' · ')
  if (cat) return cat
  const e = getSchema()?.entities?.archive
  return e?.label || labels.archiveItemLabel || ''
})
const priceLabel = computed(() => {
  const f = (archiveCopy().fields || []).find((x) => x?.key === 'author')
  return f?.label || '价格'
})
const showPriceLabel = computed(() => {
  const lab = String(priceLabel.value || '').trim()
  if (!lab) return false
  if (/单价|价格|售价/.test(lab) && lab.length <= 8) return false
  return true
})
const noticeTab = computed(() => '阅读说明')
const noticeText = computed(
  () =>
    labels.archiveBuyNotice
    || '可在本页阅读正文；收藏与足迹在个人中心查看。',
)

"""


def _meta_line_order_or_trade() -> str:
    return """const metaLine = computed(() => {
  if (!row.value) return ''
  if (typeof seatOn !== 'undefined' && seatOn.value) return ''
  const bits = []
  const stock = Number(row.value.stock)
  if (Number.isFinite(stock)) bits.push(`库存 ${stock}`)
  const sales = Number(row.value.salesCount ?? row.value.soldCount ?? row.value.sales)
  if (Number.isFinite(sales) && sales > 0) bits.push(`累计销量 ${sales}`)
  const cat = row.value.categoryName || (row.value.categoryNames || []).join(' · ')
  if (cat) bits.push(cat)
  return bits.join(' · ')
})
"""


def _meta_line_content() -> str:
    return """const metaLine = computed(() => {
  if (!row.value) return ''
  const bits = []
  const author = String(row.value.author || '').trim()
  if (author && !/^\\d+(\\.\\d+)?$/.test(author)) bits.push(author)
  const views = Number(row.value.viewCount)
  if (Number.isFinite(views) && views > 0) bits.push(`阅读 ${views}`)
  const cat = row.value.categoryName || (row.value.categoryNames || []).join(' · ')
  if (cat) bits.push(cat)
  return bits.join(' · ')
})
"""


def _detail_attrs(face: Face) -> str:
    guard = "if (!row.value) return []" if face == "content" else "if (!row.value) return []"
    # content face: still skip attrs when reading body-first; keep empty list for content
    if face == "content":
        return """const detailAttrLines = computed(() => {
  return []
})
"""
    return f"""const detailAttrLines = computed(() => {{
  {guard}
  const skip = new Set([
    'title', 'author', 'isbn', 'category', 'categoryIds', 'stock', 'coverUrl',
    'sellerNote', 'buyNotice', 'promoPrice', 'promoStart', 'promoEnd',
  ])
  const names = Array.isArray(row.value.categoryNames) && row.value.categoryNames.length
    ? row.value.categoryNames.map((x) => String(x || '').trim()).filter(Boolean)
    : (String(row.value.categoryName || '').trim() ? [String(row.value.categoryName).trim()] : [])
  const fields = archiveCopy().fields || []
  const lines = []
  for (const f of fields) {{
    if (!f?.key || skip.has(f.key)) continue
    if (f.type === 'hidden' || f.type === 'richtext') continue
    if (!shouldShowDetailAttr(row.value, f.key, names)) continue
    const text = formatArchiveScalar(f, row.value[f.key], '')
    if (!text || text === '—') continue
    lines.push({{ key: f.key, label: f.label || f.key, text }})
  }}
  return lines.slice(0, 8)
}})
"""


def _intro_html(face: Face) -> str:
    if face == "content":
        empty = "暂无正文"
    else:
        empty = "暂无详细介绍"
    # 商城脸空态与基线一致：优先 schema sellerNote.label（农产「简介」等）
    if face != "content":
        return """const introHtml = computed(() => {
  const raw = String(row.value?.sellerNote || row.value?.content || '').trim()
  if (!raw) {
    const f = (archiveCopy().fields || []).find((x) => x?.key === 'sellerNote')
    const lab = String(f?.label || '').trim() || '详细介绍'
    return `<p>暂无${lab}</p>`
  }
  if (/<[a-z][\\s\\S]*>/i.test(raw)) return raw
  return `<p>${raw.replace(/</g, '&lt;')}</p>`
})
"""
    return f"""const introHtml = computed(() => {{
  const raw = String(row.value?.sellerNote || row.value?.content || '').trim()
  if (!raw) return '<p>{empty}</p>'
  if (/<[a-z][\\s\\S]*>/i.test(raw)) return raw
  return `<p>${{raw.replace(/</g, '&lt;')}}</p>`
}})
"""


def _scrub_aid_root_class(text: str, face: Face, *, keep_seat: bool) -> str:
    """根节点 class：去掉 contentOn/aid-content 动态绑定（含演艺 aid-perf 变体）。"""
    if face == "content":
        repl = '<div class="aid aid-content" v-loading="loading">'
    else:
        # 仅订单+选座保留 aid-perf；商城无座与其它脸静态 aid
        keep_perf = face == "order" and keep_seat
        repl = (
            '<div class="aid" :class="{ \'aid-perf\': seatOn && isPerformance }" '
            'v-loading="loading">'
            if keep_perf
            else '<div class="aid" v-loading="loading">'
        )
    # 多行 / 单行旧绑定
    text = re.sub(
        r'<div\s+class="aid"\s+:class="\{[^}]*contentOn[^}]*\}"\s+v-loading="loading"\s*>',
        repl,
        text,
        count=1,
        flags=re.S,
    )
    # 已是 aid-perf 绑定、无座订单 → 压成静态
    if face == "order" and not keep_seat:
        text = re.sub(
            r'<div\s+class="aid"\s+:class="\{[^}]*aid-perf[^}]*\}"\s+v-loading="loading"\s*>',
            '<div class="aid" v-loading="loading">',
            text,
            count=1,
            flags=re.S,
        )
    # 残片：任何仍挂 contentOn 的 :class 片段
    text = re.sub(r"'aid-content'\s*:\s*contentOn\s*,?\s*", "", text)
    text = re.sub(r'\s*:class="\{\s*\}"', "", text)
    return text


def _scrub_template(text: str, face: Face, *, keep_seat: bool) -> str:
    text = _scrub_aid_root_class(text, face, keep_seat=keep_seat)

    # 购票须知 tab（仅选座演艺）；非「订单+选座」裁掉
    if not (face == "order" and keep_seat):
        text = re.sub(
            r"[ \t]*<button\b[^>]*v-if=\"seatOn && isPerformance\"[^>]*>[\s\S]*?</button>\s*",
            "",
            text,
            count=1,
        )

    if face == "order":
        text = _cut_el_button_by_pred(text, "slotOn")
        text = _cut_el_button_by_pred(text, "ticketOn")
        if keep_seat:
            # 保留 seatOn / mallOrderOn
            pass
        else:
            text = _cut_el_button_by_pred(text, "seatOn")
            text = re.sub(
                r'[ \t]*<span v-if="seatOn && isPerformance"[^>]*>[\s\S]*?</span>\s*',
                "",
                text,
            )
            text = re.sub(
                r'[ \t]*<ul v-if="seatShowFacts\.length"[\s\S]*?</ul>\s*',
                "",
                text,
                count=1,
            )
            # 链头 seatOn 已删：其后 v-else-if 须升成 v-if，否则 Vite「无 adjacent v-if」
            text = text.replace('v-else-if="mallOrderOn"', 'v-if="mallOrderOn"')
            text = text.replace(
                'v-else-if="detailAttrLines.length"', 'v-if="detailAttrLines.length"'
            )
    elif face == "slot":
        text = _cut_div_vif(text, "mallOrderOn")
        text = _cut_div_vif(text, "orderOn")
        text = _cut_el_button_by_pred(text, "seatOn")
        text = _cut_el_button_by_pred(text, "mallOrderOn")
        text = _cut_el_button_by_pred(text, "orderOn")
        text = _cut_el_button_by_pred(text, "ticketOn")
        text = text.replace('v-else-if="slotOn"', 'v-if="slotOn"')
        text = text.replace(
            'v-else-if="detailAttrLines.length"', 'v-if="detailAttrLines.length"'
        )
    elif face == "ticket":
        text = _cut_div_vif(text, "mallOrderOn")
        text = _cut_div_vif(text, "orderOn")
        text = _cut_el_button_by_pred(text, "seatOn")
        text = _cut_el_button_by_pred(text, "mallOrderOn")
        text = _cut_el_button_by_pred(text, "orderOn")
        text = _cut_el_button_by_pred(text, "slotOn")
        text = text.replace('v-else-if="ticketOn"', 'v-if="ticketOn"')
        text = text.replace(
            'v-else-if="detailAttrLines.length"', 'v-if="detailAttrLines.length"'
        )
    else:  # content
        text = _cut_div_vif(text, "mallOrderOn")
        text = _cut_div_vif(text, "orderOn")
        text = _cut_el_button_by_pred(text, "seatOn")
        text = _cut_el_button_by_pred(text, "mallOrderOn")
        text = _cut_el_button_by_pred(text, "orderOn")
        text = _cut_el_button_by_pred(text, "slotOn")
        text = _cut_el_button_by_pred(text, "ticketOn")
        text = text.replace(
            'v-else-if="detailAttrLines.length"', 'v-if="detailAttrLines.length"'
        )
    return text


def _scrub_style(text: str, face: Face, *, keep_seat: bool) -> str:
    if face != "content":
        text = re.sub(
            r"/\* 内容阅读脸：[\s\S]*?\.aid-content \.aid-rich \{[\s\S]*?\}\n",
            "",
            text,
            count=1,
        )
        # 无注释头时仍清掉 .aid-content 规则块，避免 p3lean 扫到 aid-content
        text = re.sub(
            r"\.aid-content[^{]*\{[^}]*\}\s*",
            "",
            text,
        )
    if face != "order":
        text = re.sub(
            r"\.aid-qty \{[\s\S]*?\.aid-qty span \{[\s\S]*?\}\n",
            "",
            text,
            count=1,
        )
        text = re.sub(r"\.aid-qty[^{]*\{[^}]*\}\s*", "", text)
    if not keep_seat:
        # 演艺头图皮：无座包不得留 .aid-perf
        text = re.sub(r"\.aid-perf\b[^{]*\{[^}]*\}\s*", "", text)
    return text


def _strip_seat_dead_refs(text: str) -> str:
    """无 seat_select：抹 lead/goList/loadNoticeBodies 里仍挂的 seatOn。"""
    text = re.sub(
        r"[ \t]*// 选座详情：[^\n]*\n[ \t]*if \(seatOn\.value\) return ''\n",
        "",
        text,
    )
    text = re.sub(
        r"[ \t]*// 选座：[^\n]*\n[ \t]*if \(seatOn\.value\) return ''\n",
        "",
        text,
    )
    # 半剪残留：注释已无、仍剩 if (seatOn.value) return ''
    text = re.sub(r"[ \t]*if \(seatOn\.value\) return ''\n", "", text)
    text = re.sub(
        r"function goList\(\) \{\n"
        r"  if \(seatOn\.value\) \{\n"
        r"[\s\S]*?return\n"
        r"  \}\n"
        r"  router\.push\('/archive'\)\n"
        r"\}",
        "function goList() {\n  router.push('/archive')\n}",
        text,
        count=1,
    )
    # 只 stub loadNoticeBodies；其后可能紧跟 syncFavored，禁吞到 load()
    text = re.sub(
        r"async function loadNoticeBodies\(\) \{[\s\S]*?\n\}\n"
        r"(?=\nasync function (?:syncFavored|load)\()",
        "async function loadNoticeBodies() {\n"
        "  buyNoticeLive.value = ''\n"
        "  noticeLive.value = ''\n"
        "}\n",
        text,
        count=1,
    )
    # 兜底：无座包源码不得再出现 seatOn 标识符（含半剪包）
    if "seatOn" in text:
        text = "\n".join(ln for ln in text.splitlines() if "seatOn" not in ln)
        text = text + ("\n" if text and not text.endswith("\n") else "")
    return text


def _script_glue_start(text: str) -> str:
    """胶起点：优先含选座块，否则自 orderOn。"""
    for marker in (
        "/** 选座购票",
        "const seatOn = computed",
        "const orderOn = computed",
    ):
        if marker in text:
            return marker
    return "const orderOn = computed"


def _scrub_script(text: str, face: Face, *, keep_seat: bool) -> str:
    if face == "order":
        glue = _face_glue_order(keep_seat=keep_seat)
    else:
        glue = {
            "slot": _face_glue_slot,
            "ticket": _face_glue_ticket,
            "content": _face_glue_content,
        }[face]()

    # 替换从选座/orderOn 到 noticeText 结束（下一个 const authorLooksLikePrice）
    text = _replace_between(
        text,
        _script_glue_start(text),
        "const authorLooksLikePrice = computed",
        glue,
    )

    # metaLine
    meta = _meta_line_content() if face == "content" else _meta_line_order_or_trade()
    text = _replace_between(
        text,
        "const metaLine = computed",
        "const detailAttrLines = computed",
        meta,
    )
    # 若工厂注释挡在 detailAttrLines 前
    text = re.sub(
        r"/\*\* 详情属性：[\s\S]*?\*/\s*(?=const detailAttrLines)",
        "",
        text,
        count=1,
    )

    detail_end = (
        "const seatShowFacts = computed"
        if "const seatShowFacts = computed" in text
        else "const introHtml = computed"
    )
    text = _replace_between(
        text,
        "const detailAttrLines = computed",
        detail_end,
        _detail_attrs(face),
    )
    if face != "order" or not keep_seat:
        text = _remove_const_block(text, "seatShowFacts")
        text = _remove_function(text, "goSeatMap")
        text = re.sub(
            r'[ \t]*<ul v-if="seatShowFacts\.length"[\s\S]*?</ul>\s*',
            "",
            text,
            count=1,
        )
        text = re.sub(
            r'[ \t]*<span v-if="seatOn && isPerformance"[^>]*>[\s\S]*?</span>\s*',
            "",
            text,
        )
    text = _replace_between(
        text,
        "const introHtml = computed",
        "function stripHtml",
        _intro_html(face),
    )

    if face != "ticket":
        text = _remove_function(text, "goTicketApply")
    if face != "slot":
        text = _remove_function(text, "goSlots")
    if face != "order":
        text = _remove_function(text, "buyNow")
        text = _remove_function(text, "goSeatMap")
    elif not keep_seat:
        text = _remove_function(text, "goSeatMap")

    text = _scrub_api_imports(text, need_cart=(face == "order"))

    # content 脸不用 price 强依赖 order；保留 authorLooksLikePrice
    # ticket 脸仍用 APP_DELIVERED；其它脸若未引用可保留 import（无害）

    if face != "ticket":
        # 非 ticket 可不留 APP_DELIVERED，除非 content 还要用 contentSurfaceStyle
        if face == "content":
            pass
        else:
            text = re.sub(
                r"import \{ APP_DELIVERED \} from '../../appDelivered\.js'\s*\n",
                "",
                text,
                count=1,
            )

    if face == "content":
        # shouldShowDetailAttr 若 detailAttrLines 恒空仍可能被 tree；保留 import 无害
        # 去掉未用 shouldShowDetailAttr / formatArchiveScalar? detail empty 仍可能用 format in price
        pass

    if not keep_seat:
        text = _strip_seat_dead_refs(text)

    return text


def scrub_archive_item_detail_vue(
    text: str,
    face: Face,
    caps: set[str] | list[str] | None = None,
) -> str:
    """把全脸详情页改写成单一主脸；幂等。"""
    if not text or "aid-buybox" not in text:
        return text
    c = {str(x).strip() for x in (caps or []) if str(x).strip()}
    keep_seat = face == "order" and "seat_select" in c
    # 已剪过：根节点无 contentOn 绑定且缺异域 glue 时仍再跑一遍安全
    text = _scrub_template(text, face, keep_seat=keep_seat)
    text = _scrub_script(text, face, keep_seat=keep_seat)
    text = _scrub_style(text, face, keep_seat=keep_seat)
    # 压缩多余空行
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _baseline_archive_item_detail() -> Path | None:
    """仓库骨架全脸详情；精简包若已瘦成旧稿，须从此重剪。"""
    here = Path(__file__).resolve()
    # backend/app/bake → repo root
    root = here.parents[3]
    p = root / "skeletons" / "baseline" / "frontend" / "src" / "views" / "user" / "ArchiveItemDetail.vue"
    return p if p.is_file() else None


def prune_archive_item_detail_in_fe(
    fe_src: Path, caps: set[str] | list[str] | None
) -> str | None:
    """剪 frontend/src 下详情页；成功返回相对 fe 路径，否则 None。

    以基线全脸为底再按主脸剪，避免学生包里残留「半截旧详情」被 scrub 幂等跳过。
    """
    if not fe_src or not Path(fe_src).is_dir():
        return None
    path = Path(fe_src) / "views" / "user" / "ArchiveItemDetail.vue"
    if not path.is_file():
        return None
    face = resolve_archive_detail_face(caps)
    base = _baseline_archive_item_detail()
    raw_pack = path.read_text(encoding="utf-8")
    # 缺 buybox / 明显短于基线 → 当旧稿，强制从基线重剪
    raw = raw_pack
    if base is not None:
        base_text = base.read_text(encoding="utf-8")
        if "aid-buybox" not in raw_pack or len(raw_pack) < int(len(base_text) * 0.55):
            raw = base_text
    new = scrub_archive_item_detail_vue(raw, face, caps)
    if new != raw_pack:
        path.write_text(new, encoding="utf-8", newline="\n")
        return DETAIL_REL
    # 已是目标脸或无可写变更时：仍回报路径便于统计；泄漏由 scan 把关
    if scan_archive_detail_face_leaks(new, face, caps):
        path.write_text(new, encoding="utf-8", newline="\n")
    return DETAIL_REL if path.is_file() else None



def scan_archive_detail_leaks_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """p3lean：详情页异域残留 → 路径:标记。"""
    ws = Path(workspace)
    fe = ws / "frontend" / "src"
    path = fe / "views" / "user" / "ArchiveItemDetail.vue"
    if not path.is_file():
        return []
    caps: set[str] = set()
    if isinstance(spec, dict):
        raw = spec.get("capabilities")
        if isinstance(raw, list):
            caps = {str(x).strip() for x in raw if str(x).strip()}
        else:
            sch = spec.get("schema") if isinstance(spec.get("schema"), dict) else {}
            raw2 = sch.get("capabilities") if isinstance(sch.get("capabilities"), list) else []
            caps = {str(x).strip() for x in raw2 if str(x).strip()}
    face = resolve_archive_detail_face(caps)
    text = path.read_text(encoding="utf-8")
    return [
        f"{DETAIL_REL}:{m}"
        for m in scan_archive_detail_face_leaks(text, face, caps)
    ]
