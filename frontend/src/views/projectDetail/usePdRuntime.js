/**
 * 预览运行态（启停、地址、忙碌门闩）。挂入 useProjectDetail。
 */
import { computed, onUnmounted, reactive, ref, watch } from 'vue'
import { api, message } from '../../api'
import { resolveRuntimeWaitCopy, runtimeCanStop, runtimeTransient } from './pdRuntimeFmt'

/**
 * @param {object} deps
 * @param {import('vue').Ref} deps.p
 * @param {import('vue').Ref<string>} deps.tab
 * @param {import('vue-router').RouteLocationNormalizedLoaded} deps.route
 * @param {{ load: Function, viewActive: Function, getViewEpoch: () => number }} deps.ctx
 */
export function usePdRuntime({ p, tab, route, ctx }) {
  const rt = reactive({
    backend_status: 'stopped',
    frontend_status: 'stopped',
    preview_url: null,
    backend_url: null,
    public_host: '127.0.0.1',
    backend_log_tail: '',
    frontend_log_tail: '',
  })
  const rtBusyBe = ref(false)
  const rtBusyFe = ref(false)
  const rtPendingAll = ref('')
  /** 最近一次启停操作；过渡态文案优先用它，刷新中途无记录时再按 status 推断 */
  const rtLastOp = ref({ side: '', action: '' })
  const rtAnyBusy = computed(() => rtBusyBe.value || rtBusyFe.value)
  const rtAllBusy = computed(() => rtBusyBe.value && rtBusyFe.value)
  /** IDE 式：已在跑就不能再启动；全停就不能关/重启；生成中禁止启动/重启 */
  const rtGenerating = computed(() => p.value?.status === 'generating')
  const rtBeLive = computed(() => runtimeCanStop(rt.backend_status))
  const rtFeLive = computed(() => runtimeCanStop(rt.frontend_status))
  const rtAnyLive = computed(() => rtBeLive.value || rtFeLive.value)
  const rtBothLive = computed(() => rtBeLive.value && rtFeLive.value)
  /** 启停过渡态（starting/stopping）：busy 已消时仍禁重复主操作，靠状态机而非拖住 loading */
  const rtSettling = computed(
    () => runtimeTransient(rt.backend_status) || runtimeTransient(rt.frontend_status),
  )
  const rtWaitCopy = computed(() =>
    resolveRuntimeWaitCopy({
      side: rtLastOp.value.side,
      action: rtLastOp.value.action,
      beStatus: rt.backend_status,
      feStatus: rt.frontend_status,
    }),
  )
  const rtCanStartAll = computed(
    () =>
      Boolean(p.value?.workspace_path) &&
      !rtGenerating.value &&
      !rtAnyBusy.value &&
      !rtSettling.value &&
      !rtBothLive.value,
  )
  // 停止：starting 仍可停（与改前一致）；仅 start/restart 受 settling 门闩
  const rtCanStopAll = computed(
    () => Boolean(p.value?.workspace_path) && !rtAnyBusy.value && rtAnyLive.value,
  )
  const rtCanRestartAll = computed(
    () => rtCanStopAll.value && !rtGenerating.value && !rtSettling.value,
  )
  const backendAddr = computed(() => {
    if (rt.backend_url) return rt.backend_url
    const host = rt.public_host || '127.0.0.1'
    const port = p.value?.backend_port
    return port ? `http://${host}:${port}` : ''
  })
  const frontendAddr = computed(() => {
    if (rt.preview_url) return rt.preview_url
    const host = rt.public_host || '127.0.0.1'
    const port = p.value?.frontend_port
    return port ? `http://${host}:${port}` : ''
  })
  const rtStartBlockedReason = computed(() => {
    const base = p.value?.preview_blocked_reason || ''
    if (base) return base
    if (!rtCanStartAll.value) {
      if (rtBothLive.value) return '前后端已在运行'
      if (rtAnyBusy.value || rtSettling.value) {
        const t = String(rtWaitCopy.value?.title || '').replace(/…$/, '')
        return t ? `${t} · 请稍候` : '运行态切换中 · 请稍候'
      }
    }
    return ''
  })

  async function refreshRuntime(projectId, { probe = true } = {}) {
    const id = projectId || route.params.id
    if (!id || id === 'undefined' || id === 'null') return
    let data
    try {
      // 监视轮询 probe=false：不 HTTP 探活，避免连刷占池拖死其它页（P8）
      data = await api.runtime(id, { probe, silent: !probe })
    } catch {
      return
    }
    if (route.params.id !== id) return
    rt.preview_url = data.preview_url || null
    rt.backend_url = data.backend_url || null
    rt.public_host = data.public_host || '127.0.0.1'
    if (p.value && p.value.id === id) {
      p.value.backend_port = data.backend_port || 0
      p.value.frontend_port = data.frontend_port || 0
      if (data.project_status) {
        p.value.status = data.project_status
        p.value.backend_running = ['starting', 'healthy'].includes(data.backend_status)
        p.value.frontend_running = ['starting', 'healthy'].includes(data.frontend_status)
      }
    }
    rt.backend_log_tail = data.backend_log_tail || ''
    rt.frontend_log_tail = data.frontend_log_tail || ''
    const be = data.backend_status || 'stopped'
    const fe = data.frontend_status || 'stopped'
    // 仅忙碌的那一侧保留中间态，另一侧照常刷新
    if (rtBusyBe.value) {
      if (rt.backend_status === 'stopping') {
        rt.backend_status = be === 'stopped' ? 'stopped' : 'stopping'
      } else if (rt.backend_status === 'starting') {
        rt.backend_status = be === 'stopped' ? 'starting' : be
      } else {
        rt.backend_status = be
      }
    } else {
      rt.backend_status = be
    }
    if (rtBusyFe.value) {
      if (rt.frontend_status === 'stopping') {
        rt.frontend_status = fe === 'stopped' ? 'stopped' : 'stopping'
      } else if (rt.frontend_status === 'starting') {
        rt.frontend_status = fe === 'stopped' ? 'starting' : fe
      } else {
        rt.frontend_status = fe
      }
    } else {
      rt.frontend_status = fe
    }
  }

  function _runtimeSettled(side, action) {
    const be = rt.backend_status
    const fe = rt.frontend_status
    const beDone = be !== 'starting' && be !== 'stopping'
    const feDone = fe !== 'starting' && fe !== 'stopping'
    if (side === 'backend') return beDone
    if (side === 'frontend') return feDone
    if (action === 'stop') return be === 'stopped' && fe === 'stopped'
    return beDone && feDone
  }

  /** 运行页在启动中/停止中持续刷状态，避免等超时后一直转圈要人刷新 */
  let rtWatchTimer = null
  let rtWatchInFlight = false
  /** 多数 tick 只看端口（P8）；隔几次 HTTP 探活，避免「端口在听」假 healthy 早开预览 */
  let rtWatchTick = 0
  function stopRtWatch() {
    if (rtWatchTimer) {
      clearInterval(rtWatchTimer)
      rtWatchTimer = null
    }
    rtWatchInFlight = false
    rtWatchTick = 0
  }
  function rtNeedsWatch() {
    return (
      rtBusyBe.value
      || rtBusyFe.value
      || runtimeTransient(rt.backend_status)
      || runtimeTransient(rt.frontend_status)
    )
  }
  function startRtWatch() {
    if (rtWatchTimer) return
    rtWatchTimer = setInterval(async () => {
      if (tab.value !== 'runtime') {
        stopRtWatch()
        return
      }
      if (!rtNeedsWatch()) {
        stopRtWatch()
        return
      }
      if (rtWatchInFlight) return
      rtWatchInFlight = true
      rtWatchTick += 1
      try {
        // 每第 3 次（约 4.5s）探活一次；其余只认进程/端口 → starting/stopped
        await refreshRuntime(undefined, { probe: rtWatchTick % 3 === 0 })
      } finally {
        rtWatchInFlight = false
      }
    }, 1500)
  }
  watch(
    () => [tab.value, rt.backend_status, rt.frontend_status, rtBusyBe.value, rtBusyFe.value],
    () => {
      if (tab.value === 'runtime' && rtNeedsWatch()) startRtWatch()
      else if (tab.value !== 'runtime') stopRtWatch()
    },
  )
  onUnmounted(stopRtWatch)

  async function rtAction(side, action) {
    const projectId = p.value?.id
    if (!projectId) return
    if (action === 'start' || action === 'restart') {
      const blocked = p.value?.preview_blocked_reason
      if (blocked) {
        message.warning(blocked)
        return
      }
    }
    const epoch = ctx.getViewEpoch()
    const touchBe = side === 'all' || side === 'backend'
    const touchFe = side === 'all' || side === 'frontend'
    if ((touchBe && rtBusyBe.value) || (touchFe && rtBusyFe.value)) return
    if (touchBe) rtBusyBe.value = true
    if (touchFe) rtBusyFe.value = true
    if (side === 'all') rtPendingAll.value = action
    rtLastOp.value = { side, action }

    if (action === 'start' || action === 'restart') {
      if (touchBe) rt.backend_status = 'starting'
      if (touchFe) rt.frontend_status = 'starting'
    } else if (action === 'stop') {
      if (touchBe) rt.backend_status = 'stopping'
      if (touchFe) rt.frontend_status = 'stopping'
    }
    startRtWatch()
    try {
      const res = await api.runtimeAction(projectId, side, action)
      if (!ctx.viewActive(projectId, epoch)) return
      // 启停接口已成功：用响应体 + runtime 投影对齐，勿整页 load（会拖产物/门禁、超时后按钮仍转圈）
      const meta = res?.data && typeof res.data === 'object' ? res.data : {}
      if (p.value && p.value.id === projectId) {
        if (meta.backend_port != null) p.value.backend_port = meta.backend_port
        if (meta.frontend_port != null) p.value.frontend_port = meta.frontend_port
        if (meta.project_status) p.value.status = meta.project_status
      }
      // 轻量对齐一次即可；冷启动 settled 靠 startRtWatch，勿把 busy 绑到 Maven 长轮询
      await refreshRuntime(projectId)
    } catch (e) {
      const timedOut =
        e?.code === 'ECONNABORTED' || /timeout/i.test(String(e?.message || ''))
      message.error(
        timedOut
          ? '启停请求超时 · 服务端可能已受理，请看运行状态或刷新对齐'
          : e?.response?.data?.detail || e?.message || '启停失败',
      )
    } finally {
      if (touchBe) rtBusyBe.value = false
      if (touchFe) rtBusyFe.value = false
      if (side === 'all') rtPendingAll.value = ''
      if (ctx.viewActive(projectId, epoch) && tab.value === 'runtime') {
        void refreshRuntime(projectId).then(() => {
          if (rtNeedsWatch()) startRtWatch()
        })
      }
    }
  }

  function openPreview() {
    // 只开前端不够：Vite 健康时代理到未就绪 Spring → 页面能开、接口 500，刷新才好
    if (rt.frontend_status !== 'healthy') {
      message.warning('前端未就绪')
      return
    }
    if (rt.backend_status !== 'healthy') {
      message.warning('后端未就绪 · 现在打开预览接口会失败，请稍候')
      return
    }
    const url = rt.preview_url || frontendAddr.value
    if (url) {
      window.open(url, '_blank')
      return
    }
    message.warning('前端未就绪')
  }

  watch(
    () => [rtSettling.value, rtAnyBusy.value],
    ([settling, busy]) => {
      if (!settling && !busy) rtLastOp.value = { side: '', action: '' }
    },
  )

  return {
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
  }
}
