
import { APP_DELIVERED } from '../appDelivered.js'
import { FIELD_WIDGET_RULES } from './fieldWidgetRules.js'

function moneyHintHit(key, label) {
  const list = Array.isArray(FIELD_WIDGET_RULES) ? FIELD_WIDGET_RULES : []
  for (const rule of list) {
    if (String(rule.widget || '') !== 'money') continue
    const ft = String(rule.fieldType || '').trim()
    if (ft && ft !== 'number') continue
    const keys = Array.isArray(rule.keys) ? rule.keys : []
    if (keys.length) {
      if (keys.includes(key)) return true
      continue
    }
    const exact = Array.isArray(rule.labelIsAny) ? rule.labelIsAny : []
    if (exact.length && exact.includes(label)) return true
    const words = Array.isArray(rule.labelHasAny) ? rule.labelHasAny : []
    if (words.some((w) => w && label.includes(String(w)))) return true
  }
  return false
}

export function getDelivered() {
  return APP_DELIVERED || {}
}

/** 短皮肤 id（如 library / food） */
export function getFlavor() {
  return getDelivered().flavor || 'generic'
}

/** @deprecated 兼容旧调用；等价于 getFlavor */
export function getDomain() {
  return getFlavor()
}

export function getTraits() {
  return getDelivered().traits || {}
}

export function hasTrait(name) {
  return !!getTraits()[name]
}

export function getDomainLabel() {
  return getDelivered().domainLabel || '通用'
}

export function getSchema() {
  return getDelivered().schema || {}
}

export function schemaLabels() {
  return getSchema().labels || {}
}

/** 领域主数据菜单 key（总管专属） */
export const MASTER_MENU_KEYS = new Set([
  'archive',
  'category',
  'lookup_site',
  'lookup_type',
])

/** 总管配置类菜单（含用户/公告） */
export const SUPER_ONLY_FALLBACK_KEYS = new Set([
  ...MASTER_MENU_KEYS,
  'users',
  'content',
  'guestbook',
  'ai_knowledge',
  'exam_questions',
  'exam_papers',
  'survey_forms',
  'survey_stats',
  'vote_candidates',
  'vote_results',
  'doc_files',
  'doc_logs',
])

/** 按课题启用的功能补路由入口。 */
export function schemaMenus(side = 'admin') {
  const menus = getSchema().menus || {}
  const raw = menus[side] || []
  const list = raw.map((m) => ({ ...m }))
  const keys = new Set(list.map((m) => m.key))
  const caps = new Set(getSchema().capabilities || [])
  const labs = schemaLabels()
  // 仅认 dmShopCs：多店市集与店铺客服选人分开
  const shopCs = !!getSchema().dmShopCs

  function insertBefore(key, item, befores) {
    if (keys.has(key)) return
    let at = list.length
    for (const b of befores) {
      const i = list.findIndex((m) => m.key === b)
      if (i >= 0) {
        at = i
        break
      }
    }
    list.splice(at, 0, item)
    keys.add(key)
  }

  if (side === 'user') {
    if (!keys.has('messages')) {
      insertBefore('messages', { key: 'messages', label: '消息' }, ['profile'])
    }
    if (caps.has('favorites')) {
      insertBefore(
        'favorites',
        { key: 'favorites', label: labs.favoritesPageTitle || '我的收藏' },
        ['cart', 'my_orders', 'profile'],
      )
    }
    if (caps.has('dm')) {
      insertBefore(
        'dm',
        { key: 'dm', label: labs.dmPageTitle || (shopCs ? '客服' : '私信') },
        ['messages', 'guestbook', 'profile'],
      )
    }
    if (caps.has('order_review')) {
      insertBefore(
        'order_reviews',
        { key: 'order_reviews', label: labs.orderReviewPageTitle || '我的评价' },
        ['my_orders', 'profile'],
      )
    }
    // 预约时段页须带资源 itemId（从目录点「选时段」进入），不单独挂顶栏，避免空号源空态
    return list
  }

  if (side === 'admin') {
    if (caps.has('dm')) {
      insertBefore(
        'dm',
        {
          key: 'dm',
          label: labs.dmPageTitle || (shopCs ? '客服' : '私信'),
          superOnly: false,
          clerkOnly: !!shopCs,
        },
        ['guestbook', 'orders', 'order_reviews', 'content'],
      )
    }
    if (caps.has('order_review')) {
      insertBefore(
        'order_reviews',
        { key: 'order_reviews', label: '评价管理', superOnly: false },
        ['orders'],
      )
    }
  }
  return list
}

export function isSuperOnlyMenu(item) {
  if (!item) return false
  if (item.superOnly === true) return true
  if (item.superOnly === false) return false
  return SUPER_ONLY_FALLBACK_KEYS.has(item.key)
}

/** 仅办理岗可见（平台总管菜单/路由隐藏），如多店店铺客服 */
export function isClerkOnlyMenu(item) {
  if (!item) return false
  return item.clerkOnly === true
}

/** 总管不可打开的 admin 路径（clerkOnly 菜单）；与 menuRoutes.ADMIN_MENU_PATHS 常见项对齐 */
const CLERK_ONLY_PATH_BY_KEY = {
  dm: '/admin/dm',
}

export function clerkOnlyAdminPaths() {
  const paths = new Set()
  for (const m of schemaMenus('admin')) {
    if (!isClerkOnlyMenu(m)) continue
    const p = CLERK_ONLY_PATH_BY_KEY[m.key]
    if (p) paths.add(p)
  }
  return paths
}

export function superOnlyAdminPaths() {
  const map = {
    users: '/admin/users',
    content: '/admin/notices',
    guestbook: '/admin/guestbook',
    ai_knowledge: '/admin/ai-knowledge',
    exam_questions: '/admin/exam/questions',
    exam_papers: '/admin/exam/papers',
    survey_forms: '/admin/survey/forms',
    survey_stats: '/admin/survey/stats',
    vote_candidates: '/admin/vote/candidates',
    vote_results: '/admin/vote/results',
    doc_files: '/admin/doc/files',
    doc_logs: '/admin/doc/logs',
    tb_accounts: '/admin/tb/accounts',
    stock_moves: '/admin/stock/moves',
    stock_ledger: '/admin/stock/ledger',
    balance_accounts: '/admin/balance/accounts',
    balance_ledger_admin: '/admin/balance/ledger',
    occupy_admin: '/admin/occupy',
    material_checklist: '/admin/material/checklist',
    apply_blacklist: '/admin/apply/blacklist',
    reserve_blacklist: '/admin/reserve/blacklist',
    reserve_blacklist_appeal: '/reserve/blacklist-appeal',
    e_sign_admin: '/admin/e-sign',
    tb_ledger_admin: '/admin/tb/ledger',
    lookup_site: '/admin/sites',
    lookup_type: '/admin/types',
    archive: '/admin/archive',
    category: '/admin/categories',
  }
  const paths = new Set()
  for (const m of schemaMenus('admin')) {
    if (isSuperOnlyMenu(m) && map[m.key]) paths.add(map[m.key])
  }
  if (!paths.size) {
    ;['/admin/users', '/admin/notices', '/admin/guestbook', '/admin/sites', '/admin/types'].forEach((p) => paths.add(p))
  }
  return paths
}

export function menuLabel(side, key, fallback = '') {
  const item = schemaMenus(side).find((m) => m.key === key)
  return (item && item.label) || fallback
}

/**
 * 角色显示名（门户用户 / 总管 / 子管等）。
 * @param {'user'|'admin'|'subadmin'|string} slot
 * @param {string} [fallback]
 */
export function roleLabel(slot, fallback = '') {
  const roles = getSchema().roles || {}
  const raw = roles[slot]
  const lab = raw && typeof raw === 'object' ? raw.label : ''
  if (lab) return lab
  if (fallback) return fallback
  if (slot === 'admin') return '管理'
  if (slot === 'subadmin') return '子管理'
  return '用户'
}

export function ticketCopy() {
  return (getSchema().entities || {}).ticket || {}
}

/** 到期日文案：缺省用中性「到期日」，勿 fallback「应还」 */
/** CRM 跟进 / EVENT 上报共用列：优先读 schema，再按 flavor 兜底 */
export function followChannelLabel(fallback = '联系渠道') {
  const fromSchema = ticketCopy().contactChannelLabel
  if (fromSchema) return fromSchema
  return getFlavor() === 'event' ? '上报渠道' : fallback
}

export function nextFollowLabel(fallback = '下次跟进') {
  const fromSchema = ticketCopy().nextFollowLabel
  if (fromSchema) return fromSchema
  return getFlavor() === 'event' ? '下次复核' : fallback
}

export function followChannelOptions() {
  const fromDict = getSchema()?.dicts?.contact_channel
  if (Array.isArray(fromDict) && fromDict.length) {
    return fromDict
      .map((o) => String((o && (o.label || o.value)) || '').trim())
      .filter(Boolean)
  }
  const opts = ticketCopy().contactChannelOptions
  if (Array.isArray(opts) && opts.length) return opts.map(String)
  return getFlavor() === 'event'
    ? ['电话', '现场', '系统填报', '其他']
    : ['电话', '微信', '邮件', '到访', '其他']
}

export function followChannelPlaceholder() {
  const fromSchema = ticketCopy().contactChannelPlaceholder
  if (fromSchema) return fromSchema
  return getFlavor() === 'event' ? '电话/现场/系统填报等' : '电话/微信/到访等'
}

export function ticketDueLabel(fallback = '到期日') {
  const t = ticketCopy()
  return t.dueLabel || t.dueAtLabel || fallback
}

/** 逾期费用文案：缺省「逾期费用」，图书/设备域由 schema 写「罚款」 */
export function ticketFineLabel(fallback = '逾期费用') {
  return ticketCopy().fineLabel || fallback
}

export function ticketFinePaidLabel(fallback = '费用已结清') {
  return ticketCopy().finePaidLabel || fallback
}

export function ticketCheckinLabel(fallback = '签到') {
  return ticketCopy().checkinLabel || fallback
}

export function ticketRemindVerb(fallback = '催办') {
  return ticketCopy().verbs?.remind || fallback
}

export function ticketReturnVerb(fallback = '完结') {
  return ticketCopy().verbs?.return || fallback
}

/** 单据状态码 → schema.states 文案 */
export function ticketStatusLabel(status, fallback = '') {
  if (status == null || status === '') return fallback || ''
  const key = String(status)
  const states = ticketCopy().states || {}
  if (states[key]) return states[key]
  // 历史进度曾写 noshow，与 overdue（爽约）同义
  if (key === 'noshow' && states.overdue) return states.overdue
  if (key === 'cancelled') return states.cancelled || '已撤销'
  return fallback || key
}

/** 订单状态码 → entities.order.states 文案（商城配送中 / 餐饮制作中等变词） */
export function orderStatusLabel(status, fallback = '') {
  if (status == null || status === '') return fallback || ''
  const key = String(status)
  const states = (getSchema()?.entities || {}).order?.states || {}
  if (states[key]) return states[key]
  return fallback || key
}

/** 预约状态码 → entities.reservation.states 文案 */
export function reservationStatusLabel(status, fallback = '') {
  if (status == null || status === '') return fallback || ''
  const key = String(status)
  const states = reservationCopy().states || {}
  if (states[key]) return states[key]
  return fallback || key
}

/**
 * 进度流水状态展示：优先 states；签到/领取/费用等用实体文案。
 */
export function ticketProgressStatusLabel(status) {
  if (status == null || status === '') return ''
  const key = String(status)
  const mapped = ticketStatusLabel(key, '')
  if (mapped && mapped !== key) return mapped
  if (key === 'checkin') return ticketCheckinLabel('签到')
  if (key === 'fine_paid') return ticketFinePaidLabel('费用已结清')
  if (key === 'pickup') return '领取登记'
  if (key === 'rated') return '评价'
  if (key === 'cc_comment') return schemaLabels().approveCcCommentLabel || '知会评论'
  if (key === 'reassigned') return schemaLabels().approveTransferLabel || '转审'
  return mapped || key
}

export function reservationCopy() {
  const raw = (getSchema().entities || {}).reservation || {}
  const label = typeof raw.label === 'string' ? raw.label.trim() : ''
  // 动作名词勿带「记录」（管理端菜单才用 XX记录）；避免「取消预约记录」
  if (label.endsWith('记录') && label.length > 2) {
    return { ...raw, label: label.replace(/记录$/, '') || '预约' }
  }
  return raw
}

export function archiveCopy() {
  return (getSchema().entities || {}).archive || {}
}

/**
 * 单据列表是否展示「开始/结束」：仅 pickDateRange 或档案自带时段字段。
 * 跟进类域（followUp）禁止空列占位。
 */
export function ticketShowsScheduleCols(ticket = ticketCopy(), archive = archiveCopy()) {
  if (ticket?.pickDateRange) return true
  const fields = archive?.fields || []
  return fields.some((f) => f?.key === 'startAt' || f?.key === 'endAt')
}

/** 上报渠道 / 下次复核（跟进族；旧包兼容 traits.crm） */
export function ticketShowsFollowCols() {
  return hasTrait('followUp') || hasTrait('crm')
}

/** 类型列：有分类/品类，或独立报修（无档案表） */
export function ticketShowsTypeCol(archive = archiveCopy()) {
  const fields = archive?.fields || []
  if (!fields.length) return true
  return fields.some((f) => f?.key === 'category' || f?.key === 'itemKind')
}

/** 地点列：有可用 isbn 字段；正文富文本不进单据表（会空/刷 HTML） */
export function ticketShowsLocationCol(archive = archiveCopy()) {
  const fields = archive?.fields || []
  if (!fields.length) return true
  const isbn = fields.find((f) => f?.key === 'isbn')
  if (!isbn || isbn.type === 'hidden' || isbn.type === 'richtext') return false
  return true
}

/** 独立报修（无档案）：优先级 / 联系电话 */
export function ticketIsStandalone() {
  const caps = getSchema().capabilities || []
  return caps.includes('ticket_flow') && !caps.includes('archive')
}

export function ticketShowsPriorityCols() {
  return ticketIsStandalone()
}

/**
 * 档案字段是否按金额展示（0 / 0.00 为有效值，空串才是空）。
 * 由 schema 驱动：type=number 且（format=money / author 存单价 / 标签含金额词）。
 */
export function isArchiveMoneyField(field) {
  const f = field || {}
  if (f.format === 'money' || f.money === true) return true
  if (f.type !== 'number') return false
  const key = String(f.key || '')
  const label = String(f.label || '')
  if (key === 'author') return true
  return moneyHintHit(key, label)
}

/**
 * 档案标量展示：金额域 0.00 仍显示为 0.00；其它数字 0 仍显示为 0；空串/null 才用 empty。
 */
export function formatArchiveScalar(field, value, empty = '—') {
  if (value == null || value === '') return empty
  const f = field || {}
  const type = f.type || 'string'
  if (type === 'boolean' || type === 'switch') {
    const on = value === true || value === 1 || value === '1' || value === '是'
    return on ? '是' : '否'
  }
  if (type === 'number' || isArchiveMoneyField(f)) {
    const n = Number(String(value).replace(/[¥￥,\s]/g, ''))
    if (!Number.isFinite(n)) return String(value)
    // 语义布尔（需培训 1是0否）列表也显示是/否
    if (/[（(]?\s*1\s*是\s*0\s*否\s*[）)]?|是否/.test(String(f.label || ''))) {
      return n > 0 ? '是' : '否'
    }
    if (isArchiveMoneyField(f)) return `¥${n.toFixed(2)}`
    return String(n)
  }
  if (type === 'date') {
    const s = String(value).trim()
    return s.length >= 10 ? s.slice(0, 10) : s
  }
  return String(value)
}

/**
 * 软删文案：图书/商城等用「下架」；活动/选课等用「停用」，避免活动域还写「在架」。
 */
export function softDeleteCopy() {
  const arch = archiveCopy()
  if (arch.softDeleteOnLabel || arch.softDeleteOffLabel || arch.softDeleteVerb) {
    return {
      on: arch.softDeleteOnLabel || '启用',
      off: arch.softDeleteOffLabel || '已停用',
      verb: arch.softDeleteVerb || '停用',
      include: arch.softDeleteIncludeLabel || `含${arch.softDeleteVerb || '停用'}`,
    }
  }
  if (hasTrait('shelfCopy')) {
    return { on: '在架', off: '已下架', verb: '下架', include: '含下架' }
  }
  return { on: '启用', off: '已停用', verb: '停用', include: '含停用' }
}

/** 列表/导出：优先 displayName（后端注入）/ 昵称，否则用户名 */
export function personLabel(row, fallback = '—') {
  if (!row || typeof row !== 'object') return fallback
  // 评教匿名演示：后端可写 displayUsername
  const name = (
    row.displayUsername || row.displayName || row.nickname || row.username || ''
  ).toString().trim()
  return name || fallback
}

export function acceptLevel() {
  return getDelivered().accept || getSchema().accept || 'reject'
}

/** 领域用户资料字段（含公共底座） */
export function profileFields() {
  const list = getSchema().profileFields
  return Array.isArray(list) ? list : []
}

/**
 * 资料受众：user=终端业务用户；staff=总管/子管/业务岗。
 * 领域业务字段（就诊卡、车牌等）默认仅 user。
 */
export function profileAudienceOf(account) {
  if (account && typeof account === 'object') {
    const role = String(account.role || '')
    if (account.superAdmin || account.staffPost || role === 'admin') return 'staff'
    const userId = getSchema()?.roles?.user?.id || 'user'
    if (role === userId || role === 'user' || role === 'patient') return 'user'
    if (role) return 'staff'
    return 'user'
  }
  const role = localStorage.getItem('role') || ''
  const staffPost = localStorage.getItem('staffPost') || ''
  if (role === 'admin' || staffPost) return 'staff'
  const userId = getSchema()?.roles?.user?.id || 'user'
  if (role === userId || role === 'user' || role === 'patient') return 'user'
  return role ? 'staff' : 'user'
}

/** 字段是否对某受众可见（无 forRoles=全员；含 user 仅终端用户） */
export function profileFieldAllowsAudience(f, audience = 'user') {
  if (!f) return false
  const roles = f.forRoles
  if (!Array.isArray(roles) || roles.length === 0) return true
  if (roles.includes('*')) return true
  if (audience === 'staff') {
    return roles.includes('staff') || roles.includes('admin')
  }
  return roles.includes('user') || roles.includes(audience)
}

export function profileFieldsForAudience(audience = 'user') {
  return profileFields().filter((f) => profileFieldAllowsAudience(f, audience))
}

export function profileFieldsOnRegister(audience = 'user') {
  return profileFieldsForAudience(audience).filter((f) => f && f.onRegister)
}

/** 管理端表格扩展列（跳过姓名/手机等已单独展示的底座）；受众与资料页一致 */
export function profileAdminColumns(audience = 'user', limit = 0) {
  const skip = new Set(['realName', 'phone', 'email', 'gender'])
  const cols = profileFieldsForAudience(audience).filter(
    (f) => f && f.storage !== 'phone' && !skip.has(f.key),
  )
  if (limit > 0) return cols.slice(0, limit)
  return cols
}

export function emptyProfileExtras(fields = profileFields()) {
  const o = {}
  for (const f of fields) {
    if (!f?.key || f.storage === 'phone') continue
    o[f.key] = ''
  }
  return o
}

export function hasCap(id) {
  return (getSchema().capabilities || []).includes(id)
}

/** schema.loyalty（积分/钱包等） */
export function loyaltySchema() {
  const L = getSchema().loyalty
  return L && typeof L === 'object' ? L : {}
}

export function isWalletEnabled() {
  return hasCap('wallet') || !!loyaltySchema().wallet?.enabled
}

export function isPointsEnabled() {
  return hasCap('points') || !!loyaltySchema().points?.enabled
}

export function isSpendDiscountEnabled() {
  return hasCap('spend_discount') || !!loyaltySchema().spendDiscount?.enabled
}

export function isMemberTierEnabled() {
  return hasCap('member_tier') || !!loyaltySchema().memberTiers?.enabled
}

export function isCouponEnabled() {
  return hasCap('coupon') || !!loyaltySchema().coupons?.enabled
}

export function isSearchAssistEnabled() {
  return hasCap('search_assist') || !!getSchema()?.search?.suggestEnabled
}

export function searchHotKeywords() {
  const list = getSchema()?.search?.hotKeywords
  return Array.isArray(list) ? list.filter((x) => x && String(x).trim()) : []
}

export function isGalleryEnabled() {
  return hasCap('gallery') || !!(getSchema()?.entities?.archive || {}).galleryEnabled
}

export function isBrowseHistoryEnabled() {
  return hasCap('browse_history')
}

export function isArchiveLogEnabled() {
  return hasCap('archive_log')
}

export function archiveLogCopy() {
  return getSchema()?.entities?.archiveLog || {}
}

export function anyLoyaltyEnabled() {
  return (
    isWalletEnabled() ||
    isPointsEnabled() ||
    isSpendDiscountEnabled() ||
    isMemberTierEnabled() ||
    isCouponEnabled()
  )
}
