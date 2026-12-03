<template>
  <div class="surface-page">
    <h1 class="page-title">运行环境</h1>
    <p class="page-desc">
      配置与诊断页（非履约主路径）。本机依赖、端口池与预览配额；不限制选题库存。
    </p>
    <PageSkeleton v-if="!booted" variant="dashboard" :rows="4" />
    <template v-else-if="info">
      <div class="stats">
        <div class="stat"><div class="label">JDK</div><div class="value" style="font-size:16px">{{ info.jdk }}</div></div>
        <div class="stat"><div class="label">Maven</div><div class="value" style="font-size:16px">{{ info.maven }}</div></div>
        <div class="stat"><div class="label">Node</div><div class="value" style="font-size:16px">{{ info.node }}</div></div>
        <div class="stat"><div class="label">学生 MySQL</div><div class="value" style="font-size:14px">{{ info.mysql }}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd">
          <h3>端口池</h3>
          <n-button size="small" :loading="loading" @click="load">刷新</n-button>
        </div>
        <div class="panel-bd">
          <div class="small mb-12"><span class="muted">对外地址</span> {{ info.public_host || '127.0.0.1' }} · 监听 {{ info.bind_host || '127.0.0.1' }}</div>
          <div class="small mb-12">
            <span class="muted">后端</span> {{ info.backend_ports }}
            · 占用 {{ formatPorts(info.used_backend) }}
            <span class="muted">（运行中 {{ formatPorts(info.managed_backend) }} · 可释放 {{ formatPorts(info.idle_backend) }}）</span>
          </div>
          <div class="small mb-12">
            <span class="muted">前端</span> {{ info.frontend_ports }}
            · 占用 {{ formatPorts(info.used_frontend) }}
            <span class="muted">（运行中 {{ formatPorts(info.managed_frontend) }} · 可释放 {{ formatPorts(info.idle_frontend) }}）</span>
          </div>
          <div class="small mb-12">
            <span class="muted">预览配额</span>
            {{ info.preview_running ?? 0 }} / {{ info.preview_max_running ?? 3 }} 路同时运行
          </div>
          <p class="small muted mb-12">「释放」只清理工作台未托管但仍占端口的进程，不会停止正在预览的项目。</p>
          <n-button size="small" :loading="freeing" :disabled="!hasIdle" @click="free">
            释放异常占用{{ hasIdle ? `（${idleCount}）` : '' }}
          </n-button>
        </div>
      </div>
      <n-collapse class="mt-12 sys-advanced" :default-expanded-names="[]">
        <n-collapse-item title="高级：路径 / 库" name="paths">
          <div class="stack">
            <div class="small path-row">
              <div><span class="muted">运营库</span><br /><span class="mono">{{ info.factory_db || '—' }}</span></div>
              <CopyIconButton v-if="info.factory_db" :text="info.factory_db" tip="复制" />
            </div>
            <div class="small path-row">
              <div><span class="muted">工作区</span><br /><span class="mono">{{ info.workspace }}</span></div>
              <CopyIconButton v-if="info.workspace" :text="info.workspace" tip="复制路径" />
            </div>
            <div class="small path-row">
              <div><span class="muted">上传</span><br /><span class="mono">{{ info.uploads }}</span></div>
              <CopyIconButton v-if="info.uploads" :text="info.uploads" tip="复制路径" />
            </div>
            <div class="small path-row">
              <div><span class="muted">骨架</span><br /><span class="mono">{{ info.skeletons }}</span></div>
              <CopyIconButton v-if="info.skeletons" :text="info.skeletons" tip="复制路径" />
            </div>
            <div class="small path-row">
              <div><span class="muted">共享缓存</span><br /><span class="mono">{{ info.cache || '—' }}</span></div>
              <CopyIconButton v-if="info.cache" :text="info.cache" tip="复制路径" />
            </div>
          </div>
        </n-collapse-item>
      </n-collapse>
      <div class="panel mt-16">
        <div class="panel-hd">
          <h3>起包前布局检查</h3>
          <n-button size="small" :loading="layoutLoading" @click="loadLayoutGate">刷新</n-button>
        </div>
        <div class="panel-bd">
          <p class="small muted mb-12">
            检查共享基线的界面台账对账与结构契约。全表视觉校验由自动化测试执行，本页刷新不触发。
            未通过时须修复工厂基线或检查规则，禁止仅修补单个学生交付包。
          </p>
          <template v-if="layoutGate">
            <div class="small mb-8">
              <span :class="layoutGate.ok ? 'ok' : 'bad'">{{ gateFaceLabel(layoutGate.ok) }}</span>
              <span class="muted"> · </span>
              <span>{{ layoutGate.summary }}</span>
            </div>
            <div class="small mb-8">
              <span class="muted">台账对账</span>
              {{ layoutGate.inventory?.ok ? '通过' : '未通过' }}
              · 行数 {{ layoutGate.inventory?.row_count ?? '—' }}
              · 未登记问题 {{ layoutGate.inventory?.issue_count ?? 0 }}
              · 已登记例外 {{ layoutGate.inventory?.known_debt_count ?? 0 }}
            </div>
            <div class="small mb-8">
              <span class="muted">结构契约</span>
              {{ layoutGate.contract?.ok ? '通过' : '未通过' }}
              · 未登记问题 {{ layoutGate.contract?.finding_count ?? 0 }}
              · 已登记例外 {{ layoutGate.contract?.known_debt_count ?? 0 }}
            </div>
            <div class="small mb-8">
              <span class="muted">视觉全表</span>
              {{ layoutGate.smoke?.summary || '未执行' }}
            </div>
            <ul
              v-if="layoutGate.inventory?.issues?.length || layoutGate.contract?.findings?.length"
              class="cache-list small mb-8"
            >
              <li v-for="(it, idx) in (layoutGate.inventory?.issues || []).slice(0, 8)" :key="'i'+idx">
                <span class="mono">[{{ it.code }}] {{ it.detail || it.message }}</span>
              </li>
              <li v-for="(f, idx) in (layoutGate.contract?.findings || []).slice(0, 8)" :key="'c'+idx">
                <span class="mono">[{{ f.pattern_id }}] {{ f.vue }} · {{ f.detail || f.message }}</span>
              </li>
            </ul>
          </template>
          <p v-else-if="!layoutLoading" class="small muted mb-8">尚未加载布局检查结果</p>
        </div>
      </div>
      <div class="panel mt-16">
        <div class="panel-hd">
          <h3>可交互控件检查</h3>
          <n-button size="small" :loading="controlsLoading" @click="loadFormControlsGate">刷新</n-button>
        </div>
        <div class="panel-bd">
          <p class="small muted mb-12">
            检查共享基线下拉禁造库外值（可筛选）、日期/数字控件与档案字段映射。出包另有门禁 p3controls，红则不能出 ZIP。
            未通过时须修工厂基线或检查规则，禁止仅修补单个学生交付包。
          </p>
          <template v-if="controlsGate">
            <div class="small mb-8">
              <span :class="controlsGate.ok ? 'ok' : 'bad'">{{ gateFaceLabel(controlsGate.ok) }}</span>
              <span class="muted"> · </span>
              <span>{{ controlsGate.summary }}</span>
            </div>
            <div class="small mb-8">
              <span class="muted">契约</span>
              {{ controlsGate.contract?.ok ? '通过' : '未通过' }}
              · 扫描命中 {{ controlsGate.contract?.hit_count ?? '—' }}
              · 未登记问题 {{ controlsGate.contract?.finding_count ?? 0 }}
              · 已登记例外 {{ controlsGate.contract?.known_debt_count ?? 0 }}
            </div>
            <div class="small mb-8">
              <span class="muted">出包</span>
              {{ controlsGate.bake?.gate_key || 'p3controls' }}
              · {{ controlsGate.bake?.summary || '对本包 frontend 跑同一套契约' }}
            </div>
            <ul
              v-if="controlsGate.contract?.findings?.length"
              class="cache-list small mb-8"
            >
              <li v-for="(f, idx) in (controlsGate.contract?.findings || []).slice(0, 8)" :key="'fc'+idx">
                <span class="mono">[{{ f.pattern_id }}] {{ f.vue }} · {{ f.detail || f.message }}</span>
              </li>
            </ul>
          </template>
          <p v-else-if="!controlsLoading" class="small muted mb-8">尚未加载控件检查结果</p>
        </div>
      </div>
      <div class="panel mt-16">
        <div class="panel-hd">
          <h3>共享缓存</h3>
          <n-button size="small" :loading="cacheLoading" @click="loadCache">刷新占用</n-button>
        </div>
        <div class="panel-bd">
          <p class="small muted mb-12">
            这里主要是各题共用的前端依赖（baseline-frontend）、工厂自管 npm-cache，以及配图缓存。清理后下次预览会重新装依赖，可能多等几分钟。
            不会动开题材料、项目工程、骨架和本机 Maven 仓库。有预览在跑时不能清。
          </p>
          <template v-if="cacheInfo">
            <div class="small mb-8">
              <span class="muted">合计</span> {{ cacheInfo.total_label || '0 MB' }}
              <span v-if="cacheInfo.runtime_tmp_dirs" class="muted">
                · 另有 {{ cacheInfo.runtime_tmp_dirs }} 个工作区临时目录 {{ cacheInfo.runtime_tmp_label }}
              </span>
            </div>
            <ul v-if="cacheInfo.buckets?.length" class="cache-list small mb-12">
              <li v-for="b in cacheInfo.buckets" :key="b.key">
                <span class="mono">{{ b.key }}</span>
                <span class="muted">{{ b.size_label }}</span>
              </li>
            </ul>
            <p v-if="cacheInfo.block_reason" class="small warn mb-12">{{ cacheInfo.block_reason }}</p>
          </template>
          <p v-else-if="!cacheLoading" class="small muted mb-12">尚未读取占用</p>
          <n-button
            size="small"
            type="warning"
            :loading="purging"
            :disabled="!cacheInfo?.can_purge"
            @click="purgeCache"
          >
            清理共享缓存
          </n-button>
        </div>
      </div>
    </template>
    <ErrorPage
      v-else
      :code="500"
      title="环境信息不可用"
      description="无法读取本机依赖与端口池，请确认后端已启动后重试。"
      retryable
      @retry="load"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, confirm, message, toastApiError } from '../api'
import { gateFaceLabel } from '../opsShared'
import PageSkeleton from '../components/PageSkeleton.vue'
import ErrorPage from './ErrorPage.vue'
import CopyIconButton from '../components/CopyIconButton.vue'

const info = ref(null)
const freeing = ref(false)
const loading = ref(false)
const booted = ref(false)
const cacheInfo = ref(null)
const cacheLoading = ref(false)
const purging = ref(false)
const layoutGate = ref(null)
const layoutLoading = ref(false)
const controlsGate = ref(null)
const controlsLoading = ref(false)

function formatPorts(ports) {
  return (ports && ports.length) ? ports.join(', ') : '无'
}

const idleCount = computed(
  () => (info.value?.idle_backend?.length || 0) + (info.value?.idle_frontend?.length || 0),
)
const hasIdle = computed(() => idleCount.value > 0)

async function loadCache() {
  cacheLoading.value = true
  try {
    const res = await api.systemCache()
    cacheInfo.value = res?.data || null
  } catch {
    cacheInfo.value = null
  } finally {
    cacheLoading.value = false
  }
}

async function loadLayoutGate() {
  layoutLoading.value = true
  try {
    const res = await api.layoutGate()
    layoutGate.value = res?.data || null
  } catch {
    layoutGate.value = null
  } finally {
    layoutLoading.value = false
  }
}

async function loadFormControlsGate() {
  controlsLoading.value = true
  try {
    const res = await api.formControlsGate()
    controlsGate.value = res?.data || null
  } catch {
    controlsGate.value = null
  } finally {
    controlsLoading.value = false
  }
}

async function load() {
  loading.value = true
  try {
    // 系统摘要先落地并消顶栏 loading；布局/控件闸各有按钮 loading，勿串进顶栏转圈
    info.value = await api.system()
  } catch {
    info.value = null
  } finally {
    loading.value = false
    booted.value = true
  }
  await Promise.all([loadCache(), loadLayoutGate(), loadFormControlsGate()])
}

async function free() {
  freeing.value = true
  try {
    const res = await api.freePorts()
    const cleaned = res?.data?.cleaned || 0
    if (cleaned) message.success(res.message)
    else message.info(res.message)
    // 释放端口已成功：只刷系统信息，勿串布局/控件闸（可达 120s）拖住按钮
    try {
      info.value = await api.system()
    } catch {
      /* ignore */
    }
  } finally {
    freeing.value = false
  }
}

async function purgeCache() {
  const ok = await confirm(
    '将删除 data/cache（含共用前端依赖与配图缓存），并清掉各工作区的 .runtime-tmp。下次预览会重新装依赖。开题、工程、骨架和本机 Maven 仓库不会动。',
    { title: '清理共享缓存？', positiveText: '清理', type: 'warning' },
  )
  if (!ok) return
  purging.value = true
  try {
    const res = await api.purgeSystemCache()
    if (res?.ok) message.success(res.message || '已清理')
    else message.warning(res?.message || '未能清理')
    await loadCache()
  } catch (e) {
    toastApiError(e, '清理失败')
  } finally {
    purging.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.path-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}
.cache-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.cache-list li {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 2px 0;
}
.ok { color: var(--success, #18a058); font-weight: 600; }
.bad { color: var(--error, #d03050); font-weight: 600; }
</style>
