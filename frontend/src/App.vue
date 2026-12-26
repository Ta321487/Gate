<template>
  <n-config-provider
    :locale="zhCN"
    :date-locale="dateZhCN"
    :theme="naiveTheme"
    :theme-overrides="naiveThemeOverrides"
  >
    <div class="app-shell" :class="{ 'nav-open': navOpen }">
      <div
        class="nav-backdrop"
        :hidden="!navOpen"
        @click="closeNav"
      />
      <aside class="sidebar" id="ops-sidebar">
        <div class="brand">
          <div class="brand-mark">毕设港</div>
          <div class="brand-sub">Gate · 运营台</div>
        </div>
        <nav class="nav">
          <template v-for="sec in navSections" :key="sec.id">
            <!-- 主航线常显：工作台 / 运行与连接 -->
            <div v-if="sec.items" class="nav-section">
              <div class="nav-label">{{ sec.label }}</div>
              <div
                v-for="item in sec.items"
                :key="item.to"
                class="nav-item"
                :class="{ active: isActive(item) }"
                :title="item.desc || undefined"
                role="link"
                tabindex="0"
                @click="go(item.to)"
                @keydown.enter.prevent="go(item.to)"
                @keydown.space.prevent="go(item.to)"
              >
                <span class="nav-item-label">{{ item.label }}</span>
              </div>
            </div>
            <!-- 资产台：段标与主航线同款静置；下面 4 条分组行同 nav-item，点开再出子项 -->
            <div v-else class="nav-section nav-section--asset">
              <div class="nav-label">{{ sec.label }}</div>
              <div
                v-for="g in sec.groups"
                :key="g.id"
                class="nav-subgroup"
              >
                <button
                  type="button"
                  class="nav-item nav-item--group"
                  :class="{ 'is-open': isAssetGroupOpen(g.id), active: isAssetGroupActive(g) && !isAssetGroupOpen(g.id) }"
                  :aria-expanded="isAssetGroupOpen(g.id) ? 'true' : 'false'"
                  @click="toggleAssetGroup(g.id)"
                >
                  <span class="nav-item-label">{{ g.label }}</span>
                  <span class="nav-caret" aria-hidden="true" />
                </button>
                <div v-show="isAssetGroupOpen(g.id)" class="nav-subfold-body">
                  <div
                    v-for="item in g.items"
                    :key="item.to"
                    class="nav-item nav-item--leaf"
                    :class="{ active: isActive(item) }"
                    :title="item.desc || undefined"
                    role="link"
                    tabindex="0"
                    @click="go(item.to)"
                    @keydown.enter.prevent="go(item.to)"
                    @keydown.space.prevent="go(item.to)"
                  >
                    <span class="nav-item-label">{{ item.label }}</span>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </nav>
      </aside>
      <div class="main">
        <header class="topbar">
          <div class="topbar-left">
            <button
              type="button"
              class="nav-toggle"
              :aria-label="navOpen ? '关闭菜单' : '打开菜单'"
              :aria-expanded="navOpen ? 'true' : 'false'"
              aria-controls="ops-sidebar"
              @click="toggleNav"
            >
              <span class="nav-toggle-bar" />
              <span class="nav-toggle-bar" />
              <span class="nav-toggle-bar" />
            </button>
            <nav class="crumb" aria-label="面包屑">
              <template v-for="(c, i) in crumbs" :key="i">
                <span v-if="i" class="crumb-sep"> / </span>
                <strong v-if="i === crumbs.length - 1">{{ c.label }}</strong>
                <router-link v-else-if="c.to" class="crumb-link" :to="c.to">{{ c.label }}</router-link>
                <span v-else>{{ c.label }}</span>
              </template>
            </nav>
          </div>
          <div class="theme-controls">
            <div class="accent-swatches" role="radiogroup" aria-label="主题色">
              <button
                v-for="p in ACCENT_PRESETS"
                :key="p.id"
                type="button"
                class="accent-swatch"
                role="radio"
                :aria-checked="accentId === p.id ? 'true' : 'false'"
                :aria-label="p.label"
                :title="p.label"
                :class="{ active: accentId === p.id }"
                :style="{ '--swatch': accentSwatch(p) }"
                @click="applyAccent(p.id)"
              />
            </div>
            <button
              type="button"
              class="theme-toggle"
              title="本机 git 提交，不是帮助文档"
              @click="openChangelog"
            >更新日志</button>
            <button
              type="button"
              class="theme-toggle"
              :title="isDark ? '切换日间模式' : '切换夜间模式'"
              @click="toggleTheme"
            >
              {{ isDark ? '日间' : '夜间' }}
            </button>
          </div>
        </header>
        <div class="content">
          <router-view />
        </div>
        <n-drawer v-model:show="changelogOpen" :width="440" placement="right">
          <n-drawer-content title="更新日志" closable>
            <p v-if="changelogError" class="small">{{ changelogError }}</p>
            <ContentLoading v-else-if="changelogLoading" compact :rows="4" />
            <template v-else>
              <div class="changelog-cal">
                <div class="changelog-cal-hd">
                  <button v-if="changelogView !== 'year'" type="button" class="changelog-nav" :disabled="!canShift(-1)" @click="shiftCal(-1)">‹</button>
                  <span v-else class="changelog-nav" />
                  <div class="changelog-cal-title">
                    <button v-if="changelogView === 'day'" type="button" @click="changelogView = 'month'">{{ monthName(viewMonth) }}</button>
                    <button v-if="changelogView !== 'year'" type="button" @click="changelogView = 'year'">{{ viewYear }}</button>
                    <span v-else>选择年份</span>
                  </div>
                  <button v-if="changelogView !== 'year'" type="button" class="changelog-nav" :disabled="!canShift(1)" @click="shiftCal(1)">›</button>
                  <span v-else class="changelog-nav" />
                </div>
                <div v-if="changelogView === 'year'" class="changelog-pick years">
                  <button
                    v-for="y in yearChoices"
                    :key="y"
                    type="button"
                    :class="{ on: y === viewYear }"
                    @click="pickYear(y)"
                  >{{ y }}</button>
                </div>
                <div v-else-if="changelogView === 'month'" class="changelog-pick">
                  <button
                    v-for="m in 12"
                    :key="m"
                    type="button"
                    :disabled="!monthAllowed(viewYear, m)"
                    :class="{ on: m === viewMonth }"
                    @click="pickMonth(m)"
                  >{{ monthName(m) }}</button>
                </div>
                <template v-else>
                  <div class="changelog-week">
                    <span v-for="w in weekNames" :key="w">{{ w }}</span>
                  </div>
                  <div class="changelog-days">
                    <button
                      v-for="(cell, i) in dayCells"
                      :key="i"
                      type="button"
                      class="changelog-day-btn"
                      :disabled="!cell"
                      :class="{ on: cell && isSelectedDay(cell), today: cell && isToday(cell) }"
                      @click="cell && pickDay(cell)"
                    >
                      <template v-if="cell">
                        {{ cell }}
                        <i v-if="hasChangelog(viewYear, viewMonth, cell)" />
                      </template>
                    </button>
                  </div>
                </template>
              </div>
              <div v-if="changelogView === 'day'" class="changelog-day">
                <h3>{{ changelogDayLabel }}</h3>
                <p v-if="viewedMonthHasNotes && !changelogDayNotes.length" class="small muted">这一天没有更新。</p>
                <ul v-else>
                  <li v-for="(note, i) in changelogDayNotes" :key="i">{{ note }}</li>
                </ul>
              </div>
              <p v-if="changelogView === 'day' && changelogDirty" class="small muted changelog-dirty">
                另有 {{ changelogDirty }} 个文件还没提交。
              </p>
            </template>
          </n-drawer-content>
        </n-drawer>
      </div>
    </div>
  </n-config-provider>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { zhCN, dateZhCN } from 'naive-ui'
import { api } from './api'
import ContentLoading from './components/ContentLoading.vue'
import { detailCrumb } from './opsShared'
import {
  ACCENT_PRESETS,
  accentId,
  applyAccent,
  accentColors,
  isDark,
  naiveTheme,
  naiveThemeOverrides,
  toggleTheme,
} from './theme'

function accentSwatch(preset) {
  return accentColors(isDark.value ? 'dark' : 'light', preset.id).primary
}

const route = useRoute()
const router = useRouter()
const navOpen = ref(false)
const changelogOpen = ref(false)
const changelogLoading = ref(false)
const changelogError = ref('')
const changelogItems = ref([])
const changelogDirty = ref(0)
const changelogDay = ref(Date.now())
const changelogView = ref('day')
const viewYear = ref(new Date().getFullYear())
const viewMonth = ref(new Date().getMonth() + 1)
const weekNames = ['一', '二', '三', '四', '五', '六', '日']
const monthNames = ['一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月']

function monthName(m) {
  return monthNames[m - 1]
}

const changelogClock = ref(Date.now())

function calendarBounds() {
  const now = new Date(changelogClock.value)
  return {
    now,
    max: (now.getFullYear() + 1) * 12 + 11,
    min: 2025 * 12,
  }
}

function monthIndex(year, month) {
  return year * 12 + (month - 1)
}

function monthAllowed(year, month) {
  const { min, max } = calendarBounds()
  const index = monthIndex(year, month)
  return index >= min && index <= max
}

const yearChoices = computed(() => {
  const { min, max } = calendarBounds()
  const years = []
  for (let y = Math.floor(min / 12); y <= Math.floor(max / 12); y += 1) years.push(y)
  return years
})

function syncViewFromDay() {
  const d = new Date(changelogDay.value)
  viewYear.value = d.getFullYear()
  viewMonth.value = d.getMonth() + 1
}

const dayCells = computed(() => {
  const first = new Date(viewYear.value, viewMonth.value - 1, 1)
  const lead = (first.getDay() + 6) % 7
  const count = new Date(viewYear.value, viewMonth.value, 0).getDate()
  const cells = Array(lead).fill(0)
  for (let day = 1; day <= count; day += 1) cells.push(day)
  while (cells.length % 7) cells.push(0)
  return cells
})

function canShift(delta) {
  if (changelogView.value === 'year') return false
  if (changelogView.value === 'month') {
    const next = viewYear.value + delta
    return yearChoices.value.includes(next)
  }
  return monthAllowed(
    viewYear.value + Math.floor((viewMonth.value - 1 + delta) / 12),
    ((viewMonth.value - 1 + delta) % 12 + 12) % 12 + 1,
  )
}

function latestDayInView() {
  const prefix = `${viewYear.value}-${String(viewMonth.value).padStart(2, '0')}-`
  const dates = Object.keys(changelogByDate.value).filter((day) => day.startsWith(prefix)).sort()
  return dates.length ? dates[dates.length - 1] : ''
}

function focusViewMonth() {
  const hit = latestDayInView()
  if (!hit) {
    changelogDay.value = new Date(viewYear.value, viewMonth.value - 1, 1).getTime()
    return
  }
  const [y, m, d] = hit.split('-').map(Number)
  changelogDay.value = new Date(y, m - 1, d).getTime()
}

function shiftCal(delta) {
  if (!canShift(delta)) return
  if (changelogView.value === 'month') {
    viewYear.value += delta
    return
  }
  const index = monthIndex(viewYear.value, viewMonth.value) + delta
  viewYear.value = Math.floor(index / 12)
  viewMonth.value = (index % 12) + 1
  focusViewMonth()
}

function pickYear(year) {
  viewYear.value = year
  if (!monthAllowed(year, viewMonth.value)) {
    const now = new Date(changelogClock.value)
    viewMonth.value = year === now.getFullYear() ? now.getMonth() + 1 : (year > now.getFullYear() ? 1 : 12)
  }
  changelogView.value = 'month'
}

function pickMonth(month) {
  if (!monthAllowed(viewYear.value, month)) return
  viewMonth.value = month
  changelogView.value = 'day'
  focusViewMonth()
}

function pickDay(day) {
  changelogDay.value = new Date(viewYear.value, viewMonth.value - 1, day).getTime()
}

function isSelectedDay(day) {
  const d = new Date(changelogDay.value)
  return d.getFullYear() === viewYear.value && d.getMonth() + 1 === viewMonth.value && d.getDate() === day
}

function isToday(day) {
  const now = new Date(changelogClock.value)
  return now.getFullYear() === viewYear.value
    && now.getMonth() + 1 === viewMonth.value
    && now.getDate() === day
}

function ymd(year, month, date) {
  return `${year}-${String(month).padStart(2, '0')}-${String(date).padStart(2, '0')}`
}

function ymdFromTs(ts) {
  const d = new Date(ts)
  return ymd(d.getFullYear(), d.getMonth() + 1, d.getDate())
}

const changelogByDate = computed(() => {
  const map = {}
  for (const item of changelogItems.value) {
    if (!map[item.date]) map[item.date] = []
    map[item.date].push(item.subject)
  }
  return map
})

function hasChangelog(year, month, date) {
  return !!changelogByDate.value[ymd(year, month, date)]
}

const changelogDayNotes = computed(() => changelogByDate.value[ymdFromTs(changelogDay.value)] || [])

const viewedMonthHasNotes = computed(() => !!latestDayInView())

const changelogDayLabel = computed(() => {
  if (!viewedMonthHasNotes.value) return `${monthName(viewMonth.value)}没有更新`
  const d = new Date(changelogDay.value)
  const n = changelogDayNotes.value.length
  const head = `${d.getMonth() + 1}月${d.getDate()}日`
  return n ? `${head} · ${n} 条` : head
})

async function openChangelog() {
  changelogClock.value = Date.now()
  changelogOpen.value = true
  changelogLoading.value = true
  changelogError.value = ''
  try {
    const res = await api.changelog()
    changelogItems.value = res.items || []
    changelogDirty.value = res.dirty || 0
    const latest = changelogItems.value[0]?.date
    if (latest) {
      const [y, m, day] = latest.split('-').map(Number)
      changelogDay.value = new Date(y, m - 1, day).getTime()
    }
    changelogView.value = 'day'
    syncViewFromDay()
    if (res.ok === false) changelogError.value = res.error || '读不到提交记录'
  } catch (err) {
    changelogItems.value = []
    changelogError.value = err?.message || '读不到提交记录'
  } finally {
    changelogLoading.value = false
  }
}

const assetGroups = [
  {
    id: 'copy',
    label: '文案与字典',
    items: [
      { to: '/zh-lexicon', label: '词表维护', desc: '列/表中文 COMMENT', match: ['zh-lexicon'] },
      { to: '/status-copy', label: '状态话术', desc: '状态码中文与空态', match: ['status-copy'] },
      { to: '/error-copy', label: '错误码中文', desc: '业务错误默认中文', match: ['error-copy'] },
      { to: '/dict-values', label: '字典台', desc: '业务枚举与下拉选项', match: ['dict-values'] },
      { to: '/widget-hints', label: '控件语义', desc: '字段标签到控件映射', match: ['widget-hints'] },
    ],
  },
  {
    id: 'demo',
    label: '演示与账号',
    items: [
      { to: '/demo-scripts', label: '演示剧本', desc: '答辩步骤与所需数据', match: ['demo-scripts'] },
      { to: '/demo-accounts', label: '测试账号', desc: '三端演示账号', match: ['demo-accounts'] },
      { to: '/menu-matrix', label: '菜单矩阵', desc: '岗位 × 菜单入口', match: ['menu-matrix'] },
    ],
  },
  {
    id: 'caps',
    label: '能力与规则',
    items: [
      { to: '/addon-suggest', label: '开关建议', desc: '开题扫词与开关证据', match: ['addon-suggest'] },
      { to: '/cap-cards', label: '能力说明', desc: 'README 说明与菜单入口', match: ['cap-cards'] },
      { to: '/rule-params', label: '规则参数', desc: '超时 / 提前量 / 倍率', match: ['rule-params'] },
    ],
  },
  {
    id: 'thesis',
    label: '论文图与表',
    items: [
      { to: '/diagram-titles', label: '论文图题', desc: '图种标题模板', match: ['diagram-titles'] },
      { to: '/diagram-verbs', label: '实体动作词', desc: '图内业务动词词源', match: ['diagram-verbs'] },
      { to: '/usecase-flows', label: '用例流程', desc: '用例描述表事件流', match: ['usecase-flows'] },
      { to: '/er-edge-copy', label: '表关系叙事', desc: '表边一句人话', match: ['er-edge-copy'] },
      { to: '/er-rel-verbs', label: 'E-R联系动词', desc: '菱形短词真源', match: ['er-rel-verbs'] },
    ],
  },
]

const navSections = [
  {
    id: 'work',
    label: '工作台',
    items: [
      { to: '/', label: '开工台', desc: '今日待办总览', match: ['ops-home'] },
      { to: '/projects', label: '项目', desc: '建项与履约管理', match: ['projects', 'project'] },
      {
        to: '/thesis-absorb',
        label: '终稿吸收',
        desc: '从终稿抽出要点，对照能力补齐',
        match: ['thesis-absorb', 'thesis-absorb-detail'],
      },
      { to: '/jobs', label: '任务队列', desc: '任务进度与重试', match: ['jobs'] },
      { to: '/fail-analysis', label: '失败分析', desc: '失败类型与排修', match: ['fail-analysis'] },
      { to: '/help', label: '帮助文档', desc: '流程说明与索引', match: ['help'] },
    ],
  },
  {
    id: 'runtime',
    label: '运行与连接',
    items: [
      { to: '/llm', label: '大模型', desc: '连接与用量', match: ['llm'] },
      { to: '/unsplash', label: 'Unsplash', desc: '图床配置', match: ['unsplash'] },
      { to: '/system', label: '运行环境', desc: '工具链与端口', match: ['system'] },
    ],
  },
  {
    id: 'assets',
    label: '资产台',
    groups: assetGroups,
  },
]

/** 资产台只折子组：进某维护页时展开对应组，离开主航线时收起叶子 */
const assetGroupOpen = ref({})

function isActive(item) {
  return item.match.includes(route.name)
}

function findAssetGroupId(routeName) {
  for (const g of assetGroups) {
    if (g.items.some((it) => it.match.includes(routeName))) return g.id
  }
  return null
}

function isAssetGroupOpen(id) {
  return !!assetGroupOpen.value[id]
}

function isAssetGroupActive(g) {
  return g.items.some((it) => isActive(it))
}

function syncAssetFoldFromRoute() {
  const gid = findAssetGroupId(route.name)
  assetGroupOpen.value = gid ? { [gid]: true } : {}
}

function toggleAssetGroup(id) {
  const nextOpen = !assetGroupOpen.value[id]
  // 手风琴：同时只开一组，避免资产区再次拉长
  assetGroupOpen.value = nextOpen ? { [id]: true } : {}
}

watch(() => route.name, syncAssetFoldFromRoute, { immediate: true })

function closeNav() {
  navOpen.value = false
}

function toggleNav() {
  navOpen.value = !navOpen.value
}

function go(to) {
  router.push(to)
  closeNav()
}

watch(navOpen, (open) => {
  document.body.classList.toggle('nav-lock', open)
})

function onKey(e) {
  if (e.key === 'Escape') closeNav()
}

function onResize() {
  if (window.matchMedia('(min-width: 901px)').matches) closeNav()
}

onMounted(() => {
  window.addEventListener('keydown', onKey)
  window.addEventListener('resize', onResize)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('resize', onResize)
  document.body.classList.remove('nav-lock')
})

const crumbs = computed(() => {
  const root = { label: '毕设港', to: '/' }
  if (route.name === 'project') {
    return [root, { label: '项目', to: '/projects' }, { label: detailCrumb.value || '详情' }]
  }
  if (route.name === 'not-found' || route.name === 'error-500') {
    return [root, { label: route.meta.crumb || '异常' }]
  }
  return [root, { label: route.meta.crumb || '' }]
})
</script>
