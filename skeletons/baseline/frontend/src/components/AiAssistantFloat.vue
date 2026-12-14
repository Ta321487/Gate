<template>
  <div v-if="enabled" class="ai-float" aria-live="polite">
    <transition name="ai-panel">
      <div v-if="open" class="panel" role="dialog" :aria-label="pageTitle">
        <header class="panel-hd">
          <div class="hd-text">
            <strong>{{ pageTitle }}</strong>
            <span class="hint">{{ statusHint }}</span>
          </div>
          <div class="hd-actions">
            <button
              v-if="canChat && list.length"
              type="button"
              class="text-btn"
              :disabled="clearing"
              @click="clearChat"
            >
              清空
            </button>
            <button type="button" class="icon-btn" aria-label="关闭" @click="open = false">×</button>
          </div>
        </header>

        <section v-if="hot.length" class="hot">
          <div class="hot-label">热门</div>
          <div class="hot-list">
            <button
              v-for="h in hot"
              :key="h.id"
              type="button"
              class="hot-chip"
              @click="useHot(h)"
            >
              {{ h.title }}
            </button>
          </div>
        </section>

        <div ref="scrollEl" class="msgs">
          <div v-if="!list.length" class="empty">{{ emptyHint }}</div>
          <article
            v-for="n in list"
            :key="n.id"
            class="bubble-row"
            :class="n.role === 'assistant' ? 'bot' : 'me'"
          >
            <div class="av" :class="n.role === 'assistant' ? 'bot' : 'me'" aria-hidden="true">
              {{ n.role === 'assistant' ? '助' : '我' }}
            </div>
            <div class="bubble" :class="n.role === 'assistant' ? 'bot' : 'me'">
              <p class="body">{{ n.content }}</p>
              <div v-if="n.role === 'assistant'" class="actions">
                <button type="button" class="link" @click="speak(n.content)">播报</button>
                <template v-if="!n.feedbackGiven">
                  <button type="button" class="link ok" @click="feedback(n, true)">满意</button>
                  <button type="button" class="link" @click="feedback(n, false)">不满意</button>
                </template>
                <span v-else class="rated">已反馈</span>
              </div>
            </div>
          </article>
        </div>

        <footer v-if="canChat" class="composer">
          <div class="tools">
            <label class="cat-field">
              <span class="cat-label">品类</span>
              <el-select
                v-model="category"
                size="small"
                clearable
                filterable
                :placeholder="categoryPlaceholder"
              >
                <el-option
                  v-for="c in categoryOptions"
                  :key="c.id"
                  :label="c.name"
                  :value="c.name"
                />
              </el-select>
            </label>
            <el-upload :show-file-list="false" :http-request="uploadAsk" accept="image/*">
              <el-button size="small">上传图片</el-button>
            </el-upload>
          </div>
          <div class="send-row">
            <el-input
              v-model="draft"
              type="textarea"
              :rows="2"
              maxlength="1000"
              resize="none"
              placeholder="输入问题…"
              @keydown.enter.exact.prevent="ask"
            />
            <el-button type="primary" :loading="asking" @click="ask">发送</el-button>
          </div>
        </footer>
        <footer v-else class="composer guest">
          <GuestLoginHint />
        </footer>
      </div>
    </transition>

    <button
      type="button"
      class="fab"
      :class="{ active: open }"
      :title="pageTitle"
      :aria-expanded="open ? 'true' : 'false'"
      @click="toggle"
    >
      <span v-if="!open && fabUnread" class="fab-dot" aria-label="有新回复" />
      <span class="fab-ico" aria-hidden="true">{{ open ? '×' : 'AI' }}</span>
    </button>
  </div>
</template>

<script setup>
/** 门户全局 AI 助手：右下角悬浮 + 小弹窗（能力与整页一致，形态跟市面客服） */
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api/http'
import GuestLoginHint from './GuestLoginHint.vue'
import { hasCap, schemaLabels } from '../utils/domainSchema.js'
import { isLoggedIn } from '../utils/session.js'

const OPEN_EVENT = 'thesis-open-ai-assistant'
const route = useRoute()

const enabled = computed(() => hasCap('ai_assistant'))
const labels = computed(() => schemaLabels())
const pageTitle = computed(() => labels.value.aiAssistantPageTitle || 'AI智能助手')
const categoryPlaceholder = computed(() => '分类（可选）')
const emptyHint = computed(() =>
  canChat.value ? '先提一个问题，或点上方热门。' : '登录后可对话；可先浏览热门问答。',
)
const canChat = computed(() => isLoggedIn())

const open = ref(false)
const fabUnread = ref(false)
const hot = ref([])
const list = ref([])
const draft = ref('')
const category = ref('')
/** 选项来自分类接口，与站点分类表一致 */
const categoryOptions = ref([])
const asking = ref(false)
const clearing = ref(false)
const deepseekConfigured = ref(false)
const replyPolishEnabled = ref(false)
const scrollEl = ref(null)

const statusHint = computed(() => {
  if (!deepseekConfigured.value) return '未配置 Key · 知识库回落'
  if (replyPolishEnabled.value) return 'DeepSeek 已接入 · 知识优先，相关问题可补答'
  return '已配 Key · 相关问题可补答 · 命中直出知识库'
})

function toggle() {
  open.value = !open.value
  if (open.value) fabUnread.value = false
}

function openPanel() {
  open.value = true
  fabUnread.value = false
}

async function loadHot() {
  try {
    const res = await http.get('/api/ai-assistant/hot', { params: { limit: 6 } })
    hot.value = res.data?.list || []
    deepseekConfigured.value = !!res.data?.deepseekConfigured
    replyPolishEnabled.value = !!res.data?.replyPolishEnabled
  } catch {
    hot.value = []
  }
}

async function loadCategories() {
  try {
    const res = await http.get('/api/categories')
    const rows = res.data || res || []
    categoryOptions.value = Array.isArray(rows) ? rows.filter((c) => c && c.name) : []
    // 已选值若不在表内则清空，避免手输残留
    if (category.value && !categoryOptions.value.some((c) => c.name === category.value)) {
      category.value = ''
    }
  } catch {
    categoryOptions.value = []
  }
}

async function clearChat() {
  if (!canChat.value || !list.value.length) return
  try {
    await ElMessageBox.confirm('清空当前对话记录？知识库条目不会删除。', '清空对话', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  clearing.value = true
  try {
    stopSpeak()
    await http.delete('/api/ai-assistant/messages')
    list.value = []
    ElMessage.success('对话已清空')
  } finally {
    clearing.value = false
  }
}

async function loadMessages() {
  if (!canChat.value) {
    list.value = []
    return
  }
  try {
    const res = await http.get('/api/ai-assistant/messages', {
      params: { page: 1, size: 30 },
    })
    // 弹窗里按时间正序更像聊天
    const rows = res.data?.list || []
    list.value = [...rows].reverse()
  } catch {
    list.value = []
  }
}

async function scrollBottom() {
  await nextTick()
  const el = scrollEl.value
  if (el) el.scrollTop = el.scrollHeight
}

async function useHot(h) {
  // 不把 FAQ 分类写入品类框：避免误触发货架摘录、也不出现裸露「水果」字样
  draft.value = h.title || ''
  category.value = ''
  if (!canChat.value) {
    ElMessage.info('登录后即可发送')
    return
  }
  await ask()
}

async function ask() {
  const question = draft.value.trim()
  if (!question) {
    ElMessage.warning('请输入问题')
    return
  }
  asking.value = true
  try {
    await http.post('/api/ai-assistant/ask', {
      question,
      category: category.value.trim(),
    })
    draft.value = ''
    await loadMessages()
    await loadHot()
    await scrollBottom()
  } finally {
    asking.value = false
  }
}

async function uploadAsk(option) {
  const fd = new FormData()
  fd.append('file', option.file)
  const typed = draft.value.trim()
  if (typed) fd.append('question', typed)
  if (category.value.trim()) fd.append('category', category.value.trim())
  asking.value = true
  try {
    const res = await http.post('/api/ai-assistant/ask-image', fd)
    const resolved = res.data?.resolvedCategory
    if (typed) {
      // 文字为主：不覆盖用户下拉，保留会话里的分类上下文
      ElMessage.success(
        resolved && resolved !== '通用'
          ? `已按文字提问（结合上文）；文件名参考品类：${resolved}`
          : '已按文字提问（结合上文）',
      )
      draft.value = ''
    } else if (resolved) {
      category.value = resolved
      ElMessage.success(`已按文件名匹配品类：${resolved}`)
    }
    await loadMessages()
    await loadHot()
    await scrollBottom()
  } finally {
    asking.value = false
  }
}

/** 浮层挂在布局上，换页不会卸载；须主动停播 */
function stopSpeak() {
  try {
    window.speechSynthesis?.cancel()
  } catch {
    /* ignore */
  }
}

function speak(text) {
  if (!window.speechSynthesis) {
    ElMessage.warning('当前浏览器不支持语音播报')
    return
  }
  stopSpeak()
  const u = new SpeechSynthesisUtterance(String(text || ''))
  u.lang = 'zh-CN'
  window.speechSynthesis.speak(u)
}

function onVisibilityChange() {
  if (document.visibilityState === 'hidden') stopSpeak()
}

async function feedback(row, satisfied) {
  if (!row || row.feedbackGiven) return
  let comment = ''
  try {
    const { value } = await ElMessageBox.prompt(
      satisfied ? '可以说说哪里有帮助（可留空）' : '可以说说哪里不满意（可留空）',
      '补充说明',
      {
        confirmButtonText: '提交',
        cancelButtonText: '跳过说明',
        inputPlaceholder: '选填，最多 255 字',
        inputType: 'textarea',
        inputValue: '',
        distinguishCancelAndClose: true,
        closeOnClickModal: false,
      },
    )
    comment = String(value || '').trim().slice(0, 255)
  } catch (action) {
    // 点右上角关闭 = 取消整次反馈；「跳过说明」仍只交满意/不满意
    if (action === 'close') return
    comment = ''
  }
  row.feedbackGiven = true
  try {
    await http.post('/api/ai-assistant/feedback', {
      messageId: row.id,
      satisfied,
      comment,
    })
    ElMessage.success('感谢您的反馈')
  } catch {
    row.feedbackGiven = false
  }
}

watch(open, async (v) => {
  if (!v) {
    stopSpeak()
    if (list.value.length && list.value[list.value.length - 1]?.role === 'assistant') {
      fabUnread.value = true
    }
    return
  }
  fabUnread.value = false
  await Promise.all([loadHot(), loadCategories()])
  await loadMessages()
  await scrollBottom()
})

// 门户布局常驻：换路由 = 离开当前页，停播报
watch(
  () => route.fullPath,
  () => {
    stopSpeak()
  },
)

onMounted(() => {
  window.addEventListener(OPEN_EVENT, openPanel)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('pagehide', stopSpeak)
  if (enabled.value) {
    loadHot()
    loadCategories()
  }
})
onUnmounted(() => {
  stopSpeak()
  window.removeEventListener(OPEN_EVENT, openPanel)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  window.removeEventListener('pagehide', stopSpeak)
})

defineExpose({ openPanel })
</script>

<style scoped>
.ai-float {
  position: fixed;
  right: 20px;
  bottom: 24px;
  z-index: 40;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
  pointer-events: none;
}
.ai-float > * {
  pointer-events: auto;
}
.fab {
  position: relative;
  width: 52px;
  height: 52px;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  color: #fff;
  font-weight: 700;
  font-size: 14px;
  letter-spacing: 0.04em;
  background: linear-gradient(
    135deg,
    var(--portal-accent, #0b6e75),
    color-mix(in srgb, var(--portal-accent, #0b6e75) 45%, #0a3d42)
  );
  box-shadow: 0 8px 24px color-mix(in srgb, var(--portal-accent, #0b6e75) 35%, transparent);
}
.fab-dot {
  position: absolute;
  top: 6px;
  right: 8px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #ef4444;
  box-shadow: 0 0 0 2px #fff;
}
.fab.active {
  background: var(--portal-ink, #15202b);
}
.fab-ico {
  display: block;
  line-height: 1;
}
.panel {
  width: min(380px, calc(100vw - 32px));
  height: min(520px, calc(100vh - 120px));
  display: flex;
  flex-direction: column;
  background: var(--portal-surface, #fff);
  border: 1px solid var(--portal-line, #e2e8f0);
  border-radius: 16px;
  box-shadow: 0 16px 48px rgba(15, 23, 42, 0.18);
  overflow: hidden;
}
.panel-hd {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding: 12px 14px;
  border-bottom: 1px solid var(--portal-line, #e2e8f0);
  background: color-mix(in srgb, var(--portal-accent, #0b6e75) 8%, #fff);
}
.hd-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.hd-text strong {
  font-size: 14px;
  color: var(--portal-ink, #15202b);
}
.hint {
  font-size: 11px;
  color: var(--portal-muted, #64748b);
}
.hd-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
.text-btn {
  border: none;
  background: transparent;
  font-size: 12px;
  cursor: pointer;
  color: var(--portal-muted, #64748b);
  padding: 4px 6px;
}
.text-btn:hover:not(:disabled) {
  color: var(--portal-accent, #0b6e75);
}
.text-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.icon-btn {
  border: none;
  background: transparent;
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
  color: var(--portal-muted, #64748b);
  padding: 0 4px;
}
.hot {
  padding: 8px 12px 0;
  flex-shrink: 0;
}
.hot-label {
  font-size: 11px;
  color: var(--portal-muted, #64748b);
  margin-bottom: 6px;
}
.hot-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  max-height: 72px;
  overflow: auto;
}
.hot-chip {
  border: 1px solid var(--portal-line, #e2e8f0);
  background: var(--portal-accent-soft, #f0f9fa);
  border-radius: 999px;
  padding: 4px 10px;
  font-size: 12px;
  cursor: pointer;
  color: var(--portal-ink, #15202b);
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.msgs {
  flex: 1;
  overflow: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  background: color-mix(in srgb, var(--portal-bg, #eef3f5) 70%, #fff);
}
.empty {
  margin: auto;
  font-size: 13px;
  color: var(--portal-muted, #94a3b8);
  text-align: center;
  padding: 24px 12px;
}
.bubble-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  max-width: 96%;
  align-self: flex-start;
}
.bubble-row.me {
  align-self: flex-end;
  flex-direction: row-reverse;
}
.av {
  flex-shrink: 0;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  background: var(--portal-muted, #94a3b8);
}
.av.bot {
  background: var(--portal-accent, #0b6e75);
}
.av.me {
  background: color-mix(in srgb, var(--portal-accent, #0b6e75) 70%, #111);
}
.bubble {
  min-width: 0;
  padding: 10px 12px;
  border-radius: 12px;
  font-size: 13px;
  line-height: 1.55;
  background: #fff;
  border: 1px solid var(--portal-line, #e2e8f0);
}
.bubble.me {
  background: color-mix(in srgb, var(--portal-accent, #0b6e75) 14%, #fff);
}
.bubble.bot {
  border-left: 3px solid var(--portal-accent, #0b6e75);
}
.body {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
.actions {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.link {
  border: none;
  background: none;
  padding: 0;
  font-size: 12px;
  color: var(--portal-accent, #0b6e75);
  cursor: pointer;
}
.link.ok {
  color: #15803d;
}
.rated {
  font-size: 12px;
  color: var(--portal-muted, #94a3b8);
}
.composer {
  padding: 10px 12px 12px;
  border-top: 1px solid var(--portal-line, #e2e8f0);
  background: #fff;
}
.composer.guest {
  padding: 8px 12px 12px;
}
.tools {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
  align-items: center;
}
.cat-field {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 8px 2px 10px;
  border: 1px solid var(--portal-line, #e2e8f0);
  border-radius: 8px;
  background: var(--portal-bg, #f8fafc);
}
.cat-label {
  flex-shrink: 0;
  font-size: 12px;
  color: var(--portal-muted, #64748b);
}
.cat-field :deep(.el-input__wrapper),
.cat-field :deep(.el-select__wrapper) {
  box-shadow: none !important;
  background: transparent;
  padding-left: 0;
}
.cat-field :deep(.el-select) {
  flex: 1;
  min-width: 0;
  width: 100%;
}
.send-row {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}
.send-row :deep(.el-textarea) {
  flex: 1;
}
.ai-panel-enter-active,
.ai-panel-leave-active {
  transition: opacity 0.16s ease, transform 0.16s ease;
}
.ai-panel-enter-from,
.ai-panel-leave-to {
  opacity: 0;
  transform: translateY(8px) scale(0.98);
}
@media (max-width: 480px) {
  .ai-float {
    right: 12px;
    bottom: 16px;
  }
  .panel {
    width: calc(100vw - 24px);
    height: min(70vh, 560px);
  }
}
</style>
