/** 会话：localStorage 只是壳，真登录态在服务端 HttpSession。 */

import axios from 'axios'
import { APP_DELIVERED } from '../appDelivered.js'
import { adminLoginPath, isSplitEntry, staffLoginPath } from './authEntry.js'
import { schemaLabels } from './domainSchema.js'

let kicking = false
/** @type {boolean|null} null=未探测 */
let sessionCache = null
let sessionProbe = null
let idleTimer = null
let idleBound = false

export function clearAuthStorage() {
  localStorage.removeItem('token')
  localStorage.removeItem('role')
  localStorage.removeItem('username')
  localStorage.removeItem('nickname')
  localStorage.removeItem('avatarUrl')
  localStorage.removeItem('profileEditable')
  localStorage.removeItem('superAdmin')
  localStorage.removeItem('staffPost')
  localStorage.removeItem('staffKind')
  localStorage.removeItem('mustChangePassword')
  localStorage.removeItem('mustActivateEmail')
  stopIdleWatch()
  sessionCache = null
}

/** 业务码 40100 = 未登录 / 会话失效（验证码 40101 / 停用 40102 / 锁定 40103 不踢） */
export function isUnauthorizedPayload(body) {
  if (!body || typeof body !== 'object') return false
  const code = Number(body.code)
  if (code === 40100) return true
  return code !== 40101 && code !== 40102 && code !== 40103 && String(body.message || '') === '未登录'
}

export function isAccountDisabledPayload(body) {
  if (!body || typeof body !== 'object') return false
  if (Number(body.code) === 40102) return true
  return String(body.message || '').includes('停用')
}

export function isAccountLockedPayload(body) {
  if (!body || typeof body !== 'object') return false
  return Number(body.code) === 40103
}

export function authPolicy() {
  const fromSchema = APP_DELIVERED?.schema?.authPolicy
  if (fromSchema && typeof fromSchema === 'object') return fromSchema
  return {
    lockMaxAttempts: 5,
    lockMinutes: 15,
    passwordMaxDays: 0,
    rememberDays: 7,
    passwordMinLength: 6,
    sessionIdleMinutes: 30,
    maxSessions: 5,
    requireInvite: 0,
    requireEmailActivate: 1,
  }
}

export function setMustChangePassword(flag) {
  if (flag) localStorage.setItem('mustChangePassword', '1')
  else localStorage.removeItem('mustChangePassword')
}

export function mustChangePassword() {
  return localStorage.getItem('mustChangePassword') === '1'
}

export function setMustActivateEmail(flag) {
  if (flag) localStorage.setItem('mustActivateEmail', '1')
  else localStorage.removeItem('mustActivateEmail')
}

export function mustActivateEmail() {
  return localStorage.getItem('mustActivateEmail') === '1'
}

export async function logoutOnServer() {
  try {
    await axios.post('/api/auth/logout', {}, { withCredentials: true, timeout: 8000 })
  } catch {
    /* 会话可能已失效 */
  }
}

function idleHint() {
  const fromLabels = (schemaLabels()?.sessionIdleHint || '').trim()
  return fromLabels || '登录已超时，请重新登录'
}

function onIdleActivity() {
  if (!localStorage.getItem('token')) return
  bumpIdleTimer()
}

function bumpIdleTimer() {
  if (idleTimer) clearTimeout(idleTimer)
  const mins = Number(authPolicy().sessionIdleMinutes) || 30
  idleTimer = setTimeout(() => {
    import('../router').then((mod) => {
      const router = mod.default
      kickToLogin(router, idleHint())
    }).catch(() => {})
  }, Math.max(1, mins) * 60 * 1000)
}

export function startIdleWatch() {
  if (typeof window === 'undefined' || idleBound) {
    bumpIdleTimer()
    return
  }
  idleBound = true
  ;['click', 'keydown', 'mousemove', 'touchstart'].forEach((ev) => {
    window.addEventListener(ev, onIdleActivity, { passive: true })
  })
  bumpIdleTimer()
}

export function stopIdleWatch() {
  if (idleTimer) {
    clearTimeout(idleTimer)
    idleTimer = null
  }
  if (typeof window !== 'undefined' && idleBound) {
    ;['click', 'keydown', 'mousemove', 'touchstart'].forEach((ev) => {
      window.removeEventListener(ev, onIdleActivity)
    })
    idleBound = false
  }
}

export function loginPathForRole(role, staffKind = '') {
  if (role === 'admin' && isSplitEntry()) {
    if (staffKind === 'worker' || localStorage.getItem('staffKind') === 'worker') {
      return staffLoginPath()
    }
    return adminLoginPath()
  }
  return '/login'
}

export function isLoggedIn() {
  return !!localStorage.getItem('token')
}

export function isGuestBrowseEnabled() {
  return !!APP_DELIVERED?.portalGuestBrowse
}

export function guestTeaserLimit() {
  const n = Number(APP_DELIVERED?.guestTeaserLimit)
  return Number.isFinite(n) && n > 0 ? n : 3
}

export function guestLoginCta() {
  const fromDelivered = (APP_DELIVERED?.guestLoginCta || '').trim()
  if (fromDelivered) return fromDelivered
  const fromLabels = (schemaLabels()?.guestLoginCta || '').trim()
  return fromLabels || '登录查看更多'
}

/** 游客可进的门户路径（不含管理端） */
export function isPortalPublicPath(path) {
  if (!path) return false
  if (path === '/home' || path === '/' || path === '/archive' || path === '/notices' || path === '/guestbook' || path === '/slots' || path === '/account' || path === '/cert-verify') {
    return true
  }
  // 影院/演艺主页：游客可回场次列表（选座图仍要登录）
  if (path === '/seats/shows' || path.startsWith('/seats/shows?')) return true
  // 演艺皮：场次详情可逛；点选座再登录
  if (path.startsWith('/archive/item/')) return true
  if (path.startsWith('/notices/')) return true
  return false
}

/** 登录后完整回跳（可含 ?query）；地址栏 redirect 只留 path，避免嵌套问号被追问 */
const POST_LOGIN_REDIRECT_KEY = 'gf_post_login_redirect'

export function stashPostLoginRedirect(fullPath) {
  const redir = String(fullPath || '').trim() || '/'
  try {
    sessionStorage.setItem(POST_LOGIN_REDIRECT_KEY, redir)
  } catch {
    /* 隐私模式等 */
  }
  return redir
}

export function peekPostLoginRedirect(queryRedirect) {
  let stored = ''
  try {
    stored = sessionStorage.getItem(POST_LOGIN_REDIRECT_KEY) || ''
  } catch {
    stored = ''
  }
  if (stored) return stored
  return typeof queryRedirect === 'string' ? queryRedirect : ''
}

export function clearPostLoginRedirect() {
  try {
    sessionStorage.removeItem(POST_LOGIN_REDIRECT_KEY)
  } catch {
    /* ignore */
  }
}

/**
 * 踢登录时的路由目标：地址栏最多 `?redirect=/archive`，完整 `/archive?categoryId=5` 进 sessionStorage。
 * @param {string} [fullPath]
 */
export function loginRouteLocation(fullPath) {
  const redir = stashPostLoginRedirect(fullPath || '/')
  const pathOnly = String(redir).split(/[?#]/)[0] || '/'
  if (!pathOnly.startsWith('/') || pathOnly.startsWith('//')) {
    return { path: '/login' }
  }
  if (pathOnly === '/' || pathOnly === '/home' || pathOnly === '/login') {
    return { path: '/login' }
  }
  return { path: '/login', query: { redirect: pathOnly } }
}

/**
 * 未登录则跳登录并带 redirect；已登录返回 true。
 * @param {import('vue-router').Router} router
 * @param {string} [redirect]
 */
export function requireLogin(router, redirect) {
  if (isLoggedIn()) return true
  const redir = redirect || router.currentRoute?.value?.fullPath || '/'
  router.push(loginRouteLocation(redir))
  return false
}

/** 登录成功后解析回跳：优先 session 完整路径，其次地址栏 path。 */
export function takePostLoginRedirect(queryRedirect) {
  const redir = peekPostLoginRedirect(queryRedirect)
  clearPostLoginRedirect()
  return redir
}

/** 不经业务拦截器探测会话，避免循环依赖 */
export async function probeSession() {
  if (!localStorage.getItem('token')) {
    sessionCache = false
    return false
  }
  if (sessionCache === true) return true
  if (sessionProbe) return sessionProbe
  sessionProbe = axios
    .get('/api/auth/me', { withCredentials: true, timeout: 8000 })
    .then((res) => {
      const body = res.data
      const ok = body && Number(body.code) === 0 && !isUnauthorizedPayload(body)
      sessionCache = ok
      if (!ok) {
        clearAuthStorage()
      } else if (body.data && typeof body.data === 'object') {
        const u = body.data
        if (u.staffPost != null) localStorage.setItem('staffPost', u.staffPost || '')
        if (u.staffKind != null) localStorage.setItem('staffKind', u.staffKind || '')
        if (u.superAdmin != null) localStorage.setItem('superAdmin', String(!!u.superAdmin))
        if (u.mustChangePassword != null) setMustChangePassword(!!u.mustChangePassword)
        if (u.mustActivateEmail != null) setMustActivateEmail(!!u.mustActivateEmail)
        startIdleWatch()
      }
      return ok
    })
    .catch(() => {
      sessionCache = false
      clearAuthStorage()
      return false
    })
    .finally(() => {
      sessionProbe = null
    })
  return sessionProbe
}

export function markSessionOk() {
  sessionCache = true
  startIdleWatch()
}

const PROFILE_DISPLAY_EVENT = 'gf-profile-display'

/**
 * 顶栏 / 账户短页 / 资料页身份卡同一套显示名：昵称优先，不用 realName 顶掉（真名只在表单里改）。
 * @param {string|null|undefined} nickname
 * @param {string|null|undefined} username
 * @param {string} [fallback='我']
 */
export function chromeDisplayName(nickname, username, fallback = '我') {
  const nick = String(nickname || '').trim()
  if (nick) return nick
  const user = String(username || '').trim()
  if (user) return user
  return fallback
}

/**
 * 写入昵称/头像并通知各布局顶栏立即刷新（同页保存后无需跳转）。
 * @param {{ nickname?: string|null, avatarUrl?: string|null }} [patch]
 */
export function syncProfileDisplay(patch = {}) {
  if (Object.prototype.hasOwnProperty.call(patch, 'nickname')) {
    const n = patch.nickname == null ? '' : String(patch.nickname)
    if (n) localStorage.setItem('nickname', n)
    else localStorage.removeItem('nickname')
  }
  if (Object.prototype.hasOwnProperty.call(patch, 'avatarUrl')) {
    const a = patch.avatarUrl == null ? '' : String(patch.avatarUrl)
    if (a) localStorage.setItem('avatarUrl', a)
    else localStorage.removeItem('avatarUrl')
  }
  if (typeof window === 'undefined') return
  window.dispatchEvent(
    new CustomEvent(PROFILE_DISPLAY_EVENT, {
      detail: {
        nickname: localStorage.getItem('nickname') || '',
        avatarUrl: localStorage.getItem('avatarUrl') || '',
      },
    }),
  )
}

/** @param {(detail: { nickname: string, avatarUrl: string }) => void} handler */
export function onProfileDisplayChange(handler) {
  if (typeof window === 'undefined') return () => {}
  const fn = (e) => handler(e.detail || {})
  window.addEventListener(PROFILE_DISPLAY_EVENT, fn)
  return () => window.removeEventListener(PROFILE_DISPLAY_EVENT, fn)
}

/**
 * 清本地态并跳登录页。可重复调用，只跳一次。
 * @param {import('vue-router').Router} router
 * @param {string} [message]
 */
export function kickToLogin(router, message) {
  if (kicking) return
  kicking = true
  const role = localStorage.getItem('role')
  const staffKind = localStorage.getItem('staffKind') || ''
  logoutOnServer().finally(() => {
    clearAuthStorage()
    const path = loginPathForRole(role, staffKind)
    const disabled = String(message || '').includes('停用')
    const go = () => {
      const cur = router.currentRoute?.value?.path
      if (
        cur === path
        || cur === '/login'
        || cur === '/admin/login'
        || cur === '/staff/login'
        || cur === '/register'
        || cur === '/forgot-password'
      ) {
        kicking = false
        return
      }
      const query = disabled ? { reason: 'disabled' } : undefined
      router.replace({ path, query }).finally(() => {
        kicking = false
      })
    }
    if (message) {
      import('element-plus')
        .then(({ ElMessage }) => {
          ElMessage.error(message)
          go()
        })
        .catch(go)
    } else {
      go()
    }
  })
}
