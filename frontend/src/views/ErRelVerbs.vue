<template>
  <div class="page-fill surface-page">
    <div class="surface-toolbar">
      <div>
        <h1 class="page-title">E-R 联系动词</h1>
        <p class="page-desc" style="margin-bottom:0">
          E-R 图菱形短词（加入 / 收藏 / 上架…）；与「表关系叙事」旁注分家，改这里出图跟着变。
        </p>
      </div>
      <AssetDeskActions
        :gap-loading="gapLoading"
        :migrating="migrating"
        create-label="登记动词"
        @check="scanGaps"
        @migrate="migrate"
        @create="openCreate"
      />
    </div>

    <PageSkeleton v-if="!booted" variant="dashboard" :rows="4" />
    <template v-else>
      <div class="stats mb-12" style="grid-template-columns:repeat(2,1fr);max-width:360px">
        <div class="stat">
          <div class="label">规则</div>
          <div class="value">{{ total }}</div>
        </div>
        <div class="stat">
          <div class="label">待补</div>
          <div class="value" :class="{ bad: gapsScanned && gapCount > 0 }">{{ gapStatDisplay(gapsScanned, gapCount) }}</div>
        </div>
      </div>

      <n-tabs v-model:value="mainTab" type="line" size="small" class="mb-12">
        <n-tab-pane name="entries" tab="规则" />
        <n-tab-pane name="gaps" tab="待补" />
      </n-tabs>

      <div v-show="mainTab === 'entries'" class="panel panel-quiet">
        <div class="panel-hd">
          <div class="row asset-desk-filter-row">
            <n-input
              v-model:value="q"
              size="small"
              clearable
              placeholder="via / 子表 / 动词"
              style="width:240px"
              @keyup.enter="reloadFromTop"
            />
            <n-button size="small" @click="reloadFromTop">查询</n-button>
          </div>
        </div>
        <div class="panel-bd">
          <div v-if="!items.length" class="empty-hint">
            <div class="empty-title">还没有规则</div>
            <div class="empty-desc">用顶栏导入或登记一条。</div>
          </div>
          <template v-else>
            <div class="asset-desk-table-wrap">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>via</th>
                    <th>子表</th>
                    <th>父表</th>
                    <th>匹配</th>
                    <th>动词</th>
                    <th>优先级</th>
                    <th style="width:100px"></th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="row in pagedItems"
                    :key="row.id"
                    :class="{ 'is-editing': editingId === row.id }"
                  >
                    <td class="mono">{{ row.via || '—' }}</td>
                    <td class="mono">{{ row.right || '—' }}</td>
                    <td class="mono">{{ row.left || '—' }}</td>
                    <td class="small muted">{{ matchHint(row) }}</td>
                    <td>{{ row.verb_zh || '—' }}</td>
                    <td>{{ row.priority }}</td>
                    <td>
                      <div class="row" style="gap:4px">
                        <n-button size="small" quaternary @click="editRow(row)">改</n-button>
                        <n-button
                          size="small"
                          quaternary
                          type="error"
                          :loading="deletingId === row.id"
                          @click="remove(row)"
                        >删</n-button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="pager-row">
              <span class="small muted">共 {{ total }} 条</span>
              <n-pagination
                v-model:page="page"
                v-model:page-size="pageSize"
                :item-count="total"
                :page-sizes="[20, 50]"
                show-size-picker
                size="small"
                @update:page-size="onPageSize"
              />
            </div>
          </template>
        </div>
      </div>

      <div v-show="mainTab === 'gaps'" class="panel panel-quiet">
        <div class="panel-bd">
          <div v-if="!gaps.length" class="empty-hint">
            <div class="empty-title">{{ gapsScanned ? '没有待补项' : '还没检查过' }}</div>
            <div class="empty-desc">
              {{ gapsScanned ? '种子规则已齐。' : '点顶栏「检查待补」扫描缺口。' }}
            </div>
          </div>
          <template v-else>
            <div class="asset-desk-table-wrap">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>规则键</th>
                    <th>建议动词</th>
                    <th>说明</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(g, idx) in pagedGaps" :key="`${g.rule_key}-${idx}`">
                    <td class="mono small">{{ g.rule_key }}</td>
                    <td>{{ g.verb_zh || '—' }}</td>
                    <td>{{ g.reason }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="pager-row">
              <span class="small muted">共 {{ gaps.length }} 条</span>
              <n-pagination
                v-model:page="gapPage"
                v-model:page-size="gapPageSize"
                :item-count="gaps.length"
                size="small"
              />
            </div>
          </template>
        </div>
      </div>
    </template>

    <n-drawer v-model:show="drawerOpen" :width="440" placement="right" @after-leave="onDrawerLeave">
      <n-drawer-content :title="editingId ? '改联系动词' : '登记联系动词'" closable>
        <div class="asset-desk-drawer-form">
          <n-form-item label="动词" :show-feedback="false">
            <n-input
              v-model:value="form.verb_zh"
              size="small"
              :maxlength="verbMax"
              show-count
              placeholder="如：加入"
            />
          </n-form-item>
          <n-form-item label="via（外键列）" :show-feedback="false">
            <n-input v-model:value="form.via" size="small" :disabled="identityLocked" placeholder="username" />
          </n-form-item>
          <n-form-item label="子表 right" :show-feedback="false">
            <n-input v-model:value="form.right" size="small" :disabled="identityLocked" placeholder="cart_line" />
          </n-form-item>
          <n-form-item label="父表 left" :show-feedback="false">
            <n-input v-model:value="form.left" size="small" :disabled="identityLocked" placeholder="可选" />
          </n-form-item>
          <n-form-item label="via 后缀" :show-feedback="false">
            <n-input v-model:value="form.via_suffix" size="small" :disabled="identityLocked" placeholder="_id" />
          </n-form-item>
          <n-form-item label="子表后缀" :show-feedback="false">
            <n-input v-model:value="form.right_suffix" size="small" :disabled="identityLocked" placeholder="_favorite" />
          </n-form-item>
          <n-form-item label="角色词干" :show-feedback="false">
            <n-input v-model:value="form.via_stem" size="small" :disabled="identityLocked" placeholder="publisher → publisher_username" />
          </n-form-item>
          <n-form-item label="优先级" :show-feedback="false">
            <n-input-number v-model:value="form.priority" size="small" :min="0" style="width:100%" />
          </n-form-item>
          <p class="small muted">{{ formHint }}</p>
          <div class="row" style="gap:8px;justify-content:flex-end">
            <n-button size="small" @click="closeDrawer">退出编辑</n-button>
            <n-button size="small" type="primary" :loading="saving" @click="save">保存</n-button>
          </div>
        </div>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api, message, toastApiError } from '../api'
import { gapStatDisplay } from '../utils/assetDesk'
import { confirm } from '../ui'
import PageSkeleton from '../components/PageSkeleton.vue'
import AssetDeskActions from '../components/AssetDeskActions.vue'

const booted = ref(false)
const migrating = ref(false)
const gapLoading = ref(false)
const saving = ref(false)
const deletingId = ref(0)
const editingId = ref(0)
const drawerOpen = ref(false)

const mainTab = ref('entries')
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const q = ref('')

const gaps = ref([])
const gapCount = ref(0)
const gapsScanned = ref(false)
const gapPage = ref(1)
const gapPageSize = ref(20)

const meta = reactive({ verb_max: 16 })
const form = reactive({
  verb_zh: '',
  via: '',
  right: '',
  left: '',
  via_suffix: '',
  right_suffix: '',
  via_stem: '',
  via_contains: '',
  right_contains: '',
  priority: 100,
})

const identityLocked = computed(() => !!editingId.value)
const verbMax = computed(() => meta.verb_max || 16)
const formHint = computed(() =>
  identityLocked.value
    ? '匹配条件已锁定，可改动词与优先级。换条件请删后重登。'
    : '出图读 factory_er_rel_verb；具体规则优先于开题 verbs.apply。'
)

const pagedItems = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return items.value.slice(start, start + pageSize.value)
})
const pagedGaps = computed(() => {
  const start = (gapPage.value - 1) * gapPageSize.value
  return gaps.value.slice(start, start + gapPageSize.value)
})

function matchHint(row) {
  const bits = []
  if (row.via_suffix) bits.push(`via*${row.via_suffix}`)
  if (row.right_suffix) bits.push(`右*${row.right_suffix}`)
  if (row.via_stem) bits.push(`词干=${row.via_stem}`)
  if (row.via_contains) bits.push(`via含${row.via_contains}`)
  if (row.right_contains) bits.push(`右含${row.right_contains}`)
  return bits.join(' · ') || '—'
}

function onPageSize() {
  page.value = 1
}

function resetForm() {
  form.verb_zh = ''
  form.via = ''
  form.right = ''
  form.left = ''
  form.via_suffix = ''
  form.right_suffix = ''
  form.via_stem = ''
  form.via_contains = ''
  form.right_contains = ''
  form.priority = 100
}

function openCreate() {
  editingId.value = 0
  resetForm()
  drawerOpen.value = true
}

function editRow(row) {
  editingId.value = row.id
  form.verb_zh = row.verb_zh || ''
  form.via = row.via || ''
  form.right = row.right || ''
  form.left = row.left || ''
  form.via_suffix = row.via_suffix || ''
  form.right_suffix = row.right_suffix || ''
  form.via_stem = row.via_stem || ''
  form.via_contains = row.via_contains || ''
  form.right_contains = row.right_contains || ''
  form.priority = Number(row.priority || 0)
  drawerOpen.value = true
}

function closeDrawer() {
  drawerOpen.value = false
}

function onDrawerLeave() {
  editingId.value = 0
  resetForm()
}

async function reloadFromTop() {
  page.value = 1
  await reload()
}

async function reload() {
  try {
    const res = await api.erRelVerbs({ q: q.value || undefined })
    items.value = res.items || []
    total.value = res.total || 0
  } catch (e) {
    toastApiError(e)
  }
}

async function loadMeta() {
  try {
    const res = await api.erRelVerbsMeta()
    meta.verb_max = res.verb_max || 16
  } catch (e) {
    toastApiError(e)
  }
}

async function migrate() {
  migrating.value = true
  try {
    const res = await api.erRelVerbsMigrate()
    message.success(`迁入 ${res.inserted || 0} 条，共 ${res.total || 0}`)
    await reloadFromTop()
  } catch (e) {
    toastApiError(e)
  } finally {
    migrating.value = false
  }
}

async function scanGaps() {
  gapLoading.value = true
  try {
    const res = await api.erRelVerbsGaps()
    gaps.value = res.gaps || []
    gapCount.value = res.gap_count || 0
    gapsScanned.value = true
    mainTab.value = 'gaps'
  } catch (e) {
    toastApiError(e)
  } finally {
    gapLoading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    await api.erRelVerbsUpsert({ ...form, source: 'manual' })
    message.success('已保存')
    closeDrawer()
    await reload()
  } catch (e) {
    toastApiError(e)
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  const ok = await confirm({ title: '删除这条联系动词？', content: row.verb_zh || row.rule_key })
  if (!ok) return
  deletingId.value = row.id
  try {
    await api.erRelVerbsDelete(row.id)
    message.success('已删除')
    await reload()
  } catch (e) {
    toastApiError(e)
  } finally {
    deletingId.value = 0
  }
}

onMounted(async () => {
  await loadMeta()
  await reload()
  booted.value = true
})
</script>
