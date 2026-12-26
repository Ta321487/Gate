/** Project detail page logic — extracted from ProjectDetail.vue (behavior unchanged). */
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, apiErrorMessage, message, confirm, toastApiError } from '../../api'
import { renderMarkdown } from '../../mdRender'
import { squeezeCjkAlnumSpaces, writeMaterialClipboard } from '../../utils/zhCopy'
import { softThemeSwatch } from '../../softThemeSwatches.js'
import { bakeFailBannerTitle } from '../../statusFace.js'
import { useDefensePpt } from '../../ppt/useDefensePpt.js'
import {
  CHECKLIST_RESULT,
  defaultTabForStatus,
  detailCrumb,
  getCatalog,
  normalizeStepStatus,
  projectStatusLabel,
  projectStatusPill,
  projectIsDownloadable,
  deliveryMarkLabel,
  statusPillNode,
  stepStatusLabel,
  stepStatusMark,
  domainCascaderOptions as buildDomainCascaderOptions,
} from '../../opsShared'
import { defaultDeliveryArtifactView } from '../../deliveryStages'
import {
  FILL_UNIT_KIND_ZH,
  FILL_UNIT_STATUS_ZH,
  PORTAL_HOME_FALLBACK,
  MALL_PORTAL_HOME_DOMAINS,
  defaultPortalHomeStyle,
  CONTENT_SURFACE_FALLBACK,
  CONTENT_SURFACE_DOMAINS,
  TRADE_SURFACE_FALLBACK,
  TRADE_SURFACE_DOMAINS,
  TRADE_SURFACE_STYLE_ALLOWED,
  TRADE_SURFACE_DOMAIN_DEFAULTS,
  RESERVE_SURFACE_FALLBACK,
  RESERVE_SURFACE_DOMAINS,
  RESERVE_SURFACE_STYLE_ALLOWED,
  RESERVE_SURFACE_DOMAIN_DEFAULTS,
  BORROW_SURFACE_FALLBACK,
  BORROW_SURFACE_DOMAINS,
  BORROW_SURFACE_STYLE_ALLOWED,
  BORROW_SURFACE_DOMAIN_DEFAULTS,
  APPLY_SURFACE_FALLBACK,
  APPLY_SURFACE_DOMAINS,
  APPLY_SURFACE_STYLE_ALLOWED,
  APPLY_SURFACE_DOMAIN_DEFAULTS,
  INTERACT_SURFACE_FALLBACK,
  INTERACT_SURFACE_DOMAINS,
  INTERACT_SURFACE_STYLE_ALLOWED,
  INTERACT_SURFACE_DOMAIN_DEFAULTS,
  FOLLOW_SURFACE_FALLBACK,
  FOLLOW_SURFACE_DOMAINS,
  FOLLOW_SURFACE_STYLE_ALLOWED,
  FOLLOW_SURFACE_DOMAIN_DEFAULTS,
  REPAIR_SURFACE_FALLBACK,
  REPAIR_SURFACE_DOMAINS,
  REPAIR_SURFACE_STYLE_ALLOWED,
  REPAIR_SURFACE_DOMAIN_DEFAULTS,
  APPROVE_SURFACE_FALLBACK,
  APPROVE_SURFACE_DOMAINS,
  APPROVE_SURFACE_STYLE_ALLOWED,
  APPROVE_SURFACE_DOMAIN_DEFAULTS,
  filterSurfaceOptions,
  clampSurfaceStyle,
  passwordHashOptions,
  persistenceOptions,
  securityOptions,
  aiAssistantOptions,
  llmOptions,
  planSteps,
  persistenceLabel,
  securityLabel,
  securityOn,
  aiAssistantLabel,
  aiAssistantOn,
  warningText,
  labelLooksLatin,
  countErGapsFromSchema,
  firstErGapHint,
} from './pdLabels'
import {
  formatSize,
  runtimeCanStop,
  runtimeLogView,
  runtimeStatusLabel,
  runtimeStatusPill,
  runtimeTransient,
  _tailLines,
} from './pdRuntimeFmt'
import { usePdFillLive } from './usePdFillLive'
import { usePdLogs } from './usePdLogs'
import { usePdRuntime } from './usePdRuntime'

export function useProjectDetail() {
const route = useRoute()
const router = useRouter()
/** 离开详情页 / 切换项目时递增，作废进行中的启动轮询，避免用空 id 请求 */
let viewEpoch = 0
const p = ref(null)
const loadError = ref('')
const loadErrorCode = ref(500)
const tab = ref('match')
/** 工具轨旁只留日志；出包手调挂在论文材料轨（thesisSurface） */
const toolsView = ref('logs')
/** 论文材料：cards=材料卡 · overrides=手调文案表 */
const thesisSurface = ref('cards')
/** 打开手调时锚到 OverridesTab 左侧分组 id */
const overridesFocusSection = ref('modules')
/** 对账「去处理」定位：检索词 / 第几张图 / 行键 */
const overridesFocusHint = ref(null)

const THESIS_OVERRIDE_SECTIONS = {
  modules: 'modules',
  architecture: 'architecture',
  classes: 'classes',
  sequences: 'sequence',
  sequence: 'sequence',
  activities: 'activity',
  activity: 'activity',
  usecases: 'usecase',
  usecase: 'usecase',
  'usecase-desc': 'usecase_desc',
  usecase_desc: 'usecase_desc',
  testcases: 'testcases',
  menus: 'menus',
  stale: 'stale',
}

function openTools(view = 'logs') {
  // 兼容旧入口：曾把微调塞进工具
  if (view === 'overrides') {
    openThesisOverrides()
    return
  }
  toolsView.value = 'logs'
  tab.value = 'tools'
}

function openThesisOverrides(sectionId, hint) {
  const key = sectionId != null ? String(sectionId) : 'modules'
  overridesFocusSection.value = THESIS_OVERRIDE_SECTIONS[key] || key || 'modules'
  if (hint && typeof hint === 'object') {
    overridesFocusHint.value = {
      query: String(hint.query || hint.focus_query || '').trim(),
      index:
        hint.index != null && hint.index !== ''
          ? Number(hint.index)
          : hint.focus_index != null && hint.focus_index !== ''
            ? Number(hint.focus_index)
            : null,
      key: String(hint.key || hint.focus_key || '').trim(),
    }
  } else {
    overridesFocusHint.value = null
  }
  thesisSurface.value = 'overrides'
  artifactView.value = 'thesis'
  tab.value = 'thesis'
}

function closeThesisOverrides() {
  thesisSurface.value = 'cards'
}

function isLogsSurface() {
  return tab.value === 'tools' && toolsView.value === 'logs'
}
const catalog = ref({
  archetypes: [],
  domains: [],
  themes_by_domain: {},
  chrome_styles: [],
  layout_shells: [],
  type_pairings: [],
  portal_home_styles: [],
  content_surface_styles: [],
  trade_surface_styles: [],
  reserve_surface_styles: [],
  borrow_surface_styles: [],
  apply_surface_styles: [],
  interact_surface_styles: [],
  follow_surface_styles: [],
  repair_surface_styles: [],
  approve_surface_styles: [],
  shell_color_swatches: [],
  theme_shell_previews: {},
})
const form = reactive({
  archetype: '',
  domain: '',
  persistence: 'jdbc',
  springSecurity: 'off',
  aiAssistant: 'off',
  scene: 'campus',
  entry: '',
  theme: '',
  chrome: 'soft',
  layout: 'topbar',
  typeface: 'clean',
  portalHomeStyle: 'cards',
  contentSurfaceStyle: 'folio',
  tradeSurfaceStyle: 'shelfgrid',
  reserveSurfaceStyle: 'slotstrip',
  borrowSurfaceStyle: 'bookshelf',
  applySurfaceStyle: 'eventposter',
  interactSurfaceStyle: 'profilegrid',
  followSurfaceStyle: 'dossier',
  repairSurfaceStyle: 'ticketfeed',
  approveSurfaceStyle: 'typelist',
  shellBrandSwatch: '',
  shellAccentSwatch: '',
  llm: 'on',
  passwordHash: 'none',
})
const ack = ref(false)
const ackMainPath = ref(false)
const ackDomainReview = ref(false)
const unlocked = ref(false)
const currentJob = ref(null)
const pdCtx = {
  load: async () => {},
  viewActive: () => false,
  getViewEpoch: () => viewEpoch,
}
function viewActive(projectId, epoch) {
  return epoch === viewEpoch && route.params.id === projectId
}
pdCtx.viewActive = viewActive

const pdRuntime = usePdRuntime({ p, tab, route, ctx: pdCtx })
const {
  rt,
  rtBusyBe,
  rtBusyFe,
  rtPendingAll,
  rtAnyBusy,
  rtAllBusy,
  rtGenerating,
  rtSettling,
  rtWaitCopy,
  rtBeLive,
  rtFeLive,
  rtAnyLive,
  rtBothLive,
  rtCanStartAll,
  rtCanStopAll,
  rtCanRestartAll,
  backendAddr,
  frontendAddr,
  rtStartBlockedReason,
  refreshRuntime,
  rtAction,
  openPreview,
  _runtimeSettled,
} = pdRuntime

const pdLogs = usePdLogs({ p })
const {
  logSide,
  logText,
  logFilter,
  logLoading,
  logSides,
  logReqSeq,
  logRunSel,
  logRuns,
  logRunOptions,
  showLogRunPicker,
  loadLog,
  filteredLog,
  filteredLogLines,
} = pdLogs

const pdFill = usePdFillLive({ p })
const {
  showFillPlan,
  fillPlanLoading,
  fillPlanRows,
  fillPlanCols,
  fillLiveSnap,
  fillLiveCols,
  fillLiveRows,
  fillLiveVisible,
  fillLiveSummary,
  fillPlanHint,
  fillEventSource,
  applyFillSnapshot,
  startFillEvents,
  stopFillEvents,
  openFillPlan,
} = pdFill

const showSpec = ref(false)
const showPreGenerate = ref(false)
const proposalDiff = ref(null)
const preGenBusy = ref(false)
const showEr = ref(false)
const showModules = ref(false)
const showImpl = ref(false)
const implShots = ref(null)
const implCaptureBusy = ref(false)
/** 默认只采缺图；关掉则全量重采 */
const implOnlyMissing = ref(true)
let _implProgressTimer = null
/** 工厂弹层回显可改：采图登录账号（与真包演示账号对齐，不瞎猜） */
const implCreds = ref({
  user: { username: '', password: '' },
  admin: { username: '', password: '' },
  staff: { username: '', password: '' },
})

const implHasStaff = computed(() => {
  const sug = implShots.value?.creds_suggest
  if (sug?.has_staff) return true
  return !!(sug?.roles && sug.roles.staff)
})

function applyImplCredsSuggest(body) {
  const roles = body?.creds_suggest?.roles
  if (!roles || typeof roles !== 'object') return
  const next = {
    user: { ...implCreds.value.user },
    admin: { ...implCreds.value.admin },
    staff: { ...implCreds.value.staff },
  }
  for (const role of ['user', 'admin', 'staff']) {
    const row = roles[role]
    if (!row || typeof row !== 'object') continue
    // 仅当当前为空时填建议，避免冲掉人已改的
    if (!String(next[role].username || '').trim() && row.username) {
      next[role].username = String(row.username)
    }
    if (!String(next[role].password || '') && row.password) {
      next[role].password = String(row.password)
    }
  }
  implCreds.value = next
}
const showUsecases = ref(false)
const showTestcases = ref(false)
const showUsecaseDescriptions = ref(false)
const erLoading = ref(false)
const thesisDbExportBusy = ref(false)
const showThesisDbExport = ref(false)
const thesisDbExportKind = ref('combined')
const thesisDbExportPayload = ref(null)
const modLoading = ref(false)
const ucLoading = ref(false)
const tcLoading = ref(false)
const ucdLoading = ref(false)
const matchBusy = ref(false)
const softSaving = ref(false)
const jobActing = ref('')
const artifactLoading = ref(false)
const showDelete = ref(false)
const keepDb = ref(false)
const deleting = ref(false)
const schema = ref(null)
const erLabelSaving = ref(false)
const apis = ref(null)
const apiSmokeBusy = ref(false)
const apiSmokeResult = ref(null)
const apiSmokeFactoryHint = ref('')
/** 全量冒烟门户凭据（验证码由后端自动拉明文，不在此填） */
const apiSmokeUsername = ref('')
const apiSmokePassword = ref('')
const apiSmokeLoginAs = ref('user')
const apiSmokeCredsTouched = ref(false)
const artifactView = ref('thesis')
const apiQuery = ref('')
const apiSurface = ref('all')
const collapsedApis = ref({})
const erSvgSource = ref('')
const erLayoutKey = ref(0)
const erMode = ref('total')
const erDisplay = ref('sample')
const erEntity = ref('')
const modSvgSource = ref('')
const modLayoutKey = ref(0)
const modFigureIndex = ref(0)
const modulesLayout = ref('identity')
const modulesExpandDetails = ref(true)
const modulesMeta = ref(null)
const showArchitecture = ref(false)
const archLoading = ref(false)
const showClasses = ref(false)
const classLoading = ref(false)
const showSequences = ref(false)
const seqLoading = ref(false)
const seqSvgSource = ref('')
const seqMeta = ref(null)
const seqLayoutKey = ref(0)
const seqIndex = ref(0)
const seqSelectedIds = ref([])
const showActivities = ref(false)
const actLoading = ref(false)
const actSvgSource = ref('')
const actMeta = ref(null)
const actLayoutKey = ref(0)
const actIndex = ref(0)
const actSelectedIds = ref([])
const classSvgSource = ref('')
const classMeta = ref(null)
const classGeomHealth = ref(null)
const classLayoutKey = ref(0)
const classDisplayMode = ref('sample')
const classDisplayModes = computed(() => classMeta.value?.display_modes || [
  { id: 'sample', label: '论文示例（精简方法）' },
  { id: 'full', label: '代码全量' },
])
const archSvgSource = ref('')
const archLayoutKey = ref(0)
const archMeta = ref(null)
const ucSvgSource = ref('')
const ucLayoutKey = ref(0)
const usecaseActor = ref('user')
const usecaseMeta = ref(null)
const tcFields = ref(6)
const tcColumns = ref([])
const tcRows = ref([])
const tcMarkdown = ref('')
const tcCount = ref(0)
const ucdIntro = ref('')
const ucdSourceNote = ref('')
const ucdCases = ref([])
const ucdMarkdown = ref('')
const ucdCount = ref(0)
const ucdRubricGate = ref(null)
const erRubricGate = computed(() => schema.value?.rubric_gate || null)
const erGeomHealth = computed(() => schema.value?.geom_health || null)
const thesisAuditBusy = ref(false)
const thesisAuditReport = ref(null)
const archOptions = computed(() => catalog.value.archetypes.map((x) => ({ label: x.label, value: x.id })))
const domCascaderOptions = computed(() => buildDomainCascaderOptions(catalog.value))
const themeOptions = computed(() => {
  const list = catalog.value.themes_by_domain?.[form.domain] || []
  return list.map((x) => ({ label: x.label, value: x.id }))
})
function themePreviewTokens(themeId) {
  const fromCss = catalog.value.theme_shell_previews?.[themeId]
  if (fromCss?.brand && fromCss?.accent) {
    return {
      brand: fromCss.brand,
      accent: fromCss.accent,
      bg: fromCss.bg,
      surface: fromCss.surface,
      ink: fromCss.ink,
      soft: fromCss.soft || fromCss.accent,
    }
  }
  const s = softThemeSwatch(themeId)
  return {
    brand: s.brand || s.accent,
    accent: s.accent,
    bg: s.bg,
    surface: s.surface,
    ink: s.ink,
    soft: s.soft,
  }
}
const themeChipOptions = computed(() => {
  const list = catalog.value.themes_by_domain?.[form.domain] || []
  return list.map((x) => {
    const s = themePreviewTokens(x.id)
    return {
      id: x.id,
      label: x.label,
      brand: s.brand,
      accent: s.accent,
      bg: s.bg,
    }
  })
})
const shellSwatchCatalog = computed(() => catalog.value.shell_color_swatches || [])
const shellBrandSwatchOptions = computed(() =>
  shellSwatchCatalog.value.filter((x) => x.brand_ok || (x.roles || []).includes('brand')),
)
const shellAccentSwatchOptions = computed(() =>
  shellSwatchCatalog.value.filter((x) => x.accent_ok || (x.roles || []).includes('accent')),
)
const chromeOptions = computed(() => {
  const list = catalog.value.chrome_styles || []
  return list.map((x) => ({ label: x.label, value: x.id }))
})
const layoutOptions = computed(() => {
  const list = catalog.value.layout_shells || []
  return list.map((x) => ({ label: x.label, value: x.id }))
})
function softThemeWireStyle(themeId) {
  const s = themePreviewTokens(themeId)
  const brandPick = shellSwatchCatalog.value.find((x) => x.id === form.shellBrandSwatch)
  const accentPick = shellSwatchCatalog.value.find((x) => x.id === form.shellAccentSwatch)
  const brand = brandPick?.hex || s.brand || s.accent
  const accent = accentPick?.hex || s.accent
  // 自配后卡片软色跟点缀走，避免线框还停在旧行业 soft
  const soft =
    brandPick || accentPick
      ? `color-mix(in srgb, ${accent} 24%, #ffffff)`
      : s.soft
  return {
    '--lsw-bg': s.bg,
    '--lsw-surface': s.surface,
    '--lsw-ink': s.ink,
    '--lsw-brand': brand,
    '--lsw-accent': accent,
    '--lsw-soft': soft,
  }
}
const softVisualWireStyle = computed(() => {
  // 显式依赖：换色板 / 自配色点都要重算示意
  void form.theme
  void form.shellBrandSwatch
  void form.shellAccentSwatch
  void catalog.value.theme_shell_previews
  return softThemeWireStyle(form.theme)
})
const shellColorCustomOpen = ref(false)
watch(
  () => [form.shellBrandSwatch, form.shellAccentSwatch],
  ([b, a]) => {
    if (b || a) shellColorCustomOpen.value = true
  },
  { immediate: true },
)
function pickThemeChip(themeId) {
  if (softSaving.value || form.theme === themeId) return
  form.theme = themeId
  // 换行业配色：自配重置（与后端钉死策略一致）
  form.shellBrandSwatch = ''
  form.shellAccentSwatch = ''
  saveSoft()
}
function pickShellSwatch(role, swatchId) {
  if (softSaving.value) return
  if (role === 'brand') {
    form.shellBrandSwatch = form.shellBrandSwatch === swatchId ? '' : swatchId
  } else {
    form.shellAccentSwatch = form.shellAccentSwatch === swatchId ? '' : swatchId
  }
  saveSoft()
}
function clearShellSwatches() {
  if (softSaving.value) return
  form.shellBrandSwatch = ''
  form.shellAccentSwatch = ''
  saveSoft()
}
const typefaceOptions = computed(() => {
  const list = catalog.value.type_pairings || []
  return list.map((x) => ({ label: x.label, value: x.id }))
})
const portalHomeOptions = computed(() => {
  const list = catalog.value.portal_home_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : PORTAL_HOME_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  if (MALL_PORTAL_HOME_DOMAINS.has(dom)) return base
  return base.filter((x) => x.value !== 'mall')
})
const showContentSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return CONTENT_SURFACE_DOMAINS.has(dom)
})
const contentSurfaceOptions = computed(() => {
  const list = catalog.value.content_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  return mapped.length ? mapped : CONTENT_SURFACE_FALLBACK
})
const showTradeSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return TRADE_SURFACE_DOMAINS.has(dom)
})
const tradeSurfaceOptions = computed(() => {
  const list = catalog.value.trade_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : TRADE_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, TRADE_SURFACE_STYLE_ALLOWED, dom)
})
const showReserveSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return RESERVE_SURFACE_DOMAINS.has(dom)
})
const reserveSurfaceOptions = computed(() => {
  const list = catalog.value.reserve_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : RESERVE_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, RESERVE_SURFACE_STYLE_ALLOWED, dom)
})
const showBorrowSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return BORROW_SURFACE_DOMAINS.has(dom)
})
const borrowSurfaceOptions = computed(() => {
  const list = catalog.value.borrow_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : BORROW_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, BORROW_SURFACE_STYLE_ALLOWED, dom)
})
const showApplySurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return APPLY_SURFACE_DOMAINS.has(dom)
})
const applySurfaceOptions = computed(() => {
  const list = catalog.value.apply_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : APPLY_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, APPLY_SURFACE_STYLE_ALLOWED, dom)
})
const showInteractSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return INTERACT_SURFACE_DOMAINS.has(dom)
})
const interactSurfaceOptions = computed(() => {
  const list = catalog.value.interact_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : INTERACT_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, INTERACT_SURFACE_STYLE_ALLOWED, dom)
})
const showFollowSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return FOLLOW_SURFACE_DOMAINS.has(dom)
})
const followSurfaceOptions = computed(() => {
  const list = catalog.value.follow_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : FOLLOW_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, FOLLOW_SURFACE_STYLE_ALLOWED, dom)
})
const showRepairSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return REPAIR_SURFACE_DOMAINS.has(dom)
})
const repairSurfaceOptions = computed(() => {
  const list = catalog.value.repair_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : REPAIR_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, REPAIR_SURFACE_STYLE_ALLOWED, dom)
})
const showApproveSurface = computed(() => {
  const dom = form.domain || p.value?.domain || ''
  return APPROVE_SURFACE_DOMAINS.has(dom)
})
const approveSurfaceOptions = computed(() => {
  const list = catalog.value.approve_surface_styles || []
  const mapped = list
    .map((x) => ({ label: x.label || x.id, value: x.id }))
    .filter((x) => !!x.value)
  const base = mapped.length ? mapped : APPROVE_SURFACE_FALLBACK
  const dom = form.domain || p.value?.domain || ''
  return filterSurfaceOptions(base, APPROVE_SURFACE_STYLE_ALLOWED, dom)
})
watch(
  () => [
    form.domain,
    p.value?.domain,
    form.tradeSurfaceStyle,
    form.reserveSurfaceStyle,
    form.borrowSurfaceStyle,
    form.applySurfaceStyle,
    form.interactSurfaceStyle,
    form.followSurfaceStyle,
    form.repairSurfaceStyle,
    form.approveSurfaceStyle,
  ],
  () => {
    const dom = form.domain || p.value?.domain || ''
    form.tradeSurfaceStyle = clampSurfaceStyle(
      form.tradeSurfaceStyle,
      TRADE_SURFACE_STYLE_ALLOWED,
      TRADE_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'shelfgrid',
    )
    form.reserveSurfaceStyle = clampSurfaceStyle(
      form.reserveSurfaceStyle,
      RESERVE_SURFACE_STYLE_ALLOWED,
      RESERVE_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'slotstrip',
    )
    form.borrowSurfaceStyle = clampSurfaceStyle(
      form.borrowSurfaceStyle,
      BORROW_SURFACE_STYLE_ALLOWED,
      BORROW_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'bookshelf',
    )
    form.applySurfaceStyle = clampSurfaceStyle(
      form.applySurfaceStyle,
      APPLY_SURFACE_STYLE_ALLOWED,
      APPLY_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'eventposter',
    )
    form.interactSurfaceStyle = clampSurfaceStyle(
      form.interactSurfaceStyle,
      INTERACT_SURFACE_STYLE_ALLOWED,
      INTERACT_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'profilegrid',
    )
    form.followSurfaceStyle = clampSurfaceStyle(
      form.followSurfaceStyle,
      FOLLOW_SURFACE_STYLE_ALLOWED,
      FOLLOW_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'dossier',
    )
    form.repairSurfaceStyle = clampSurfaceStyle(
      form.repairSurfaceStyle,
      REPAIR_SURFACE_STYLE_ALLOWED,
      REPAIR_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'ticketfeed',
    )
    form.approveSurfaceStyle = clampSurfaceStyle(
      form.approveSurfaceStyle,
      APPROVE_SURFACE_STYLE_ALLOWED,
      APPROVE_SURFACE_DOMAIN_DEFAULTS,
      dom,
      'typelist',
    )
  },
)
const persistenceDeviant = computed(() => {
  if (!p.value) return false
  return (form.persistence || 'jdbc') !== (p.value.recommended_persistence || 'jdbc')
})
const securityDeviant = computed(() => {
  if (!p.value) return false
  return securityOn(form.springSecurity) !== securityOn(p.value.recommended_spring_security)
})
const aiAssistantDeviant = computed(() => {
  if (!p.value) return false
  return aiAssistantOn(form.aiAssistant) !== aiAssistantOn(p.value.recommended_ai_assistant)
})
const matchPath = computed(() => {
  const mp = p.value?.spec?.match_path
  return mp && typeof mp === 'object' ? mp : {}
})
const sceneOptions = computed(() =>
  (matchPath.value.scene_options || []).map((o) => ({
    label: o.label || o.id,
    value: o.id,
  })),
)
const entryOptions = computed(() =>
  (matchPath.value.entry_options || []).map((o) => ({
    label: o.label || o.id,
    value: o.id,
  })),
)
const pathSceneDeviant = computed(() => {
  const mp = matchPath.value
  return Boolean(mp.scene && mp.recommended_scene && mp.scene !== mp.recommended_scene)
})
const pathEntryDeviant = computed(() => {
  const mp = matchPath.value
  return Boolean(mp.entry && mp.recommended_entry && mp.entry !== mp.recommended_entry)
})
const archDomainDeviant = computed(() => {
  if (!p.value) return false
  return (
    form.archetype !== p.value.recommended_arch
    || form.domain !== p.value.recommended_domain
  )
})
const deviant = computed(() => {
  if (!p.value) return false
  return (
    archDomainDeviant.value
    || persistenceDeviant.value
    || securityDeviant.value
    || aiAssistantDeviant.value
    || pathSceneDeviant.value
    || pathEntryDeviant.value
    || Boolean(matchPath.value.deviant)
  )
})
/** 交叉题：推荐能力路径并集（多 ARCH） */
const recommendedArchesText = computed(() => {
  const arches = p.value?.spec?.archetypes
  if (!Array.isArray(arches) || arches.length < 2) return ''
  const labels = arches.map((id) => {
    const hit = (catalog.value.archetypes || []).find((x) => x.id === id)
    return hit?.label || id
  })
  return labels.join(' + ')
})
const displayConf = computed(() => (deviant.value ? 0.41 : (p.value?.confidence || 0)))
/** 低置信 / 没判死的通用壳：确认前须勾「已人工核域」。
 *  只有命中里写了「已改用通用壳」才免勾，人看说明再确认。 */
const needsDomainAck = computed(() => {
  const conf = Number(displayConf.value ?? 1)
  const dom = form.domain || p.value?.domain || ''
  if (dom === 'DOM-GENERIC') return matchEvidence.value.downgradeKind !== 'dual_path'
  return conf < 0.75
})
const matchPillClass = computed(() => {
  if (deviant.value) return 'pill-red'
  if (unlocked.value) return 'pill-amber'
  return 'pill-green'
})
const matchPillText = computed(() => {
  if (deviant.value) return '已偏离推荐'
  if (unlocked.value) return '已解锁'
  return '已锁定推荐'
})
const matchWarnings = computed(() => {
  const spec = p.value?.spec || {}
  const stackWarn = spec.match_meta?.stack?.warnings
  if (Array.isArray(stackWarn) && stackWarn.length) {
    return [...stackWarn, ...((Array.isArray(spec.match_warnings) && spec.match_warnings) || [])]
  }
  if (Array.isArray(spec.match_warnings) && spec.match_warnings.length) return spec.match_warnings
  return (spec.hits || []).filter((h) => typeof h === 'string' && h.startsWith('提示：'))
})
const preGenStackWarnings = computed(() => {
  const spec = p.value?.spec || {}
  const stackWarn = spec.match_meta?.stack?.warnings
  return Array.isArray(stackWarn) ? stackWarn : []
})
const preGenTechDual = computed(() => {
  if (!p.value) return ''
  const stack = p.value.spec?.match_meta?.stack
  if (!stack || typeof stack !== 'object') return ''
  const parts = []
  const chosen = String(p.value.persistence || 'jdbc')
  const rec = String(p.value.recommended_persistence || chosen)
  if (stack.persistence_hint && stack.persistence_hint !== chosen) {
    parts.push(`持久层 · 开题：${stack.persistence_hint} · 拟选：${chosen}`)
  } else if (rec && rec !== chosen) {
    parts.push(`持久层 · 推荐：${rec} · 拟选：${chosen}`)
  }
  if (stack.security_hint != null && stack.security_hint !== p.value.spring_security) {
    parts.push(`Security · 开题：${stack.security_hint ? '是' : '否'} · 拟选：${p.value.spring_security ? '是' : '否'}`)
  }
  const recAi = stack.recommended_ai_assistant
  if (recAi != null && !!recAi !== !!p.value.ai_assistant) {
    parts.push(`AI助手 · 开题推荐：${recAi ? '开' : '关'} · 拟选：${p.value.ai_assistant ? '开' : '关'}`)
  }
  return parts.join(' · ')
})
const preGenReady = computed(() => {
  const d = proposalDiff.value
  if (!d) return false
  if (d.ready === true) return true
  return !!d.ok && !(d.unmatched_proposal || []).length
})
/** 易混近邻 / 关键词 ≠ 推荐时双显（周报 vs 投递等） */
const narrativeDualText = computed(() => {
  if (!p.value) return ''
  const kwArch = matchMeta.value?.keyword_arch
  const kwDom = matchMeta.value?.keyword_domain
  const recArch = p.value.recommended_arch
  const recDom = p.value.recommended_domain
  if (kwArch && kwDom && (kwArch !== recArch || kwDom !== recDom)) {
    return `关键词 ${kwArch} × ${kwDom}；系统推荐 ${recArch} × ${recDom}`
  }
  const pairMap = {
    'DOM-INTERN': ['DOM-RECRUIT', '易混近邻：招聘投递（DOM-RECRUIT）— 本题是交周报/在岗填报，不是投简历找岗'],
    'DOM-RECRUIT': ['DOM-INTERN', '易混近邻：实习周报（DOM-INTERN）— 本题是岗→投递→初筛，不是在岗周报'],
    'DOM-ACTIVITY': ['DOM-COURSE', '易混近邻：选课学分（DOM-COURSE）— 本题是活动报名占名额，不是选课'],
    'DOM-COURSE': ['DOM-ACTIVITY', '易混近邻：活动报名（DOM-ACTIVITY）— 本题是选课学分，不是社团志愿报名'],
    'DOM-ATTEND': ['DOM-EVENT', '易混近邻：健康打卡/上报（DOM-EVENT）— 本题是请销假单据，不是晨午检'],
    'DOM-EVENT': ['DOM-ATTEND', '易混近邻：请假考勤（DOM-ATTEND）— 本题是上报/随访/巡检，不是请销假'],
    'DOM-HOSPITAL': ['DOM-LOST', '易混近邻：领养认领（DOM-LOST）— 本题是挂号/预约时段，不是领养'],
    'DOM-LOST': ['DOM-HOSPITAL', '易混近邻：宠物医院挂号（DOM-HOSPITAL）— 本题是认领/领养申请，不是门诊'],
    'DOM-INSTRUMENT': ['DOM-MEETING', '易混近邻：纯场地预约（DOM-MEETING）— 本题是仪器借+机时一体'],
    'DOM-BED': ['DOM-DORM', '易混近邻：宿舍报修（DOM-DORM）— 本题是床位分配/调宿，不是报修'],
    'DOM-DORM': ['DOM-BED', '易混近邻：床位调宿（DOM-BED）— 本题是宿舍报修工单，不是分床'],
  }
  const oos = p.value.spec?.out_of_mvp || []
  if (recDom === 'DOM-COURSE' && Array.isArray(oos) && oos.some((x) => String(x).includes('排课'))) {
    return '开题拟选排课引擎 · 实包为选课占名额与冲突检测（无自动排课）'
  }
  const pair = pairMap[recDom]
  if (!pair) return ''
  const [neighbor, tip] = pair
  const alts = matchMeta.value?.alts
  const altHit = Array.isArray(alts) && alts.some((a) => a?.domain === neighbor)
  const tipHit = (matchWarnings.value || []).some(
    (w) => typeof w === 'string' && (w.includes(neighbor) || w.includes('请人工确认') || w.includes('排课')),
  )
  return altHit || tipHit ? tip : ''
})
const keywordHits = computed(() =>
  (p.value?.spec?.hits || []).filter((h) => typeof h === 'string' && !h.startsWith('提示：')),
)
function warningText(w) {
  return String(w || '').replace(/^提示：/, '')
}
const confirmHint = computed(() => {
  if (deviant.value) return '确认按当前骨架 / 领域 / 持久层 / 鉴权生成。'
  return '已核对骨架、领域与本期范围，确认后开始生成。'
})
const canDownload = computed(() => projectIsDownloadable(p.value))
const downloadZipLabel = computed(() => (p.value?.status === 'generating' ? '生成中…' : '下载 ZIP'))
const downloadBlockedReason = computed(() => p.value?.download_blocked_reason || '')
const zipLockHint = computed(() =>
  canDownload.value ? '质量检查已通过 · 可下载' : (downloadBlockedReason.value || '暂锁定'),
)
const deliveryMark = computed(() => String(p.value?.delivery_mark || 'none'))
const deliveryBusy = ref(false)
const canMarkReady = computed(() =>
  canDownload.value
  && ['generated', 'running'].includes(p.value?.status)
  && deliveryMark.value === 'none',
)
/** 已审待发暂存，或质检可下时一步标已发出 */
const canMarkDelivered = computed(() =>
  deliveryMark.value === 'ready'
  || (
    deliveryMark.value === 'none'
    && canDownload.value
    && ['generated', 'running'].includes(p.value?.status)
  ),
)
const canDownloadAndDeliver = computed(() =>
  deliveryMark.value === 'ready' && canDownload.value,
)
const canUndoDelivery = computed(() =>
  deliveryMark.value === 'ready' || deliveryMark.value === 'delivered',
)
const undoDeliveryLabel = computed(() =>
  deliveryMark.value === 'delivered' ? '撤回已发出' : '撤回待发',
)
const genSuccessBannerTitle = computed(() => {
  if (deliveryMark.value === 'delivered' || deliveryMark.value === 'ready') {
    const base = deliveryMarkLabel(deliveryMark.value)
    return genState.value === 'live' ? `${base} · 预览运行中` : base
  }
  return genState.value === 'live'
    ? '已生成 · 预览运行中'
    : '生成完成 · 质量检查已通过 · 可下载'
})
const genSuccessBannerHint = computed(() => {
  if (deliveryMark.value === 'delivered') return '已发给学生。重新生成会清掉履约标记。'
  if (deliveryMark.value === 'ready') return '人工已审过。发出时用页头「下载并发出」。'
  return '机器质检已通过。履约请用页头：直接「标记已发出」，或先「暂存待发」。'
})
const failedBannerTitle = computed(() => bakeFailBannerTitle(currentJob.value?.error))

const deleteBlocked = computed(() => {
  if (!p.value) return true
  if (p.value.status === 'running' || p.value.status === 'generating') return true
  if (p.value.backend_running || p.value.frontend_running) return true
  const be = rt.backend_status
  const fe = rt.frontend_status
  if (['starting', 'healthy', 'stopping'].includes(be) || ['starting', 'healthy', 'stopping'].includes(fe)) {
    return true
  }
  return false
})
const deleteBlockedReason = computed(() =>
  deleteBlocked.value ? '运行中或生成中 · 停止后再删除' : '',
)

const statusLabel = computed(() =>
  projectStatusLabel(p.value?.status, {
    zipReady: canDownload.value,
    deliveryMark: deliveryMark.value,
    blockedReason: downloadBlockedReason.value,
    reviewStatus: p.value?.delivery_review?.review?.status || '',
  }),
)
const statusPill = computed(() =>
  projectStatusPill(p.value?.status, {
    zipReady: canDownload.value,
    deliveryMark: deliveryMark.value,
    blockedReason: downloadBlockedReason.value,
    reviewStatus: p.value?.delivery_review?.review?.status || '',
  }),
)

const jobInFlight = computed(() => {
  const st = String(currentJob.value?.status || '')
  return st === 'queued' || st === 'running'
})

const genState = computed(() => {
  if (!p.value) return 'idle'
  if (p.value.status === 'generating' || jobInFlight.value) return 'running'
  if (p.value.status === 'running') return 'live'
  if (p.value.status === 'generated') return 'success'
  if (p.value.status === 'failed') return 'failed'
  return 'idle'
})

const showJobSteps = computed(() => {
  const steps = currentJob.value?.steps || []
  if (!steps.length) return false
  if (jobInFlight.value) return true
  return ['running', 'failed', 'success', 'live'].includes(genState.value)
})

/** 重生中：工程目录在改写，导出类对照操作冻结 */
const artifactsFrozen = computed(() => genState.value === 'running')
const artifactsFrozenReason = '工程正在重新生成，完成后可再打开'
/** 跟黄框同一套：按当前 schema 展示名现算，不盲信接口 er_gap_count（有建议未勾时也会计） */
const schemaErGapCount = computed(() => countErGapsFromSchema(schema.value))
const schemaErGapTitle = computed(() => {
  const hint = firstErGapHint(schema.value)
  const base = '展示名仍含英文；有「建议」也须点勾写入。改完点勾或回车保存'
  return hint ? `${base} · 例：${hint}` : base
})

/** 物理全量 ≠ 概念 6～15：同源 summary，禁止拿壳表总数打红「不符合」 */
const schemaTableSummary = computed(() => {
  const s = schema.value?.table_summary
  if (s && typeof s === 'object') return s
  const tables = (schema.value?.tables || []).filter(
    (t) => t && !t.role_of && !String(t.name || '').includes(':'),
  )
  const conceptual = (schema.value?.conceptual_entities || []).filter(Boolean)
  const n = conceptual.length || tables.length
  return {
    physical: tables.length,
    business: tables.length,
    shell: 0,
    conceptual: conceptual.length,
    comfort_n: n,
    comfort_min: 6,
    comfort_max: 15,
    comfort_ok: n >= 6 && n <= 15,
    comfort_basis: conceptual.length ? 'conceptual' : 'business',
  }
})

async function putErLabelPatch(body) {
  if (!p.value?.id || artifactsFrozen.value || erLabelSaving.value) return null
  erLabelSaving.value = true
  try {
    const res = await api.putErLabels(p.value.id, body)
    schema.value = res
    return res
  } catch (e) {
    toastApiError(e, '保存中文名失败')
    return null
  } finally {
    erLabelSaving.value = false
  }
}

async function commitTableZh(t, inputEl) {
  const el = inputEl
  const next = String(el?.value || '').trim()
  const prev = String(t?.label || '').trim()
  if (!next || next === prev) {
    if (el && t) el.value = t.label || ''
    return
  }
  if (labelLooksLatin(next)) {
    message.warning('请填纯中文短名')
    if (el) el.value = t.label || ''
    return
  }
  const ok = await putErLabelPatch({ tables: { [t.name]: next } })
  if (ok) message.success('已保存表中文名')
  else if (el) el.value = t.label || ''
}

async function commitColZh(t, c, inputEl) {
  const el = inputEl
  let next = String(el?.value || '').trim()
  const prev = String(c?.label || '').trim()
  const suggested = String(c?.suggested_zh || '').trim()
  // 输入框可能正显示建议中文，但 label 仍英文：点勾应写入建议
  if ((!next || next === prev || labelLooksLatin(next)) && suggested && !labelLooksLatin(suggested)) {
    next = suggested
  }
  if (!next || next === prev) {
    if (el && c) el.value = c.label || ''
    return
  }
  if (labelLooksLatin(next)) {
    message.warning('请填纯中文短名')
    if (el) el.value = c.label || ''
    return
  }
  // 角色逻辑实体（sys_user:user）列补丁归物理表，否则保存了盖不上
  const tableKey = t.role_of || t.name
  const ok = await putErLabelPatch({ columns: { [tableKey]: { [c.name]: next } } })
  if (ok) message.success('已保存列中文名')
  else if (el) el.value = c.label || ''
}

async function commitRelZh(r, inputEl) {
  const el = inputEl
  const next = String(el?.value || '').trim()
  const prev = String(r?.label || r?.name || '').trim()
  if (!next || next === prev) {
    if (el && r) el.value = r.label || r.name || ''
    return
  }
  if (labelLooksLatin(next)) {
    message.warning('请填纯中文短名')
    if (el) el.value = r.label || r.name || ''
    return
  }
  const key = r.name || `${r.left}|${r.right}|${r.via}`
  const ok = await putErLabelPatch({ relations: { [key]: next } })
  if (ok) message.success('已保存联系中文名')
  else if (el) el.value = r.label || r.name || ''
}

const cardOptions = ['1', 'n', 'm']

function cardTitle(r, side) {
  if (artifactsFrozen.value) return artifactsFrozenReason
  const sug =
    side === 'left'
      ? r?.card_left_suggested || r?.card_left || '1'
      : r?.card_right_suggested || r?.card_right || 'n'
  const cur = side === 'left' ? r?.card_left : r?.card_right
  if (String(cur || '') === String(sug || '')) return `推荐 ${sug}（推断）`
  return `已手改；推荐仍为 ${sug}`
}

async function commitRelCard(r, field, value) {
  const next = String(value || '').trim().toLowerCase()
  if (!cardOptions.includes(next)) {
    message.warning('联系类型仅允许 1 / n / m')
    return
  }
  const prev = String(r?.[field] || '').trim().toLowerCase()
  if (next === prev) return
  const key = r.name || `${r.left}|${r.right}|${r.via}`
  const payload = {
    card_left: field === 'card_left' ? next : String(r.card_left || '1'),
    card_right: field === 'card_right' ? next : String(r.card_right || 'n'),
  }
  const ok = await putErLabelPatch({ relation_cards: { [key]: payload } })
  if (ok) message.success('已保存联系类型')
}

/** 已有工程产物（含运行中 / 失败），匹配页不再当首次门禁 */
const alreadyBaked = computed(() =>
  ['success', 'live', 'failed'].includes(genState.value),
)

const showSoftBakePanel = computed(() => {
  if (!p.value || genState.value === 'running') return false
  return !!(p.value.match_confirmed || alreadyBaked.value)
})

const softBakeHint = computed(() =>
  genState.value === 'idle'
    ? '先选行业底皮；不信默认再可选盖主色/点缀。示意只有一套'
    : '底皮 + 可选壳色自配。选项即时保存；点下方按钮写入工程',
)
const shellColorCustomized = computed(
  () => !!(form.shellBrandSwatch || form.shellAccentSwatch),
)
const softColorPreviewLabel = computed(() => {
  const themeLabel =
    themeChipOptions.value.find((t) => t.id === form.theme)?.label || form.theme || '当前底皮'
  if (shellColorCustomized.value) {
    return `生效示意（壳色已自配 · 底皮仍是「${themeLabel}」）`
  }
  return `生效示意（整页跟「${themeLabel}」）`
})
const softThemeHeadHint = computed(() =>
  shellColorCustomized.value
    ? '色块只换底皮氛围；点了会清空自配。示意里的主色/点缀以自配为准'
    : '先点一档作整页起点；不信默认再打开下方自配',
)

const softApplying = ref(false)

const specText = computed(() => JSON.stringify(p.value?.spec || {}, null, 2))
const proposal = computed(() => p.value?.spec?.proposal || {})
const matchMeta = computed(() => p.value?.spec?.match_meta || {})
const matchSourceLabel = computed(() => {
  const s = matchMeta.value?.source
  if (s === 'llm') return '大模型推荐'
  if (s === 'keyword') return '关键词'
  return ''
})
/** 匹配降级留痕：模型没生效时说明原因，避免把关键词兜底当成大模型推荐 */
const matchFallback = computed(() => {
  const f = matchMeta.value?.fallback
  if (!f || typeof f !== 'object') return { active: false, reason: '' }
  const reason = String(f.reason || '').trim()
  return { active: Boolean(reason), reason }
})
const matchAltsText = computed(() => {
  const alts = matchMeta.value?.alts
  if (!Array.isArray(alts) || !alts.length) return ''
  return alts
    .map((a) => {
      const label = a.label || `${a.archetype}×${a.domain}`
      const c = typeof a.confidence === 'number' ? a.confidence.toFixed(2) : ''
      return c ? `${label}(${c})` : label
    })
    .join('；')
})
/** 后端只读派生：把「壳的词」和「域的词」分开，避免把壳能接当成域对上 */
const matchEvidence = computed(() => {
  const ev = p.value?.spec?.match_evidence
  const pick = (k) => (Array.isArray(ev?.[k]) ? ev[k].filter((s) => typeof s === 'string') : [])
  if (!ev || typeof ev !== 'object') {
    return { domainHits: [], archHits: [], foreignHits: [], otherHits: [], foreignDomains: [], foreignTop: '', keywordDomain: '', keywordArch: '', downgradeKind: '', decisionNote: '', altDomains: [], altCount: 0, sameDomainOnly: false, shellOnly: false, archLabel: '', known: false }
  }
  const fdom = Array.isArray(ev.foreign_domains)
    ? ev.foreign_domains.filter((r) => r && typeof r === 'object')
    : []
  return {
    domainHits: pick('domain_hits'),
    archHits: pick('arch_hits'),
    foreignHits: pick('foreign_hits'),
    otherHits: pick('other_hits'),
    foreignDomains: fdom,
    foreignTop: typeof ev.foreign_top === 'string' ? ev.foreign_top : '',
    keywordDomain: typeof ev.keyword_domain === 'string' ? ev.keyword_domain : '',
    keywordArch: typeof ev.keyword_arch === 'string' ? ev.keyword_arch : '',
    downgradeKind: typeof ev.downgrade_kind === 'string' ? ev.downgrade_kind : '',
    decisionNote: typeof ev.decision_note === 'string' ? ev.decision_note : '',
    altDomains: pick('alt_domains'),
    altCount: Number(ev.alt_count || 0),
    sameDomainOnly: Boolean(ev.alts_same_domain_only),
    shellOnly: Boolean(ev.domain_evidence_only_shell),
    archLabel: typeof ev.arch_label === 'string' ? ev.arch_label : '',
    known: true,
  }
})
/** 证据构成：领域 / 形态 / 他域 / 未计入 的条数占比，用于替代单一置信度条 */
const evidenceTotal = computed(
  () =>
    matchEvidence.value.domainHits.length
    + matchEvidence.value.archHits.length
    + matchEvidence.value.foreignHits.length
    + matchEvidence.value.otherHits.length,
)
const evidencePct = computed(() => {
  const t = evidenceTotal.value || 1
  return {
    domain: (matchEvidence.value.domainHits.length / t) * 100,
    arch: (matchEvidence.value.archHits.length / t) * 100,
    foreign: (matchEvidence.value.foreignHits.length / t) * 100,
    other: (matchEvidence.value.otherHits.length / t) * 100,
  }
})
/** 依据主数字：本域证据为主；双主路径降级单子本域必为 0，改用他域（领域侧）计数 */
const evidenceLead = computed(() => {
  const ev = matchEvidence.value
  if (ev.downgradeKind === 'dual_path') return ev.foreignHits.length
  return ev.domainHits.length
})
const evidenceLeadTag = computed(() =>
  matchEvidence.value.downgradeKind === 'dual_path' ? '他域' : '',
)
/** 单子结论：一句判词 + 依据 + 该做什么（确定式；同材料必同结论） */
const matchVerdict = computed(() => {
  const ev = matchEvidence.value
  const dom = String(p.value?.domain || form.domain || '')
  const recDom = String(p.value?.recommended_domain || dom || '推荐域')
  // 只有规则原文写了「已改用通用壳」才免勾核域。人看这句话再确认。
  if (ev.downgradeKind === 'dual_path') {
    const from = ev.keywordDomain || '原领域'
    return {
      tone: 'ok',
      color: 'var(--green)',
      title: '通用壳 · 规则已保住主路径',
      why: ev.decisionNote || '行业皮盖不住开题里的另一条主路径，已改用通用壳。',
      action: `请看清上面这句话再确认。只做其中一条时，解锁改回 ${from}。`,
    }
  }
  if (dom === 'DOM-GENERIC' || recDom === 'DOM-GENERIC') {
    const top = Array.isArray(ev.foreignDomains) ? ev.foreignDomains[0] : null
    if (top && Number(top.count) >= 2) {
      return {
        tone: 'warn',
        color: 'var(--amber)',
        title: `落通用壳 · 材料指向 ${top.domain}`,
        why: `${top.count} 项行业锚点属于「${top.label}」（${top.domain}）：${(top.words || []).join(' / ')}，当前推荐域是通用壳。`,
        action: `解锁后二选一：改域为 ${top.domain}，或保留通用壳保多主路径并集；定完再勾「已人工核域」确认。`,
      }
    }
    return {
      tone: 'warn',
      color: 'var(--amber)',
      title: '落通用壳 · 须指定领域',
      why: '推荐域是通用壳，只能出通用增删改查，行业能力不成立。',
      action: '解锁后在「领域」里指定具体域；拿不准先比下方备选。',
    }
  }
  if (!ev.known) {
    return {
      tone: 'muted',
      color: 'rgba(140,140,140,.8)',
      title: '无匹配证据 · 需重跑匹配',
      why: '本单没有命中记录，判定无依据（多为早期建项或匹配未落库）。',
      action: '回材料页重跑匹配，再回来确认。',
    }
  }
  const d = ev.domainHits.length
  const a = ev.archHits.length
  if (d >= 2) {
    return {
      tone: 'ok',
      color: 'var(--green)',
      title: `域对上 · ${recDom}`,
      why: `${d} 项领域锚点命中：${ev.domainHits.join(' / ')}。`,
      action: '核对角色与主路径后勾选确认，可按推荐出包。',
    }
  }
  if (d === 1) {
    return {
      tone: 'warn',
      color: 'var(--amber)',
      title: '域存疑 · 需人工核域',
      why: `仅 1 项领域锚点命中：${ev.domainHits[0]}；另有 ${a} 项仅流程形态。`,
      action: '解锁核对领域，确认无误后勾「已人工核域」再生成。',
    }
  }
  return {
    tone: 'warn',
    color: 'var(--amber)',
    title: '仅形态对上 · 领域待定',
    why: `没有领域锚点命中，${a} 项证据全部来自流程形态（${ev.archLabel || '流程'}）。`,
    action: '须人工指定领域，不能按推荐直接出包。',
  }
})
/** 统一登录无身份选择时不展示身份控件样式，避免文案打架 */
const authEntryDisplay = computed(() => {
  const spec = p.value?.spec || {}
  const modeLabel = spec.auth_entry_mode_label || '—'
  const mode = spec.auth_entry_mode
  const needWidget = mode === 'role_pick' || mode === 'split_entry'
  if (needWidget && spec.auth_role_widget_label) {
    return `${modeLabel} · ${spec.auth_role_widget_label}`
  }
  return modeLabel
})
const zipFileName = computed(() => {
  const name = p.value?.spec?.zip_name || p.value?.spec?.match_meta?.zip_name
  return (typeof name === 'string' && name.endsWith('.zip')) ? name : 'thesis-app.zip'
})
/** Spec 角色文案：schema.roles / staff_posts[].label，不写死中文 */
const roleSpecText = computed(() => {
  const roles = p.value?.spec?.roles || []
  if (!roles.length) return '—'
  const byId = p.value?.spec?.schema?.roles || {}
  const posts = Array.isArray(byId.staff_posts) ? byId.staff_posts : []
  const postLabel = Object.fromEntries(
    posts.filter((x) => x?.id).map((x) => [x.id, x.label || x.id]),
  )
  return roles
    .map((id) => {
      const label = postLabel[id] || byId[id]?.label
      const kind = posts.find((x) => x?.id === id)?.kind
      const kindZh = kind === 'worker' ? '员工' : kind === 'clerk' ? '子管理' : ''
      if (label && kindZh) return `${id}（${label}·${kindZh}）`
      return label ? `${id}（${label}）` : id
    })
    .join('、')
})

const gateCols = [
  { title: '级别', key: 'level', width: 80, render: (r) => statusPillNode(r.level, 'pill-neutral') },
  { title: '检查项', key: 'label' },
  {
    title: '结果',
    key: 'ok',
    width: 100,
    render: (r) => {
      if (r.ok && r.warn) return statusPillNode('警告', 'pill-amber')
      return statusPillNode(r.ok ? '通过' : '未通过', r.ok ? 'pill-green' : 'pill-red')
    },
  },
  { title: '说明', key: 'desc' },
]
const gateRows = computed(() => {
  const g = p.value?.gates || {}
  // 含 p3c/p3d/p3copy/accept：否则 overall 被这些项卡住时 UI 看不见原因
  const keys = [
    'p0a', 'p0b', 'p1', 'p2', 'p3a', 'p3b', 'p3t', 'p3s', 'p3n', 'p3ac', 'p3lean', 'p3layout',
    'p3controls', 'p3q', 'p3copy', 'p3c', 'p3d', 'accept',
  ]
  const levels = {
    p0a: 'P0', p0b: 'P0', p1: 'P1', p2: 'P2',
    p3a: 'P3', p3b: 'P3', p3t: 'P3', p3s: 'P3', p3n: 'P3', p3ac: 'P3', p3lean: 'P3', p3layout: 'P3',
    p3controls: 'P3', p3q: 'P3', p3copy: 'P3', p3c: 'P3', p3d: 'P3', accept: 'P3',
  }
  return keys
    .filter((k) => g[k] != null)
    .map((k) => ({
      key: k,
      level: levels[k] || 'P3',
      label: g[k]?.label || k,
      ok: !!g[k]?.ok,
      warn: !!g[k]?.warn,
      desc: g[k]?.desc || '',
    }))
})

const copyGateHits = computed(() => {
  const hits = p.value?.gates?.p3copy?.detail?.hits
  if (!Array.isArray(hits)) return []
  return hits
    .filter((h) => h && typeof h === 'object')
    .map((h) => ({
      path: String(h.path || ''),
      bad: String(h.bad || ''),
      snippet: String(h.snippet || ''),
    }))
})
/** 门禁未过就显示清洗入口（不只依赖 hits 列表；旧数据可能缺 detail） */
const copyGateNeedsScrub = computed(() => {
  const g = p.value?.gates || {}
  if (g.p3copy?.ok === false) return true
  // 演示口吻同属学生可见脏文案，清洗按钮应露出
  if (g.p3s?.ok === false && (g.p3s?.detail?.demo_hits || []).length) return true
  return false
})
const checkCols = [
  { title: '清单项', key: 'name' },
  {
    title: '实现状态',
    key: 'result',
    render: (r) => {
      const m = CHECKLIST_RESULT[r.result] || CHECKLIST_RESULT.pending
      return statusPillNode(m.label, m.pill)
    },
  },
  {
    title: '说明',
    key: 'status',
    render: (r) => {
      // status 若只是 result 的英文 key，不再重复展示
      if (!r.status || CHECKLIST_RESULT[r.status]) return '—'
      return String(r.status)
    },
  },
]
const checkRows = computed(() => (p.value?.checklist || []).map((x) => ({
  name: x.name,
  result: x.result || (x.status === 'out_of_mvp' ? 'out_of_mvp' : 'pending'),
  status: x.status,
})))

/** 开：varchar(60)；关：类型 / 长度 分列 */
const TYPE_PAREN_KEY = 'gf-ops-schema-type-paren'
const typeParenMode = ref(
  (() => {
    try {
      const v = localStorage.getItem(TYPE_PAREN_KEY)
      if (v === '0' || v === 'false') return false
    } catch { /* ignore */ }
    return true
  })(),
)
watch(typeParenMode, (v) => {
  try {
    localStorage.setItem(TYPE_PAREN_KEY, v ? '1' : '0')
  } catch { /* ignore */ }
  thesisDbExportPayload.value = null
  if (showThesisDbExport.value) openThesisDbExport()
})

/** 解析 MySQL 类型 → 标准小写 + 可选长度参数 */
function parseMysqlType(raw) {
  const s = String(raw || '').trim()
  const m = s.match(/^([a-zA-Z][a-zA-Z0-9_]*)\s*(?:\(([^)]*)\))?/)
  if (!m) {
    const base = s.toLowerCase()
    return { base, len: '', full: base }
  }
  const base = m[1].toLowerCase()
  const len = (m[2] || '').replace(/\s+/g, '').trim()
  return { base, len, full: len ? `${base}(${len})` : base }
}

/**
 * 单表复制：制表符分隔，可贴进 Word「文本转换成表格」。
 * 随 typeParenMode：合并类型 或 类型/长度分列。
 */
function tableCopyText(t) {
  if (!t) return ''
  const title = squeezeCjkAlnumSpaces(
    t.label && t.label !== t.name
      ? `表${t.label}（${t.name}）`
      : `表${t.name}`,
  )
  const paren = typeParenMode.value
  const rows = paren
    ? [['字段名', '中文名', '数据类型', '外键']]
    : [['字段名', '中文名', '类型', '长度', '外键']]
  for (const c of t.columns || []) {
    const { base, len, full } = parseMysqlType(c.type)
    const fkMark = c.fk ? '是' : ''
    if (paren) {
      rows.push([c.name || '', c.label || c.name || '', full, fkMark])
    } else {
      rows.push([c.name || '', c.label || c.name || '', base, len, fkMark])
    }
  }
  const body = rows.map((cols) => cols.join('\t')).join('\n')
  return squeezeCjkAlnumSpaces(`${title}\n\n${body}`)
}

async function fetchThesisDbExport() {
  if (!p.value?.id) throw new Error('no project')
  const body = await api.getThesisDbExport(p.value.id, {
    typeParen: !!typeParenMode.value,
  })
  return body || {}
}

function thesisDbExportSliceKey(kind) {
  return kind === 'conceptual' || kind === 'logical' || kind === 'physical' ? kind : 'combined'
}

const thesisDbExportText = computed(() => {
  const body = thesisDbExportPayload.value || {}
  return String(body[thesisDbExportSliceKey(thesisDbExportKind.value)] || '').trim()
})

const thesisDbExportHtml = computed(() => {
  const body = thesisDbExportPayload.value || {}
  const key = thesisDbExportSliceKey(thesisDbExportKind.value)
  return String(body[`${key}_html`] || '').trim()
})

/** 弹窗预览：优先渲染 *_md（含主键下划线/外键波浪线），与下载 .md 同源 */
const thesisDbExportPreviewHtml = computed(() => {
  const body = thesisDbExportPayload.value || {}
  const key = thesisDbExportSliceKey(thesisDbExportKind.value)
  const mdSrc = String(body[`${key}_md`] || '').trim()
  if (mdSrc) return renderMarkdown(mdSrc)
  // 后备：旧缓存只有 html
  const raw = String(body[`${key}_html`] || '').trim()
  if (!raw) return ''
  const m = raw.match(/<body[^>]*>([\s\S]*?)<\/body>/i)
  return (m ? m[1] : raw).trim()
})

async function writeThesisClipboard(html, text) {
  await writeMaterialClipboard({
    html: String(html || '').trim(),
    text: String(text || '').trim(),
  })
}

/** 预览弹窗：一次拉同源稿，逻辑/物理/全文切换，复制与下载共用同一份 */
async function openThesisDbExport() {
  if (!p.value || thesisDbExportBusy.value || artifactsFrozen.value) return
  if (!schema.value?.tables?.length) return
  thesisDbExportBusy.value = true
  try {
    thesisDbExportPayload.value = await fetchThesisDbExport()
    if (!thesisDbExportKind.value) thesisDbExportKind.value = 'combined'
    showThesisDbExport.value = true
  } catch {
    message.error('加载库表论文稿失败')
  } finally {
    thesisDbExportBusy.value = false
  }
}

async function copyThesisDbExport(kind) {
  if (!p.value || artifactsFrozen.value) return
  const key =
    kind === 'conceptual' || kind === 'logical' || kind === 'physical' || kind === 'combined'
      ? kind
      : thesisDbExportSliceKey(thesisDbExportKind.value)
  try {
    let body = thesisDbExportPayload.value
    if (!body) {
      if (thesisDbExportBusy.value) return
      thesisDbExportBusy.value = true
      try {
        body = await fetchThesisDbExport()
        thesisDbExportPayload.value = body
      } finally {
        thesisDbExportBusy.value = false
      }
    }
    const text = String(body?.[key] || '').trim()
    const html = String(body?.[`${key}_html`] || '').trim()
    if (!text && !html) {
      message.warning('未生成库表论文稿')
      return
    }
    await writeThesisClipboard(html, text)
    const tip =
      key === 'conceptual'
        ? '已复制概念设计（可贴 4.6.1）'
        : key === 'logical'
          ? '已复制逻辑设计（可贴 4.6.2）'
          : key === 'physical'
            ? `已复制物理设计 HTML 表（${body.table_count || ''} 张，贴 Word 成表、禁折）`
            : `已复制全文 HTML（${body.table_count || ''} 张表；物理为固定列宽表）`
    message.success(tip)
  } catch {
    message.error('复制库表论文稿失败')
  }
}

async function downloadThesisDbExport() {
  if (!p.value || artifactsFrozen.value) return
  try {
    thesisDbExportBusy.value = true
    // 下载主路径：python-docx 真表；复制仍走 HTML <table>
    const url = api.thesisDbExportDocxUrl(p.value.id)
    const a = document.createElement('a')
    a.href = url
    a.download = `${p.value.id || 'db'}-物理设计表.docx`
    a.click()
    message.success('已开始下载物理设计 .docx（固定列宽、禁折）')
  } catch {
    message.error('下载物理设计 Word 失败')
  } finally {
    thesisDbExportBusy.value = false
  }
}

/** 表卡片折叠（点表头空白处切换；复制按钮自带 stop） */
const collapsedTables = ref({})
function isTableCollapsed(name) {
  return !!collapsedTables.value[name]
}
function toggleTable(name) {
  collapsedTables.value = {
    ...collapsedTables.value,
    [name]: !collapsedTables.value[name],
  }
}



async function load({ syncTab = false, lite = false, id: idOpt } = {}) {
  const id = idOpt || route.params.id
  loadError.value = ''
  if (!id || id === 'undefined' || id === 'null') {
    p.value = null
    detailCrumb.value = ''
    loadErrorCode.value = 404
    loadError.value = '项目 ID 无效'
    return
  }
  try {
    if (
      !lite
      && (
        !catalog.value.archetypes.length
        || !(catalog.value.portal_home_styles || []).length
      )
    ) {
      catalog.value = await getCatalog({
        force: !(catalog.value.portal_home_styles || []).length
          && !!catalog.value.archetypes.length,
      })
    }
    // 轮询：/poll 轻量投影合并进现有详情，保留 spec/gates 等大字段（P1）
    if (lite) {
      const poll = await api.getProjectPoll(id)
      p.value = { ...(p.value || {}), ...(poll || {}) }
    } else {
      p.value = await api.getProject(id)
    }
    detailCrumb.value = p.value.title || ''
    pollSyncHint.value = ''
    pollFailStreak.value = 0
    if (!lite) {
      form.archetype = p.value.archetype
      form.domain = p.value.domain
      form.persistence = p.value.persistence || p.value.spec?.persistence || 'jdbc'
      form.springSecurity = securityOn(p.value.spring_security ?? p.value.spec?.spring_security) ? 'on' : 'off'
      form.aiAssistant = aiAssistantOn(p.value.ai_assistant ?? p.value.spec?.ai_assistant) ? 'on' : 'off'
      form.scene = p.value.spec?.match_path?.scene || 'campus'
      form.entry = p.value.spec?.match_path?.entry || ''
      form.theme = p.value.theme
      form.chrome = p.value.spec?.chrome || 'soft'
      form.layout = p.value.spec?.layout || 'topbar'
      form.typeface = p.value.spec?.typeface || 'clean'
      form.portalHomeStyle =
        p.value.spec?.portal_home_style || defaultPortalHomeStyle(form.domain)
      form.contentSurfaceStyle = p.value.spec?.content_surface_style || 'folio'
      form.tradeSurfaceStyle = p.value.spec?.trade_surface_style || 'shelfgrid'
      form.reserveSurfaceStyle = p.value.spec?.reserve_surface_style || 'slotstrip'
      form.borrowSurfaceStyle = p.value.spec?.borrow_surface_style || 'bookshelf'
      form.applySurfaceStyle = p.value.spec?.apply_surface_style || 'eventposter'
      form.interactSurfaceStyle = p.value.spec?.interact_surface_style || 'profilegrid'
      form.followSurfaceStyle = p.value.spec?.follow_surface_style || 'dossier'
      form.repairSurfaceStyle = p.value.spec?.repair_surface_style || 'ticketfeed'
      form.approveSurfaceStyle = p.value.spec?.approve_surface_style || 'typelist'
      form.shellBrandSwatch = p.value.spec?.shell_brand_swatch || ''
      form.shellAccentSwatch = p.value.spec?.shell_accent_swatch || ''
      form.llm = p.value.llm_enabled ? 'on' : 'off'
      form.passwordHash = p.value.password_hash || 'none'
      unlocked.value = !p.value.match_locked
      ack.value = p.value.match_confirmed
      ackMainPath.value = p.value.match_confirmed
      ackDomainReview.value = p.value.match_confirmed
    }
    // 仅进入/切项目时同步主 tab；轮询禁止强切，否则无法停在日志/质检页
    if (syncTab) {
      tab.value = defaultTabForStatus(p.value.status)
      // 生成后默认落论文材料；二级默认论文材料卡
      if (tab.value === 'thesis') {
        artifactView.value = defaultDeliveryArtifactView(p.value)
      }
    }
    // P10：详情已回后并行拉 job / 论文材料 / PPT 状态，禁止串 await 叠墙钟
    const after = []
    if (!lite && p.value.workspace_path && tab.value === 'runtime') {
      after.push(refreshRuntime(id))
    }
    // 详情进页用按项目 poll，禁止全量 listJobs（P10）
    after.push(refreshJob({ silent: true }))
    // schema / 论文图 / API 在论文材料轨拉；质检交付不再挂对照
    if (!lite && tab.value === 'thesis') after.push(loadArtifactView())
    // 答辩 PPT 状态：非 lite 拉 status；仅 PPT 面才 loadDeck（勿在论文材料预取 404 deck）
    if (!lite) {
      initPptSkinSeed()
      after.push(
        refreshPptStatus({
          loadDeck: tab.value === 'ppt' || artifactView.value === 'ppt',
        }),
      )
    } else if (pptPhase.value === 'generating') {
      after.push(refreshPptStatus())
    }
    if (after.length) await Promise.all(after)
  } catch (e) {
    if (lite) {
      pollFailStreak.value += 1
      if (pollFailStreak.value >= 2) {
        const timedOut =
          e?.code === 'ECONNABORTED' ||
          /timeout/i.test(String(e?.message || ''))
        pollSyncHint.value = timedOut
          ? '状态刷新变慢（复制骨架等步骤较重），后台任务仍在跑，自动重试中…'
          : '状态同步暂时中断（后端可能在重载），后台任务仍在跑，自动重试中…'
      }
      return
    }
    p.value = null
    detailCrumb.value = ''
    const status = e?.response?.status
    loadErrorCode.value = status === 404 ? 404 : 500
    const detail = e?.response?.data?.detail
    loadError.value = (typeof detail === 'string' ? detail : '') || e?.message || '加载失败'
  }
}
pdCtx.load = load

async function reload() {
  stopPoll()
  fillLiveSnap.value = null
  const id = route.params.id
  // 生成中先进 /poll 出壳，避免全量详情扫盘堵在 bake 后；全量后台补
  if (id && id !== 'undefined' && id !== 'null') {
    try {
      const poll = await api.getProjectPoll(id)
      if (poll?.status === 'generating') {
        p.value = { ...(p.value || {}), ...(poll || {}) }
        detailCrumb.value = p.value.title || ''
        tab.value = defaultTabForStatus('generating')
        loadError.value = ''
        await refreshJob({ silent: true })
        startPoll()
        void load({ syncTab: false, lite: false }).catch(() => {})
        return
      }
    } catch {
      /* fall through 全量 */
    }
  }
  await load({ syncTab: true })
  if (p.value?.status === 'generating') startPoll()
}

async function loadSchema() {
  if (!p.value?.workspace_path) {
    schema.value = null
    return
  }
  artifactLoading.value = true
  try {
    schema.value = await api.getSchema(p.value.id)
  } catch {
    schema.value = null
  } finally {
    artifactLoading.value = false
  }
}

async function loadApis() {
  if (!p.value?.workspace_path) {
    apis.value = null
    return
  }
  artifactLoading.value = true
  try {
    apis.value = await api.getApis(p.value.id)
  } catch {
    apis.value = null
  } finally {
    artifactLoading.value = false
  }
}

function smokeStatusLabel(row) {
  if (!row) return '—'
  if (row.skip || row.error_source === 'skip') return '跳过'
  if (row.layer === 'reachability' || row.reachable) {
    if (!row.ok) return '失败'
    return '可达'
  }
  if (row.ok) return '通过'
  return '失败'
}

function smokePillClass(row) {
  if (!row) return 'pill-neutral'
  if (row.skip || row.error_source === 'skip') return 'pill-neutral'
  if (!row.ok) {
    if (row.error_source === 'factory') return 'pill-amber'
    return 'pill-red'
  }
  if ((row.layer === 'reachability' || row.reachable) && row.business_ok === false) {
    return 'pill-amber'
  }
  return 'pill-green'
}

function smokeRowClass(row) {
  if (!row) return ''
  if (row.skip || row.error_source === 'skip') return 'smoke-row-skip'
  if (row.error_source === 'factory' && !row.ok) return 'smoke-row-factory'
  if (row.error_source === 'student' && !row.ok) return 'smoke-row-student'
  if ((row.layer === 'reachability' || row.reachable) && row.business_ok === false) {
    return 'smoke-row-biz'
  }
  return ''
}

function smokeDetailText(row) {
  if (!row) return ''
  if (row.detail) return row.detail
  const body = row.student_body
  if (body && typeof body === 'object') {
    const data = body.data
    if (
      data &&
      typeof data === 'object' &&
      data.message != null &&
      (data.ok === false || body.message === 'ok' || body.message == null)
    ) {
      return String(data.message)
    }
    if (body.message != null && String(body.message) !== 'ok') {
      return String(body.message)
    }
    try {
      return typeof body === 'string' ? body : ''
    } catch {
      return ''
    }
  }
  if (row.http_status && !(row.layer === 'reachability' || row.reachable)) {
    return `HTTP ${row.http_status}`
  }
  return ''
}

function smokeDetailFromAxios(err) {
  const d = err?.response?.data?.detail
  if (d && typeof d === 'object') return d
  if (typeof d === 'string') return { message: d, error_source: 'factory' }
  return { message: err?.message || '冒烟请求失败', error_source: 'factory' }
}

async function runThesisDiagramAudit() {
  if (!p.value?.id || thesisAuditBusy.value || artifactsFrozen.value) return
  thesisAuditBusy.value = true
  try {
    const res = await api.runThesisDiagramAudit(p.value.id)
    const data = res?.data || res || {}
    thesisAuditReport.value = data
    const summary = res?.message || data.summary || '论文图对账完成'
    if (data.ok === false) message.warning(summary)
    else message.success(summary)
  } catch (e) {
    toastApiError(e, '论文图对账失败')
  } finally {
    thesisAuditBusy.value = false
  }
}

function _demoAccountsFromSpec() {
  const rows = p.value?.spec?.schema?.demoAccounts
  return Array.isArray(rows) ? rows.filter((r) => r && typeof r === 'object') : []
}

function _roleLabelForSmoke(role) {
  const id = String(role || '').trim()
  if (!id) return ''
  const byId = p.value?.spec?.schema?.roles || {}
  const lab = byId[id]?.label
  if (lab) return String(lab)
  if (id === 'user') return '用户端'
  if (id === 'admin') return '管理端'
  if (id === 'staff') return '受理端'
  return id
}

const apiSmokeRoleOptions = computed(() => {
  const demos = _demoAccountsFromSpec()
  const seen = new Set()
  const out = []
  for (const row of demos) {
    const role = String(row.role || '').trim()
    if (!role || seen.has(role)) continue
    seen.add(role)
    out.push({
      value: role,
      label: _roleLabelForSmoke(role),
      username: String(row.username || '').trim(),
      password: String(row.password || '').trim(),
    })
  }
  if (!out.length) {
    out.push(
      { value: 'user', label: _roleLabelForSmoke('user'), username: 'user', password: 'user123' },
      { value: 'admin', label: _roleLabelForSmoke('admin'), username: 'admin', password: 'admin123' },
    )
  } else if (![...seen].includes('user')) {
    out.unshift({
      value: 'user',
      label: _roleLabelForSmoke('user'),
      username: 'user',
      password: 'user123',
    })
  }
  return out
})

function applyApiSmokeDemoCreds(role) {
  const want = String(role || apiSmokeLoginAs.value || 'user').trim() || 'user'
  apiSmokeLoginAs.value = want
  const hit = apiSmokeRoleOptions.value.find((o) => o.value === want)
    || apiSmokeRoleOptions.value[0]
  if (!hit) return
  apiSmokeUsername.value = hit.username || ''
  apiSmokePassword.value = hit.password || ''
}

function onApiSmokeLoginAsChange(role) {
  apiSmokeCredsTouched.value = true
  applyApiSmokeDemoCreds(role)
}

function onApiSmokeCredFieldEdit() {
  apiSmokeCredsTouched.value = true
}

watch(
  () => [p.value?.id, p.value?.spec?.schema?.demoAccounts],
  () => {
    if (apiSmokeCredsTouched.value) return
    const opts = apiSmokeRoleOptions.value
    const prefer = opts.find((o) => o.value === 'user') || opts[0]
    if (prefer) applyApiSmokeDemoCreds(prefer.value)
  },
  { immediate: true },
)

async function runApiSmoke() {
  if (!p.value?.id || apiSmokeBusy.value) return
  apiSmokeBusy.value = true
  apiSmokeFactoryHint.value = ''
  apiSmokeResult.value = null
  try {
    const body = {
      username: String(apiSmokeUsername.value || '').trim() || undefined,
      password: String(apiSmokePassword.value || '').trim() || undefined,
      login_as: String(apiSmokeLoginAs.value || '').trim() || undefined,
    }
    const res = await api.smokeStudentApis(p.value.id, body)
    apiSmokeResult.value = res
  } catch (err) {
    const d = smokeDetailFromAxios(err)
    if (d.need_runtime || err?.response?.status === 409) {
      apiSmokeFactoryHint.value = d.message || '到运行页启动前后端预览'
    } else {
      apiSmokeFactoryHint.value = d.message || '冒烟失败'
    }
  } finally {
    apiSmokeBusy.value = false
  }
}

const copyScrubBusy = ref(false)
async function scrubStudentCopy() {
  if (!p.value?.id || copyScrubBusy.value || artifactsFrozen.value) return
  copyScrubBusy.value = true
  let wroteOk = false
  try {
    const res = await api.scrubStudentCopy(p.value.id)
    const data = res?.data || {}
    // 接口已成功：先用响应体对齐门禁/合卷提示，勿 await 整页 load（产物视图重、失败会误报清洗失败）
    const gates = { ...(p.value.gates || {}) }
    const prevCopy = gates.p3copy && typeof gates.p3copy === 'object' ? gates.p3copy : {}
    const prevSem = gates.p3s && typeof gates.p3s === 'object' ? gates.p3s : {}
    const prevLean = gates.p3lean && typeof gates.p3lean === 'object' ? gates.p3lean : {}
    if ('copy_ok' in data) {
      gates.p3copy = {
        ...prevCopy,
        ok: !!data.copy_ok,
        desc: data.copy_desc || prevCopy.desc || '',
        detail: {
          ...(prevCopy.detail && typeof prevCopy.detail === 'object' ? prevCopy.detail : {}),
          hits: Array.isArray(data.hits) ? data.hits : [],
        },
      }
    }
    if ('semantic_ok' in data) {
      gates.p3s = {
        ...prevSem,
        ok: !!data.semantic_ok,
        desc: data.semantic_desc || prevSem.desc || '',
        detail: {
          ...(prevSem.detail && typeof prevSem.detail === 'object' ? prevSem.detail : {}),
          demo_hits: Array.isArray(data.demo_hits) ? data.demo_hits : (prevSem.detail?.demo_hits || []),
        },
      }
    }
    if ('lean_ok' in data) {
      gates.p3lean = {
        ...prevLean,
        ok: !!data.lean_ok,
        desc: data.lean_desc || prevLean.desc || '',
      }
    }
    applyDeliveryReviewPanel({
      ...(p.value.delivery_review || {}),
      zip_stale: true,
      gates,
      zip_ready: false,
      download_blocked_reason:
        data.download_blocked_reason
        || p.value.download_blocked_reason
        || '工程已变更 · 验收后重打包再下载',
    })
    const ok = !!data.copy_ok && data.semantic_ok !== false
    message.success(
      ok
        ? '学生可见文案已清洗 · 请到质检交付验收后重打包'
        : (res?.message || '已尝试清洗 · 请看是否仍有命中'),
    )
    wroteOk = true
  } catch (err) {
    const timedOut =
      err?.code === 'ECONNABORTED' || /timeout/i.test(String(err?.message || ''))
    message.error(
      timedOut
        ? '清洗请求超时 · 服务端可能已成功，请刷新对齐状态'
        : err?.response?.data?.detail || err?.message || '清洗失败',
    )
  } finally {
    copyScrubBusy.value = false
  }
  // A2：权威投影放 busy 之后；失败不否定写成功
  if (wroteOk) {
    void refreshDeliveryReviewPanel().catch(() => {})
  }
}

/**
 * 交付复审投影写回：review 字段进 delivery_review；
 * gates/checklist/zip_ready 等升到详情顶层（质量检查 Tab / canDownload 读顶层）。
 */
function applyDeliveryReviewPanel(panel) {
  if (!p.value || !panel || typeof panel !== 'object') return
  const {
    gates,
    checklist,
    zip_ready,
    download_blocked_reason,
    status,
    delivery_mark,
    ...reviewFields
  } = panel
  const next = {
    ...p.value,
    delivery_review: {
      ...(p.value.delivery_review || {}),
      ...reviewFields,
      ...(gates && typeof gates === 'object' ? { gates } : {}),
      ...(Array.isArray(checklist) ? { checklist } : {}),
    },
  }
  if (gates && typeof gates === 'object') next.gates = gates
  if (Array.isArray(checklist)) next.checklist = checklist
  if (zip_ready !== undefined) next.zip_ready = !!zip_ready
  if (download_blocked_reason !== undefined) {
    next.download_blocked_reason = download_blocked_reason
  }
  if (status) next.status = status
  if (delivery_mark !== undefined) next.delivery_mark = delivery_mark
  p.value = next
}

async function refreshDeliveryReviewPanel() {
  if (!p.value?.id) return
  const panel = await api.getDeliveryReview(p.value.id)
  applyDeliveryReviewPanel(panel)
}

function goArtifacts(view = 'db') {
  const v = String(view || 'db')
  // 清洗/门禁/复审 → 质检交付工作台
  if (v === 'gates' || v === 'review' || v === 'delivery') {
    tab.value = 'artifacts'
    if (artifactView.value === 'gates' || artifactView.value === 'review') {
      artifactView.value = 'thesis'
    }
    void Promise.resolve().then(() => {
      if (typeof document !== 'undefined') {
        document.getElementById('delivery-workbench')?.scrollIntoView({
          behavior: 'smooth',
          block: 'start',
        })
      }
    })
    return
  }
  // 答辩 PPT → 独立主轨阶段
  if (v === 'ppt') {
    artifactView.value = 'ppt'
    tab.value = 'ppt'
    void loadPptDeck()
    return
  }
  // 库表 / 论文图 / API → 论文材料主轨
  artifactView.value = v
  tab.value = 'thesis'
  // 点阶段「论文材料」回材料卡；手调入口自行设 thesisSurface
  if (v === 'thesis') thesisSurface.value = 'cards'
  loadArtifactView()
}

const defensePpt = useDefensePpt({
  p,
  canDownload,
  tab,
  artifactView,
  goArtifacts,
})
const {
  pptStatus,
  pptDeck,
  pptJob,
  pptLoading,
  pptActing,
  pptPageIndex,
  pptCheckResult,
  showPptCheck,
  pptCover,
  pptSkin,
  pptPhase,
  pptEvidence,
  pptCoverComplete,
  pptHasDeck,
  pptBizDirty,
  pptCanGenerate,
  pptCanExport,
  pptDeckSummary,
  pptFingerprintHint,
  pptDirtyBanner,
  pptThemeOptions,
  pptLayoutOptions,
  pptMasterOptions,
  pptCurrentPage,
  refreshPptStatus,
  stopPptPoll,
  disposePpt,
  savePptCover,
  startPptGenerate,
  cancelPptGenerate,
  loadPptDeck,
  patchPptPage,
  savePptBullet,
  togglePptBulletLock,
  applyPptSkin,
  syncPptBiz,
  runPptCheck,
  exportPptx,
  capturePptScreenshot,
  uploadPptScreenshot,
  openPptCompare,
  goGeneratePpt,
  initPptSkinSeed,
} = defensePpt

async function loadArtifactView() {
  if (artifactView.value === 'api') await loadApis()
  else if (artifactView.value === 'db' || artifactView.value === 'thesis') {
    // P10：schema 与模块图元数据并行，少一截串行墙钟
    if (artifactView.value === 'thesis') {
      await Promise.all([loadSchema(), ensureModulesMeta()])
    } else {
      await loadSchema()
    }
  } else if (artifactView.value === 'ppt') await loadPptDeck()
  else {
    // 门禁数据已在项目上；顺带预热 schema
    await loadSchema()
  }
}

function onArtifactView(name) {
  if (name === 'api') loadApis()
  else if (name === 'db' || name === 'thesis') {
    loadSchema()
    if (name === 'thesis') ensureModulesMeta()
  } else if (name === 'ppt') loadPptDeck()
}

function isApiCollapsed(name) {
  return !!collapsedApis.value[name]
}

function toggleApi(name) {
  collapsedApis.value = {
    ...collapsedApis.value,
    [name]: !collapsedApis.value[name],
  }
}

const filteredApiGroups = computed(() => {
  const inv = apis.value
  if (!inv?.controllers?.length) return []
  const q = (apiQuery.value || '').trim().toLowerCase()
  const surface = apiSurface.value
  const groups = []
  for (const c of inv.controllers) {
    const endpoints = (c.endpoints || []).filter((ep) => {
      if (surface !== 'all' && ep.surface !== surface) return false
      if (!q) return true
      const blob = `${ep.method} ${ep.path} ${ep.handler} ${(ep.flow_keys || []).join(' ')} ${c.controller}`.toLowerCase()
      return blob.includes(q)
    })
    if (endpoints.length) groups.push({ ...c, endpoints })
  }
  return groups
})

function apiGroupCopyText(g) {
  return (g.endpoints || [])
    .map((ep) => `${ep.method} ${ep.path}`)
    .join('\n')
}

const apiCopyText = computed(() => {
  const groups = filteredApiGroups.value
  if (!groups.length) return ''
  return groups.map((g) => apiGroupCopyText(g)).filter(Boolean).join('\n')
})

async function fetchErSvg() {
  return svgFromPack(schema.value)
}

async function loadErPack() {
  if (!p.value) return
  const params = {
    mode: erMode.value,
    display: erDisplay.value === 'full' ? 'full' : 'sample',
  }
  if (erMode.value === 'part' && erEntity.value) params.entity = erEntity.value
  const body = await api.getEr(p.value.id, params)
  // 合并表清单，供分图实体下拉；保留 svg 在 schema 上供 svgFromPack
  schema.value = {
    ...(schema.value || {}),
    ...body,
    tables: body.tables || schema.value?.tables || [],
    conceptual_entities: body.conceptual_entities || schema.value?.conceptual_entities || [],
  }
  if (erMode.value === 'part' && !erEntity.value) {
    const opts = erEntityOptions.value
    if (opts.length) erEntity.value = opts[0].value
  }
  erSvgSource.value = svgFromPack(body)
}

async function openEr() {
  if (!p.value || erLoading.value || artifactsFrozen.value) return
  if (!erEntity.value) {
    const opts = erEntityOptions.value
    if (opts.length) erEntity.value = opts[0].value
  }
  erLoading.value = true
  try {
    await loadErPack()
    erLayoutKey.value += 1
    showEr.value = true
  } catch {
    message.error('无法加载 E-R 图')
  } finally {
    erLoading.value = false
  }
}

async function saveErView(payload) {
  if (!p.value || !payload?.svg) return
  const mode = payload.mode === 'part' ? 'part' : 'total'
  const entity = mode === 'part' ? (payload.entity || '') : ''
  const display = payload.display === 'full' || erDisplay.value === 'full' ? 'full' : 'sample'
  try {
    await api.putErView(p.value.id, {
      mode,
      entity,
      display,
      svg: payload.svg,
      reset: false,
    })
  } catch {
    /* 拦截器已提示 */
  }
}

async function rerouteErView(payload) {
  if (!p.value || erLoading.value) return
  const mode = 'total'
  const display = payload?.display === 'full' || erDisplay.value === 'full' ? 'full' : 'sample'
  const svg = payload?.svg || erSvgSource.value || ''
  if (!svg) {
    message.warning('没有可整理的图')
    return
  }
  erLoading.value = true
  try {
    await api.putErView(p.value.id, {
      mode,
      entity: '',
      display,
      svg,
      reset: false,
      reroute: true,
    })
    await loadErPack()
    erLayoutKey.value += 1
    message.success('已整理连线（框位未动）')
  } catch {
    message.error('整理连线失败')
  } finally {
    erLoading.value = false
  }
}

async function resetErLayout() {
  if (!p.value || erLoading.value) return
  erLoading.value = true
  try {
    const mode = erMode.value === 'part' ? 'part' : 'total'
    const entity = mode === 'part' ? (erEntity.value || '') : ''
    const display = erDisplay.value === 'full' ? 'full' : 'sample'
    await api.putErView(p.value.id, { mode, entity, display, svg: '', reset: true })
    await loadErPack()
    erLayoutKey.value += 1
    message.success('已恢复自动排版')
  } catch {
    message.error('无法恢复自动排版')
  } finally {
    erLoading.value = false
  }
}

async function reloadErSvg() {
  if (!p.value || erLoading.value) return
  erLoading.value = true
  try {
    await loadErPack()
    erLayoutKey.value += 1
  } catch {
    message.error('无法重新加载 E-R 图')
  } finally {
    erLoading.value = false
  }
}

const erEntityOptions = computed(() => {
  const tables = schema.value?.tables || []
  const conceptual = schema.value?.conceptual_entities
  const allow = Array.isArray(conceptual) && conceptual.length
    ? new Set(conceptual.map(String))
    : null
  return tables
    .filter((t) => {
      if (!t?.name) return false
      if (t.assoc_link || t.role_of) return false
      if (allow && !allow.has(t.name)) return false
      return true
    })
    .map((t) => ({
      value: t.name,
      label: t.label && t.label !== t.name ? `${t.label}（${t.name}）` : t.name,
    }))
})

const erDrawioUrl = computed(() => {
  if (!p.value?.id) return ''
  const params = {
    mode: erMode.value === 'part' ? 'part' : 'total',
    display: erDisplay.value === 'full' ? 'full' : 'sample',
  }
  if (params.mode === 'part' && erEntity.value) params.entity = erEntity.value
  return api.erDrawioUrl(p.value.id, params)
})

const erMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  const params = {
    mode: erMode.value === 'part' ? 'part' : 'total',
    display: erDisplay.value === 'full' ? 'full' : 'sample',
  }
  if (params.mode === 'part' && erEntity.value) params.entity = erEntity.value
  return api.erMmdUrl(p.value.id, params)
})

const erDownloadBase = computed(() => {
  const id = p.value?.id || 'er'
  if (erMode.value === 'part') {
    const ent = erEntity.value || 'entity'
    const lab = (schema.value?.tables || []).find((t) => t.name === ent)?.label
    const tag = lab && lab !== ent ? lab : ent
    return `${id}-er-实体属性-${tag}`
  }
  return `${id}-er-概念总图`
})

const modulesOk = computed(() => !!modulesMeta.value?.root || !!schema.value)
/** 已拉过图且闸绿才算可导出；未核验 ≠ 绿 */
const modulesLabelOk = computed(() => {
  const m = modulesMeta.value
  if (!m?.root) return false
  if (m.label_gate && m.label_gate.ok === false) return false
  return true
})
/** 工作区在、尚未拉过模块图——灰「待核验」，禁止假绿 */
const modulesLabelPending = computed(
  () => !!p.value?.workspace_path && !modulesMeta.value?.root,
)
/** 已拉过图且闸红——材料卡「文案红」、弹窗工厂提示 */
const modulesLabelRed = computed(() => {
  const m = modulesMeta.value
  return !!m?.root && m?.label_gate?.ok === false
})
const modulesLabelFindings = computed(() => {
  const raw = modulesMeta.value?.label_gate?.findings
  return Array.isArray(raw) ? raw : []
})
const modDrawioUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.modulesDrawioUrl(p.value.id, {
    layout: modulesLayout.value,
    expandDetails: modulesExpandDetails.value,
  })
})

const modMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.modulesMmdUrl(p.value.id, {
    layout: modulesLayout.value,
    expandDetails: modulesExpandDetails.value,
  })
})

const modDownloadBase = computed(() => {
  const id = p.value?.id || 'modules'
  const title = modulesMeta.value?.title || '功能模块图'
  const tag = modulesLayout.value === 'biz' ? '按业务' : '按身份'
  const fig = modulesMeta.value?.figures?.[modFigureIndex.value]
  const who = fig?.label ? `-${fig.label}` : ''
  return `${id}-模块图-${tag}${who}-${title}`
})

function moduleSvgAt(body, index = 0) {
  const figs = body?.figures
  if (Array.isArray(figs) && figs.length) {
    const i = Math.min(Math.max(0, index), figs.length - 1)
    if (figs[i]?.svg) return String(figs[i].svg)
  }
  return svgFromPack(body)
}

function applyModulesPack(body) {
  modulesMeta.value = body
  const figs = Array.isArray(body?.figures) ? body.figures : []
  if (modFigureIndex.value >= figs.length) modFigureIndex.value = 0
  modSvgSource.value = moduleSvgAt(body, modFigureIndex.value)
}

function svgFromPack(body, index = 0) {
  if (!body || typeof body !== 'object') return ''
  const diagrams = body.diagrams
  if (Array.isArray(diagrams) && diagrams[index]?.svg) return String(diagrams[index].svg)
  if (body.svg) return String(body.svg)
  return ''
}

async function fetchModSvg() {
  return svgFromPack(modulesMeta.value)
}


/** 材料页预检 label_gate：有工作区且未拉过图时拉一次（不弹窗） */
async function ensureModulesMeta({ force = false } = {}) {
  if (!p.value?.workspace_path || artifactsFrozen.value) return
  if (modulesMeta.value?.root && !force) return
  if (modLoading.value) return
  modLoading.value = true
  try {
    applyModulesPack(await api.getModules(p.value.id, {
      layout: modulesLayout.value,
      expandDetails: modulesExpandDetails.value,
      force,
    }))
  } catch {
    // 预检失败保持待核验，不打断材料页
  } finally {
    modLoading.value = false
  }
}

async function openModules() {
  if (!p.value || modLoading.value || artifactsFrozen.value) return
  modLoading.value = true
  try {
    // 曾文案红则强制重算（图缓存只跟 schema/spec，不跟 modules.py）
    const force = modulesLabelRed.value
    applyModulesPack(await api.getModules(p.value.id, {
      layout: modulesLayout.value,
      expandDetails: modulesExpandDetails.value,
      force,
    }))
    modLayoutKey.value += 1
    showModules.value = true
  } catch {
    message.error('无法加载功能模块图')
  } finally {
    modLoading.value = false
  }
}

const implPlain = computed(() => {
  const fromShots = String(implShots.value?.chapter5_plain || '').trim()
  if (fromShots) return fromShots
  return String(modulesMeta.value?.chapter5_plain || '').trim()
})

const implFigures = computed(() => {
  const rows = implShots.value?.figures
  return Array.isArray(rows) ? rows : []
})

const implShotsOk = computed(() => implShots.value?.ok === true)

const implCaptureProgress = computed(() => {
  const pr = implShots.value?.progress
  if (!pr || typeof pr !== 'object') return null
  return pr
})

const implCaptureProgressText = computed(() => {
  const pr = implCaptureProgress.value
  if (!pr) return ''
  const done = Number(pr.done || 0)
  const total = Number(pr.total || 0)
  const detail = String(pr.detail || '').trim()
  if (total > 0) {
    return detail ? `采图 ${done}/${total} · ${detail}` : `采图 ${done}/${total}`
  }
  return detail || (pr.status === 'running' ? '采图中…' : '')
})

function stopImplProgressPoll() {
  if (_implProgressTimer) {
    clearInterval(_implProgressTimer)
    _implProgressTimer = null
  }
}

function startImplProgressPoll() {
  stopImplProgressPoll()
  if (!p.value?.id) return
  _implProgressTimer = setInterval(async () => {
    if (!p.value?.id || !implCaptureBusy.value) {
      stopImplProgressPoll()
      return
    }
    try {
      // 轻量进度：禁止走 getImplShots（曾默认 force 全量重算，预览会被拖反复热更）
      const body = await api.getImplShotsProgress(p.value.id)
      if (body && typeof body === 'object') {
        implShots.value = {
          ...(implShots.value || {}),
          progress: body.progress,
          preview_ok: body.preview_ok,
        }
      }
    } catch {
      /* 轮询失败不打断采图请求 */
    }
  }, 1200)
}

const implShotImageSrc = computed(() => {
  const id = p.value?.id
  if (!id) return () => ''
  const bust = String(implShots.value?.captured_at || Date.now())
  return (figureNo) => {
    const n = Number(figureNo)
    if (!n) return ''
    return `${api.implShotImageUrl(id, n)}?t=${encodeURIComponent(bust)}`
  }
})

async function refreshImplShots({ force = false, quiet = false } = {}) {
  if (!p.value) return null
  try {
    const body = await api.getImplShots(p.value.id, {
      layout: modulesLayout.value,
      expandDetails: modulesExpandDetails.value,
      force,
    })
    // 齐度/打开：进入等操作态，不带上次采图失败红字与进度残骸
    implShots.value = { ...body, error: '', progress: null }
    applyImplCredsSuggest(body)
    if (body?.chapter5_plain && modulesMeta.value) {
      modulesMeta.value = { ...modulesMeta.value, chapter5_plain: body.chapter5_plain }
    }
    return body
  } catch (e) {
    if (!quiet) message.error(apiErrorMessage(e, '无法加载系统实现'))
    throw e
  }
}

async function openImpl() {
  if (!p.value || modLoading.value || artifactsFrozen.value) return
  modLoading.value = true
  try {
    const body = await refreshImplShots({ force: modulesLabelRed.value, quiet: true })
    const plain = String(body?.chapter5_plain || '').trim()
    if (!plain && !(Array.isArray(body?.figures) && body.figures.length)) {
      message.warning('未生成系统实现正文')
      return
    }
    showImpl.value = true
  } catch (e) {
    message.error(apiErrorMessage(e, '无法加载系统实现'))
  } finally {
    modLoading.value = false
  }
}

async function captureImpl() {
  if (!p.value || implCaptureBusy.value || artifactsFrozen.value) return
  const u = String(implCreds.value.user?.username || '').trim()
  const up = String(implCreds.value.user?.password || '')
  const a = String(implCreds.value.admin?.username || '').trim()
  const ap = String(implCreds.value.admin?.password || '')
  const s = String(implCreds.value.staff?.username || '').trim()
  const sp = String(implCreds.value.staff?.password || '')
  if (!u || !up) {
    message.warning('请填写用户端账号和密码（可先点刷新齐度回显建议再改）')
    return
  }
  if (implHasStaff.value && (!s || !sp)) {
    message.warning('本题有岗位端，请填写岗位账号和密码')
    return
  }
  implCaptureBusy.value = true
  startImplProgressPoll()
  try {
    const body = await api.captureImplShots(p.value.id, {
      layout: modulesLayout.value,
      expandDetails: modulesExpandDetails.value,
      onlyMissing: implOnlyMissing.value !== false,
      creds: {
        user: { username: u, password: up },
        ...(a && ap ? { admin: { username: a, password: ap } } : {}),
        ...(s && sp ? { staff: { username: s, password: sp } } : {}),
      },
    })
    implShots.value = body
    applyImplCredsSuggest(body)
    const n = Array.isArray(body?.capture?.captured) ? body.capture.captured.length : 0
    const skipN = Array.isArray(body?.capture?.skipped_existing)
      ? body.capture.skipped_existing.length
      : 0
    const fail = Array.isArray(body?.capture?.failed) ? body.capture.failed.length : 0
    if (body?.ok) {
      if (n === 0 && skipN > 0) message.success(`缺图已齐（跳过已有 ${skipN} 张）`)
      else message.success(`已采齐系统实现图（新采 ${n} 张${skipN ? ` · 跳过 ${skipN}` : ''}）`)
    } else if (n) {
      message.warning(`已采 ${n} 张，仍缺 ${body?.missing_count || fail} 张`)
    } else {
      message.error(body?.error || '采图失败 · 请用工厂「运行」起预览后再试')
    }
  } catch (e) {
    // silent 请求：只在这里弹一次；红字仅本次采图失败才出现（打开弹层不回显旧失败）
    const msg = apiErrorMessage(e, '采图失败')
    message.error(msg)
    implShots.value = { ...(implShots.value || {}), error: msg }
  } finally {
    stopImplProgressPoll()
    implCaptureBusy.value = false
  }
}

async function copyImpl() {
  if (!implPlain.value || artifactsFrozen.value) return
  const note = String(modulesMeta.value?.chapter_align_note || '').trim()
  const body = note ? `${implPlain.value}\n${note}` : implPlain.value
  try {
    await writeMaterialClipboard({ text: body })
    message.success('已复制系统实现')
  } catch {
    message.error('复制失败')
  }
}

async function reloadModSvg() {
  if (!p.value || modLoading.value) return
  modLoading.value = true
  try {
    // 重新加载一律 force：修工厂清洗后须绕过磁盘缓存
    applyModulesPack(await api.getModules(p.value.id, {
      layout: modulesLayout.value,
      expandDetails: modulesExpandDetails.value,
      force: true,
    }))
    modLayoutKey.value += 1
  } catch {
    message.error('无法重新加载模块图')
  } finally {
    modLoading.value = false
  }
}

function onModFigureIndex(i) {
  const n = Number(i) || 0
  if (n === modFigureIndex.value) return
  const figs = modulesMeta.value?.figures
  if (!Array.isArray(figs) || !figs[n]?.svg) return
  modFigureIndex.value = n
  modSvgSource.value = String(figs[n].svg)
}

async function onModulesLayout(v) {
  modulesLayout.value = v === 'biz' ? 'biz' : 'identity'
  await reloadModSvg()
}

async function onModulesExpandDetails(v) {
  modulesExpandDetails.value = !!v
  await reloadModSvg()
}

const archDownloadBase = computed(() => {
  const id = p.value?.id || 'arch'
  const title = archMeta.value?.figure_title || archMeta.value?.title || '系统逻辑架构图'
  return `${id}-逻辑架构图-${title}`
})

const archDrawioUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.architectureDrawioUrl(p.value.id)
})

const archMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.architectureMmdUrl(p.value.id)
})

async function fetchArchSvg() {
  return svgFromPack(archMeta.value)
}

async function openArchitecture() {
  if (!p.value || archLoading.value || artifactsFrozen.value) return
  archLoading.value = true
  try {
    archMeta.value = await api.getArchitecture(p.value.id)
    archSvgSource.value = svgFromPack(archMeta.value)
    archLayoutKey.value += 1
    showArchitecture.value = true
  } catch {
    message.error('无法加载系统逻辑架构图')
  } finally {
    archLoading.value = false
  }
}

async function reloadArchSvg() {
  if (!p.value || archLoading.value) return
  archLoading.value = true
  try {
    archMeta.value = await api.getArchitecture(p.value.id)
    archSvgSource.value = svgFromPack(archMeta.value)
    archLayoutKey.value += 1
  } catch {
    message.error('无法重新加载架构图')
  } finally {
    archLoading.value = false
  }
}

const seqDownloadBase = computed(() => {
  const id = p.value?.id || 'seq'
  const d = seqMeta.value?.diagrams?.[seqIndex.value]
  const title = d?.figure_title || seqMeta.value?.figure_title || '系统序列图'
  return `${id}-序列图-${title}`
})

const seqMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.sequencesMmdUrl(p.value.id, {
    index: seqIndex.value,
    ids: seqSelectedIds.value.length === 3 ? seqSelectedIds.value : undefined,
  })
})

async function fetchSeqSvg() {
  return svgFromPack(seqMeta.value, seqIndex.value)
}

async function loadSequences(ids) {
  if (!p.value) return
  const body = await api.getSequences(p.value.id, { ids })
  seqMeta.value = body
  seqSelectedIds.value = Array.isArray(body?.selected) ? [...body.selected] : []
  if (seqIndex.value >= (body?.diagrams?.length || 0)) seqIndex.value = 0
  seqSvgSource.value = svgFromPack(body, seqIndex.value)
  seqLayoutKey.value += 1
}

async function openSequences() {
  if (!p.value || seqLoading.value || artifactsFrozen.value) return
  seqLoading.value = true
  try {
    await loadSequences(seqSelectedIds.value.length === 3 ? seqSelectedIds.value : undefined)
    showSequences.value = true
  } catch {
    message.error('无法加载系统序列图')
  } finally {
    seqLoading.value = false
  }
}

async function reloadSeqSvg() {
  if (!p.value || seqLoading.value) return
  seqLoading.value = true
  try {
    await loadSequences(seqSelectedIds.value.length === 3 ? seqSelectedIds.value : undefined)
  } catch {
    message.error('无法重新加载序列图')
  } finally {
    seqLoading.value = false
  }
}

/** 勾选写入 Overrides，重 bake / 重开仍在（pack-overrides P1） */
async function persistDiagramSelection(section, ids) {
  if (!p.value?.id || !Array.isArray(ids) || !ids.length) return
  try {
    const cur = await api.getOverrides(p.value.id)
    const payload = { ...(cur.payload || {}), schema_version: 1 }
    const prev = payload[section] && typeof payload[section] === 'object' ? payload[section] : {}
    payload[section] = {
      ...prev,
      selected_ids: [...ids],
      labels: prev.labels && typeof prev.labels === 'object' ? prev.labels : {},
      hand_picked: true,
    }
    if (section === 'usecase_desc') {
      payload[section].cell_overrides =
        prev.cell_overrides && typeof prev.cell_overrides === 'object' ? prev.cell_overrides : {}
      payload[section].hand_picked = ids.length > 0
    }
    await api.putOverrides(p.value.id, {
      payload,
      version: cur.version || 0,
      apply: true,
    })
  } catch {
    /* 图已换选；持久化失败不挡预览，下次仍可再勾 */
  }
}

async function onSeqApplySelection(ids) {
  if (!Array.isArray(ids) || ids.length !== 3) {
    message.warning('请恰好勾选 3 个交付功能')
    return
  }
  seqLoading.value = true
  try {
    seqIndex.value = 0
    await loadSequences(ids)
    await persistDiagramSelection('sequence', ids)
  } catch (e) {
    toastApiError(e, '无法按所选功能生成序列图')
  } finally {
    seqLoading.value = false
  }
}

async function onSeqDiagramIndex(i) {
  const n = Number(i) || 0
  if (n === seqIndex.value) return
  seqIndex.value = n
  seqSvgSource.value = svgFromPack(seqMeta.value, n)
  seqLayoutKey.value += 1
}

const actMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.activitiesMmdUrl(p.value.id, {
    index: actIndex.value,
    ids: actSelectedIds.value.length === 3 ? actSelectedIds.value : undefined,
  })
})

const actDownloadBase = computed(() => {
  const id = p.value?.id || 'act'
  const d = actMeta.value?.diagrams?.[actIndex.value]
  const title = d?.figure_title || actMeta.value?.figure_title || '系统活动图'
  return `${id}-活动图-${title}`
})

async function fetchActSvg() {
  return svgFromPack(actMeta.value, actIndex.value)
}

async function loadActivities(ids) {
  if (!p.value) return
  const body = await api.getActivities(p.value.id, { ids })
  actMeta.value = body
  actSelectedIds.value = Array.isArray(body?.selected) ? [...body.selected] : []
  if (actIndex.value >= (body?.diagrams?.length || 0)) actIndex.value = 0
  actSvgSource.value = svgFromPack(body, actIndex.value)
  actLayoutKey.value += 1
}

async function openActivities() {
  if (!p.value || actLoading.value || artifactsFrozen.value) return
  actLoading.value = true
  try {
    // 默认与序列图同选；未开过序列图则走服务端默认三选
    const prefer =
      actSelectedIds.value.length === 3
        ? actSelectedIds.value
        : seqSelectedIds.value.length === 3
          ? seqSelectedIds.value
          : undefined
    await loadActivities(prefer)
    showActivities.value = true
  } catch {
    message.error('无法加载系统活动图')
  } finally {
    actLoading.value = false
  }
}

async function reloadActSvg() {
  if (!p.value || actLoading.value) return
  actLoading.value = true
  try {
    await loadActivities(actSelectedIds.value.length === 3 ? actSelectedIds.value : undefined)
  } catch {
    message.error('无法重新加载活动图')
  } finally {
    actLoading.value = false
  }
}

async function onActApplySelection(ids) {
  if (!Array.isArray(ids) || ids.length !== 3) {
    message.warning('请恰好勾选 3 个交付功能')
    return
  }
  actLoading.value = true
  try {
    actIndex.value = 0
    await loadActivities(ids)
    await persistDiagramSelection('activity', ids)
  } catch (e) {
    toastApiError(e, '无法按所选功能生成活动图')
  } finally {
    actLoading.value = false
  }
}

async function onActDiagramIndex(i) {
  const n = Number(i) || 0
  if (n === actIndex.value) return
  actIndex.value = n
  actSvgSource.value = svgFromPack(actMeta.value, n)
  actLayoutKey.value += 1
}

const classDrawioUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.classesDrawioUrl(p.value.id, { display: classDisplayMode.value })
})

const classMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.classesMmdUrl(p.value.id, { display: classDisplayMode.value })
})

const classDownloadBase = computed(() => {
  const id = p.value?.id || 'classes'
  const title = classMeta.value?.figure_title || classMeta.value?.title || '系统类图'
  return `${id}-类图-${title}`
})

const classEvidenceNote = computed(() => {
  const ev = classMeta.value?.evidence
  if (!ev) return ''
  const n = ev.table_count ?? (classMeta.value?.classes || []).length
  const r = ev.assoc_drawn ?? ev.relation_count ?? (classMeta.value?.associations || []).length
  const total = ev.assoc_total ?? r
  const matched = (ev.entity_keys_matched || []).length
  const miss = ev.entity_keys_missing_in_sql || []
  const ja = ev.classes_attrs_from_java ?? 0
  const jm = ev.classes_methods_from_java ?? 0
  const algo = ev.layout_algo ? ` · 布局 ${ev.layout_algo}` : ''
  const oo = ev.oo_relations_added ?? 0
  const dep = ev.dependency_relations_added ?? 0
  let s = `共 ${n} 个类 · 关系 ${r}`
  if (total !== r) s += `/${total}（零交叉少画 ${total - r}）`
  else s += ` 条`
  if (oo || dep) s += `（含继承/实现 ${oo} · 依赖 ${dep}）`
  s += `${algo} · Java 属性 ${ja} / 方法 ${jm}`
  if (matched) s += ` · 开题实体 key 已对照 ${matched} 个`
  if (miss.length) s += ` · 未在 SQL 找到：${miss.join('、')}`
  return s
})

async function openClasses() {
  if (!p.value || classLoading.value || artifactsFrozen.value) return
  classLoading.value = true
  try {
    // force：废掉叠堆旧 SVG；后端会推开重叠框并写回坐标
    classMeta.value = await api.getClasses(p.value.id, {
      display: classDisplayMode.value,
      force: true,
    })
    classGeomHealth.value = classMeta.value?.geom_health || null
    classSvgSource.value = svgFromPack(classMeta.value)
    classLayoutKey.value += 1
    showClasses.value = true
  } catch {
    message.error('无法加载系统类图')
  } finally {
    classLoading.value = false
  }
}

async function reloadClassSvg() {
  if (!p.value || classLoading.value) return
  classLoading.value = true
  try {
    classMeta.value = await api.getClasses(p.value.id, {
      display: classDisplayMode.value,
      force: true,
    })
    classGeomHealth.value = classMeta.value?.geom_health || null
    classSvgSource.value = svgFromPack(classMeta.value)
    classLayoutKey.value += 1
  } catch {
    message.error('无法重新加载类图')
  } finally {
    classLoading.value = false
  }
}

async function onClassDisplayMode(mode) {
  const next = mode === 'full' ? 'full' : 'sample'
  if (next === classDisplayMode.value) return
  classDisplayMode.value = next
  await reloadClassSvg()
}

async function saveClassLayout(payload) {
  const layout = payload && payload.layout ? payload.layout : payload
  const routes = payload && Array.isArray(payload.routes) ? payload.routes : null
  if (!p.value || !layout || typeof layout !== 'object' || classLoading.value) return
  classLoading.value = true
  try {
    // 落盘框位和当时的折线。画面保持松手时的样子，只刷新这一页有没有交叉。
    const saved = await api.putClassesLayout(p.value.id, {
      layout,
      routes,
      reset: false,
      display_mode: classDisplayMode.value,
    })
    if (saved?.geom_health) classGeomHealth.value = saved.geom_health
  } catch {
    /* api 拦截器已提示 */
  } finally {
    classLoading.value = false
  }
}

async function resetClassLayout() {
  if (!p.value || classLoading.value) return
  classLoading.value = true
  try {
    await api.putClassesLayout(p.value.id, { layout: {}, reset: true })
    classMeta.value = await api.getClasses(p.value.id, { display: classDisplayMode.value })
    classGeomHealth.value = classMeta.value?.geom_health || null
    classSvgSource.value = svgFromPack(classMeta.value)
    classLayoutKey.value += 1
    message.success('已恢复自动排版')
  } catch {
    message.error('无法复位类图布局')
  } finally {
    classLoading.value = false
  }
}


const ucDownloadBase = computed(() => {
  const id = p.value?.id || 'uc'
  const title = usecaseMeta.value?.title || schema.value?.title || '用例图'
  const actorLab =
    (usecaseMeta.value?.actors || []).find((a) => a.id === usecaseActor.value)?.label ||
    usecaseActor.value
  return `${id}-用例图-${actorLab}-${title}`
})

const ucMdjUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.usecasesMdjUrl(p.value.id, { actor: usecaseActor.value })
})

const ucDrawioUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.usecasesDrawioUrl(p.value.id, { actor: usecaseActor.value })
})

const ucMmdUrl = computed(() => {
  if (!p.value?.id) return ''
  return api.usecasesMmdUrl(p.value.id, { actor: usecaseActor.value })
})

async function fetchUcSvg() {
  return svgFromPack(usecaseMeta.value)
}

async function openUsecases() {
  if (!p.value || ucLoading.value || artifactsFrozen.value) return
  ucLoading.value = true
  try {
    usecaseMeta.value = await api.getUsecases(p.value.id, { actor: usecaseActor.value })
    const actors = usecaseMeta.value?.actors || []
    if (actors.length && !actors.some((a) => a.id === usecaseActor.value)) {
      usecaseActor.value = actors[0].id
      usecaseMeta.value = await api.getUsecases(p.value.id, { actor: usecaseActor.value })
    }
    ucSvgSource.value = svgFromPack(usecaseMeta.value)
    ucLayoutKey.value += 1
    showUsecases.value = true
  } catch (e) {
    toastApiError(e, '无法加载用例图')
  } finally {
    ucLoading.value = false
  }
}

async function reloadUsecases() {
  if (!p.value || ucLoading.value) return
  ucLoading.value = true
  try {
    usecaseMeta.value = await api.getUsecases(p.value.id, { actor: usecaseActor.value })
    ucSvgSource.value = svgFromPack(usecaseMeta.value)
    ucLayoutKey.value += 1
  } catch (e) {
    toastApiError(e, '无法重新加载用例图')
  } finally {
    ucLoading.value = false
  }
}

async function onUsecaseActor(v) {
  usecaseActor.value = String(v || 'user')
  await reloadUsecases()
}

const tcDownloadBase = computed(() => {
  const id = p.value?.id || 'tc'
  const title = modulesMeta.value?.title || schema.value?.title || '测试用例'
  return `${id}-测试用例-${tcFields.value}字段-${title}`
})

const ucdDownloadBase = computed(() => {
  const id = p.value?.id || 'ucd'
  const title = modulesMeta.value?.title || schema.value?.title || '用例描述'
  return `${id}-用例描述表-${title}`
})

async function reloadTestcases() {
  if (!p.value || tcLoading.value) return
  tcLoading.value = true
  try {
    const data = await api.getTestcases(p.value.id, { fields: tcFields.value })
    tcColumns.value = data.columns || []
    tcRows.value = data.rows || []
    tcMarkdown.value = data.markdown || ''
    tcCount.value = data.count || 0
    if (data.fields) tcFields.value = data.fields
  } catch {
    message.error('无法加载测试用例')
  } finally {
    tcLoading.value = false
  }
}

async function openTestcases() {
  if (!p.value || tcLoading.value || artifactsFrozen.value) return
  await reloadTestcases()
  if (tcRows.value.length || tcColumns.value.length) {
    showTestcases.value = true
  }
}

async function onTcFields(v) {
  const n = Number(v)
  tcFields.value = [5, 6, 7, 8, 9].includes(n) ? n : 6
  await reloadTestcases()
}

async function reloadUsecaseDescriptions() {
  if (!p.value || ucdLoading.value) return
  ucdLoading.value = true
  try {
    const data = await api.getUsecaseDescriptions(p.value.id, { count: 4, tableStart: '3.1' })
    ucdIntro.value = data.intro || ''
    ucdSourceNote.value = data.source_note || ''
    ucdCases.value = data.cases || []
    ucdMarkdown.value = data.markdown || ''
    ucdCount.value = data.count || 0
    ucdRubricGate.value = data.rubric_gate || null
  } catch {
    message.error('无法加载用例描述表')
  } finally {
    ucdLoading.value = false
  }
}

async function openUsecaseDescriptions() {
  if (!p.value || ucdLoading.value || artifactsFrozen.value) return
  await reloadUsecaseDescriptions()
  if (ucdCases.value.length || ucdMarkdown.value) {
    showUsecaseDescriptions.value = true
  }
}

async function onErMode(v) {
  erMode.value = v === 'part' ? 'part' : 'total'
  if (erMode.value === 'part' && !erEntity.value) {
    const opts = erEntityOptions.value
    if (opts.length) erEntity.value = opts[0].value
  }
  await reloadErSvg()
}

async function onErDisplay(v) {
  erDisplay.value = v === 'full' ? 'full' : 'sample'
  await reloadErSvg()
}

async function onErEntity(v) {
  erEntity.value = v || ''
  if (erMode.value === 'part') await reloadErSvg()
}

/** 全部实体属性图 → 一个多页 .drawio（diagrams.net 左侧切页） */
async function exportAllErParts() {
  if (!p.value || erLoading.value) return
  const opts = erEntityOptions.value
  if (!opts.length) {
    message.warning('没有可导出的概念实体')
    return
  }
  erLoading.value = true
  try {
    const display = erDisplay.value === 'full' ? 'full' : 'sample'
    const url = `${api.erPartsDrawioUrl(p.value.id, { display })}&t=${Date.now()}`
    const res = await fetch(url)
    if (!res.ok) throw new Error('er-parts-drawio')
    const text = await res.text()
    const blob = new Blob([text], { type: 'application/xml;charset=utf-8' })
    const href = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = href
    a.download = `${p.value.id || 'er'}-实体属性-全部.drawio`
    a.click()
    URL.revokeObjectURL(href)
    message.success(`已导出 ${opts.length} 页实体属性图（Draw.io）`)
  } catch {
    message.error('批量导出实体属性图失败')
  } finally {
    erLoading.value = false
  }
}

async function refreshJob({ silent = false } = {}) {
  try {
    const pid = route.params.id
    const jobs = silent
      ? await api.listJobsPoll(pid)
      : await api.listJobs()
    currentJob.value = silent
      ? (jobs[0] || null)
      : (jobs.find((j) => j.project_id === pid) || null)
  } catch (e) {
    if (!silent) throw e
  }
}


async function toggleUnlock() {
  if (matchBusy.value) return
  if (!unlocked.value) {
    const ok = await confirm('解锁后可调整骨架、领域与持久层。确认解锁？', {
      title: '解锁匹配',
      type: 'warning',
      positiveText: '解锁',
    })
    if (!ok) return
    matchBusy.value = true
    try {
      // patch 已回 ProjectDetail：直接落地，勿再 await 整页 load
      p.value = await api.patchMatch(p.value.id, { unlock: true })
      unlocked.value = !p.value.match_locked
      message.success('已解锁')
    } finally {
      matchBusy.value = false
    }
  } else {
    if (deviant.value) {
      message.warning('已偏离推荐 · 恢复推荐后再锁定')
      return
    }
    matchBusy.value = true
    try {
      p.value = await api.patchMatch(p.value.id, { unlock: false })
      unlocked.value = !p.value.match_locked
      message.success('已重新锁定')
    } finally {
      matchBusy.value = false
    }
  }
}

async function resetMatch() {
  if (matchBusy.value) return
  matchBusy.value = true
  try {
    p.value = await api.patchMatch(p.value.id, { reset: true })
    form.archetype = p.value.archetype
    form.domain = p.value.domain
    form.persistence = p.value.persistence || 'jdbc'
    form.springSecurity = securityOn(p.value.spring_security) ? 'on' : 'off'
    form.aiAssistant = aiAssistantOn(p.value.ai_assistant) ? 'on' : 'off'
    form.scene = p.value.spec?.match_path?.scene || 'campus'
    form.entry = p.value.spec?.match_path?.entry || ''
    form.theme = p.value.theme
    form.chrome = p.value.spec?.chrome || 'soft'
    form.layout = p.value.spec?.layout || 'topbar'
    form.typeface = p.value.spec?.typeface || 'clean'
    form.portalHomeStyle =
      p.value.spec?.portal_home_style || defaultPortalHomeStyle(form.domain)
    form.contentSurfaceStyle = p.value.spec?.content_surface_style || 'folio'
    form.tradeSurfaceStyle = p.value.spec?.trade_surface_style || 'shelfgrid'
    form.reserveSurfaceStyle = p.value.spec?.reserve_surface_style || 'slotstrip'
    form.borrowSurfaceStyle = p.value.spec?.borrow_surface_style || 'bookshelf'
    form.applySurfaceStyle = p.value.spec?.apply_surface_style || 'eventposter'
    form.interactSurfaceStyle = p.value.spec?.interact_surface_style || 'profilegrid'
    form.followSurfaceStyle = p.value.spec?.follow_surface_style || 'dossier'
    form.repairSurfaceStyle = p.value.spec?.repair_surface_style || 'ticketfeed'
    form.approveSurfaceStyle = p.value.spec?.approve_surface_style || 'typelist'
    form.shellBrandSwatch = p.value.spec?.shell_brand_swatch || ''
    form.shellAccentSwatch = p.value.spec?.shell_accent_swatch || ''
    form.passwordHash = p.value.password_hash || 'none'
    unlocked.value = false
    ack.value = false
    ackMainPath.value = false
    ackDomainReview.value = false
    message.success('已恢复推荐')
  } finally {
    matchBusy.value = false
  }
}

async function onArchDomChange() {
  if (matchBusy.value) return
  matchBusy.value = true
  try {
    p.value = await api.patchMatch(p.value.id, {
      archetype: form.archetype,
      domain: form.domain,
      persistence: form.persistence,
      spring_security: securityOn(form.springSecurity),
      ai_assistant: aiAssistantOn(form.aiAssistant),
    })
    form.theme = p.value.theme
    form.chrome = p.value.spec?.chrome || form.chrome
    form.layout = p.value.spec?.layout || form.layout
    form.typeface = p.value.spec?.typeface || form.typeface
    form.portalHomeStyle = p.value.spec?.portal_home_style || form.portalHomeStyle
    form.contentSurfaceStyle = p.value.spec?.content_surface_style || form.contentSurfaceStyle
    form.tradeSurfaceStyle = p.value.spec?.trade_surface_style || form.tradeSurfaceStyle
    form.reserveSurfaceStyle = p.value.spec?.reserve_surface_style || form.reserveSurfaceStyle
    form.borrowSurfaceStyle = p.value.spec?.borrow_surface_style || form.borrowSurfaceStyle
    form.applySurfaceStyle = p.value.spec?.apply_surface_style || form.applySurfaceStyle
    form.interactSurfaceStyle = p.value.spec?.interact_surface_style || form.interactSurfaceStyle
    form.followSurfaceStyle = p.value.spec?.follow_surface_style || form.followSurfaceStyle
    form.repairSurfaceStyle = p.value.spec?.repair_surface_style || form.repairSurfaceStyle
    form.approveSurfaceStyle = p.value.spec?.approve_surface_style || form.approveSurfaceStyle
    form.persistence = p.value.persistence || form.persistence
    form.springSecurity = securityOn(p.value.spring_security) ? 'on' : 'off'
    form.aiAssistant = aiAssistantOn(p.value.ai_assistant) ? 'on' : 'off'
    form.scene = p.value.spec?.match_path?.scene || form.scene
    form.entry = p.value.spec?.match_path?.entry || ''
    ack.value = false
    ackMainPath.value = false
    ackDomainReview.value = false
  } catch {
    form.archetype = p.value.archetype
    form.domain = p.value.domain
    form.persistence = p.value.persistence || 'jdbc'
    form.springSecurity = securityOn(p.value.spring_security) ? 'on' : 'off'
    form.aiAssistant = aiAssistantOn(p.value.ai_assistant) ? 'on' : 'off'
    form.theme = p.value.theme
    form.chrome = p.value.spec?.chrome || form.chrome
    form.layout = p.value.spec?.layout || form.layout
    form.typeface = p.value.spec?.typeface || form.typeface
    form.portalHomeStyle = p.value.spec?.portal_home_style || form.portalHomeStyle
    form.contentSurfaceStyle = p.value.spec?.content_surface_style || form.contentSurfaceStyle
    form.tradeSurfaceStyle = p.value.spec?.trade_surface_style || form.tradeSurfaceStyle
    form.reserveSurfaceStyle = p.value.spec?.reserve_surface_style || form.reserveSurfaceStyle
    form.borrowSurfaceStyle = p.value.spec?.borrow_surface_style || form.borrowSurfaceStyle
    form.applySurfaceStyle = p.value.spec?.apply_surface_style || form.applySurfaceStyle
    form.interactSurfaceStyle = p.value.spec?.interact_surface_style || form.interactSurfaceStyle
    form.followSurfaceStyle = p.value.spec?.follow_surface_style || form.followSurfaceStyle
    form.repairSurfaceStyle = p.value.spec?.repair_surface_style || form.repairSurfaceStyle
    form.approveSurfaceStyle = p.value.spec?.approve_surface_style || form.approveSurfaceStyle
    form.scene = p.value.spec?.match_path?.scene || form.scene
    form.entry = p.value.spec?.match_path?.entry || form.entry
  } finally {
    matchBusy.value = false
  }
}

async function onPathChange() {
  if (matchBusy.value) return
  matchBusy.value = true
  try {
    const body = { scene: form.scene }
    if (entryOptions.value.length) body.entry = form.entry
    p.value = await api.patchMatch(p.value.id, body)
    form.scene = p.value.spec?.match_path?.scene || form.scene
    form.entry = p.value.spec?.match_path?.entry || form.entry
    ack.value = false
    ackMainPath.value = false
    ackDomainReview.value = false
  } catch {
    form.scene = p.value.spec?.match_path?.scene || form.scene
    form.entry = p.value.spec?.match_path?.entry || form.entry
  } finally {
    matchBusy.value = false
  }
}

async function saveSoft() {
  if (softSaving.value) return
  softSaving.value = true
  try {
    const body = {
      theme: form.theme,
      chrome: form.chrome,
      layout: form.layout,
      typeface: form.typeface,
      portal_home_style: form.portalHomeStyle,
      llm_enabled: form.llm === 'on',
      password_hash: form.passwordHash,
    }
    if (showContentSurface.value && form.contentSurfaceStyle) {
      body.content_surface_style = form.contentSurfaceStyle
    }
    if (showTradeSurface.value && form.tradeSurfaceStyle) {
      body.trade_surface_style = form.tradeSurfaceStyle
    }
    if (showReserveSurface.value && form.reserveSurfaceStyle) {
      body.reserve_surface_style = form.reserveSurfaceStyle
    }
    if (showBorrowSurface.value && form.borrowSurfaceStyle) {
      body.borrow_surface_style = form.borrowSurfaceStyle
    }
    if (showApplySurface.value && form.applySurfaceStyle) {
      body.apply_surface_style = form.applySurfaceStyle
    }
    if (showInteractSurface.value && form.interactSurfaceStyle) {
      body.interact_surface_style = form.interactSurfaceStyle
    }
    if (showFollowSurface.value && form.followSurfaceStyle) {
      body.follow_surface_style = form.followSurfaceStyle
    }
    if (showRepairSurface.value && form.repairSurfaceStyle) {
      body.repair_surface_style = form.repairSurfaceStyle
    }
    if (showApproveSurface.value && form.approveSurfaceStyle) {
      body.approve_surface_style = form.approveSurfaceStyle
    }
    body.shell_brand_swatch = form.shellBrandSwatch || ''
    body.shell_accent_swatch = form.shellAccentSwatch || ''
    p.value = await api.patchMatch(p.value.id, body)
    // 换皮后端会清自配，与表单对齐
    form.shellBrandSwatch = p.value.spec?.shell_brand_swatch || ''
    form.shellAccentSwatch = p.value.spec?.shell_accent_swatch || ''
    message.success('已保存')
  } finally {
    softSaving.value = false
  }
}

async function confirmMatch() {
  if (matchBusy.value) return
  if (matchPath.value.needs_path_ack && !ackMainPath.value) {
    message.warning('勾选「主路径已核对」，或解锁后选入口')
    return
  }
  if (needsDomainAck.value && !ackDomainReview.value) {
    message.warning('置信度偏低或通用壳 · 勾选「已人工核域」后确认')
    return
  }
  if (deviant.value) {
    const ok = await confirm('当前已偏离系统推荐。确认仍按当前骨架、领域、身份入口与持久层生成？', {
      title: '偏离推荐确认',
      type: 'warning',
    })
    if (!ok) return
  }
  matchBusy.value = true
  try {
    p.value = await api.patchMatch(p.value.id, {
      confirm: true,
      ack: true,
      ack_main_path: Boolean(ackMainPath.value || !matchPath.value.needs_path_ack),
      ack_domain_review: Boolean(ackDomainReview.value || !needsDomainAck.value),
    })
    unlocked.value = false
    message.success(deviant.value ? '已按当前选择确认' : '已确认匹配')
    tab.value = 'generate'
  } finally {
    matchBusy.value = false
  }
}

async function startGenerate() {
  if (softApplying.value) return
  if (p.value?.source_path || p.value?.source_filename) {
    preGenBusy.value = true
    try {
      proposalDiff.value = await api.getProposalDiff(p.value.id)
      showPreGenerate.value = true
    } catch (e) {
      toastApiError(e, '加载开题措辞核对失败')
    } finally {
      preGenBusy.value = false
    }
    return
  }
  await runGenerateJob()
}

async function confirmPreGenerate() {
  if (!p.value?.id || preGenBusy.value) return
  preGenBusy.value = true
  try {
    await runGenerateJob({ confirmDiff: true })
    showPreGenerate.value = false
  } catch (e) {
    toastApiError(e, '启动生成失败')
  } finally {
    preGenBusy.value = false
  }
}

async function runGenerateJob(opts = {}) {
  if (softApplying.value) {
    message.info('生成请求进行中，请稍候')
    return
  }
  const reviewStatus = p.value?.delivery_review?.review?.status || ''
  if (reviewStatus === 'active' && !opts.skipReviewGuard) {
    const ok = await confirm(
      '复审中不可重生成 · 同步 ZIP 到质检交付重打包；改工程需结束复审后生成',
      {
        title: '复审中',
        type: 'warning',
        positiveText: '结束复审并继续生成',
        negativeText: '取消',
      },
    )
    if (!ok) return
    try {
      const closeRes = await api.closeDeliveryReview(p.value.id)
      const st = closeRes?.data?.review
      if (st && typeof st === 'object') {
        applyDeliveryReviewPanel({
          ...(p.value.delivery_review || {}),
          review: st,
        })
      }
      message.success('已结束复审')
    } catch (e) {
      toastApiError(e, '结束复审失败')
      return
    }
  }
  softApplying.value = true
  try {
    const res = await api.generate(p.value.id, { confirmDiff: !!opts.confirmDiff })
    message.success(res.message || '已启动生成')
    // 写已入队：立刻切 generating，勿等 lite load 才放按钮
    if (p.value) {
      p.value = { ...p.value, status: 'generating' }
    }
    const jobId = res?.data?.job_id
    if (jobId) {
      try {
        currentJob.value = await api.getJob(jobId)
      } catch {
        /* listJobs 兜底 */
      }
    }
    await refreshJob()
    tab.value = 'generate'
    startPoll()
  } catch (e) {
    const detail = apiErrorMessage(e, '启动生成失败')
    if (typeof detail === 'string' && detail.includes('交付复审进行中')) {
      message.error('复审中 · 结束复审后再生成')
    } else {
      toastApiError(e, '启动生成失败')
    }
    throw e
  } finally {
    softApplying.value = false
  }
  // 入队成功后 busy 已消；投影由轮询对齐，勿堵在 lite load
  if (p.value?.status === 'generating') {
    void load({ syncTab: false, lite: true }).catch(() => {})
  }
}

async function cancelCurrent() {
  if (!currentJob.value || jobActing.value) return
  const ok = await confirm('确认取消该生成任务？进行中的步骤将中止。', {
    title: '取消任务',
    type: 'warning',
    positiveText: '确认取消',
  })
  if (!ok) return
  jobActing.value = 'cancel'
  try {
    await api.cancelJob(currentJob.value.id)
    message.success('已取消')
    if (currentJob.value) {
      currentJob.value = { ...currentJob.value, status: 'cancelled' }
    }
  } finally {
    jobActing.value = ''
  }
  void load({ syncTab: false, lite: true }).catch(() => {})
}

async function retryCurrent() {
  if (jobActing.value) return
  if (!currentJob.value) {
    await startGenerate()
    return
  }
  jobActing.value = 'retry'
  try {
    const res = await api.retryJob(currentJob.value.id)
    message.success(res?.message || '已从失败步骤续跑')
    if (p.value) {
      p.value = { ...p.value, status: 'generating' }
    }
    if (currentJob.value) {
      currentJob.value = { ...currentJob.value, status: 'running' }
    }
    startPoll()
  } finally {
    jobActing.value = ''
  }
  void load({ syncTab: false, lite: true }).catch(() => {})
}

function downloadZip() {
  if (!canDownload.value) {
    message.error(downloadBlockedReason.value || '质量检查未通过 · 暂不可下载交付包')
    if (p.value?.status !== 'generating') goArtifacts('gates')
    return
  }
  const a = document.createElement('a')
  a.href = api.downloadUrl(p.value.id)
  a.target = '_self'
  a.rel = 'noopener'
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
}

async function markDelivery(mark) {
  if (!p.value || deliveryBusy.value) return
  deliveryBusy.value = true
  try {
    const detail = await api.patchDelivery(p.value.id, mark)
    p.value = detail
    message.success(
      mark === 'delivered' || mark === 'ready'
        ? `已标记为${deliveryMarkLabel(mark)}`
        : '已清除履约标记',
    )
  } finally {
    deliveryBusy.value = false
  }
}

async function downloadAndDeliver() {
  downloadZip()
  await markDelivery('delivered')
}

async function undoDelivery() {
  const next = deliveryMark.value === 'delivered' ? 'ready' : 'none'
  await markDelivery(next)
}

function onDelete() {
  if (deleteBlocked.value) {
    message.warning(deleteBlockedReason.value || '停止运行后再删除')
    return
  }
  keepDb.value = false
  showDelete.value = true
}

async function confirmDelete() {
  if (!p.value || deleting.value) return false
  deleting.value = true
  try {
    const res = await api.deleteProject(p.value.id, { keepDb: keepDb.value })
    message.success(res?.message || '已删除')
    showDelete.value = false
    router.push('/projects')
    return true
  } catch (e) {
    toastApiError(e, '删除失败')
    return false
  } finally {
    deleting.value = false
  }
}



let pollTimer = null
let pollInFlight = false
const pollSyncHint = ref('')
const pollFailStreak = ref(0)

function startPoll() {
  stopPoll()
  pollSyncHint.value = ''
  pollFailStreak.value = 0
  if (p.value?.status === 'generating') startFillEvents()
  pollTimer = setInterval(async () => {
    if (pollInFlight) return
    pollInFlight = true
    try {
      // 轻量轮询：只刷项目状态/Job/日志，不拉 catalog/schema
      await load({ syncTab: false, lite: true })
      if (isLogsSurface()) await loadLog(logSide.value, { silent: true })
      const jobActive = currentJob.value
        && ['queued', 'running'].includes(String(currentJob.value.status || ''))
      const generating = p.value?.status === 'generating'
      if (!generating && !jobActive) {
        stopPoll()
        stopFillEvents()
        pollSyncHint.value = ''
        // 结束后补一次完整刷新；人在工具·日志 / 质检交付则不强切（否则 B2 落到质检交付）
        if (p.value) {
          const keepTab = isLogsSurface() || tab.value === 'artifacts'
          await load({ syncTab: !keepTab, lite: false })
        }
      } else if (generating) {
        startFillEvents()
      }
    } finally {
      pollInFlight = false
    }
  }, 1500)
}

function stopPoll() {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = null
  pollInFlight = false
  stopFillEvents()
}

watch(tab, async (v) => {
  if (v === 'tools' && toolsView.value === 'logs') loadLog(logSide.value)
  if (v === 'runtime') refreshRuntime()
  if (v === 'artifacts') {
    // 从预览回来时同步运行态；双端 healthy 则清掉过期的「请先启动」提示
    await refreshRuntime()
    if (rt.backend_status === 'healthy' && rt.frontend_status === 'healthy') {
      apiSmokeFactoryHint.value = ''
    }
    loadArtifactView()
  }
})

watch(toolsView, (v) => {
  if (tab.value === 'tools' && v === 'logs') loadLog(logSide.value)
})

watch(artifactsFrozen, (frozen) => {
  if (!frozen) return
  showEr.value = false
  showModules.value = false
  showImpl.value = false
  showArchitecture.value = false
  showSequences.value = false
  showActivities.value = false
  showClasses.value = false
  showUsecases.value = false
  showTestcases.value = false
  showUsecaseDescriptions.value = false
})

watch(
  () => route.params.id,
  async (id, prev) => {
    if (!id || id === prev) return
    viewEpoch += 1
    stopPoll()
    stopPptPoll()
    disposePpt()
    p.value = null
    loadError.value = ''
    await reload()
  },
)

onMounted(reload)
onUnmounted(() => {
  viewEpoch += 1
  stopPoll()
  stopFillEvents()
  stopPptPoll()
  disposePpt()
  fillLiveSnap.value = null
  detailCrumb.value = ''
})

  return {
    FILL_UNIT_KIND_ZH,
    FILL_UNIT_STATUS_ZH,
    PORTAL_HOME_FALLBACK,
    CONTENT_SURFACE_FALLBACK,
    TRADE_SURFACE_FALLBACK,
    RESERVE_SURFACE_FALLBACK,
    BORROW_SURFACE_FALLBACK,
    APPLY_SURFACE_FALLBACK,
    INTERACT_SURFACE_FALLBACK,
    FOLLOW_SURFACE_FALLBACK,
    REPAIR_SURFACE_FALLBACK,
    APPROVE_SURFACE_FALLBACK,
    TYPE_PAREN_KEY,
    _runtimeSettled,
    _tailLines,
    ack,
    ackMainPath,
    ackDomainReview,
    needsDomainAck,
    archDownloadBase,
    archDrawioUrl,
    archLayoutKey,
    archLoading,
    archMeta,
    archMmdUrl,
    archSvgSource,
    classDownloadBase,
    classDrawioUrl,
    classMmdUrl,
    classEvidenceNote,
    classLayoutKey,
    classLoading,
    classMeta,
    classGeomHealth,
    classSvgSource,
    classDisplayMode,
    classDisplayModes,
    alreadyBaked,
    apiCopyText,
    apiGroupCopyText,
    apiQuery,
    apiSmokeBusy,
    apiSmokeFactoryHint,
    apiSmokeLoginAs,
    apiSmokePassword,
    apiSmokeResult,
    apiSmokeRoleOptions,
    apiSmokeUsername,
    apiSurface,
    applyApiSmokeDemoCreds,
    onApiSmokeCredFieldEdit,
    onApiSmokeLoginAsChange,
    apis,
    applyFillSnapshot,
    applyPptSkin,
    archDomainDeviant,
    archOptions,
    artifactLoading,
    artifactView,
    artifactsFrozen,
    artifactsFrozenReason,
    authEntryDisplay,
    backendAddr,
    canDownload,
    canDownloadAndDeliver,
    canMarkDelivered,
    canMarkReady,
    canUndoDelivery,
    cancelCurrent,
    cancelPptGenerate,
    capturePptScreenshot,
    catalog,
    checkCols,
    checkRows,
    chromeOptions,
    collapsedApis,
    collapsedTables,
    commitColZh,
    commitRelZh,
    commitRelCard,
    cardOptions,
    cardTitle,
    commitTableZh,
    confirmDelete,
    confirmHint,
    confirmMatch,
    confirmPreGenerate,
    currentJob,
    deleteBlocked,
    deleteBlockedReason,
    deleting,
    deliveryBusy,
    deliveryMark,
    deviant,
    displayConf,
    disposePpt,
    domCascaderOptions,
    downloadAndDeliver,
    downloadBlockedReason,
    downloadZip,
    downloadZipLabel,
    entryOptions,
    erDownloadBase,
    erDrawioUrl,
    erMmdUrl,
    erEntity,
    erEntityOptions,
    erLabelSaving,
    erLayoutKey,
    erLoading,
    erMode,
    erDisplay,
    erSvgSource,
    exportPptx,
    failedBannerTitle,
    fetchErSvg,
    fetchModSvg,
    fillEventSource,
    fillLiveCols,
    fillLiveRows,
    fillLiveSnap,
    fillLiveSummary,
    fillLiveVisible,
    fillPlanCols,
    fillPlanHint,
    fillPlanLoading,
    fillPlanRows,
    filteredApiGroups,
    filteredLog,
    filteredLogLines,
    form,
    formatSize,
    frontendAddr,
    gateCols,
    gateRows,
    copyGateHits,
    copyGateNeedsScrub,
    copyScrubBusy,
    scrubStudentCopy,
    applyDeliveryReviewPanel,
    refreshDeliveryReviewPanel,
    genState,
    genSuccessBannerHint,
    genSuccessBannerTitle,
    goArtifacts,
    initPptSkinSeed,
    isApiCollapsed,
    isTableCollapsed,
    jobActing,
    jobInFlight,
    keepDb,
    keywordHits,
    labelLooksLatin,
    layoutOptions,
    llmOptions,
    load,
    loadApis,
    loadArtifactView,
    loadError,
    loadErrorCode,
    loadLog,
    loadSchema,
    logFilter,
    logLoading,
    logReqSeq,
    logRunOptions,
    logRunSel,
    logRuns,
    logSide,
    logSides,
    logText,
    showLogRunPicker,
    loadPptDeck,
    markDelivery,
    matchAltsText,
    matchBusy,
    matchEvidence,
    matchFallback,
    evidencePct,
    evidenceTotal,
    evidenceLead,
    evidenceLeadTag,
    matchMeta,
    matchPath,
    matchPillClass,
    matchPillText,
    matchVerdict,
    matchSourceLabel,
    matchWarnings,
    modDownloadBase,
    modFigureIndex,
    onModFigureIndex,
    modDrawioUrl,
    modMmdUrl,
    modLayoutKey,
    modLoading,
    modSvgSource,
    modulesLayout,
    modulesExpandDetails,
    modulesMeta,
    modulesOk,
    modulesLabelOk,
    modulesLabelPending,
    modulesLabelRed,
    modulesLabelFindings,
    ensureModulesMeta,
    narrativeDualText,
    normalizeStepStatus,
    onArchDomChange,
    onArtifactView,
    onDelete,
    onErEntity,
    onErDisplay,
    onErMode,
    exportAllErParts,
    onModulesExpandDetails,
    onModulesLayout,
    onPathChange,
    onTcFields,
    onUsecaseActor,
    openArchitecture,
    openSequences,
    onSeqApplySelection,
    onSeqDiagramIndex,
    openActivities,
    onActApplySelection,
    onActDiagramIndex,
    openClasses,
    openEr,
    openFillPlan,
    openImpl,
    copyImpl,
    captureImpl,
    refreshImplShots,
    implShots,
    implFigures,
    implShotsOk,
    implShotImageSrc,
    implCaptureBusy,
    implOnlyMissing,
    implCaptureProgress,
    implCaptureProgressText,
    implCreds,
    implHasStaff,
    openModules,
    openPptCompare,
    goGeneratePpt,
    openPreview,
    openTestcases,
    openUsecaseDescriptions,
    openUsecases,
    p,
    parseMysqlType,
    patchPptPage,
    passwordHashOptions,
    pathEntryDeviant,
    pathSceneDeviant,
    persistenceDeviant,
    persistenceLabel,
    persistenceOptions,
    planSteps,
    pollFailStreak,
    pollInFlight,
    pollSyncHint,
    pollTimer,
    portalHomeOptions,
    showContentSurface,
    contentSurfaceOptions,
    showTradeSurface,
    tradeSurfaceOptions,
    showReserveSurface,
    reserveSurfaceOptions,
    showBorrowSurface,
    borrowSurfaceOptions,
    showApplySurface,
    applySurfaceOptions,
    showInteractSurface,
    interactSurfaceOptions,
    showFollowSurface,
    followSurfaceOptions,
    showRepairSurface,
    repairSurfaceOptions,
    showApproveSurface,
    approveSurfaceOptions,
    pptActing,
    pptBizDirty,
    pptCanExport,
    pptCanGenerate,
    pptCheckResult,
    pptCover,
    pptCoverComplete,
    pptCurrentPage,
    pptDeck,
    pptDeckSummary,
    pptDirtyBanner,
    pptEvidence,
    pptFingerprintHint,
    pptHasDeck,
    pptJob,
    pptLayoutOptions,
    pptLoading,
    pptMasterOptions,
    pptPageIndex,
    pptPhase,
    pptSkin,
    pptStatus,
    pptThemeOptions,
    preGenBusy,
    preGenReady,
    preGenStackWarnings,
    preGenTechDual,
    proposal,
    proposalDiff,
    putErLabelPatch,
    recommendedArchesText,
    refreshJob,
    refreshPptStatus,
    refreshRuntime,
    reload,
    reloadArchSvg,
    reloadSeqSvg,
    reloadClassSvg,
    onClassDisplayMode,
    saveClassLayout,
    resetClassLayout,
    reloadErSvg,
    saveErView,
    rerouteErView,
    resetErLayout,
    reloadModSvg,
    reloadTestcases,
    reloadUsecaseDescriptions,
    reloadUsecases,
    resetMatch,
    retryCurrent,
    roleSpecText,
    route,
    router,
    rt,
    rtAction,
    rtAllBusy,
    rtAnyBusy,
    rtAnyLive,
    rtBeLive,
    rtBothLive,
    rtBusyBe,
    rtBusyFe,
    rtCanRestartAll,
    rtCanStartAll,
    rtCanStopAll,
    rtFeLive,
    rtGenerating,
    rtSettling,
    rtWaitCopy,
    rtPendingAll,
    rtStartBlockedReason,
    runThesisDiagramAudit,
    thesisAuditBusy,
    thesisAuditReport,
    runApiSmoke,
    runGenerateJob,
    runPptCheck,
    runtimeCanStop,
    runtimeLogView,
    runtimeStatusLabel,
    runtimeStatusPill,
    runtimeTransient,
    savePptBullet,
    savePptCover,
    saveSoft,
    sceneOptions,
    schema,
    schemaErGapCount,
    schemaErGapTitle,
    schemaTableSummary,
    securityDeviant,
    securityLabel,
    securityOn,
    securityOptions,
    aiAssistantDeviant,
    aiAssistantLabel,
    aiAssistantOn,
    aiAssistantOptions,
    showDelete,
    showEr,
    showFillPlan,
    showJobSteps,
    showArchitecture,
    showSequences,
    seqDownloadBase,
    seqMmdUrl,
    seqIndex,
    seqLayoutKey,
    seqLoading,
    seqMeta,
    seqSelectedIds,
    seqSvgSource,
    showActivities,
    actDownloadBase,
    actMmdUrl,
    actIndex,
    actLayoutKey,
    actLoading,
    actMeta,
    actSelectedIds,
    actSvgSource,
    reloadActSvg,
    showClasses,
    showImpl,
    implPlain,
    showModules,
    showPptCheck,
    showPreGenerate,
    showSoftBakePanel,
    showSpec,
    showTestcases,
    showUsecaseDescriptions,
    showUsecases,
    smokeDetailFromAxios,
    smokeDetailText,
    smokePillClass,
    smokeRowClass,
    smokeStatusLabel,
    softApplying,
    softBakeHint,
    softSaving,
    softThemeWireStyle,
    softVisualWireStyle,
    softColorPreviewLabel,
    softThemeHeadHint,
    shellColorCustomized,
    shellColorCustomOpen,
    shellBrandSwatchOptions,
    shellAccentSwatchOptions,
    themeChipOptions,
    pickThemeChip,
    pickShellSwatch,
    clearShellSwatches,
    specText,
    startFillEvents,
    startGenerate,
    startPptGenerate,
    startPoll,
    statusLabel,
    statusPill,
    stepStatusLabel,
    stepStatusMark,
    stopFillEvents,
    stopPptPoll,
    stopPoll,
    syncPptBiz,
    tab,
    toolsView,
    thesisSurface,
    overridesFocusSection,
    overridesFocusHint,
    openTools,
    openThesisOverrides,
    closeThesisOverrides,
    tableCopyText,
    thesisDbExportBusy,
    showThesisDbExport,
    thesisDbExportKind,
    thesisDbExportPayload,
    thesisDbExportText,
    thesisDbExportHtml,
    thesisDbExportPreviewHtml,
    openThesisDbExport,
    copyThesisDbExport,
    downloadThesisDbExport,
    tcColumns,
    tcCount,
    tcDownloadBase,
    tcFields,
    tcLoading,
    tcMarkdown,
    tcRows,
    themeOptions,
    toggleApi,
    togglePptBulletLock,
    toggleTable,
    toggleUnlock,
    typeParenMode,
    typefaceOptions,
    ucDownloadBase,
    ucLayoutKey,
    ucLoading,
    ucDrawioUrl,
    ucMmdUrl,
    ucMdjUrl,
    ucSvgSource,
    ucdCases,
    ucdCount,
    ucdDownloadBase,
    ucdIntro,
    ucdLoading,
    ucdMarkdown,
    ucdRubricGate,
    ucdSourceNote,
    erRubricGate,
    erGeomHealth,
    undoDelivery,
    undoDeliveryLabel,
    unlocked,
    uploadPptScreenshot,
    usecaseActor,
    usecaseMeta,
    viewActive,
    viewEpoch,
    warningText,
    zipFileName,
    zipLockHint,
  }
}
