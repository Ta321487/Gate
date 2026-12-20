<template>
  <AuthShell
    :template="template"
    :title="title"
    :watermark="watermark"
    :eyebrow="labels.authEyebrow || '欢迎使用'"
    :lead="authLead"
    :points="authPoints"
    :heading="heading"
    :sub="sub"
    :note="note"
    :bg-url="loginBgUrl"
  >
    <form class="form" @submit.prevent="onLogin">
      <label v-if="showRolePicker" class="field">
        <span class="lab">登录身份<i class="req" aria-hidden="true">*</i></span>
        <el-radio-group v-if="roleWidget === 'radio'" v-model="form.loginAs" class="role-radio">
          <el-radio v-for="opt in roleOptions" :key="opt.id" :value="opt.id" border>
            {{ opt.label }}
          </el-radio>
        </el-radio-group>
        <el-select
          v-else
          v-model="form.loginAs"
          placeholder="请选择登录身份"
          style="width: 100%"
        >
          <el-option v-for="opt in roleOptions" :key="opt.id" :label="opt.label" :value="opt.id" />
        </el-select>
      </label>
      <label class="field">
        <span class="lab">用户名<i class="req" aria-hidden="true">*</i></span>
        <el-input v-model="form.username" autocomplete="username" placeholder="请输入用户名" />
      </label>
      <label class="field">
        <span class="lab">密码<i class="req" aria-hidden="true">*</i></span>
        <el-input
          v-model="form.password"
          type="password"
          show-password
          autocomplete="current-password"
          placeholder="请输入密码"
        />
      </label>
      <label class="field">
        <span class="lab">验证码<i class="req" aria-hidden="true">*</i></span>
        <div class="captcha-row">
          <el-input v-model="form.captcha" placeholder="验证码" maxlength="4" />
          <button
            type="button"
            class="captcha-btn"
            :class="{ spinning: captchaSpin }"
            :title="labels.captchaRefreshHint || '点击刷新验证码'"
            :aria-label="labels.captchaRefreshHint || '点击刷新验证码'"
            @click="loadCaptcha"
          >
            <img v-if="captchaImg" :src="captchaImg" alt="验证码图片，点击可刷新" />
            <span v-else>加载中</span>
          </button>
        </div>
        <p v-if="captchaFailHintOn" class="field-hint warn">{{ labels.captchaFailHint || '验证码多次错误，请看清后重试' }}</p>
      </label>
      <div class="extras-row">
        <el-checkbox v-model="form.remember">{{ labels.rememberLoginLabel || '记住登录' }}</el-checkbox>
        <button type="button" class="linkish" @click="fillTrial">
          {{ labels.trialLoginFillLabel || '填入试用账号' }}
        </button>
      </div>
      <el-button class="submit" type="primary" native-type="submit" :loading="loading">
        登录
      </el-button>
    </form>
    <template #footer>
      <template v-if="entrySide === 'admin' || entrySide === 'staff'">
        <span>{{ userLabel }}？</span>
        <router-link to="/login">返回门户登录</router-link>
        <template v-if="entrySide === 'admin' && showStaffLink">
          <span class="sep">·</span>
          <router-link to="/staff/login">员工端入口</router-link>
        </template>
        <template v-if="entrySide === 'staff'">
          <span class="sep">·</span>
          <router-link to="/admin/login">管理端入口</router-link>
        </template>
      </template>
      <template v-else>
        <template v-if="showBackHome">
          <router-link :to="backHomePath">{{ backHomeLabel }}</router-link>
          <span class="sep">·</span>
        </template>
        <router-link to="/forgot-password">{{ labels.forgotPasswordLink || '忘记密码' }}</router-link>
        <span class="sep">·</span>
        <span>还没有账号？</span>
        <router-link to="/register">立即注册</router-link>
        <template v-if="orderShareOn">
          <span class="sep">·</span>
          <button type="button" class="share-lookup" @click="lookupShare">凭口令查单</button>
        </template>
        <template v-if="entryMode === 'split_entry'">
          <span class="sep">·</span>
          <router-link to="/admin/login">管理端入口</router-link>
          <template v-if="showStaffLink">
            <span class="sep">·</span>
            <router-link to="/staff/login">员工端入口</router-link>
          </template>
        </template>
      </template>
    </template>
  </AuthShell>
</template>

<script setup>
/** 登录页：入口模式与身份控件读应用交付配置 */
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api/http'
import AuthShell from '../components/AuthShell.vue'
import { pickAuthTemplate } from '../utils/authTemplates'
import {
  loginRoleOptions,
  pickAuthEntryMode,
  pickAuthRoleWidget,
  showStaffLoginLink,
} from '../utils/authEntry'
import { APP_DELIVERED } from '../appDelivered.js'
import { roleLabel, schemaLabels, getSchema } from '../utils/domainSchema.js'
import { portalBrandHomePath } from '../utils/menuRoutes.js'
import { homePathAfterLogin } from '../utils/staffPosts.js'
import {
  authPolicy,
  isGuestBrowseEnabled,
  mustActivateEmail,
  peekPostLoginRedirect,
  setMustActivateEmail,
  setMustChangePassword,
  takePostLoginRedirect,
} from '../utils/session.js'

const props = defineProps({
  /** portal | admin | staff */
  entrySide: { type: String, default: '' },
})

const router = useRouter()
const route = useRoute()
const template = ref(pickAuthTemplate())
const entryMode = pickAuthEntryMode()
const roleWidget = pickAuthRoleWidget()
const labels = schemaLabels()
const marketplace = computed(() => !!getSchema()?.shopMarketplace)
const orderShareOn = computed(() => !!getSchema()?.tradeThicken?.orderShare)
const orderShareLabel = computed(() => labels.orderShareLabel || '分享口令')
const orderShareHint = computed(() => labels.orderShareHint || '')
const userLabel = computed(() => roleLabel('user', '用户'))
const subLabel = computed(() => roleLabel('subadmin', '子管'))
const showStaffLink = computed(() => showStaffLoginLink())
const showBackHome = computed(() => isGuestBrowseEnabled())
const backHomePath = computed(() => portalBrandHomePath())
const backHomeLabel = computed(
  () => String(labels.loginBackHome || labels.backHomeLabel || '返回首页').trim() || '返回首页',
)
const title = ref(
  labels.appName || APP_DELIVERED.title || import.meta.env.VITE_APP_TITLE || '毕设系统',
)
const loginBgUrl = ref('')

const entrySide = computed(() => {
  if (props.entrySide === 'admin' || props.entrySide === 'portal' || props.entrySide === 'staff') {
    return props.entrySide
  }
  if (route.path.startsWith('/admin/login')) return 'admin'
  if (route.path.startsWith('/staff/login')) return 'staff'
  return 'portal'
})

const roleOptions = computed(() => {
  if (entryMode === 'role_pick') return loginRoleOptions('all')
  if (entryMode === 'split_entry' && entrySide.value === 'admin') return loginRoleOptions('admin')
  if (entryMode === 'split_entry' && entrySide.value === 'staff') return loginRoleOptions('staff')
  return loginRoleOptions('portal')
})

const showRolePicker = computed(() => {
  if (entryMode === 'unified') return false
  if (entryMode === 'split_entry' && entrySide.value === 'portal') return false
  return roleOptions.value.length > 0
})

const needLoginAs = computed(() => entryMode !== 'unified')

const heading = computed(() => {
  if (entrySide.value === 'admin') return marketplace.value ? '管理端登录' : '管理端登录'
  if (entrySide.value === 'staff') return '员工端登录'
  return '登录'
})
const sub = computed(() => {
  if (entrySide.value === 'admin') {
    return marketplace.value
      ? '平台管理员账号登录后台（无自助注册）'
      : `使用总管或${subLabel.value}账号进入后台`
  }
  if (entrySide.value === 'staff') return '使用岗位账号进入作业台'
  // 多店：跟域角色名（商城买家/商家，影院观影者/主办方），禁止写死买家商家
  if (marketplace.value) {
    return (
      String(labels.marketplaceLoginSub || '').trim() ||
      `${userLabel.value}或${subLabel.value}账号登录`
    )
  }
  return '使用已有账号进入系统'
})
const note = computed(() => {
  if (marketplace.value && entrySide.value === 'admin') {
    return (
      String(labels.marketplaceAdminLoginNote || '').trim() ||
      `平台管理员由系统预制，不开放自助注册；${subLabel.value}入驻请走门户注册并等待审核。`
    )
  }
  if (entryMode === 'role_pick') return '请选择与账号匹配的登录身份。'
  if (entryMode === 'split_entry' && entrySide.value === 'admin') {
    return `管理端仅接受总管/${subLabel.value}账号；岗位员工请走员工端，${userLabel.value}请走门户。`
  }
  if (entryMode === 'split_entry' && entrySide.value === 'staff') {
    return '员工端仅接受岗位员工账号；管理岗请走管理端入口。'
  }
  if (entryMode === 'split_entry') {
    return `门户仅接受${userLabel.value}；管理/员工请走对应入口。`
  }
  if (marketplace.value) {
    return (
      String(labels.marketplacePortalLoginNote || '').trim() ||
      `${userLabel.value}与${subLabel.value}可注册；平台管理员仅登录、不开放注册。`
    )
  }
  return '新用户可先注册再登录。'
})
const authLead = computed(() => {
  if (entrySide.value === 'admin') {
    if (marketplace.value) {
      return (
        String(labels.marketplaceAdminAuthLead || '').trim() ||
        `管理端仅登录：平台监管${userLabel.value}、${subLabel.value}与业务审核。`
      )
    }
    return '管理端独立入口，按总管/子管理身份登录。'
  }
  if (entrySide.value === 'staff') return '员工端独立入口，办理派送、维修等现场作业。'
  const raw = String(labels.authLead || '').trim()
  return raw || '验证码登录，开放注册；登录后可使用系统基础能力。'
})
const authPoints = computed(() => {
  if (entrySide.value === 'admin') {
    return marketplace.value
      ? ['仅登录无注册', `${userLabel.value}/${subLabel.value}管理`, '审核与售后']
      : ['身份校验', '总管/子管理分权', '验证码登录']
  }
  if (entrySide.value === 'staff') return ['岗位校验', '作业台', '验证码登录']
  const base =
    Array.isArray(labels.authPoints) && labels.authPoints.length
      ? [...labels.authPoints]
      : ['验证码登录', '开放注册', '个人资料与头像']
  // 开了站内激活时提示跟 Register / authPolicy 同源，禁止裸用未 import 的 authPolicy
  if (
    Number(authPolicy().requireEmailActivate) > 0 &&
    !base.some((x) => /激活码/.test(String(x)))
  ) {
    base.push('新注册须用站内激活码完成激活')
  }
  return base
})

const captchaImg = ref('')
const captchaSpin = ref(false)
const captchaFailHintOn = ref(false)
const loading = ref(false)
const form = reactive({ username: '', password: '', captcha: '', loginAs: '', remember: false })

watch(
  roleOptions,
  (opts) => {
    if (!opts.length) return
    if (!opts.some((o) => o.id === form.loginAs)) form.loginAs = opts[0].id
  },
  { immediate: true },
)

const watermark = computed(() => {
  const brow = (labels.authEyebrow || '').trim()
  if (brow && brow.length <= 8) return brow
  const t = (title.value || '系统').trim()
  return t.length <= 6 ? t : t.slice(0, 4)
})

function persist(user) {
  localStorage.setItem('token', user.token)
  localStorage.setItem('role', user.role)
  localStorage.setItem('username', user.username)
  localStorage.setItem('nickname', user.nickname || '')
  localStorage.setItem('avatarUrl', user.avatarUrl || '')
  localStorage.setItem('profileEditable', String(!!user.profileEditable))
  localStorage.setItem('superAdmin', String(!!user.superAdmin))
  localStorage.setItem('staffPost', user.staffPost || '')
  localStorage.setItem('staffKind', user.staffKind || '')
  import('../utils/staffPosts.js').then((m) => m.setMenuKeyOverride?.(user.menuKeys, user.menuUsePacks !== false))
  setMustChangePassword(!!user.mustChangePassword)
  setMustActivateEmail(!!user.mustActivateEmail)
  import('../utils/session.js').then((m) => m.markSessionOk?.())
}

function fillTrial() {
  form.username = 'user'
  form.password = 'user123'
  ElMessage.success(labels.trialLoginFillLabel || '已填入试用账号')
}

function defaultLoginAs() {
  if (entrySide.value === 'admin') return 'admin'
  if (entrySide.value === 'staff') return 'worker'
  return 'user'
}

function activateQuery(username) {
  const query = { u: username }
  const redir = peekPostLoginRedirect(route.query.redirect)
  if (!redir.startsWith('/activate')) return query
  try {
    const code = new URL(redir, 'http://local').searchParams.get('code')
    if (code) query.code = code
  } catch { /* 无码则激活页手填 */ }
  return query
}

async function loadCaptcha() {
  captchaSpin.value = true
  try {
    const res = await http.get('/api/auth/captcha')
    captchaImg.value = res.data.image
  } finally {
    setTimeout(() => { captchaSpin.value = false }, 280)
  }
}

async function lookupShare() {
  const { value } = await ElMessageBox.prompt(
    orderShareHint.value || '请输入订单分享口令',
    orderShareLabel.value,
    { inputPlaceholder: orderShareLabel.value },
  ).catch(() => ({ value: null }))
  if (value == null) return
  const token = String(value).trim()
  if (!token) {
    ElMessage.warning('请输入分享口令')
    return
  }
  try {
    const res = await http.get(`/api/order-share/${encodeURIComponent(token)}`)
    const d = res.data || {}
    const lines = Array.isArray(d.lines) ? d.lines.map((x) => x.title).filter(Boolean).join('、') : ''
    ElMessage.success(
      `订单 #${d.id || ''} ${d.status || ''} ¥${Number(d.totalYuan || 0).toFixed(2)}`
        + (d.trackingNo ? ` 运单 ${d.trackingNo}` : '')
        + (lines ? ` ${lines}` : ''),
    )
  } catch {
    /* http 拦截器已提示 */
  }
}

async function onLogin() {
  if (loading.value) return
  if (showRolePicker.value && !form.loginAs) {
    ElMessage.warning('请选择登录身份')
    return
  }
  if (!form.username || !form.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  if (!form.captcha) {
    ElMessage.warning('请填写验证码')
    return
  }
  loading.value = true
  try {
    const payload = {
      username: form.username,
      password: form.password,
      captcha: form.captcha,
      remember: form.remember ? 'true' : 'false',
    }
    if (needLoginAs.value) {
      // split 门户无选择器时仍带 loginAs，防止跨端误登
      payload.loginAs = form.loginAs || defaultLoginAs()
    }
    const res = await http.post('/api/auth/login', payload)
    persist(res.data)
    captchaFailHintOn.value = false
    if (res.data?.mustActivateEmail) {
      ElMessage.warning(labels.mustActivateEmailHint || '请先用站内激活码完成账号激活')
      router.replace({ path: '/activate', query: activateQuery(form.username) })
      return
    }
    if (res.data?.mustChangePassword) {
      ElMessage.warning(labels.mustChangePasswordHint || '请先修改密码后再使用系统')
      // 完整回跳已在 sessionStorage；地址栏只带 path，禁止嵌套 ?
      const pathOnly = String(peekPostLoginRedirect(route.query.redirect) || '')
        .split(/[?#]/)[0] || ''
      router.replace({
        path: '/force-change-password',
        query: pathOnly && pathOnly.startsWith('/') ? { redirect: pathOnly } : {},
      })
      return
    }
    ElMessage.success('登录成功')
    const redir = takePostLoginRedirect(route.query.redirect)
    if (
      redir.startsWith('/')
      && !redir.startsWith('//')
      && !redir.startsWith('/login')
      && !redir.startsWith('/admin/login')
      && !redir.startsWith('/staff/login')
    ) {
      router.replace(redir)
      return
    }
    router.push(homePathAfterLogin(res.data))
  } catch (e) {
    // 业务失败一般由 http.notifyFail 弹出；40100 游客静默时这里兜底，避免登录失败无感
    const msg = String(e?.response?.data?.message || e?.message || '')
    if (msg && !msg.includes('Network Error')) {
      // notifyFail 已对非 40100 弹过；仅当拦截器未弹（40100 无 token）时补提示
      const code = Number(e?.code ?? e?.response?.data?.code)
      if (code === 40100 || !Number.isFinite(code)) {
        ElMessage.error(msg)
      }
    } else if (!msg) {
      ElMessage.error('登录失败，请检查用户名、密码和验证码')
    }
    if (msg.includes('多次') || msg.includes('验证码')) {
      captchaFailHintOn.value = msg.includes('多次')
    }
    form.captcha = ''
    loadCaptcha()
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  // 非分端模式不提供独立管理/员工登录页
  if (entryMode !== 'split_entry' && (entrySide.value === 'admin' || entrySide.value === 'staff')) {
    router.replace('/login')
    return
  }
  if (entryMode === 'split_entry' && entrySide.value === 'staff' && !showStaffLink.value) {
    router.replace('/admin/login')
    return
  }
  if (typeof route.query.u === 'string' && route.query.u) form.username = route.query.u
  if (route.query.reason === 'password') {
    ElMessage.info('密码已修改，请使用新密码登录')
  }
  if (route.query.reason === 'disabled') {
    ElMessage.warning('账号已停用，请联系管理员')
  }
  // 注册半截草稿：提醒须先提交注册，勿当成已开好的账号
  try {
    const raw = sessionStorage.getItem('thesis.register.draft')
    if (raw) {
      const data = JSON.parse(raw)
      const draftUser = String(data?.form?.username || '').trim()
      if (draftUser && !form.username) form.username = draftUser
      if (draftUser) {
        ElMessage.info('检测到未完成的注册，请返回注册页提交后再登录')
      }
    }
  } catch { /* ignore */ }
  // 已有 schema.appName / 交付标题时勿被 /api/meta 的「毕设系统」盖掉
  const hasName = !!(labels.appName || APP_DELIVERED.title)
  if (!hasName) {
    try {
      const meta = await http.get('/api/meta')
      if (meta.data?.title) title.value = meta.data.title
    } catch { /* ignore */ }
  }
  if (getSchema()?.orgCrosscut?.siteSettings) {
    try {
      const site = await http.get('/api/site-settings')
      if (site.data?.siteName) title.value = String(site.data.siteName).trim()
      if (site.data?.loginBgUrl) loginBgUrl.value = String(site.data.loginBgUrl).trim()
    } catch { /* ignore */ }
  }
  // 分端时已登录用户打开对方登录页 → 按角色回跳（须服务端会话仍有效）
  // 未激活时停在登录页：否则回跳首页会被激活闸弹回，返回登录点了也回不去
  const token = localStorage.getItem('token')
  if (token && !mustActivateEmail()) {
    try {
      const me = await http.get('/api/auth/me')
      const home = homePathAfterLogin(me.data || {})
      if (entrySide.value === 'admin' && home.startsWith('/admin')) {
        router.replace(home)
        return
      }
      if (entrySide.value === 'staff' && home.startsWith('/staff')) {
        router.replace(home)
        return
      }
      if (entrySide.value === 'portal' && home === '/') {
        router.replace('/')
        return
      }
    } catch {
      // 会话失效：http 拦截器已踢登录；此处只保证停在登录页并出验证码
    }
  }
  loadCaptcha()
})
</script>

<style scoped>
.form { display: flex; flex-direction: column; gap: 14px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.extras-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.linkish {
  border: 0;
  background: transparent;
  color: var(--portal-accent, #0b6e75);
  cursor: pointer;
  padding: 0;
  font-size: 13px;
}
.lab {
  font-size: 13px;
  font-weight: 500;
  color: var(--portal-ink, #15202b);
}
.req {
  color: var(--el-color-danger, #f56c6c);
  margin-left: 2px;
  font-style: normal;
  font-weight: 600;
}
.form :deep(.el-input__wrapper) {
  border-radius: var(--portal-radius-sm, 10px);
  box-shadow: 0 0 0 var(--portal-border-width, 1px) var(--portal-line, #d5dde3) inset;
  background: color-mix(in srgb, var(--portal-surface, #fff) 88%, var(--portal-bg, #eef3f5));
}
.form :deep(.el-input__wrapper:hover),
.form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 var(--portal-border-width, 1px) var(--portal-accent, #0b6e75) inset;
}
/* 登录页底略灰：autofill 跟 wrapper 同色，避免灰蓝块浮在白框里 */
.form :deep(.el-input__wrapper:has(input:-webkit-autofill)) {
  background: color-mix(in srgb, var(--portal-surface, #fff) 88%, var(--portal-bg, #eef3f5)) !important;
}
.form :deep(.el-input__inner:-webkit-autofill),
.form :deep(.el-input__inner:-webkit-autofill:hover),
.form :deep(.el-input__inner:-webkit-autofill:focus) {
  box-shadow: 0 0 0 1000px color-mix(in srgb, var(--portal-surface, #fff) 88%, var(--portal-bg, #eef3f5)) inset !important;
  -webkit-text-fill-color: var(--portal-ink, #15202b) !important;
}
.role-radio {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.role-radio :deep(.el-radio) {
  margin-right: 0;
  border-radius: var(--portal-radius-sm, 10px);
}
.field-hint { font-size: 0.8rem; color: var(--el-text-color-secondary); margin: 4px 0 0; }
.field-hint.warn { color: var(--el-color-danger, #f56c6c); }
.captcha-row { display: flex; gap: 10px; align-items: stretch; }
.captcha-btn {
  width: 112px;
  flex-shrink: 0;
  border: var(--portal-border-width, 1px) solid var(--portal-line, #d5dde3);
  border-radius: var(--portal-radius-sm, 10px);
  background: var(--portal-accent-soft, #d7eef0);
  cursor: pointer;
  padding: 0;
  overflow: hidden;
  display: grid;
  place-items: center;
  color: var(--portal-accent, #0b6e75);
  font-size: 12px;
}
.captcha-btn img {
  width: 100%;
  height: 40px;
  object-fit: cover;
  display: block;
  transition: transform 0.28s ease, opacity 0.28s ease;
}
.captcha-btn.spinning img {
  transform: rotate(12deg) scale(0.92);
  opacity: 0.55;
}
.submit {
  margin-top: 8px;
  width: 100%;
  height: var(--portal-control-h, 40px) !important;
  border-radius: var(--portal-btn-radius, 10px) !important;
  font-weight: 600;
  background: var(--portal-accent, #0b6e75) !important;
  border-color: var(--portal-accent, #0b6e75) !important;
}
.sep { margin: 0 6px; color: var(--portal-muted, #8a9aa6); }
.share-lookup {
  border: 0;
  background: none;
  padding: 0;
  color: var(--portal-accent, #0b6e75);
  cursor: pointer;
  font: inherit;
}
</style>
