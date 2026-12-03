/** 运营端共享：状态文案、默认 Tab、catalog 缓存、面包屑、debounce —— 避免各页各写一份 */

import { h, ref } from 'vue'
import { api } from './api'
import { DELIVERY_MARK_LABEL, STATUS_FACE } from './statusFace.js'

export { DELIVERY_MARK_LABEL, STATUS_FACE } from './statusFace.js'

/** 详情页面包屑标题（App.vue 读取） */
export const detailCrumb = ref('')

/**
 * 状态徽章统一用 `.pill`（页头 / panel-hd / 表格单元格同一套）。
 * `tag` 仅作 Naive 兼容映射，新代码请用 pill。
 */
export const PROJECT_STATUS = {
  needs_confirm: { label: STATUS_FACE.needs_confirm.full, pill: 'pill-amber', tag: 'warning' },
  ready: { label: STATUS_FACE.ready.full, pill: 'pill-teal', tag: 'info' },
  generating: { label: STATUS_FACE.generating.full, pill: 'pill-teal', tag: 'info' },
  generated: { label: STATUS_FACE.generated.full, pill: 'pill-teal', tag: 'info' },
  failed: { label: STATUS_FACE.failed.full, pill: 'pill-red', tag: 'error' },
  // running = 预览已拉起；文案与 generated 同族，「运行中」只出现在「运行」列
  running: { label: STATUS_FACE.running.full, pill: 'pill-teal', tag: 'info' },
  archived: { label: STATUS_FACE.archived.full, pill: 'pill-neutral', tag: 'default' },
}

/** 表格 render 用：`h('span', { class: ['pill', …] }, label)` */
export function statusPillNode(label, pillClass = 'pill-neutral') {
  return h('span', { class: ['pill', pillClass] }, label || '—')
}

/**
 * 可点 stats / filter-pill 的选中态。
 * 「全部」是默认清单，进门不高亮；只有收窄筛才点亮（避免莓果强调色整格红）。
 */
export function filterChipOn(current, id, allId = 'all') {
  return current === id && id !== allId
}

/**
 * 人工履约标记文案（内部值 ready / delivered 不变）。
 * ready = 已审待发；delivered = 已发出。勿与机器「可下载」混称。
 * 词表真源：statusFace.js
 */
export function deliveryMarkLabel(mark) {
  const m = String(mark || 'none')
  return DELIVERY_MARK_LABEL[m] || DELIVERY_MARK_LABEL.none
}

/**
 * 是否可下载 ZIP：与后端 delivery_block_reason 同源。
 * 优先看 download_blocked_reason（列表/详情均下发）；缺省时回退 zip_ready。
 */
export function projectIsDownloadable(row) {
  if (!row) return false
  if ('download_blocked_reason' in row) {
    return !row.download_blocked_reason
  }
  return !!row.zip_ready
}

/**
 * 机器质检（zipReady）与人工履约（deliveryMark）分层；
 * blockedReason / reviewStatus 用于复审工位细分（列表仅有 reason，详情可带 review）。
 * short=true → 开工台 / 筛选项短标；默认长标给列表与详情页头。
 */
export function projectStatusLabel(status, opts = {}) {
  return projectStatusFace(status, opts, { short: false })
}

/** 开工台待办标、筛选项：与 projectStatusLabel 同分支，只换短脸。 */
export function projectStatusShort(status, opts = {}) {
  return projectStatusFace(status, opts, { short: true })
}

export function projectStatusFace(status, opts = {}, { short = false } = {}) {
  const zipReady = opts.zipReady
  const mark = String(opts.deliveryMark || 'none')
  const reason = String(opts.blockedReason || '')
  const reviewStatus = String(opts.reviewStatus || '')
  const pick = (key) => {
    const face = STATUS_FACE[key]
    if (!face) return short ? key : key
    return short ? face.short : face.full
  }
  if (status === 'generated' || status === 'running') {
    if (mark === 'delivered' || mark === 'ready') return deliveryMarkLabel(mark)
    if (zipReady === false) {
      if (reason.includes('合卷') || reason.includes('重打包')) return pick('repack')
      if (reason.includes('复审偏差') || reason.includes('待结案')) return pick('review_settle')
      if (reason.includes('回退')) return pick('review_revert')
      if (
        reason.includes('质量检查')
        || reason.includes('质检')
        || reason.includes('门禁')
      ) {
        return pick('gate_blocked')
      }
      return pick('zip_blocked')
    }
    if (reviewStatus === 'active') return pick('review_active')
    if (zipReady === true) {
      // 可下且未发出：短脸给开工台「可下未发」；长脸仍「已生成 · 质检通过」
      if (short && mark === 'none') return pick('undelivered')
      return pick('zip_ok')
    }
  }
  if (status === 'needs_confirm') return pick('needs_confirm')
  if (status === 'failed') return pick('failed')
  const base = PROJECT_STATUS[status]?.label
  if (base) return short ? (STATUS_FACE[status]?.short || base) : base
  return status || '—'
}

/** 交付复审 pane / 开工台：同一套复审态文案。 */
export function reviewStatusLabel(status, { short = false } = {}) {
  const s = String(status || '').trim()
  if (s === 'active') return short ? STATUS_FACE.review_active.short : STATUS_FACE.review_active.short
  if (s === 'closed') return STATUS_FACE.review_closed.full
  return STATUS_FACE.review_none.full
}

/**
 * 布局闸 / 控件闸徽章脸：System 与 OpsHome 同规则（通过 / 未通过 / 未加载）。
 * 失败细节放 title/旁注，禁止一页用 summary 截断当徽章、另一页写「未通过」。
 */
export function gateFaceLabel(ok) {
  if (ok === true) return '通过'
  if (ok === false) return '未通过'
  return '未加载'
}

/** Token 已用/预算同脸（开工台与项目统计）。 */
export function formatTokenQuota(used, budget) {
  const formatK = (n) => {
    const x = Number(n) || 0
    if (x >= 1000) return `${(x / 1000).toFixed(x >= 10000 ? 0 : 1)}k`
    return String(x)
  }
  return `Token ${formatK(used)}/${formatK(budget)}`
}

export function projectStatusPill(status, opts = {}) {
  const zipReady = opts.zipReady
  const mark = String(opts.deliveryMark || 'none')
  const reason = String(opts.blockedReason || '')
  const reviewStatus = String(opts.reviewStatus || '')
  if (status === 'generated' || status === 'running') {
    if (mark === 'delivered') return 'pill-neutral'
    if (mark === 'ready') return 'pill-green'
    if (zipReady === false) {
      if (reason.includes('回退') || reason.includes('质量检查')) return 'pill-red'
      if (reason.includes('合卷') || reason.includes('复审偏差') || reason.includes('待结案')) return 'pill-amber'
      return 'pill-amber'
    }
    if (reviewStatus === 'active') return 'pill-amber'
    if (zipReady === true) return 'pill-teal'
  }
  return PROJECT_STATUS[status]?.pill || 'pill-neutral'
}

export function projectStatusTag(status, opts = {}) {
  const zipReady = opts.zipReady
  const mark = String(opts.deliveryMark || 'none')
  const reason = String(opts.blockedReason || '')
  const reviewStatus = String(opts.reviewStatus || '')
  if (status === 'generated' || status === 'running') {
    if (mark === 'delivered') return 'default'
    if (mark === 'ready') return 'success'
    if (zipReady === false) {
      if (reason.includes('回退') || reason.includes('质量检查')) return 'error'
      return 'warning'
    }
    if (reviewStatus === 'active') return 'warning'
    if (zipReady === true) return 'info'
  }
  return PROJECT_STATUS[status]?.tag || 'default'
}

/** 进入详情时默认 Tab（B2：生成成功 → 质检交付 artifacts） */
export { defaultTabForStatus } from './deliveryStages.js'

export const CHECKLIST_RESULT = {
  done: { label: '已实现', type: 'success', pill: 'pill-green' },
  out_of_mvp: { label: '本期不做', type: 'default', pill: 'pill-neutral' },
  pending: { label: '未覆盖', type: 'error', pill: 'pill-red' },
}

export const JOB_STATUS = {
  queued: { label: '排队', pill: 'pill-neutral' },
  running: { label: '生成中', pill: 'pill-teal' },
  success: { label: '成功', pill: 'pill-green' },
  failed: { label: '失败', pill: 'pill-red' },
  cancelled: { label: '已取消', pill: 'pill-neutral' },
}

/** 与 backend STEP_DEFS 对齐；任务列表 step 字段存 key */
export const JOB_STEP_LABELS = {
  queued: '排队',
  parse_merge: '解析开题 · 合并 Spec',
  copy_bake: '复制骨架 · 领域 SQL',
  island_fill: '业务配置填充（拆解 Unit）',
  defense_ppt: '答辩 PPT（填页 Unit）',
  build_verify: '构建验证',
  gate_e2e: '门禁：登录 + 主流程',
  pack: '清单验收 · 打包 ZIP',
}

export function jobStepLabel(step) {
  const raw = String(step || '').trim()
  if (!raw) return '—'
  if (JOB_STEP_LABELS[raw]) return JOB_STEP_LABELS[raw]
  if (raw.startsWith('resume:')) {
    const key = raw.slice('resume:'.length)
    const title = JOB_STEP_LABELS[key] || key
    return `续跑 · ${title}`
  }
  return raw
}

/** 步骤状态：旧数据 wait → pending，供 step-rail class 使用 */
export function normalizeStepStatus(st) {
  const s = String(st || 'pending')
  return s === 'wait' ? 'pending' : s
}

export function stepStatusLabel(st) {
  const s = normalizeStepStatus(st)
  return ({ done: '已完成', run: '进行中', fail: '失败', pending: '等待中' })[s] || s || '等待中'
}

export function stepStatusMark(st) {
  const s = normalizeStepStatus(st)
  return s === 'done' ? '✓' : s === 'run' ? '' : s === 'fail' ? '!' : '·'
}

export const LOG_SIDES = [
  { id: 'job', label: '任务', file: 'job.log' },
  { id: 'backend', label: '后端', file: 'backend.log' },
  { id: 'frontend', label: '前端', file: 'frontend.log' },
  { id: 'deepseek', label: '大模型', file: 'deepseek.log' },
]

let _catalogPromise = null

/** 全页共用一份 catalog，避免轮询/多页重复拉取 */
export function getCatalog({ force = false } = {}) {
  if (force) _catalogPromise = null
  if (!_catalogPromise) {
    _catalogPromise = api.catalog().catch((err) => {
      _catalogPromise = null
      throw err
    })
  }
  return _catalogPromise
}

export function catalogLabel(list, id) {
  const hit = (list || []).find((x) => x.id === id)
  // 目录常见中文在 name；勿只读 label，否则列表会裸出 ARCH-*/DOM-*
  return hit?.name || hit?.label || id || '—'
}

/** 列表主路径展示：人话；工厂码进 raw（title /「标识」）。 */
export function formatArchDomParts(catalog, archetype, domain) {
  const raw = [archetype, domain].filter(Boolean).join(' · ')
  let label = formatArchDom(catalog, archetype, domain)
  if (/ARCH-|DOM-/.test(label)) {
    const parts = label
      .split('·')
      .map((s) => s.trim())
      .filter((s) => s && !/^ARCH-/.test(s) && !/^DOM-/.test(s))
    label = parts.length ? parts.join(' · ') : '已匹配类型'
  }
  return { label: label || '—', raw }
}

/** 领域级联选项：分组 → 短中文名；value 仍为 DOM-* */
export function domainCascaderOptions(catalog) {
  const byId = Object.fromEntries((catalog?.domains || []).map((d) => [d.id, d]))
  const groups = catalog?.domain_groups || []
  if (groups.length) {
    return groups
      .map((g) => {
        const children = (g.domains || [])
          .map((id) => {
            const d = byId[id]
            if (!d) return null
            return { label: d.name || d.label || id, value: id }
          })
          .filter(Boolean)
        if (!children.length) return null
        return { label: g.label, value: g.id, children }
      })
      .filter(Boolean)
  }
  // 无分组时回落为单层（兼容旧 catalog）
  return (catalog?.domains || []).map((d) => ({
    label: d.name || d.label || d.id,
    value: d.id,
  }))
}

export function formatArchDom(catalog, archetype, domain) {
  if (!archetype && !domain) return '—'
  const a = catalogLabel(catalog?.archetypes, archetype)
  const d = catalogLabel(catalog?.domains, domain)
  return `${a} · ${d}`
}

/**
 * 面板约定：
 * - 状态徽章一律 `.pill`（见 statusPillNode）
 * - panel-hd 刷新 / 工具栏按钮 size="small"（勿用 tiny/quaternary）
 * - size="large" 仅用于匹配确认 / 一键生成主 CTA
 * - confirm() = 是/否；n-modal dialog = 需额外字段的危险操作；n-modal card = 查看器
 */
export const PANEL_REFRESH = { size: 'small' }

/** 默认本月 00:00 → 现在，供 datetimerange */
export function monthRangeMs(now = Date.now()) {
  const end = new Date(now)
  const start = new Date(end.getFullYear(), end.getMonth(), 1, 0, 0, 0, 0)
  return [start.getTime(), end.getTime()]
}

function toLocalIso(ms) {
  const d = new Date(ms)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

/** 本地时间 ISO，避免 toISOString 变 UTC 导致筛选偏移 */
export function rangeToParams(range) {
  if (!range || range.length !== 2 || range[0] == null || range[1] == null) return {}
  return {
    date_from: toLocalIso(range[0]),
    date_to: toLocalIso(range[1]),
  }
}

export const dateRangeShortcuts = {
  本月: () => monthRangeMs(),
  近7天: () => {
    const end = Date.now()
    return [end - 7 * 86400000, end]
  },
  近30天: () => {
    const end = Date.now()
    return [end - 30 * 86400000, end]
  },
}

export function debounce(fn, ms = 300) {
  let t = null
  const wrapped = (...args) => {
    clearTimeout(t)
    t = setTimeout(() => fn(...args), ms)
  }
  wrapped.cancel = () => clearTimeout(t)
  return wrapped
}
