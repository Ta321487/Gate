<template>
  <div class="surface-page">
    <h1 class="page-title">Unsplash</h1>
    <p class="page-desc">
      配置页（非履约主路径）。登录氛围图与门户轮播：出包优先读本机缓存；仅缓存未命中时拉图。
    </p>
    <PageSkeleton v-if="!booted" variant="dashboard" :rows="2" />
    <template v-else>
      <div class="panel" style="max-width:640px">
        <div class="panel-hd">
          <h3>连接</h3>
          <span class="pill" :class="cfg.key_configured ? 'pill-green' : 'pill-amber'">
            {{ cfg.key_configured ? '已配置 Key' : '未配置 Key' }}
          </span>
          <span
            class="pill"
            :class="cfg.proxy_configured ? 'pill-green' : 'pill-muted'"
            title="UNSPLASH_HTTP_PROXY"
          >
            {{ cfg.proxy_configured ? '已配代理' : '未配代理' }}
          </span>
        </div>
        <div class="panel-bd stack">
          <n-form-item label="Access Key">
            <n-input :value="cfg.key_masked" disabled />
          </n-form-item>
          <p class="small muted">
            申请：
            <a href="https://unsplash.com/developers" target="_blank" rel="noopener">unsplash.com/developers</a>
            · 写入 <span class="mono">backend/.env</span> 的
            <span class="mono">UNSPLASH_ACCESS_KEY</span>
            ；可选 <span class="mono">UNSPLASH_HTTP_PROXY</span>。改完重启后端。
          </p>
          <p class="small">
            本机缓存：登录氛围
            <button type="button" class="vault-count" :disabled="!cfg.vault_auth_heroes" @click="openAlbum('auth')">
              <strong>{{ cfg.vault_auth_heroes }}</strong>
            </button>
            张 · 门户轮播
            <button type="button" class="vault-count" :disabled="!cfg.vault_portal_banners" @click="openAlbum('portal')">
              <strong>{{ cfg.vault_portal_banners }}</strong>
            </button>
            张
          </p>
          <div class="row">
            <n-button type="primary" size="small" :loading="testing" :disabled="!cfg.key_configured" @click="test">
              测试连接
            </n-button>
            <n-button size="small" :loading="loading" @click="load">刷新</n-button>
            <span class="small muted">{{ latency }}</span>
          </div>
        </div>
      </div>

      <div class="panel" style="max-width:640px;margin-top:16px">
        <div class="panel-hd">
          <h3>运营提示</h3>
        </div>
        <div class="panel-bd">
          <ul class="hint-list">
            <li v-for="(h, i) in cfg.hints" :key="i">{{ h }}</li>
          </ul>
          <p v-if="!cfg.hints.length" class="small muted">{{ cfg.hint || '暂无提示' }}</p>
        </div>
      </div>
    </template>

    <n-modal
      v-model:show="albumOpen"
      preset="card"
      :title="albumTitle"
      style="width:min(1080px,96vw)"
      :segmented="{ content: true }"
    >
      <ContentLoading v-if="albumLoading" :rows="3" block compact />
      <p v-else-if="!albumGroups.length" class="small muted">这套缓存里还没有图。</p>
      <template v-else>
        <div class="album-bar">
          <n-button v-if="browsing" size="small" quaternary @click="leaveAlbum">相册</n-button>
          <span v-else class="small muted">点开一个域。选择后可删掉不要的图，下次出包未命中会再拉。</span>
          <span class="album-bar-gap" />
          <template v-if="selecting">
            <span class="small">已选 {{ picked.length }}</span>
            <n-button size="small" quaternary @click="toggleAll">{{ allPicked ? '取消全选' : '全选' }}</n-button>
            <n-button size="small" type="error" :disabled="!picked.length || deleting" :loading="deleting" @click="removePicked">
              删除
            </n-button>
            <n-button size="small" quaternary @click="cancelSelect">取消</n-button>
          </template>
          <n-button v-else size="small" @click="startSelect">选择</n-button>
        </div>
        <div class="album-scroll">
          <div v-if="!currentGroup" class="album-shelf">
            <button
              v-for="group in albumGroups"
              :key="group.domain"
              type="button"
              class="album-card"
              :class="{ on: selecting && isPicked(group.domain) }"
              @click="onAlbumClick(group)"
            >
              <img
                v-if="group.items[0]"
                class="album-cover"
                :src="vaultSrc(albumKind, group.items[0].name)"
                :alt="group.label"
              />
              <span v-if="selecting" class="photo-check" :class="{ on: isPicked(group.domain) }" />
              <span class="album-meta">
                <strong>{{ group.label }}</strong>
                <span class="small muted">{{ group.domain }} · {{ group.count }} 张</span>
              </span>
            </button>
          </div>
          <template v-else>
            <n-image-group v-if="!selecting">
              <div class="album-grid">
                <n-image
                  v-for="item in currentGroup.items"
                  :key="item.name"
                  :src="vaultSrc(albumKind, item.name)"
                  :alt="currentGroup.label"
                  width="100%"
                  height="112"
                  object-fit="cover"
                  lazy
                />
              </div>
            </n-image-group>
            <div v-else class="album-grid">
              <button
                v-for="item in currentGroup.items"
                :key="item.name"
                type="button"
                class="photo-cell"
                :class="{ on: isPicked(item.name) }"
                @click="togglePick(item.name)"
              >
                <img :src="vaultSrc(albumKind, item.name)" :alt="currentGroup.label" />
                <span class="photo-check" :class="{ on: isPicked(item.name) }" />
              </button>
            </div>
          </template>
        </div>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api, confirm, message, toastApiError } from '../api'
import ContentLoading from '../components/ContentLoading.vue'
import PageSkeleton from '../components/PageSkeleton.vue'

const cfg = reactive({
  key_configured: false,
  key_masked: '',
  proxy_configured: false,
  vault_auth_heroes: 0,
  vault_portal_banners: 0,
  hints: [],
  hint: '',
})
const booted = ref(false)
const loading = ref(false)
const testing = ref(false)
const latency = ref('')
const albumOpen = ref(false)
const albumKind = ref('auth')
const albumLoading = ref(false)
const albumGroups = ref([])
const browsing = ref('')
const selecting = ref(false)
const picked = ref([])
const deleting = ref(false)

const libraryName = computed(() => (albumKind.value === 'portal' ? '门户轮播' : '登录氛围'))
const currentGroup = computed(() => albumGroups.value.find((group) => group.domain === browsing.value) || null)
const albumTitle = computed(() => {
  if (albumLoading.value) return libraryName.value
  if (currentGroup.value) return `${currentGroup.value.label} · ${currentGroup.value.count} 张`
  const total = albumGroups.value.reduce((n, group) => n + Number(group.count || 0), 0)
  return `${libraryName.value} · ${albumGroups.value.length} 个相册 · ${total} 张`
})
const allPicked = computed(() => {
  const keys = currentGroup.value
    ? currentGroup.value.items.map((item) => item.name)
    : albumGroups.value.map((group) => group.domain)
  return keys.length > 0 && keys.every((key) => picked.value.includes(key))
})

function resetBrowse() {
  browsing.value = ''
  selecting.value = false
  picked.value = []
}

function isPicked(key) {
  return picked.value.includes(key)
}

function togglePick(key) {
  const next = picked.value.slice()
  const at = next.indexOf(key)
  if (at >= 0) next.splice(at, 1)
  else next.push(key)
  picked.value = next
}

function startSelect() {
  selecting.value = true
  picked.value = []
}

function cancelSelect() {
  selecting.value = false
  picked.value = []
}

function toggleAll() {
  if (allPicked.value) {
    picked.value = []
    return
  }
  picked.value = currentGroup.value
    ? currentGroup.value.items.map((item) => item.name)
    : albumGroups.value.map((group) => group.domain)
}

function onAlbumClick(group) {
  if (selecting.value) {
    togglePick(group.domain)
    return
  }
  browsing.value = group.domain
  picked.value = []
}

function leaveAlbum() {
  browsing.value = ''
  cancelSelect()
}

function vaultSrc(kind, name) {
  return `/api/unsplash/vault/${kind}/${encodeURIComponent(name)}`
}

async function readAlbum(kind) {
  const res = await api.unsplashVault(kind)
  albumGroups.value = Array.isArray(res?.groups) ? res.groups : []
  if (browsing.value && !albumGroups.value.some((group) => group.domain === browsing.value)) {
    browsing.value = ''
  }
}

async function openAlbum(kind) {
  albumKind.value = kind
  resetBrowse()
  albumOpen.value = true
  albumLoading.value = true
  albumGroups.value = []
  try {
    await readAlbum(kind)
  } catch (e) {
    toastApiError(e, '读取缓存图失败')
  } finally {
    albumLoading.value = false
  }
}

async function refreshCounts() {
  const fresh = await api.unsplash()
  cfg.vault_auth_heroes = Number(fresh?.vault_auth_heroes || 0)
  cfg.vault_portal_banners = Number(fresh?.vault_portal_banners || 0)
}

async function removePicked() {
  if (!picked.value.length || deleting.value) return
  const names = currentGroup.value
    ? picked.value.slice()
    : albumGroups.value
      .filter((group) => picked.value.includes(group.domain))
      .flatMap((group) => group.items.map((item) => item.name))
  if (!names.length) return
  const what = currentGroup.value
    ? `这 ${names.length} 张图`
    : `这 ${picked.value.length} 个相册里的 ${names.length} 张图`
  const ok = await confirm(
    `从本机缓存删掉${what}？下次出包没有这些图时会再拉。`,
    { title: '删除', positiveText: '删除', type: 'error' },
  )
  if (!ok) return
  deleting.value = true
  try {
    const res = await api.unsplashVaultDelete(albumKind.value, names)
    if (res?.ok === false) {
      message.error(res.message || '没有删掉图')
      return
    }
    message.success(res?.message || '已删除')
    cancelSelect()
    await readAlbum(albumKind.value)
    await refreshCounts()
  } catch (e) {
    toastApiError(e, '删除缓存图失败')
  } finally {
    deleting.value = false
  }
}

watch(albumOpen, (open) => {
  if (!open) resetBrowse()
})

async function load() {
  loading.value = true
  try {
    Object.assign(cfg, await api.unsplash())
  } catch (e) {
    toastApiError(e, '读取 Unsplash 配置失败')
  } finally {
    loading.value = false
    booted.value = true
  }
}

async function test() {
  if (testing.value) return
  testing.value = true
  latency.value = '测试中…'
  try {
    const res = await api.testUnsplash()
    latency.value = res.message
    if (res.ok) message.success(res.message)
    else message.error(res.message)
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.hint-list {
  margin: 0;
  padding-left: 1.2em;
  line-height: 1.55;
}
.hint-list li + li {
  margin-top: 0.45em;
}
.pill-muted {
  opacity: 0.65;
}
.vault-count {
  padding: 0 2px;
  border: 0;
  background: none;
  color: var(--teal);
  font: inherit;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.vault-count:disabled {
  color: inherit;
  cursor: default;
  text-decoration: none;
}
.album-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}
.album-bar-gap {
  flex: 1;
}
.album-scroll {
  max-height: min(72vh, 820px);
  overflow: auto;
  padding-right: 4px;
}
.album-shelf,
.album-grid {
  display: grid;
  gap: 10px;
}
.album-shelf {
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
}
.album-grid {
  grid-template-columns: repeat(auto-fill, minmax(168px, 1fr));
  gap: 8px;
}
.album-card,
.photo-cell {
  position: relative;
  display: block;
  width: 100%;
  padding: 0;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface);
  color: inherit;
  text-align: left;
  cursor: pointer;
  overflow: hidden;
}
.album-card.on,
.photo-cell.on {
  border-color: var(--teal);
  box-shadow: 0 0 0 1px var(--teal);
}
.album-cover,
.photo-cell img {
  display: block;
  width: 100%;
  height: 120px;
  object-fit: cover;
  background: var(--surface-2);
}
.album-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px 10px;
}
.photo-check {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 18px;
  height: 18px;
  border: 2px solid #fff;
  border-radius: 50%;
  background: rgba(15, 23, 42, 0.35);
  box-shadow: 0 0 0 1px rgba(15, 23, 42, 0.25);
}
.photo-check.on {
  background: var(--teal);
}
.album-grid :deep(.n-image) {
  border-radius: 6px;
  overflow: hidden;
  background: var(--surface-2);
}
</style>
