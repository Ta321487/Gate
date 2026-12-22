/** 工厂 Ops 日/夜 + 主题色（仅工厂端，不进学生交付壳） */

import { computed, ref } from 'vue'
import { darkTheme } from 'naive-ui'

const STORAGE_KEY = 'gf-ops-theme'
const ACCENT_KEY = 'gf-ops-accent'

/**
 * 中性色真源：与 styles.css :root / [data-theme=dark] 对齐（Primer / Linear 级 AA）。
 * Naive overrides 读这里，避免日夜切换后控件仍吃旧硬编码。
 */
export const OPS_NEUTRALS = {
  light: {
    ink: '#0f172a',
    ink2: '#334155',
    muted: '#57606a',
    line: '#d0d7de',
    lineSoft: '#e8eef3',
    surface: '#ffffff',
    surface2: '#f6f8fa',
    surface3: '#eef2f6',
    bg: '#eef1f4',
    success: '#047857',
    warning: '#b45309',
    error: '#b91c1c',
  },
  dark: {
    ink: '#e6edf3',
    ink2: '#c9d1d9',
    muted: '#8b949e',
    line: '#30363d',
    lineSoft: '#21262d',
    surface: '#161b22',
    surface2: '#1c2128',
    surface3: '#21262d',
    bg: '#0d1117',
    success: '#3fb950',
    warning: '#fbbf24',
    error: '#f85149',
  },
}

/**
 * 主色板：偏 Naive / Element 系可用主色，避开默认紫渐变与奶油陶土套路。
 * light/dark 各给 primary / deep / soft / tint / pressed。
 * 深色主色偏亮时，按钮字色由 onAccentColor() 自动选深墨，避免白字翻车。
 */
export const ACCENT_PRESETS = [
  {
    id: 'harbor',
    label: '港湾',
    light: {
      primary: '#0f766e',
      deep: '#115e59',
      soft: '#ccfbf1',
      tint: 'rgba(15, 118, 110, 0.05)',
      pressed: '#134e4a',
      dropHover: '#f0fdfa',
    },
    dark: {
      primary: '#2dd4bf',
      deep: '#5eead4',
      soft: '#115e59',
      tint: 'rgba(45, 212, 191, 0.07)',
      pressed: '#14b8a6',
      dropHover: '#102624',
    },
  },
  {
    id: 'tide',
    label: '潮汐',
    light: {
      primary: '#1d4ed8',
      deep: '#1e40af',
      soft: '#dbeafe',
      tint: 'rgba(29, 78, 216, 0.05)',
      pressed: '#1e3a8a',
      dropHover: '#eff6ff',
    },
    dark: {
      primary: '#58a6ff',
      deep: '#79b8ff',
      soft: '#1e3a8a',
      tint: 'rgba(88, 166, 255, 0.08)',
      pressed: '#388bfd',
      dropHover: '#0f1f36',
    },
  },
  {
    id: 'berry',
    label: '莓果',
    light: {
      primary: '#be123c',
      deep: '#9f1239',
      soft: '#ffe4e6',
      tint: 'rgba(190, 18, 60, 0.05)',
      pressed: '#881337',
      dropHover: '#fff1f2',
    },
    dark: {
      primary: '#f778ba',
      deep: '#ff9bce',
      soft: '#881337',
      tint: 'rgba(247, 120, 186, 0.08)',
      pressed: '#db61a2',
      dropHover: '#2a1218',
    },
  },
  {
    id: 'bamboo',
    label: '竹青',
    light: {
      primary: '#15803d',
      deep: '#166534',
      soft: '#bbf7d0',
      tint: 'rgba(21, 128, 61, 0.05)',
      pressed: '#14532d',
      dropHover: '#f0fdf4',
    },
    dark: {
      primary: '#3fb950',
      deep: '#56d364',
      soft: '#14532d',
      tint: 'rgba(63, 185, 80, 0.08)',
      pressed: '#2ea043',
      dropHover: '#102418',
    },
  },
  {
    id: 'cinnabar',
    label: '朱砂',
    light: {
      primary: '#c2410c',
      deep: '#9a3412',
      soft: '#fed7aa',
      tint: 'rgba(194, 65, 12, 0.05)',
      pressed: '#7c2d12',
      dropHover: '#fff7ed',
    },
    dark: {
      primary: '#ffa657',
      deep: '#ffb77c',
      soft: '#9a3412',
      tint: 'rgba(255, 166, 87, 0.08)',
      pressed: '#f0883e',
      dropHover: '#2a160c',
    },
  },
  {
    id: 'slate',
    label: '岩灰',
    light: {
      primary: '#334155',
      deep: '#1e293b',
      soft: '#cbd5e1',
      tint: 'rgba(51, 65, 85, 0.05)',
      pressed: '#0f172a',
      dropHover: '#f1f5f9',
    },
    dark: {
      primary: '#8b949e',
      deep: '#c9d1d9',
      soft: '#30363d',
      tint: 'rgba(139, 148, 158, 0.08)',
      pressed: '#6e7681',
      dropHover: '#141a22',
    },
  },
]

function readInitialMode() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'dark' || saved === 'light') return saved
  } catch {
    /* ignore */
  }
  if (typeof window !== 'undefined' && window.matchMedia?.('(prefers-color-scheme: dark)').matches) {
    return 'dark'
  }
  return 'light'
}

const ACCENT_ALIASES = { element: 'berry', sky: 'tide' }

function readInitialAccent() {
  try {
    const saved = localStorage.getItem(ACCENT_KEY)
    const mapped = ACCENT_ALIASES[saved] || saved
    if (mapped && ACCENT_PRESETS.some((p) => p.id === mapped)) return mapped
  } catch {
    /* ignore */
  }
  return 'harbor'
}

function hexToRgb(hex) {
  const h = String(hex || '').replace('#', '')
  const full = h.length === 3 ? h.split('').map((c) => c + c).join('') : h
  const n = parseInt(full, 16)
  if (Number.isNaN(n)) return { r: 15, g: 118, b: 110 }
  return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 }
}

function rgba(hex, alpha) {
  const { r, g, b } = hexToRgb(hex)
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

function channelLin(c) {
  const s = c / 255
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
}

/** WCAG 相对亮度 */
export function relativeLuminance(hex) {
  const { r, g, b } = hexToRgb(hex)
  return 0.2126 * channelLin(r) + 0.7152 * channelLin(g) + 0.0722 * channelLin(b)
}

function contrastRatio(fgHex, bgHex) {
  const L1 = relativeLuminance(fgHex)
  const L2 = relativeLuminance(bgHex)
  const hi = Math.max(L1, L2)
  const lo = Math.min(L1, L2)
  return (hi + 0.05) / (lo + 0.05)
}

/** 主色实心底上的字色：优先白，不够 AA 则深墨（产品常见做法） */
export function onAccentColor(bgHex) {
  const white = '#ffffff'
  const ink = '#0f172a'
  return contrastRatio(white, bgHex) >= 4.5 ? white : ink
}

export const themeMode = ref(readInitialMode())
export const accentId = ref(readInitialAccent())

export const isDark = computed(() => themeMode.value === 'dark')

export const naiveTheme = computed(() => (isDark.value ? darkTheme : null))

export const activeAccent = computed(() => {
  return ACCENT_PRESETS.find((p) => p.id === accentId.value) || ACCENT_PRESETS[0]
})

export function accentColors(mode = themeMode.value, id = accentId.value) {
  const preset = ACCENT_PRESETS.find((p) => p.id === id) || ACCENT_PRESETS[0]
  return mode === 'dark' ? preset.dark : preset.light
}

function paintAccentVars() {
  if (typeof document === 'undefined') return
  const c = accentColors()
  const on = onAccentColor(c.primary)
  const root = document.documentElement
  root.setAttribute('data-accent', accentId.value)
  root.style.setProperty('--teal', c.primary)
  root.style.setProperty('--teal-deep', c.deep)
  root.style.setProperty('--teal-soft', c.soft)
  root.style.setProperty('--accent', c.primary)
  root.style.setProperty('--on-accent', on)
  root.style.setProperty('--main-tint', c.tint)
  root.style.setProperty('--dropzone-hover', c.dropHover)
  root.style.setProperty('--focus-ring', rgba(c.primary, isDark.value ? 0.5 : 0.45))
}

/** Naive 主色与卡片底对齐 Ops 中性色，日夜/主题色切换后控件对比度跟 CSS 同一套 */
export const naiveThemeOverrides = computed(() => {
  const dark = isDark.value
  const n = dark ? OPS_NEUTRALS.dark : OPS_NEUTRALS.light
  const c = accentColors()
  const on = onAccentColor(c.primary)
  const hoverOn = onAccentColor(c.deep)
  const line = `1px solid ${n.line}`
  return {
    common: {
      fontFamily:
        '"IBM Plex Sans", "Noto Sans SC", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif',
      fontFamilyMono: '"IBM Plex Mono", "Noto Sans SC", ui-monospace, monospace',
      primaryColor: c.primary,
      primaryColorHover: c.deep,
      primaryColorPressed: c.pressed,
      primaryColorSuppl: c.primary,
      infoColor: c.primary,
      successColor: n.success,
      warningColor: n.warning,
      errorColor: n.error,
      textColorBase: n.ink,
      textColor1: n.ink,
      textColor2: n.ink2,
      textColor3: n.muted,
      placeholderColor: n.muted,
      borderColor: n.line,
      dividerColor: n.lineSoft,
      cardColor: n.surface,
      modalColor: n.surface,
      popoverColor: n.surface,
      tableColor: n.surface,
      tableHeaderColor: n.surface2,
      inputColor: n.surface2,
      actionColor: n.surface2,
      hoverColor: dark ? rgba('#e6edf3', 0.06) : rgba('#0f172a', 0.04),
      bodyColor: n.bg,
      invertedColor: dark ? n.ink : n.bg,
      borderRadius: '6px',
    },
    Button: {
      textColorPrimary: on,
      textColorHoverPrimary: hoverOn,
      textColorPressedPrimary: on,
      textColorFocusPrimary: on,
      textColorDisabledPrimary: on,
      opacityDisabled: '0.45',
    },
    Card: {
      color: n.surface,
      colorModal: n.surface,
      borderColor: n.line,
      titleTextColor: n.ink,
      textColor: n.ink2,
    },
    DataTable: {
      thColor: n.surface2,
      tdColor: n.surface,
      borderColor: n.line,
      thTextColor: n.ink2,
      tdTextColor: n.ink,
    },
    Tabs: {
      tabTextColorLine: n.muted,
      tabTextColorActiveLine: dark ? c.deep : c.deep,
      tabTextColorHoverLine: n.ink,
      barColor: c.primary,
    },
    // radio-button：未选中禁止主色描边/主色字，否则像「双选中」
    Radio: {
      buttonBorderColor: n.line,
      buttonBorderColorHover: n.line,
      buttonBorderColorActive: c.primary,
      buttonColor: n.surface,
      buttonColorActive: rgba(c.primary, dark ? 0.18 : 0.12),
      buttonTextColor: n.ink,
      buttonTextColorHover: n.ink,
      buttonTextColorActive: dark ? c.deep : c.deep,
      buttonBoxShadow: 'inset 0 0 0 1px transparent',
      buttonBoxShadowHover: 'inset 0 0 0 1px transparent',
      buttonBoxShadowFocus: 'inset 0 0 0 1px transparent',
    },
    Collapse: {
      titleTextColor: n.ink,
      arrowColor: n.muted,
    },
    Input: {
      color: n.surface2,
      colorFocus: n.surface2,
      border: line,
      borderHover: `1px solid ${c.primary}`,
      borderFocus: `1px solid ${c.primary}`,
      placeholderColor: n.muted,
      textColor: n.ink,
      caretColor: c.primary,
    },
    InternalSelection: {
      color: n.surface2,
      border: line,
      borderHover: `1px solid ${c.primary}`,
      borderActive: `1px solid ${c.primary}`,
      borderFocus: `1px solid ${c.primary}`,
      placeholderColor: n.muted,
      textColor: n.ink,
    },
    Tag: {
      textColor: n.ink2,
      border: n.line,
      color: n.surface2,
    },
    Tooltip: {
      color: dark ? '#21262d' : n.ink,
      textColor: dark ? n.ink : '#ffffff',
    },
    Dialog: {
      color: n.surface,
      titleTextColor: n.ink,
      textColor: n.ink2,
    },
    Dropdown: {
      color: n.surface,
      optionTextColor: n.ink,
      optionTextColorHover: n.ink,
      optionTextColorActive: dark ? c.deep : c.deep,
      optionColorHover: dark ? rgba('#e6edf3', 0.08) : rgba('#0f172a', 0.05),
      optionColorActive: rgba(c.primary, dark ? 0.16 : 0.1),
    },
    Pagination: {
      itemTextColor: n.ink2,
      itemTextColorHover: c.deep,
      itemTextColorActive: on,
      itemColor: n.surface,
      itemColorHover: n.surface2,
      itemColorActive: c.primary,
      itemColorActiveHover: c.deep,
      itemBorder: line,
      itemBorderActive: `1px solid ${c.primary}`,
      buttonColor: n.surface,
      buttonBorder: line,
    },
    Alert: {
      colorSuccess: dark ? 'rgba(13, 59, 36, 0.55)' : '#ecfdf5',
      colorWarning: dark ? 'rgba(66, 32, 6, 0.55)' : '#fffbeb',
      colorError: dark ? 'rgba(73, 2, 2, 0.55)' : '#fef2f2',
      colorInfo: dark ? rgba(c.primary, 0.16) : c.soft,
      borderSuccess: dark ? '#238636' : '#6ee7b7',
      borderWarning: dark ? '#d29922' : '#fcd34d',
      borderError: dark ? '#da3633' : '#fca5a5',
      borderInfo: c.primary,
      titleTextColorSuccess: n.success,
      titleTextColorWarning: n.warning,
      titleTextColorError: n.error,
      titleTextColorInfo: c.deep,
      contentTextColorSuccess: n.ink2,
      contentTextColorWarning: n.ink2,
      contentTextColorError: n.ink2,
      contentTextColorInfo: n.ink2,
    },
  }
})

export function applyTheme(mode) {
  const next = mode === 'dark' ? 'dark' : 'light'
  themeMode.value = next
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-theme', next)
    document.documentElement.style.colorScheme = next
  }
  try {
    localStorage.setItem(STORAGE_KEY, next)
  } catch {
    /* ignore */
  }
  paintAccentVars()
}

export function applyAccent(id) {
  const next = ACCENT_PRESETS.some((p) => p.id === id) ? id : 'harbor'
  accentId.value = next
  try {
    localStorage.setItem(ACCENT_KEY, next)
  } catch {
    /* ignore */
  }
  paintAccentVars()
}

export function toggleTheme() {
  applyTheme(isDark.value ? 'light' : 'dark')
}

/** 启动时立刻落到 <html>，避免闪白 */
export function initTheme() {
  applyTheme(themeMode.value)
  applyAccent(accentId.value)
}
