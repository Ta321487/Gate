<template>
  <div class="surface-page">
    <h1 class="page-title">大模型</h1>
    <p class="page-desc">
      配置页（非履约主路径）。DeepSeek / Gemini：Key 仅环境变量；可单开或双开接力。用量与阶段开关共用一套。
    </p>
    <PageSkeleton v-if="!booted" variant="dashboard" :rows="4" />
    <template v-else>

    <div class="panel mb-16">
      <div class="panel-hd"><h3>连接模式</h3></div>
      <div class="panel-bd">
        <p class="small muted mb-12">{{ modeHint }}</p>
        <p v-if="providerLockHint" class="small warn mb-12">{{ providerLockHint }}</p>
        <div class="grid-2">
          <n-form-item label="启用 DeepSeek">
            <n-switch v-model:value="form.deepseek_enabled" :disabled="providerLocked('deepseek')" />
          </n-form-item>
          <n-form-item label="启用 Gemini">
            <n-switch v-model:value="form.gemini_enabled" :disabled="providerLocked('gemini')" />
          </n-form-item>
        </div>
        <n-form-item label="双开时优先">
          <n-select
            v-model:value="form.preferred"
            :options="preferredOptions"
            :disabled="!(form.deepseek_enabled && form.gemini_enabled) || !!lockedProvider"
          />
        </n-form-item>
      </div>
    </div>

    <div class="grid-2 mb-16">
      <div class="panel">
        <div class="panel-hd">
          <h3>DeepSeek 连接</h3>
          <span class="pill" :class="ds.key_configured ? 'pill-green' : 'pill-amber'">
            {{ ds.key_configured ? '已配置' : '未配置 Key' }}
          </span>
        </div>
        <div class="panel-bd stack">
          <n-form-item label="API Key">
            <n-input :value="ds.key_masked" disabled />
          </n-form-item>
          <p class="small muted">环境变量 <span class="mono">DEEPSEEK_API_KEY</span> · DeepSeek V4</p>
          <n-form-item label="Base URL">
            <n-input v-model:value="form.ds_base_url" />
          </n-form-item>
          <div class="grid-2">
            <n-form-item label="模型">
              <n-select v-model:value="form.ds_model" :options="dsModelOptions" />
            </n-form-item>
            <n-form-item label="Thinking">
              <n-select
                v-model:value="form.thinking"
                :options="[{label:'开启 · 更准更贵',value:true},{label:'关闭 · 更快更省',value:false}]"
              />
            </n-form-item>
          </div>
          <div class="row">
            <n-button size="small" :loading="testingDs" @click="testDs">测试连接</n-button>
            <span class="small muted">{{ latencyDs }}</span>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-hd">
          <h3>Gemini 连接</h3>
          <span class="pill" :class="gm.key_configured ? 'pill-green' : 'pill-amber'">
            {{ gm.key_configured ? '已配置' : '未配置 Key' }}
          </span>
        </div>
        <div class="panel-bd stack">
          <n-form-item label="API Key">
            <n-input :value="gm.key_masked" disabled />
          </n-form-item>
          <p class="small muted">
            环境变量 <span class="mono">GEMINI_API_KEY</span> ·
            <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">Google AI Studio</a>
          </p>
          <n-form-item label="Base URL">
            <n-input v-model:value="form.gm_base_url" />
          </n-form-item>
          <n-form-item label="模型">
            <n-select v-model:value="form.gm_model" :options="gmModelOptions" filterable tag />
          </n-form-item>
          <div class="row">
            <n-button size="small" :loading="testingGm" :disabled="!gm.key_configured" @click="testGm">
              测试连接
            </n-button>
            <span class="small muted">{{ latencyGm }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="panel mb-16">
      <div class="panel-hd">
        <h3>用量与预算</h3>
        <n-button size="small" :loading="balanceLoading" @click="loadBalance">刷新余额</n-button>
      </div>
      <div class="panel-bd">
        <div class="balance-box mb-16">
          <div class="small muted mb-8">DeepSeek 账户余额（官方接口；Gemini 无对等余额 API）</div>
          <template v-if="balance.ok && balance.balance_infos?.length">
            <div v-for="(b, i) in balance.balance_infos" :key="i" class="balance-row">
              <strong class="mono">{{ b.total_balance }} {{ b.currency }}</strong>
              <span class="small muted">充值 {{ b.topped_up_balance }} · 赠送 {{ b.granted_balance }}</span>
            </div>
            <div class="small mt-8" :class="balance.is_available === false ? 'warn' : 'muted'">
              {{ balance.is_available === false ? '当前余额可能不足以调用 API' : '账户可调用' }}
            </div>
          </template>
          <div v-else class="small muted">{{ balance.message || '点击刷新查询余额' }}</div>
        </div>
        <div class="small mb-8">
          本月 Token ·
          <span class="mono">{{ ds.monthly_tokens_used || 0 }}</span>
          /
          <span class="mono">{{ form.monthly_token_budget || ds.monthly_token_budget }}</span>
          <span v-if="budgetTier === 'over'" class="warn"> · 已超限</span>
          <span v-else-if="budgetTier === 'near'" class="warn"> · 接近上限</span>
        </div>
        <p class="small muted mb-8">
          流水线
          <span class="mono">{{ ds.monthly_tokens_pipeline || 0 }}</span>
          · 系统支持
          <span class="mono">{{ ds.monthly_tokens_support || 0 }}</span>
          （上传分堆、样例开题等；预算按合计扣）
        </p>
        <p v-if="budgetLockHint" class="small warn mb-8">{{ budgetLockHint }}</p>
        <div class="progress mb-16"><i :style="{ width: monthPct + '%' }" /></div>
        <div class="grid-2">
          <n-form-item label="月度 Token 预算">
            <n-input-number v-model:value="form.monthly_token_budget" :min="10000" :step="10000" style="width:100%" />
          </n-form-item>
          <n-form-item label="项目级 Token 预算">
            <n-input-number
              v-model:value="form.project_token_budget"
              :min="1000"
              :max="form.monthly_token_budget || undefined"
              :step="10000"
              style="width:100%"
            />
          </n-form-item>
        </div>
        <p v-if="projectBudgetHint" class="small mb-8" :class="projectBudgetHintWarn ? 'warn' : 'muted'">
          {{ projectBudgetHint }}
        </p>
        <p class="small muted mb-8">项目级预算不能超过月度预算</p>
        <n-form-item label="修复轮次上限">
          <n-input-number v-model:value="form.fix_rounds_max" :min="0" :max="10" style="width:100%" />
        </n-form-item>
        <n-form-item label="业务配置并发数">
          <n-input-number v-model:value="form.fill_unit_concurrency" :min="1" :max="8" style="width:100%" />
        </n-form-item>
        <p class="small muted mb-8">
          业务配置填充会拆成多个任务并行调大模型（文案 / E-R / 模块图 / 用例）；过大可能限流，默认 3。本页保存后生效。
        </p>
        <div class="row mt-8">
          <n-button type="primary" size="small" :loading="saving" @click="save">保存本页设置</n-button>
        </div>
      </div>
    </div>

    <div class="panel mb-16">
      <div class="panel-hd">
        <h3>阶段开关</h3>
        <span class="small muted">{{ stagePanelHint }}</span>
      </div>
      <div class="panel-bd">
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>匹配推荐</strong><div class="small muted">大模型推荐骨架×领域；关闭或失败时回落关键词</div></div>
          <n-switch v-model:value="form.match_recommend" :disabled="stageLocked('match_recommend')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>摘要润色</strong><div class="small muted">润色开题摘要与功能点；关闭后仅用关键词</div></div>
          <n-switch v-model:value="form.parse_spec" :disabled="stageLocked('parse_spec')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>业务配置填充</strong><div class="small muted">拆成多任务并发：文案 / E-R / 模块图 / 用例；不改业务源码</div></div>
          <n-switch v-model:value="form.island_fill" :disabled="stageLocked('island_fill')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>答辩 PPT 填页</strong><div class="small muted">与业务配置填充同一流水线；只整形开题∪实包，不编造技术/模块</div></div>
          <n-switch v-model:value="form.defense_ppt" :disabled="stageLocked('defense_ppt')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>E-R 中文补全</strong><div class="small muted">把漏网英文表/列名补成中文展示，不改 SQL</div></div>
          <n-switch v-model:value="form.er_labels" :disabled="stageLocked('er_labels')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>模块图命名</strong><div class="small muted">按开题用语微调模块图节点名，不增删模块</div></div>
          <n-switch v-model:value="form.module_labels" :disabled="stageLocked('module_labels')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>测试用例文案</strong><div class="small muted">只润色已有用例的步骤/预期等，不增删用例、不发明功能</div></div>
          <n-switch v-model:value="form.testcase_labels" :disabled="stageLocked('testcase_labels')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>终稿吸收三栏</strong><div class="small muted">角色/实体/功能与覆盖预选；关闭则仅表题注弱抽</div></div>
          <n-switch v-model:value="form.thesis_absorb_drafts" :disabled="stageLocked('thesis_absorb_drafts')" />
        </div>
        <div class="row-between" style="padding:10px 0;border-bottom:1px solid var(--line-soft)">
          <div><strong>编译修复</strong><div class="small muted">构建失败时诊断并重试交付配置</div></div>
          <n-switch v-model:value="form.auto_fix" :disabled="stageLocked('auto_fix')" />
        </div>
        <div class="row-between" style="padding:10px 0">
          <div><strong>质量摘要</strong><div class="small muted">扫描配置漂移并生成质量摘要报告</div></div>
          <n-switch v-model:value="form.qa_report" :disabled="stageLocked('qa_report')" />
        </div>
        <div class="row mt-12">
          <n-button size="small" secondary :loading="saving" @click="save">保存阶段开关</n-button>
          <span class="small muted">与「保存本页设置」同一接口</span>
        </div>
      </div>
    </div>

    <div class="panel mb-16">
      <div class="panel-hd">
        <h3>用量明细</h3>
        <n-button
          size="small"
          :loading="usageTab === 'project' ? usageLoading : supportLoading"
          @click="refreshUsageTab"
        >刷新</n-button>
      </div>
      <div class="panel-bd" style="padding-top:4px">
        <n-tabs v-model:value="usageTab" type="line" size="small" animated>
          <n-tab-pane name="project" tab="按项目用量">
            <div class="row mb-12" style="gap:10px;flex-wrap:wrap">
              <n-date-picker
                v-model:value="usageRange"
                type="datetimerange"
                clearable
                size="small"
                :shortcuts="dateRangeShortcuts"
                start-placeholder="开始时间"
                end-placeholder="结束时间"
                style="width:340px"
                @update:value="onUsageRange"
              />
              <n-input
                v-model:value="usageQ"
                clearable
                size="small"
                placeholder="项目 ID…"
                style="width:200px"
                @update:value="onUsageSearch"
              />
              <n-select
                v-model:value="usagePresence"
                size="small"
                :options="usagePresenceOptions"
                style="width:120px"
                @update:value="onUsagePresence"
              />
            </div>
            <p class="small muted mb-12">
              仅统计<strong>项目流水线</strong>。超出<strong>项目</strong>预算时仅跳过该项目的模型调用；超出<strong>月度</strong>预算时跳过全部调用并锁定上方阶段开关。点击项目可筛选调用。
            </p>
            <UsageCharts class="mb-16" :daily="usageChart.daily" />
            <n-data-table
              v-if="projectUsages.length"
              :columns="usageCols"
              :data="projectUsages"
              :row-key="(r) => r.project_id"
              :bordered="false"
              size="small"
              remote
              :row-props="usageRowProps"
              @update:sorter="onUsageSorter"
            />
            <div v-else-if="usageLoading">
              <ContentLoading :rows="4" compact />
            </div>
            <div v-else class="empty-hint">
              <div class="empty-title">无匹配项目</div>
              <div class="empty-desc">调整筛选后刷新</div>
            </div>
            <div v-if="usageTotal > 0" class="pager-row">
              <span class="small muted">共 {{ usageTotal }} 个项目</span>
              <n-pagination
                v-model:page="usagePage"
                v-model:page-size="usagePageSize"
                :item-count="usageTotal"
                :page-sizes="[10, 20, 50]"
                show-size-picker
                size="small"
                @update:page="loadUsage"
                @update:page-size="onUsagePageSize"
              />
            </div>
          </n-tab-pane>
          <n-tab-pane name="support" tab="系统支持用量">
            <div class="row mb-12" style="gap:10px;flex-wrap:wrap">
              <n-date-picker
                v-model:value="supportRange"
                type="datetimerange"
                clearable
                size="small"
                :shortcuts="dateRangeShortcuts"
                start-placeholder="开始时间"
                end-placeholder="结束时间"
                style="width:340px"
                @update:value="onSupportRange"
              />
            </div>
            <p class="small muted mb-12">
              工厂辅助调用（上传分堆、样例开题等），仍计入月度合计预算。合计
              <span class="mono">{{ supportUsage.tokens || 0 }}</span>
              tokens ·
              <span class="mono">{{ supportUsage.calls || 0 }}</span>
              次。点击阶段可筛选下方调用明细。
            </p>
            <UsageCharts class="mb-16" :daily="supportUsage.daily" />
            <n-data-table
              v-if="supportUsage.by_stage?.length"
              :columns="supportCols"
              :data="supportUsage.by_stage"
              :row-key="(r) => r.stage"
              :bordered="false"
              size="small"
              :row-props="supportRowProps"
            />
            <div v-else-if="supportLoading">
              <ContentLoading :rows="2" compact />
            </div>
            <div v-else class="empty-hint">
              <div class="empty-title">暂无系统支持调用</div>
              <div class="empty-desc">调整筛选后刷新</div>
            </div>
          </n-tab-pane>
        </n-tabs>
      </div>
    </div>

    <div class="panel">
      <div class="panel-hd">
        <h3>最近调用</h3>
        <n-button size="small" :loading="callsLoading" @click="loadCalls">刷新</n-button>
      </div>
      <div class="panel-bd">
        <div class="row mb-12" style="gap:10px;flex-wrap:wrap">
          <n-date-picker
            v-model:value="callRange"
            type="datetimerange"
            clearable
            size="small"
            :shortcuts="dateRangeShortcuts"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            style="width:340px"
            @update:value="onCallFilter"
          />
          <n-input
            v-model:value="callFilter.project_id"
            clearable
            size="small"
            placeholder="项目 ID（精确）"
            style="width:180px"
            @update:value="onCallFilter"
          />
          <n-select
            v-model:value="callFilter.stage"
            clearable
            size="small"
            placeholder="阶段"
            :options="stageOptions"
            style="width:130px"
            @update:value="onCallFilter"
          />
        </div>
        <n-data-table
          v-if="calls.length"
          :columns="cols"
          :data="calls"
          :bordered="false"
          size="small"
          :row-key="(r) => r.id"
        />
        <div v-else-if="callsLoading">
          <ContentLoading :rows="4" compact />
        </div>
        <div v-else class="empty-hint">
          <div class="empty-title">无匹配调用</div>
          <div class="empty-desc">调整筛选后刷新</div>
        </div>
        <div v-if="callsTotal > 0" class="pager-row">
          <span class="small muted">共 {{ callsTotal }} 条</span>
          <n-pagination
            v-model:page="callsPage"
            v-model:page-size="callsPageSize"
            :item-count="callsTotal"
            :page-sizes="[10, 20, 50]"
            show-size-picker
            size="small"
            @update:page="loadCalls"
            @update:page-size="onCallsPageSize"
          />
        </div>
      </div>
    </div>
    </template>
  </div>
</template>

<script setup>
import { computed, h, onMounted, reactive, ref, watch } from 'vue'
import { NButton } from 'naive-ui'
import { api, message, toastApiError } from '../api'
import PageSkeleton from '../components/PageSkeleton.vue'
import ContentLoading from '../components/ContentLoading.vue'
import UsageCharts from '../components/UsageCharts.vue'
import { longTextCellNode } from '../components/longTextCellNode.js'
import { blendYuanPer1M, pricierProvider } from '../llmPricing'
import {
  dateRangeShortcuts,
  debounce,
  monthRangeMs,
  rangeToParams,
  statusPillNode,
} from '../opsShared'

const HEAVY_STAGES = [
  'auto_fix',
  'island_fill',
  'defense_ppt',
  'match_recommend',
  'parse_spec',
  'thesis_absorb_drafts',
]
const LIGHT_STAGES = ['er_labels', 'module_labels', 'testcase_labels', 'qa_report']
const ALL_STAGES = [...HEAVY_STAGES, ...LIGHT_STAGES]

/** @type {Record<string, boolean | string>} 锁前快照，抬高预算后恢复 */
const lockPrefs = reactive({})
let applyingLock = false
let locksReady = false

function stagesForTier(tier) {
  if (tier === 'over') return ALL_STAGES
  if (tier === 'near') return HEAVY_STAGES
  return []
}

const ds = reactive({
  key_configured: false,
  key_masked: '',
  monthly_tokens_used: 0,
  monthly_tokens_pipeline: 0,
  monthly_tokens_support: 0,
  monthly_token_budget: 1000000,
  project_token_budget: 100000,
})
const gm = reactive({
  key_configured: false,
  key_masked: '',
})
const form = reactive({
  ds_base_url: '',
  ds_model: 'deepseek-flash',
  gm_base_url: 'https://generativelanguage.googleapis.com/v1beta/openai',
  gm_model: 'gemini-2.5-flash',
  thinking: true,
  match_recommend: true,
  parse_spec: true,
  island_fill: true,
  defense_ppt: true,
  er_labels: true,
  module_labels: true,
  testcase_labels: true,
  auto_fix: true,
  qa_report: false,
  thesis_absorb_drafts: true,
  project_token_budget: 100000,
  monthly_token_budget: 1000000,
  fix_rounds_max: 5,
  fill_unit_concurrency: 3,
  deepseek_enabled: true,
  gemini_enabled: false,
  preferred: 'deepseek',
})
const booted = ref(false)
const latencyDs = ref('')
const latencyGm = ref('')
const saving = ref(false)
const testingDs = ref(false)
const testingGm = ref(false)
const calls = ref([])
const projectUsages = ref([])
/** 库内全部项目全期 Token，供项目预算汇总（与下方看板分页无关） */
const projectLifetimeTokens = ref([])
const usageChart = reactive({ daily: [] })
const usageTab = ref('project')
const usageLoading = ref(false)
const supportLoading = ref(false)
const supportRange = ref(monthRangeMs())
const supportUsage = reactive({
  tokens: 0,
  calls: 0,
  by_stage: [],
  daily: [],
})
const callsLoading = ref(false)
const usageQ = ref('')
/** all | alive | deleted · 默认隐藏已删 */
const usagePresence = ref('alive')
const usagePresenceOptions = [
  { label: '在库', value: 'alive' },
  { label: '已删除', value: 'deleted' },
  { label: '全部', value: 'all' },
]
const usageRange = ref(monthRangeMs())
const usagePage = ref(1)
const usagePageSize = ref(10)
const usageTotal = ref(0)
/** @type {import('vue').Ref<{ columnKey: string, order: 'ascend' | 'descend' | false } | null>} */
const usageSorter = ref({ columnKey: 'tokens', order: 'descend' })
const callRange = ref(monthRangeMs())
const callsPage = ref(1)
const callsPageSize = ref(20)
const callsTotal = ref(0)
const callFilter = reactive({
  project_id: null,
  stage: null,
})
const balanceLoading = ref(false)
const balance = reactive({
  ok: false,
  message: '',
  is_available: null,
  balance_infos: [],
})
const preferredOptions = [
  { label: '优先 DeepSeek，失败再 Gemini', value: 'deepseek' },
  { label: '优先 Gemini，失败再 DeepSeek', value: 'gemini' },
]
const dsModelOptions = ref([
  { label: 'deepseek-flash · V4.1 Flash（日常 / 官方现行）', value: 'deepseek-flash' },
  { label: 'deepseek-v4-pro · 旧 Pro 名（官方正路由到 Flash）', value: 'deepseek-v4-pro' },
])
const gmModelOptions = [
  { label: 'gemini-2.5-flash · 日常 / 省钱', value: 'gemini-2.5-flash' },
  { label: 'gemini-2.5-pro · 难任务 / 质量', value: 'gemini-2.5-pro' },
  { label: 'gemini-2.0-flash · 兼容旧名', value: 'gemini-2.0-flash' },
]
const stageOptions = [
  {
    type: 'group',
    label: '系统支持',
    key: 'support',
    children: [
      { label: '上传分堆', value: 'upload_cluster' },
      { label: '样例开题', value: 'sample_proposal' },
    ],
  },
  {
    type: 'group',
    label: '项目流水线',
    key: 'pipeline',
    children: [
      { label: '匹配推荐', value: 'match_recommend' },
      { label: '摘要润色', value: 'parse_spec' },
      { label: '业务配置填充', value: 'island_fill' },
      { label: '答辩 PPT 填页', value: 'defense_ppt' },
      { label: 'E-R 中文补全', value: 'er_labels' },
      { label: '模块图命名', value: 'module_labels' },
      { label: '测试用例文案', value: 'testcase_labels' },
      { label: '用例说明润色', value: 'usecase_prose' },
      { label: '编译修复', value: 'auto_fix' },
      { label: '质量摘要', value: 'qa_report' },
      { label: '终稿吸收三栏', value: 'thesis_absorb_drafts' },
      { label: '论文图对账', value: 'thesis_diagram_audit' },
      { label: '配置写出', value: 'emit' },
    ],
  },
]
const stageLabelMap = Object.fromEntries(
  stageOptions.flatMap((g) => (g.children || []).map((o) => [o.value, o.label])),
)
/** unit:{id} 填岛拆解明细 → 中文（未知 id 仍带可读前缀，禁止裸英文） */
const UNIT_ID_ZH = {
  'island.roles': '填岛·岗位称呼',
  'island.seeds': '填岛·公告种子',
  'island.entities': '填岛·实体文案',
}
const UNIT_PREFIX_ZH = [
  ['island.labels.', '填岛·界面文案'],
  ['ppt.', '答辩 PPT'],
  ['island.', '填岛'],
  ['er.', 'E-R 中文'],
  ['module.', '模块图命名'],
  ['testcase.', '测试用例'],
]
function stageLabel(stage) {
  if (!stage) return '—'
  const exact = stageLabelMap[stage]
  if (exact) return exact
  const raw = String(stage)
  if (raw.startsWith('unit:')) {
    const id = raw.slice(5)
    if (UNIT_ID_ZH[id]) return UNIT_ID_ZH[id]
    for (const [prefix, label] of UNIT_PREFIX_ZH) {
      if (id.startsWith(prefix)) {
        const rest = id.slice(prefix.length)
        return rest ? `${label}·${rest}` : label
      }
    }
    return `填岛单元·${id}`
  }
  return raw
}

/** 调用明细展示：新旧英文/中文片段统一成可读中文 */
const DETAIL_WORD_LABELS = {
  'fallback structural only': '确定性结构闸（未调用大模型）',
  'qa llm failed': '质量摘要：大模型失败',
  '确定性结构闸（未调用大模型）': '确定性结构闸（未调用大模型）',
  'match recommend': '匹配推荐',
  'spec enrich': '摘要润色',
  'sample proposal': '样例开题',
  'upload cluster': '上传分堆',
  'no english gaps': '无需补全 · 无英文缺口',
  'compile ok / skip': '编译通过 / 已跳过',
  'compile failed': '编译失败',
  llm: '大模型',
  deterministic: '确定性',
  deterministic_recover: '确定性恢复',
  deterministic_only: '仅确定性',
  llm_fallback_deterministic: '大模型回退·确定性',
  clean: '无需补全',
  skip: '跳过',
  llm_failed: '大模型失败',
  llm_failed_keep_old: '大模型失败·保留旧值',
  gaps_only: '仅补缺口',
  branch_refine: '分支精炼',
  ok: '成功',
}
const DETAIL_KEY_LABELS = {
  in: '输入',
  out: '输出',
  think: '思考',
  filled: '已填',
  gaps: '缺口',
  remain: '剩余',
  rows: '行数',
  scope: '范围',
  latin_gaps: '拉丁缺口',
  slots: '写入',
  accept: '验收',
  输入: '输入',
  输出: '输出',
  思考: '思考',
  已填: '已填',
  缺口: '缺口',
  剩余: '剩余',
  行数: '行数',
  范围: '范围',
  拉丁缺口: '拉丁缺口',
}
function callDetailLabel(detail) {
  if (!detail) return '—'
  const raw = String(detail)
  if (DETAIL_WORD_LABELS[raw]) return DETAIL_WORD_LABELS[raw]
  // fixed after N round(s)
  const fixM = raw.match(/^fixed after (\d+) round\(s\)$/i)
  if (fixM) return `修复成功 · 共 ${fixM[1]} 轮`
  return raw
    .split(' · ')
    .map((part) => {
      const full = DETAIL_WORD_LABELS[part]
      if (full) return full
      const eq = part.indexOf('=')
      if (eq > 0) {
        const key = part.slice(0, eq)
        const val = part.slice(eq + 1)
        const keyZh = DETAIL_KEY_LABELS[key] || key
        const valZh = DETAIL_WORD_LABELS[val] || val
        return `${keyZh}=${valZh}`
      }
      if (part.includes(',') && !part.includes(' ')) {
        return part
          .split(',')
          .map((bit) => DETAIL_WORD_LABELS[bit] || bit)
          .join('、')
      }
      return part
    })
    .join(' · ')
}

const monthBudget = computed(() => form.monthly_token_budget || ds.monthly_token_budget || 1)
const monthUsed = computed(() => ds.monthly_tokens_used || 0)
const monthPct = computed(() =>
  Math.min(100, Math.round((monthUsed.value / monthBudget.value) * 100)),
)
const budgetTier = computed(() => {
  const ratio = monthUsed.value / monthBudget.value
  if (ratio >= 1) return 'over'
  if (ratio >= 0.9) return 'near'
  return 'normal'
})

/** 双开意图下当前应锁的更贵厂商 */
const lockedProvider = computed(() => {
  if (budgetTier.value === 'normal') return null
  const intendDs =
    'deepseek_enabled' in lockPrefs ? !!lockPrefs.deepseek_enabled : form.deepseek_enabled
  const intendGm =
    'gemini_enabled' in lockPrefs ? !!lockPrefs.gemini_enabled : form.gemini_enabled
  if (!(intendDs && intendGm)) return null
  return pricierProvider({ deepseekModel: form.ds_model, geminiModel: form.gm_model })
})

function stageLocked(key) {
  return stagesForTier(budgetTier.value).includes(key)
}

function providerLocked(name) {
  return lockedProvider.value === name
}

const budgetLockHint = computed(() => {
  if (budgetTier.value === 'over') {
    return '已超限 · 阶段开关已锁定，模型调用将跳过；调高月度预算可解锁'
  }
  if (budgetTier.value === 'near') {
    return '接近上限 · 已锁定高耗阶段；调高月度预算可解锁'
  }
  return ''
})

const stagePanelHint = computed(() => {
  if (budgetTier.value === 'over') return '已超限 · 全部阶段已锁定'
  if (budgetTier.value === 'near') return '接近上限 · 高耗阶段已锁定'
  return '关闭后仍可完成基线生成'
})

const providerLockHint = computed(() => {
  const p = lockedProvider.value
  if (!p) return ''
  const model = p === 'gemini' ? form.gm_model : form.ds_model
  const blend = blendYuanPer1M(model)
  const label = p === 'gemini' ? 'Gemini' : 'DeepSeek'
  const price =
    blend != null ? ` · 约 ${blend.toFixed(2)} 元/百万 Token` : ''
  return `预算紧张 · 已锁定更贵的 ${label}${price}`
})

function projectBudgetTier(used, budget) {
  const b = budget || 1
  const ratio = (used || 0) / b
  if (ratio >= 1) return 'over'
  if (ratio >= 0.9) return 'near'
  return 'normal'
}

const projectBudget = computed(() => form.project_token_budget || ds.project_token_budget || 1)

const projectBudgetStats = computed(() => {
  const budget = projectBudget.value
  let over = 0
  let near = 0
  for (const row of projectLifetimeTokens.value) {
    const tier = projectBudgetTier(row.tokens, budget)
    if (tier === 'over') over += 1
    else if (tier === 'near') near += 1
  }
  return { over, near, total: projectLifetimeTokens.value.length }
})

const projectBudgetHintWarn = computed(
  () => projectBudgetStats.value.over > 0 || projectBudgetStats.value.near > 0,
)

const projectBudgetHint = computed(() => {
  const { over, near, total } = projectBudgetStats.value
  if (!total) {
    return '库内暂无项目；单项目超限只拦该项目，不锁全局阶段开关'
  }
  if (over || near) {
    const parts = []
    if (over) parts.push(`${over} 个已超限`)
    if (near) parts.push(`${near} 个接近`)
    return `库内 ${total} 个项目：${parts.join('、')}（全期用量 · 相对录入中的项目预算）`
  }
  return `库内 ${total} 个项目均在项目预算内（全期用量）`
})

function applyBudgetLocks() {
  if (!locksReady || applyingLock) return
  applyingLock = true
  try {
    const tier = budgetTier.value
    const stageSet = new Set(stagesForTier(tier))

    for (const key of ALL_STAGES) {
      if (stageSet.has(key)) {
        if (!(key in lockPrefs)) lockPrefs[key] = !!form[key]
        form[key] = false
      } else if (key in lockPrefs) {
        form[key] = !!lockPrefs[key]
        delete lockPrefs[key]
      }
    }

    if (tier !== 'normal' && form.deepseek_enabled && form.gemini_enabled) {
      if (!('deepseek_enabled' in lockPrefs)) lockPrefs.deepseek_enabled = true
      if (!('gemini_enabled' in lockPrefs)) lockPrefs.gemini_enabled = true
      if (!('preferred' in lockPrefs)) lockPrefs.preferred = form.preferred
    }

    const intendDs =
      'deepseek_enabled' in lockPrefs ? !!lockPrefs.deepseek_enabled : form.deepseek_enabled
    const intendGm =
      'gemini_enabled' in lockPrefs ? !!lockPrefs.gemini_enabled : form.gemini_enabled
    let pricier = null
    if (tier !== 'normal' && intendDs && intendGm) {
      pricier = pricierProvider({ deepseekModel: form.ds_model, geminiModel: form.gm_model })
    }

    for (const name of ['deepseek', 'gemini']) {
      const key = `${name}_enabled`
      if (pricier === name) {
        if (!(key in lockPrefs)) lockPrefs[key] = !!form[key]
        form[key] = false
        if (form.preferred === name) {
          form.preferred = name === 'gemini' ? 'deepseek' : 'gemini'
        }
      } else if (tier === 'normal' && key in lockPrefs) {
        form[key] = !!lockPrefs[key]
        delete lockPrefs[key]
      } else if (pricier && pricier !== name && key in lockPrefs) {
        form[key] = !!lockPrefs[key]
      }
    }

    if (tier === 'normal' && 'preferred' in lockPrefs) {
      form.preferred = String(lockPrefs.preferred)
      delete lockPrefs.preferred
    }
  } finally {
    applyingLock = false
  }
}

watch(
  () => [
    budgetTier.value,
    form.ds_model,
    form.gm_model,
    form.monthly_token_budget,
    ds.monthly_tokens_used,
  ],
  () => applyBudgetLocks(),
)

function clampProjectBudget() {
  const monthly = form.monthly_token_budget
  if (monthly == null || form.project_token_budget == null) return
  if (form.project_token_budget > monthly) {
    form.project_token_budget = monthly
  }
}

watch(() => form.monthly_token_budget, () => clampProjectBudget())

const modeHint = computed(() => {
  const onDs = form.deepseek_enabled
  const onGm = form.gemini_enabled
  if (onDs && onGm) {
    const first = form.preferred === 'gemini' ? 'Gemini' : 'DeepSeek'
    const second = form.preferred === 'gemini' ? 'DeepSeek' : 'Gemini'
    return `双开接力：每次调用先打 ${first}；失败或 JSON 不可用时自动换 ${second}，共同服务工厂。`
  }
  if (onDs && !onGm) return '仅 DeepSeek：全部 LLM 阶段只走 DeepSeek；失败则该阶段回退确定性逻辑。'
  if (!onDs && onGm) return '仅 Gemini：全部 LLM 阶段只走 Gemini；失败则该阶段回退确定性逻辑。'
  return '两家都关：不调大模型，生成仍可完成（业务岛走确定性填充）。'
})
function usageSortOrder(key) {
  const s = usageSorter.value
  if (!s || s.columnKey !== key || !s.order) return false
  return s.order
}

const usageCols = computed(() => [
  {
    title: '项目',
    key: 'project_id',
    ellipsis: { tooltip: true },
    render: (r) =>
      h('div', { style: 'display:inline-flex;align-items:center;gap:8px;min-width:0' }, [
        h(
          NButton,
          {
            text: true,
            type: 'primary',
            size: 'small',
            title: r.title || undefined,
            onClick: (e) => {
              e.stopPropagation()
              filterCallsByProject(r.project_id)
            },
          },
          { default: () => r.project_id },
        ),
        r.deleted ? statusPillNode('已删除', 'pill-amber') : null,
      ]),
  },
  {
    title: 'Tokens',
    key: 'tokens',
    width: 100,
    sorter: true,
    sortOrder: usageSortOrder('tokens'),
    render: (r) => h('span', { class: 'mono' }, String(r.tokens)),
  },
  {
    title: '次数',
    key: 'calls',
    width: 70,
    sorter: true,
    sortOrder: usageSortOrder('calls'),
  },
  {
    title: '占项目预算',
    key: 'pct',
    width: 150,
    sorter: true,
    sortOrder: usageSortOrder('pct'),
    render: (r) => {
      const budget = form.project_token_budget || ds.project_token_budget || 1
      const pct = Math.min(100, Math.round((r.tokens / budget) * 100))
      const tier = projectBudgetTier(r.tokens, budget)
      const label = tier === 'over' ? ' · 已超限' : tier === 'near' ? ' · 接近' : ''
      return h(
        'span',
        { class: tier === 'normal' ? 'mono' : 'warn mono' },
        `${pct}%${label}`,
      )
    },
  },
  {
    title: '最近',
    key: 'last_at',
    width: 160,
    sorter: true,
    sortOrder: usageSortOrder('last_at'),
    render: (r) => (r.last_at ? new Date(r.last_at).toLocaleString() : '—'),
  },
])
const cols = [
  { title: '时间', key: 'created_at', width: 160, render: (r) => (r.created_at ? new Date(r.created_at).toLocaleString() : '—') },
  { title: '项目', key: 'project_id', ellipsis: { tooltip: true } },
  { title: '阶段', key: 'stage', width: 110, render: (r) => stageLabel(r.stage) },
  { title: 'Tokens', key: 'tokens', width: 90, render: (r) => h('span', { class: 'mono' }, String(r.tokens)) },
  {
    title: '结果',
    key: 'ok',
    width: 70,
    render: (r) => statusPillNode(r.ok ? '成功' : '失败', r.ok ? 'pill-green' : 'pill-red'),
  },
  {
    title: '明细',
    key: 'detail',
    render: (r) =>
      longTextCellNode(callDetailLabel(r.detail), {
        title: `调用明细 · ${stageLabel(r.stage)}`,
        empty: '—',
      }),
  },
]

function usageRowProps(row) {
  return {
    style: 'cursor:pointer',
    onClick: () => filterCallsByProject(row.project_id),
  }
}

const supportCols = [
  {
    title: '阶段',
    key: 'stage',
    render: (r) =>
      h(
        NButton,
        {
          text: true,
          type: 'primary',
          size: 'small',
          onClick: (e) => {
            e.stopPropagation()
            filterCallsByStage(r.stage)
          },
        },
        { default: () => stageLabel(r.stage) },
      ),
  },
  {
    title: 'Tokens',
    key: 'tokens',
    width: 100,
    render: (r) => h('span', { class: 'mono' }, String(r.tokens)),
  },
  { title: '次数', key: 'calls', width: 70 },
  {
    title: '最近',
    key: 'last_at',
    width: 160,
    render: (r) => (r.last_at ? new Date(r.last_at).toLocaleString() : '—'),
  },
]

function supportRowProps(row) {
  return {
    style: 'cursor:pointer',
    onClick: () => filterCallsByStage(row.stage),
  }
}

function filterCallsByProject(pid) {
  callFilter.project_id = pid
  callFilter.stage = null
  callRange.value = usageRange.value ? [...usageRange.value] : null
  callsPage.value = 1
  loadCalls()
}

function filterCallsByStage(stage) {
  callFilter.stage = stage || null
  callFilter.project_id = null
  callRange.value = supportRange.value ? [...supportRange.value] : null
  callsPage.value = 1
  loadCalls()
}

async function loadBalance() {
  balanceLoading.value = true
  try {
    const res = await api.deepseekBalance()
    Object.assign(balance, {
      ok: !!res.ok,
      message: res.message || '',
      is_available: res.is_available,
      balance_infos: res.balance_infos || [],
    })
    if (!res.ok) message.warning(res.message || '余额查询失败')
  } finally {
    balanceLoading.value = false
  }
}

function migrateModel(m) {
  const aliases = {
    'deepseek-chat': 'deepseek-flash',
    'deepseek-reasoner': 'deepseek-flash',
    'deepseek-v4-flash': 'deepseek-flash',
    'deepseek-v4-flash-vision-exp': 'deepseek-flash',
    'deepseek-v4.1-flash': 'deepseek-flash',
  }
  if (!m) return 'deepseek-flash'
  return aliases[m] || m
}

async function loadProjectLifetimeTokens() {
  try {
    const res = await api.llmProjectTokens()
    projectLifetimeTokens.value = res?.items || []
  } catch {
    projectLifetimeTokens.value = []
  }
}

async function loadUsageChart(rangeParams) {
  try {
    const chart = await api.llmUsageChart({
      q: usageQ.value || undefined,
      presence: usagePresence.value || undefined,
      ...rangeParams,
    })
    usageChart.daily = chart?.daily || []
  } catch {
    usageChart.daily = []
  }
}

async function loadSupportUsage() {
  supportLoading.value = true
  try {
    const res = await api.llmUsageSupport(rangeToParams(supportRange.value))
    supportUsage.tokens = res?.tokens || 0
    supportUsage.calls = res?.calls || 0
    supportUsage.by_stage = res?.by_stage || []
    supportUsage.daily = res?.daily || []
  } catch {
    supportUsage.tokens = 0
    supportUsage.calls = 0
    supportUsage.by_stage = []
    supportUsage.daily = []
  } finally {
    supportLoading.value = false
  }
}

async function loadUsage() {
  usageLoading.value = true
  try {
    const s = usageSorter.value
    const rangeParams = rangeToParams(usageRange.value)
    const params = {
      q: usageQ.value || undefined,
      presence: usagePresence.value || undefined,
      page: usagePage.value,
      page_size: usagePageSize.value,
      ...rangeParams,
    }
    if (s?.columnKey && s.order) {
      params.sort_by = s.columnKey
      params.sort_order = s.order === 'ascend' ? 'asc' : 'desc'
    }
    const [res] = await Promise.all([
      api.llmUsage(params),
      loadUsageChart(rangeParams),
      loadProjectLifetimeTokens(),
    ])
    projectUsages.value = res?.items || []
    usageTotal.value = res?.total || 0
  } finally {
    usageLoading.value = false
  }
}

function refreshUsageTab() {
  if (usageTab.value === 'support') loadSupportUsage()
  else loadUsage()
}

function onUsageSorter(sorter) {
  // remote：单列排序；取消时回退 tokens 降序
  const next = Array.isArray(sorter) ? sorter[0] : sorter
  if (next?.columnKey && next.order) {
    usageSorter.value = { columnKey: next.columnKey, order: next.order }
  } else {
    usageSorter.value = { columnKey: 'tokens', order: 'descend' }
  }
  usagePage.value = 1
  loadUsage()
}

async function loadCalls() {
  callsLoading.value = true
  try {
    const params = {
      page: callsPage.value,
      page_size: callsPageSize.value,
      ...rangeToParams(callRange.value),
    }
    if (callFilter.project_id) params.project_id = callFilter.project_id
    if (callFilter.stage) params.stage = callFilter.stage
    const res = await api.llmCalls(params)
    if (Array.isArray(res)) {
      calls.value = res
      callsTotal.value = res.length
    } else {
      calls.value = res.items || []
      callsTotal.value = res.total || 0
    }
  } finally {
    callsLoading.value = false
  }
}

const onUsageSearch = debounce(() => {
  usagePage.value = 1
  loadUsage()
}, 300)

function onUsageRange() {
  usagePage.value = 1
  loadUsage()
}

function onUsagePresence() {
  usagePage.value = 1
  loadUsage()
}

function onSupportRange() {
  loadSupportUsage()
}

function onCallFilter() {
  callsPage.value = 1
  loadCalls()
}

function onUsagePageSize() {
  usagePage.value = 1
  loadUsage()
}

function onCallsPageSize() {
  callsPage.value = 1
  loadCalls()
}

async function load() {
  try {
    const [dsRes, gmRes] = await Promise.all([api.deepseek(), api.gemini()])
    Object.assign(ds, {
      key_configured: dsRes.key_configured,
      key_masked: dsRes.key_masked,
      monthly_tokens_used: dsRes.monthly_tokens_used,
      monthly_tokens_pipeline: dsRes.monthly_tokens_pipeline || 0,
      monthly_tokens_support: dsRes.monthly_tokens_support || 0,
      monthly_token_budget: dsRes.monthly_token_budget,
      project_token_budget: dsRes.project_token_budget,
    })
    Object.assign(gm, {
      key_configured: gmRes.key_configured,
      key_masked: gmRes.key_masked,
    })
    form.ds_base_url = dsRes.base_url
    form.ds_model = migrateModel(dsRes.model)
    if (Array.isArray(dsRes.model_options) && dsRes.model_options.length) {
      dsModelOptions.value = dsRes.model_options.map((o) => ({
        label: o.label || o.id,
        value: o.id,
      }))
    }
    form.thinking = dsRes.thinking
    form.gm_base_url = gmRes.base_url
    form.gm_model = gmRes.model || 'gemini-2.5-flash'
    form.match_recommend = dsRes.match_recommend !== false
    form.parse_spec = dsRes.parse_spec
    form.island_fill = dsRes.island_fill
    form.defense_ppt = dsRes.defense_ppt !== false
    form.er_labels = dsRes.er_labels !== false
    form.module_labels = dsRes.module_labels !== false
    form.testcase_labels = dsRes.testcase_labels !== false
    form.auto_fix = dsRes.auto_fix
    form.qa_report = dsRes.qa_report
    form.thesis_absorb_drafts = dsRes.thesis_absorb_drafts !== false
    form.project_token_budget = dsRes.project_token_budget
    form.monthly_token_budget = dsRes.monthly_token_budget
    clampProjectBudget()
    form.fix_rounds_max = dsRes.fix_rounds_max
    form.fill_unit_concurrency = dsRes.fill_unit_concurrency ?? 3
    form.deepseek_enabled = !!dsRes.deepseek_enabled
    form.gemini_enabled = !!dsRes.gemini_enabled
    form.preferred = dsRes.preferred || 'deepseek'
    locksReady = true
    applyBudgetLocks()
    await Promise.all([
      loadUsage(),
      loadSupportUsage(),
      loadCalls(),
      loadBalance(),
      loadProjectLifetimeTokens(),
    ])
  } catch (e) {
    toastApiError(e, '读取大模型配置失败（请确认已重启后端）')
  } finally {
    booted.value = true
  }
}

async function save() {
  if (saving.value) return
  clampProjectBudget()
  saving.value = true
  try {
    const [dsRes] = await Promise.all([
      api.saveDeepseek({
        base_url: form.ds_base_url,
        model: form.ds_model,
        thinking: form.thinking,
        match_recommend: form.match_recommend,
        parse_spec: form.parse_spec,
        island_fill: form.island_fill,
        defense_ppt: form.defense_ppt,
        er_labels: form.er_labels,
        module_labels: form.module_labels,
        testcase_labels: form.testcase_labels,
        auto_fix: form.auto_fix,
        qa_report: form.qa_report,
        thesis_absorb_drafts: form.thesis_absorb_drafts,
        project_token_budget: form.project_token_budget,
        monthly_token_budget: form.monthly_token_budget,
        fix_rounds_max: form.fix_rounds_max,
        fill_unit_concurrency: form.fill_unit_concurrency,
        deepseek_enabled: form.deepseek_enabled,
        gemini_enabled: form.gemini_enabled,
        preferred: form.preferred,
      }),
      api.saveGemini({
        base_url: form.gm_base_url,
        model: form.gm_model,
        match_recommend: form.match_recommend,
        parse_spec: form.parse_spec,
        island_fill: form.island_fill,
        defense_ppt: form.defense_ppt,
        er_labels: form.er_labels,
        module_labels: form.module_labels,
        testcase_labels: form.testcase_labels,
        auto_fix: form.auto_fix,
        qa_report: form.qa_report,
        thesis_absorb_drafts: form.thesis_absorb_drafts,
        project_token_budget: form.project_token_budget,
        monthly_token_budget: form.monthly_token_budget,
        fix_rounds_max: form.fix_rounds_max,
        fill_unit_concurrency: form.fill_unit_concurrency,
        deepseek_enabled: form.deepseek_enabled,
        gemini_enabled: form.gemini_enabled,
        preferred: form.preferred,
      }),
    ])
    Object.assign(ds, {
      key_configured: dsRes.key_configured,
      key_masked: dsRes.key_masked,
      monthly_tokens_used: dsRes.monthly_tokens_used,
      monthly_tokens_pipeline: dsRes.monthly_tokens_pipeline || 0,
      monthly_tokens_support: dsRes.monthly_tokens_support || 0,
      monthly_token_budget: dsRes.monthly_token_budget,
      project_token_budget: dsRes.project_token_budget,
    })
    form.deepseek_enabled = !!dsRes.deepseek_enabled
    form.gemini_enabled = !!dsRes.gemini_enabled
    form.preferred = dsRes.preferred || form.preferred
    applyBudgetLocks()
    message.success('已保存（Key 仍只读环境变量）')
  } finally {
    saving.value = false
  }
}

async function testDs() {
  if (testingDs.value) return
  testingDs.value = true
  latencyDs.value = '测试中…'
  try {
    const res = await api.testDeepseek()
    latencyDs.value = res.message
    if (res.ok) message.success(res.message)
    else message.error(res.message)
  } finally {
    testingDs.value = false
  }
}

async function testGm() {
  if (testingGm.value) return
  testingGm.value = true
  latencyGm.value = '测试中…'
  try {
    const res = await api.testGemini()
    latencyGm.value = res.message
    if (res.ok) message.success(res.message)
    else message.error(res.message)
  } finally {
    testingGm.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.balance-box {
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--bg-soft);
  border: 1px solid var(--line-soft);
}
.balance-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.balance-row + .balance-row { margin-top: 8px; }
.pager-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 12px;
  padding-top: 4px;
}
</style>
