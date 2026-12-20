<template>
  <AuthShell
    :template="template"
    :title="title"
    :watermark="watermark"
    wide
    eyebrow="开放注册"
    :lead="stepLead"
    :points="[]"
    heading="注册"
    :sub="stepSub"
  >
    <form class="form" @submit.prevent="onPrimary">
      <div v-if="hasProfileStep" class="steps" aria-label="注册步骤">
        <button type="button" class="step" :class="{ on: step === 1 }" @click="goStep(1)">
          <span class="n">1</span>账号
        </button>
        <span class="bar" />
        <button type="button" class="step" :class="{ on: step === 2 }" @click="goStep(2)">
          <span class="n">2</span>资料
        </button>
      </div>

      <!-- 步骤 1：账号与安全（一屏装下） -->
      <div v-show="step === 1" class="pane">
        <div class="grid">
          <label v-if="shopMarketplace" class="field wide">
            <span class="lab">账号类型<i class="req" aria-hidden="true">*</i></span>
            <el-select v-model="form.accountType" placeholder="请选择">
              <el-option :label="userLabel" value="buyer" />
              <el-option :label="subLabel" value="merchant" />
            </el-select>
          </label>
          <label class="field">
            <span class="lab">用户名<i class="req" aria-hidden="true">*</i></span>
            <el-input v-model="form.username" autocomplete="username" placeholder="字母 / 数字 / 下划线" />
          </label>
          <label class="field">
            <span class="lab">昵称</span>
            <el-input v-model="form.nickname" placeholder="选填，默认与用户名相同" />
          </label>
          <label class="field">
            <span class="lab">密码<i class="req" aria-hidden="true">*</i></span>
            <el-input
              v-model="form.password"
              type="password"
              show-password
              autocomplete="new-password"
              :placeholder="strengthHint"
            />
            <span class="field-hint">{{ strengthHint }}</span>
          </label>
          <label class="field">
            <span class="lab">确认密码<i class="req" aria-hidden="true">*</i></span>
            <el-input
              v-model="form.confirmPassword"
              type="password"
              show-password
              autocomplete="new-password"
              placeholder="再次输入密码"
            />
          </label>
          <label class="field">
            <span class="lab">{{ labels.securityQuestionLabel || '密保问题' }}</span>
            <el-input v-model="form.securityQuestion" placeholder="选填，用于找回密码" />
          </label>
          <label class="field">
            <span class="lab">{{ labels.securityAnswerLabel || '密保答案' }}</span>
            <el-input v-model="form.securityAnswer" placeholder="选填" autocomplete="off" />
          </label>
          <label v-if="commissionOn" class="field">
            <span class="lab">{{ labels.inviterLabel || '邀请人账号' }}</span>
            <el-input v-model="form.inviter" placeholder="选填，填写后其可获得一级佣金" />
          </label>
          <label v-if="requireInvite" class="field">
            <span class="lab">{{ labels.inviteCodeLabel || '邀请码' }}<i class="req" aria-hidden="true">*</i></span>
            <el-input v-model="form.inviteCode" :placeholder="labels.inviteCodeHint || '请填写本校邀请码'" />
          </label>
          <label class="field wide">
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
            <span v-if="captchaFailHintOn" class="field-hint warn">{{ labels.captchaFailHint || '验证码多次错误，请看清后重试' }}</span>
          </label>
          <label class="field wide agree">
            <el-checkbox v-model="form.agreeTerms">
              {{ labels.agreeTermsLabel || '我已阅读并同意用户协议与隐私政策' }}
            </el-checkbox>
            <span class="agree-links">
              <a :href="docHref('/agreement')" target="_blank" rel="noopener noreferrer">用户协议</a>
              ·
              <a :href="docHref('/privacy')" target="_blank" rel="noopener noreferrer">隐私政策</a>
            </span>
          </label>
        </div>
      </div>

      <!-- 步骤 2：业务资料（双栏） -->
      <div v-show="step === 2 && hasProfileStep" class="pane">
        <div class="grid">
          <ProfileFieldInputs
            :fields="regFields"
            v-model:phone="form.phone"
            v-model:extras="form.extras"
          />
        </div>
      </div>

      <div class="actions">
        <el-button v-if="step === 2" class="ghost" @click="step = 1">上一步</el-button>
        <el-button
          class="submit"
          type="primary"
          native-type="submit"
          :loading="loading"
        >
          {{ primaryLabel }}
        </el-button>
      </div>
    </form>
    <template #footer>
      <template v-if="showBackHome">
        <router-link :to="backHomePath">{{ backHomeLabel }}</router-link>
        <span class="sep">·</span>
      </template>
      <span>已有账号？</span>
      <a href="#login" class="login-link" @click.prevent="goLogin">返回登录</a>
    </template>
  </AuthShell>
</template>

<script setup>
/**
 * 两步注册：账号安全 → 业务资料。避免一长页滚动（各领域共用基线）。
 */
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api/http'
import AuthShell from '../components/AuthShell.vue'
import ProfileFieldInputs from '../components/ProfileFieldInputs.vue'
import { pickAuthTemplate } from '../utils/authTemplates'
import { APP_DELIVERED } from '../appDelivered.js'
import { portalBrandHomePath } from '../utils/menuRoutes.js'
import { authPolicy, isGuestBrowseEnabled } from '../utils/session.js'
import { checkPhone, validateProfileFormats as validateFormats } from '../utils/profileValidate.js'
import {
  emptyProfileExtras,
  getSchema,
  profileFieldsOnRegister,
  roleLabel,
  schemaLabels,
} from '../utils/domainSchema.js'
import { isProfileFieldRequired, isProfileFieldVisible } from '../utils/profileValidate.js'

const router = useRouter()
const template = ref(pickAuthTemplate())
const labels = schemaLabels()
const commissionOn = computed(() => !!getSchema()?.uxCrosscut?.commission)
const showBackHome = computed(() => isGuestBrowseEnabled())
const backHomePath = computed(() => portalBrandHomePath())
const backHomeLabel = computed(
  () => String(labels.loginBackHome || labels.backHomeLabel || '返回首页').trim() || '返回首页',
)
const userLabel = computed(() => roleLabel('user', '用户'))
const subLabel = computed(() => roleLabel('subadmin', '子管'))
const title = ref(
  labels.appName || APP_DELIVERED.title || import.meta.env.VITE_APP_TITLE || '毕设系统',
)
const captchaImg = ref('')
const captchaSpin = ref(false)
const captchaFailHintOn = ref(false)
const loading = ref(false)
const requireInvite = computed(() => Number(authPolicy().requireInvite) > 0)
const step = ref(1)
const shopMarketplace = ref(false)
const registerAudience = computed(() =>
  shopMarketplace.value && form.accountType === 'merchant' ? 'staff' : 'user',
)
const regFields = computed(() => profileFieldsOnRegister(registerAudience.value))
const hasProfileStep = computed(() => regFields.value.length > 0)
const stepLead = computed(() =>
  labels.registerRoleHint || '分步填写，完善后即可登录；管理员不开放自助注册。',
)
const stepSub = computed(() => {
  if (!hasProfileStep.value) {
    return shopMarketplace.value && form.accountType === 'merchant'
      ? `创建${subLabel.value}账号（待平台审核）`
      : `创建${userLabel.value}账号`
  }
  if (step.value === 1) return '第 1 步 · 账号与安全'
  return shopMarketplace.value && form.accountType === 'merchant'
    ? `第 2 步 · ${subLabel.value}资料`
    : `第 2 步 · ${userLabel.value}资料`
})
const primaryLabel = computed(() => {
  if (hasProfileStep.value && step.value === 1) return '下一步'
  return '注册并去登录'
})
const minPwdLen = computed(() => Math.max(1, Number(authPolicy().passwordMinLength) || 6))
const strengthHint = computed(
  () => labels.passwordStrengthHint || `密码至少 ${minPwdLen.value} 位，建议包含字母和数字`,
)

const form = reactive({
  accountType: 'buyer',
  username: '',
  nickname: '',
  phone: '',
  password: '',
  confirmPassword: '',
  securityQuestion: '',
  securityAnswer: '',
  captcha: '',
  inviteCode: '',
  inviter: '',
  agreeTerms: false,
  extras: emptyProfileExtras(profileFieldsOnRegister()),
})

/** 同页跳协议会卸掉本组件；草稿兜底，新标签打开也更稳 */
const REGISTER_DRAFT_KEY = 'thesis.register.draft'

function docHref(path) {
  return router.resolve(path).href
}

function saveRegisterDraft() {
  try {
    sessionStorage.setItem(
      REGISTER_DRAFT_KEY,
      JSON.stringify({
        step: step.value,
        form: {
          accountType: form.accountType,
          username: form.username,
          nickname: form.nickname,
          phone: form.phone,
          password: form.password,
          confirmPassword: form.confirmPassword,
          securityQuestion: form.securityQuestion,
          securityAnswer: form.securityAnswer,
          captcha: form.captcha,
          inviteCode: form.inviteCode,
          inviter: form.inviter,
          agreeTerms: form.agreeTerms,
          extras: { ...form.extras },
        },
      }),
    )
  } catch { /* ignore quota */ }
}

function restoreRegisterDraft() {
  try {
    const raw = sessionStorage.getItem(REGISTER_DRAFT_KEY)
    if (!raw) return
    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object') return
    if (data.step === 1 || data.step === 2) step.value = data.step
    const f = data.form
    if (!f || typeof f !== 'object') return
    form.accountType = f.accountType === 'merchant' ? 'merchant' : 'buyer'
    form.username = f.username || ''
    form.nickname = f.nickname || ''
    form.phone = f.phone || ''
    form.password = f.password || ''
    form.confirmPassword = f.confirmPassword || ''
    form.securityQuestion = f.securityQuestion || ''
    form.securityAnswer = f.securityAnswer || ''
    form.captcha = f.captcha || ''
    form.inviteCode = f.inviteCode || ''
    form.inviter = f.inviter || ''
    form.agreeTerms = !!f.agreeTerms
    form.extras = {
      ...emptyProfileExtras(profileFieldsOnRegister(registerAudience.value)),
      ...(f.extras && typeof f.extras === 'object' ? f.extras : {}),
    }
  } catch { /* ignore bad draft */ }
}

function clearRegisterDraft() {
  try {
    sessionStorage.removeItem(REGISTER_DRAFT_KEY)
  } catch { /* ignore */ }
}

watch(
  () => form.accountType,
  () => {
    form.extras = emptyProfileExtras(profileFieldsOnRegister(registerAudience.value))
    if (step.value === 2 && !hasProfileStep.value) step.value = 1
  },
)

watch([step, form], () => saveRegisterDraft(), { deep: true })

const watermark = computed(() => {
  const brow = (labels.authEyebrow || '').trim()
  if (brow && brow.length <= 8) return brow
  const t = (title.value || '系统').trim()
  return t.length <= 6 ? t : t.slice(0, 4)
})

async function loadCaptcha() {
  captchaSpin.value = true
  try {
    const res = await http.get('/api/auth/captcha')
    captchaImg.value = res.data.image
  } finally {
    setTimeout(() => { captchaSpin.value = false }, 280)
  }
}

function goStep(n) {
  if (n === 2 && !validateAccount()) return
  if (n === 2 && !hasProfileStep.value) return
  step.value = n
}

function validateAccount() {
  if (!form.username || !form.password) {
    ElMessage.warning('请填写用户名和密码')
    return false
  }
  if (form.password.length < minPwdLen.value) {
    ElMessage.warning(strengthHint.value)
    return false
  }
  if (form.password !== form.confirmPassword) {
    ElMessage.warning('两次密码不一致')
    return false
  }
  if ((form.securityQuestion && !form.securityAnswer) || (!form.securityQuestion && form.securityAnswer)) {
    ElMessage.warning('密保问题与答案需同时填写')
    return false
  }
  if (requireInvite.value && !form.inviteCode.trim()) {
    ElMessage.warning(labels.inviteCodeHint || '请填写本校邀请码')
    return false
  }
  if (!form.captcha) {
    ElMessage.warning('请填写验证码')
    return false
  }
  if (!form.agreeTerms) {
    ElMessage.warning('请先阅读并同意用户协议与隐私政策')
    return false
  }
  return true
}

function validateProfile() {
  for (const f of regFields.value) {
    if (!isProfileFieldVisible(f, form.extras)) continue
    if (!isProfileFieldRequired(f, form.extras)) continue
    if (f.storage === 'phone') {
      if (!form.phone?.trim()) {
        ElMessage.warning(`请填写${f.label}`)
        return false
      }
    } else if (!String(form.extras[f.key] || '').trim()) {
      ElMessage.warning(`请填写${f.label}`)
      return false
    }
  }
  const phoneErr = checkPhone(form.phone)
  if (phoneErr) {
    ElMessage.warning(labels.phoneFormatHint || phoneErr)
    return false
  }
  const fmt = validateFormats(form.phone, form.extras)
  if (fmt) {
    ElMessage.warning(fmt.includes('邮箱') ? (labels.emailFormatHint || fmt) : (labels.phoneFormatHint || fmt))
    return false
  }
  return true
}

async function onPrimary() {
  if (loading.value) return
  if (hasProfileStep.value && step.value === 1) {
    if (!validateAccount()) return
    step.value = 2
    return
  }
  if (!validateAccount()) return
  if (hasProfileStep.value && !validateProfile()) return
  loading.value = true
  try {
    const payload = {
      username: form.username,
      nickname: form.nickname,
      phone: form.phone,
      password: form.password,
      confirmPassword: form.confirmPassword,
      captcha: form.captcha,
      inviteCode: form.inviteCode,
      agreeTerms: form.agreeTerms ? 'true' : 'false',
      extras: commissionOn.value && form.inviter.trim()
        ? { ...form.extras, inviter: form.inviter.trim() }
        : form.extras,
      securityQuestion: form.securityQuestion,
      securityAnswer: form.securityAnswer,
    }
    if (shopMarketplace.value) {
      payload.accountType = form.accountType === 'merchant' ? 'merchant' : 'buyer'
    }
    const res = await http.post('/api/auth/register', payload)
    captchaFailHintOn.value = false
    clearRegisterDraft()
    const asMerchant = shopMarketplace.value && form.accountType === 'merchant'
    // 开了激活闸：商家也必须先回显激活码并进激活页，禁止「待审核」吞掉激活导致注册卡死
    if (res.data?.mustActivateEmail || res.data?.activationCode) {
      const code = res.data?.activationCode
      const activateMsg = code
        ? `注册成功，站内激活码：${code}`
        : '注册成功，请使用站内激活码激活'
      ElMessage.success(
        asMerchant ? `${activateMsg}；激活后仍待平台审核开通` : activateMsg,
      )
      router.push({
        path: '/activate',
        query: {
          u: form.username,
          ...(code ? { code } : {}),
        },
      })
      return
    }
    if (asMerchant) {
      ElMessage.success('已提交，待平台审核开通')
    } else {
      ElMessage.success('注册成功，请登录')
    }
    router.push({ path: '/login', query: { u: form.username } })
  } catch (e) {
    // http 拦截器已对业务码 notifyFail；此处补域文案与兜底（避免只刷新验证码无感）
    const msg = String(e?.response?.data?.message || e?.message || '')
    if (msg.includes('手机号已被')) ElMessage.warning(labels.phoneDupHint || msg)
    else if (
      msg.includes('学号')
      || msg.includes('工号')
      || msg.includes('账号资料')
    ) ElMessage.warning(labels.studentNoDupHint || msg)
    else if (!msg) {
      ElMessage.error('注册失败，请检查填写后重试')
    }
    // 有 msg 时 http.notifyFail 已弹过，勿重复 ElMessage
    if (msg.includes('多次')) captchaFailHintOn.value = true
    form.captcha = ''
    step.value = 1
    loadCaptcha()
  } finally {
    loading.value = false
  }
}

/** 账号步已填却未提交注册：离开前说清，避免去登录后「没提示」 */
function goLogin() {
  const unfinished = !!(form.username || form.password || form.captcha)
  if (unfinished) {
    ElMessage.warning('注册尚未完成，请先点「注册并去登录」提交；未注册账号无法登录')
  }
  router.push('/login')
}

onMounted(async () => {
  try {
    const meta = await http.get('/api/meta')
    const hasName = !!(labels.appName || APP_DELIVERED.title)
    if (!hasName && meta.data?.title) title.value = meta.data.title
    shopMarketplace.value = !!meta.data?.shopMarketplace
  } catch { /* ignore */ }
  Object.assign(form.extras, emptyProfileExtras(profileFieldsOnRegister(registerAudience.value)))
  restoreRegisterDraft()
  loadCaptcha()
})
</script>

<style scoped>
.form { display: flex; flex-direction: column; gap: 8px; }
.steps {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.step {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  color: var(--portal-muted, #8a9aa6);
}
.step .n {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 700;
  background: var(--portal-bg, #eef3f5);
  color: var(--portal-muted, #6b7c8a);
}
.step.on { color: var(--portal-ink, #15202b); }
.step.on .n {
  background: var(--portal-accent, #0b6e75);
  color: #fff;
}
.bar {
  flex: 1;
  height: 1px;
  background: var(--portal-line, #dfe7ec);
  max-width: 48px;
}
.pane { min-height: 0; }
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 12px;
  row-gap: 10px;
}
.grid :deep(.field.wide),
.grid > .wide {
  grid-column: 1 / -1;
}
.field { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.field-hint { font-size: 0.8rem; color: var(--el-text-color-secondary); }
.field-hint.warn { color: var(--el-color-danger, #f56c6c); }
.agree { gap: 6px; }
.agree-links { font-size: 12px; color: var(--el-text-color-secondary); }
.agree-links a { color: var(--portal-accent, #0b6e75); }
.lab {
  font-size: 12px;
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
  border-radius: var(--portal-radius-sm, 8px);
  box-shadow: 0 0 0 var(--portal-border-width, 1px) var(--portal-line, #d5dde3) inset;
  background: color-mix(in srgb, var(--portal-surface, #fff) 88%, var(--portal-bg, #eef3f5));
}
.form :deep(.el-input__wrapper:hover),
.form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 var(--portal-border-width, 1px) var(--portal-accent, #0b6e75) inset;
}
.captcha-row { display: flex; gap: 8px; }
.captcha-btn {
  width: 104px;
  flex-shrink: 0;
  border: var(--portal-border-width, 1px) solid var(--portal-line, #d5dde3);
  border-radius: var(--portal-radius-sm, 8px);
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
  height: 30px;
  object-fit: cover;
  display: block;
  transition: transform 0.28s ease, opacity 0.28s ease;
}
.captcha-btn.spinning img {
  transform: rotate(12deg) scale(0.92);
  opacity: 0.55;
}
.actions {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}
.ghost {
  flex: 0 0 auto;
}
.submit {
  flex: 1;
  height: var(--portal-control-h, 38px) !important;
  border-radius: var(--portal-btn-radius, 8px) !important;
  font-weight: 600;
  background: var(--portal-accent, #0b6e75) !important;
  border-color: var(--portal-accent, #0b6e75) !important;
}
@media (max-width: 560px) {
  .grid { grid-template-columns: 1fr; }
}
.sep { margin: 0 6px; color: var(--portal-muted, #8a9aa6); }
.login-link {
  color: var(--portal-accent, #0b6e75);
  text-decoration: none;
  cursor: pointer;
}
.login-link:hover { text-decoration: underline; }
</style>
