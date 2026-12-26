<template>
  <div>
    <div class="file-row">
      <span>源材料：<strong>{{ p.source_filename }}</strong> · {{ formatSize(p.source_size) }}</span>
      <n-button text size="small" @click="$router.push('/projects')">另建项目</n-button>
    </div>
    <div class="banner success">
      <h4>{{ alreadyBaked ? '工程已生成' : '推荐匹配已给出' }}</h4>
      <p class="small muted">
        {{ alreadyBaked
          ? '改骨架 / 领域 / 持久层需解锁；视觉选项在「一键生成」。'
          : '确认后到「一键生成」；改骨架 / 领域 / 持久层需解锁。' }}
      </p>
    </div>
    <div v-if="preBakeRisks.length" class="banner warn">
      <h4>生成前风险</h4>
      <ul class="warn-list">
        <li v-for="(line, i) in preBakeRisks" :key="i">{{ line }}</li>
      </ul>
    </div>
    <div v-if="matchWarnings.length && !alreadyBaked" class="banner warn">
      <h4>匹配说明</h4>
      <ul class="warn-list">
        <li v-for="(w, i) in matchWarnings" :key="i">{{ warningText(w) }}</li>
      </ul>
    </div>
    <n-collapse
      v-if="matchWarnings.length && alreadyBaked"
      class="match-notes-fold mt-12"
      :default-expanded-names="[]"
    >
      <n-collapse-item title="匹配说明（已生成 · 排障时展开）" name="warn">
        <ul class="warn-list" style="margin:0">
          <li v-for="(w, i) in matchWarnings" :key="i">{{ warningText(w) }}</li>
        </ul>
      </n-collapse-item>
    </n-collapse>
    <!-- 依据弱：仍置顶；一般说明折进「说明」免挡确认 -->
    <n-alert
      v-if="materialWeakHint"
      class="material-weak-tip"
      type="warning"
      :bordered="false"
      title="开题依据弱 · 核清后确认"
      style="margin:12px 0"
    >
      <p class="small" style="margin:0 0 6px">
        出现「依据弱 / 主路径必勾」表示对主路径把握不足：请对照题名与正文核清领域与入口，不得以材料不足为由交差。
      </p>
      <ul class="warn-list" style="margin:0">
        <li>勾选「主路径已核对」表示已确认理解正确，而非为偏差预留退路。</li>
        <li>禁止改开题迁就工厂；禁止以「材料薄」为错包开脱。</li>
        <li>
          <router-link to="/help#help-card-开题笼统时仍要写对">帮助 · 开题笼统时仍要写对</router-link>
        </li>
      </ul>
    </n-alert>
    <n-collapse
      v-else
      class="match-notes-fold"
      style="margin:12px 0"
      :default-expanded-names="[]"
    >
      <n-collapse-item title="说明：开题笼统时仍要写对" name="tip">
        <p class="small" style="margin:0 0 6px">
          功能行即使偏于笼统，已确认的开题仍是合同依据；出包不符默认属于匹配或理解问题。
        </p>
        <p class="small muted" style="margin:0">
          详见
          <router-link to="/help#help-card-开题笼统时仍要写对">帮助 · 开题笼统时仍要写对</router-link>
        </p>
      </n-collapse-item>
    </n-collapse>
    <div class="grid-2 stage-grid">
      <div class="panel panel-quiet">
        <div class="panel-hd">
          <h3>推荐匹配</h3>
          <span class="pill" :class="matchPillClass">{{ matchPillText }}</span>
        </div>
        <div class="panel-bd">
          <div
            style="border:1px solid rgba(128,128,128,.25);border-left-width:3px;border-left-style:solid;border-radius:8px;padding:10px 12px;margin-bottom:12px"
            :style="{ borderLeftColor: matchVerdict.color }"
          >
            <div style="font-weight:600;font-size:13px">{{ matchVerdict.title }}</div>
            <div class="small muted" style="margin-top:4px">{{ matchVerdict.why }}</div>
            <div class="small" style="margin-top:6px">{{ matchVerdict.action }}</div>
            <div v-if="deviant" class="small muted" style="margin-top:4px">
              注：当前出包已偏离该推荐，判定只针对推荐本身。
            </div>
          </div>
          <div class="rec-box">
            <div class="rec-title">
             系统推荐
              <span v-if="matchMeta.source" class="rec-src">· {{ matchSourceLabel }}</span>
            </div>
            <div class="rec-main">{{ p.recommended_arch }} × {{ p.recommended_domain }}</div>
            <div v-if="matchFallback.active" class="rec-sub" style="color:var(--amber)">
              匹配降级 · {{ matchFallback.reason }}
            </div>
            <div class="rec-sub" v-if="recommendedArchesText">
              能力路径并集：{{ recommendedArchesText }}
            </div>
            <div class="rec-sub generic-tip" v-if="genericShellTip">
              {{ genericShellTip }}
            </div>
            <div class="rec-sub" v-if="archDomainDeviant">
              当前出包：{{ form.archetype }} × {{ form.domain }}
            </div>
            <div class="rec-sub">
              推荐持久层：{{ persistenceLabel(p.recommended_persistence || 'jdbc') }}
              <span v-if="persistenceDeviant"> · 当前出包：{{ persistenceLabel(form.persistence) }}</span>
            </div>
            <div class="rec-sub">
              推荐鉴权：{{ securityLabel(p.recommended_spring_security) }}
              <span v-if="securityDeviant"> · 当前出包：{{ securityLabel(form.springSecurity) }}</span>
            </div>
            <div class="rec-sub">
              推荐 AI 助手：{{ aiAssistantLabel(p.recommended_ai_assistant) }}
              <span v-if="aiAssistantDeviant"> · 当前出包：{{ aiAssistantLabel(form.aiAssistant) }}</span>
            </div>
            <div class="rec-sub" v-if="matchPath.recommended_scene_label || matchPath.scene_label">
              推荐身份：{{ matchPath.recommended_scene_label || '—' }}
              <span v-if="pathSceneDeviant"> · 当前出包：{{ matchPath.scene_label }}</span>
            </div>
            <div class="rec-sub" v-if="matchPath.entry_options?.length">
              推荐入口：{{ matchPath.recommended_entry_label || '—' }}
              <span v-if="pathEntryDeviant"> · 当前出包：{{ matchPath.entry_label }}</span>
              <span v-if="matchPath.entry_weak && !pathEntryDeviant" class="path-weak"> · 依据弱，请人工核</span>
            </div>
            <div class="rec-sub" v-if="matchMeta.rationale">理由：{{ matchMeta.rationale }}</div>
            <div class="rec-sub" v-if="narrativeDualText">
              拟选叙事对照：{{ narrativeDualText }}
            </div>
            <div class="rec-sub" v-if="matchAltsText">备选：{{ matchAltsText }}</div>
            <div class="rec-sub" v-if="matchEvidence.domainHits.length">
              <b>领域佐证</b> · {{ matchEvidence.domainHits.join(' / ') }}
            </div>
            <div class="rec-sub" v-if="matchEvidence.archHits.length">
              <b>形态佐证</b> · {{ matchEvidence.archHits.join(' / ') }}
              <span class="muted">（仅{{ matchEvidence.archLabel || '流程形态' }}，不代表业务领域）</span>
            </div>
            <div class="rec-sub" v-if="matchEvidence.foreignHits.length" style="color:#6ea8fe">
              <b>他域佐证</b> · {{ matchEvidence.foreignHits.join(' / ') }}
              <span class="muted">
                （属{{ matchEvidence.foreignDomains[0]?.label || '其他域' }}
                {{ matchEvidence.foreignDomains[0]?.domain }}，非本单推荐域）
              </span>
            </div>
            <div class="rec-sub" v-if="matchEvidence.otherHits.length">
              <b>未计入</b> · {{ matchEvidence.otherHits.join(' / ') }}
            </div>
            <div
              class="rec-sub"
              v-if="matchEvidence.shellOnly"
              style="color:#c2410c"
            >
              <b>领域佐证缺失</b> · 当前判定仅由流程形态支撑，建议核对领域后再确认。
            </div>
            <div
              class="rec-sub"
              v-if="matchEvidence.sameDomainOnly"
              style="color:#c2410c"
            >
              <b>备选未跨领域验证</b> · {{ matchEvidence.altCount }} 个候选同属一个领域，差异仅在流程形态。
            </div>
            <div class="rec-sub" v-if="!matchEvidence.known && keywordHits.length">
              命中：{{ keywordHits.join(' / ') }}
            </div>
            <div class="rec-sub" v-if="p.spec?.out_of_mvp?.length">本期不做：{{ p.spec.out_of_mvp.join('、') }}</div>
            <div v-if="addonSuggestions.length" class="addon-suggest-card">
              <div class="addon-suggest-hd">开关建议</div>
              <div
                v-for="sug in addonSuggestions"
                :key="sug.addon_id"
                class="addon-suggest-row"
              >
                <div class="addon-suggest-title">
                  <strong>{{ sug.addon_label || sug.addon_id }}</strong>
                  <span class="pill" :class="sug.recommended ? 'pill-teal' : 'pill-muted'">
                    {{ sug.recommended ? '建议开启' : '仅记录命中' }}
                  </span>
                </div>
                <p v-if="sug.summary_zh" class="small muted" style="margin:4px 0 0">{{ sug.summary_zh }}</p>
                <ul v-if="sug.evidences?.length" class="addon-suggest-ev">
                  <li v-for="(ev, i) in sug.evidences" :key="i">{{ ev }}</li>
                </ul>
              </div>
              <p class="small muted" style="margin:8px 0 0">
                建议不自动落库；请在下方解锁后确认鉴权 / AI 助手等开关。
              </p>
            </div>
          </div>
          <div class="lock-row">
            <span class="small muted">{{ unlocked ? '骨架 / 领域 / 身份入口 / 持久层 / 鉴权 / AI助手可调整' : '骨架 / 领域 / 身份入口 / 持久层 / 鉴权 / AI助手已锁定' }}</span>
            <div class="row">
              <n-button
                size="small"
                :loading="matchBusy"
                :title="unlocked ? '锁定当前匹配项；偏离推荐时可能无法锁定' : '解锁后可改匹配项；改完须再确认'"
                @click="toggleUnlock"
              >{{ unlocked ? '重新锁定' : '解锁调整' }}</n-button>
              <n-button
                v-if="unlocked || deviant"
                text
                size="small"
                :loading="matchBusy"
                title="丢掉手改，回到扫描推荐并重新锁定"
                @click="resetMatch"
              >恢复推荐</n-button>
            </div>
          </div>
          <div class="grid-2">
            <div class="field" :class="{ locked: !unlocked }">
              <n-form-item label="骨架">
                <n-select v-model:value="form.archetype" :options="archOptions" :disabled="!unlocked || matchBusy" :loading="matchBusy" @update:value="onArchDomChange" />
              </n-form-item>
            </div>
            <div class="field" :class="{ locked: !unlocked }">
              <n-form-item label="领域">
                <n-cascader
                  v-model:value="form.domain"
                  :options="domCascaderOptions"
                  check-strategy="child"
                  :show-path="true"
                  filterable
                  :disabled="!unlocked || matchBusy"
                  @update:value="onArchDomChange"
                />
              </n-form-item>
            </div>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <div class="field" :class="{ locked: !unlocked }">
              <n-form-item label="身份场景">
                <n-select
                  v-model:value="form.scene"
                  :options="sceneOptions"
                  :disabled="!unlocked || matchBusy"
                  :loading="matchBusy"
                  @update:value="onPathChange"
                />
              </n-form-item>
            </div>
            <div class="field" :class="{ locked: !unlocked }" v-if="entryOptions.length">
              <n-form-item label="主路径入口">
                <n-select
                  v-model:value="form.entry"
                  :options="entryOptions"
                  :disabled="!unlocked || matchBusy"
                  :loading="matchBusy"
                  @update:value="onPathChange"
                />
              </n-form-item>
            </div>
          </div>
          <div class="confidence">
            <span class="small muted">匹配依据</span>
            <div
              v-if="evidenceTotal"
              class="bar"
              style="display:flex;overflow:hidden"
            >
              <i :style="{ width: evidencePct.domain + '%', background: 'var(--green)' }" />
              <i :style="{ width: evidencePct.arch + '%', background: 'var(--amber)' }" />
              <i :style="{ width: evidencePct.foreign + '%', background: '#6ea8fe' }" />
              <i :style="{ width: evidencePct.other + '%', background: 'rgba(150,150,150,.35)' }" />
            </div>
            <div v-else class="bar">
              <i :style="{ width: displayConf * 100 + '%', background: displayConf >= 0.75 ? 'var(--green)' : 'var(--amber)' }" />
            </div>
            <strong v-if="evidenceTotal">
              <span v-if="evidenceLeadTag" class="small muted" style="margin-right:3px">{{ evidenceLeadTag }}</span>{{ evidenceLead }}<span class="small muted">/{{ evidenceTotal }}</span>
            </strong>
            <strong v-else>{{ displayConf.toFixed(2) }}</strong>
          </div>
          <p
            class="small muted"
            style="margin:6px 0 0;display:flex;gap:12px;flex-wrap:wrap;align-items:center"
          >
            <span>
              <i style="display:inline-block;width:7px;height:7px;border-radius:2px;background:var(--green);margin-right:5px" />领域 {{ matchEvidence.domainHits.length }}
            </span>
            <span>
              <i style="display:inline-block;width:7px;height:7px;border-radius:2px;background:var(--amber);margin-right:5px" />形态 {{ matchEvidence.archHits.length }}
            </span>
            <span v-if="matchEvidence.foreignHits.length">
              <i style="display:inline-block;width:7px;height:7px;border-radius:2px;background:#6ea8fe;margin-right:5px" />他域 {{ matchEvidence.foreignHits.length }}
            </span>
            <span>
              <i style="display:inline-block;width:7px;height:7px;border-radius:2px;background:rgba(150,150,150,.5);margin-right:5px" />未计入 {{ matchEvidence.otherHits.length }}
            </span>
          </p>
          <p class="small muted" style="margin:2px 0 0">
            模型自报 {{ (p.confidence || 0).toFixed(2) }} · 未校准，不作判定依据
          </p>
          <p v-if="deviant" class="small muted" style="margin:4px 0 0">
            当前选择已偏离推荐。
          </p>
          <n-collapse class="match-advanced mt-12" :default-expanded-names="[]">
            <n-collapse-item title="高级：技术栈与能力开关" name="stack">
              <p class="small muted" style="margin:0 0 10px">
                默认跟推荐。持久层 / 鉴权 / AI 解锁后可改；视觉在「生成」页。
              </p>
              <div class="field" :class="{ locked: !unlocked }">
                <n-form-item label="持久层">
                  <n-select
                    v-model:value="form.persistence"
                    :options="persistenceOptions"
                    :disabled="!unlocked || matchBusy"
                    :loading="matchBusy"
                    @update:value="onArchDomChange"
                  />
                </n-form-item>
              </div>
              <div class="field" :class="{ locked: !unlocked }" style="margin-top:10px">
                <n-form-item label="Spring Security">
                  <n-select
                    v-model:value="form.springSecurity"
                    :options="securityOptions"
                    :disabled="!unlocked || matchBusy"
                    :loading="matchBusy"
                    @update:value="onArchDomChange"
                  />
                </n-form-item>
              </div>
              <div class="field" :class="{ locked: !unlocked }" style="margin-top:10px">
                <n-form-item label="AI 助手">
                  <n-select
                    v-model:value="form.aiAssistant"
                    :options="aiAssistantOptions"
                    :disabled="!unlocked || matchBusy"
                    :loading="matchBusy"
                    @update:value="onArchDomChange"
                  />
                </n-form-item>
              </div>
            </n-collapse-item>
          </n-collapse>
          <div
            class="override-banner"
            :class="{
              show: unlocked || deviant || matchPath.needs_path_ack || needsDomainAck,
              danger: deviant || matchPath.needs_path_ack || needsDomainAck,
            }"
          >
            <template v-if="matchPath.needs_path_ack">
              开题未写清用法 · 解锁选入口，或勾选「主路径已核对」。
            </template>
            <template v-else-if="matchEvidence.downgradeKind === 'dual_path'">
              规则已改用通用壳。请看说明再确认；只做一条请解锁改域。
            </template>
            <template v-else-if="needsDomainAck">
              置信度偏低或通用壳 · 核清领域后勾选「已人工核域」。
            </template>
            <template v-else-if="deviant">
              已偏离推荐 · 确认后再生成。
            </template>
            <template v-else>
              可调骨架 / 领域 / 入口 / 持久层 / 鉴权 / AI；无把握则恢复推荐。
            </template>
          </div>
        </div>
      </div>
      <div class="panel panel-quiet">
        <div class="panel-hd">
          <h3>开题摘要</h3>
          <div class="row" style="margin:0;gap:6px">
            <CopyIconButton :text="specText" tip="复制配置" />
            <n-button text size="small" @click="showSpec = true">查看全文配置</n-button>
          </div>
        </div>
        <div class="panel-bd">
          <div class="parse-title">{{ proposal.title || p.title }}</div>
          <p v-if="proposal.background" class="parse-bg small">{{ proposal.background }}</p>
          <div v-if="keywordHits.length" class="parse-hits" style="margin-top:8px">
            <span v-for="h in keywordHits" :key="h" class="hit-chip">{{ h }}</span>
          </div>
          <n-collapse class="match-advanced mt-12" :default-expanded-names="[]">
            <n-collapse-item title="高级：功能点 / 生成配置明细" name="parse">
              <div class="parse-panel">
                <div class="parse-block">
                  <div v-if="proposal.feature_lines?.length" class="parse-sec">
                    <div class="parse-sec-hd">开题功能点</div>
                    <ol class="parse-list">
                      <li v-for="(line, i) in proposal.feature_lines" :key="i">{{ line }}</li>
                    </ol>
                  </div>
                  <div v-if="proposal.out_scope_lines?.length" class="parse-sec">
                    <div class="parse-sec-hd">开题写明不在本期</div>
                    <ul class="parse-list plain">
                      <li v-for="(line, i) in proposal.out_scope_lines" :key="i">{{ line }}</li>
                    </ul>
                  </div>
                  <details v-if="proposal.excerpt" class="parse-excerpt">
                    <summary>原文摘录 · {{ proposal.char_count || proposal.excerpt.length }} 字</summary>
                    <pre>{{ proposal.excerpt }}</pre>
                  </details>
                  <p v-if="!proposal.excerpt && !proposal.feature_lines?.length" class="small muted">暂无开题正文摘要</p>
                </div>
                <div class="parse-block">
                  <div class="parse-label">生成配置</div>
                  <dl class="spec-dl">
                    <div><dt>角色</dt><dd>{{ roleSpecText }}</dd></div>
                    <div><dt>实体</dt><dd>{{ (p.spec?.entities || []).join('、') || '—' }}</dd></div>
                    <div><dt>主流程</dt><dd>{{ (p.spec?.flows || []).join('；') || '—' }}</dd></div>
                    <div><dt>基线</dt><dd>{{ (p.spec?.baseline || []).join('、') || '—' }}</dd></div>
                    <div v-if="p.spec?.out_of_mvp?.length"><dt>本期不做</dt><dd>{{ p.spec.out_of_mvp.join('、') }}</dd></div>
                    <div><dt>登录入口</dt><dd>{{ authEntryDisplay }}</dd></div>
                  </dl>
                </div>
              </div>
            </n-collapse-item>
          </n-collapse>
        </div>
      </div>
    </div>
    <div class="match-checklist panel panel-quiet mb-12">
      <div class="panel-hd"><h3>确认前快速核对</h3></div>
      <div class="panel-bd">
        <ul class="warn-list" style="margin:0">
          <li>业务类型：推荐是否就是开题在做的事（借阅、报修、商城等）。</li>
          <li>谁怎么用：管理员 / 店员 / 学生等角色是否对得上开题。</li>
          <li>对得上再勾选下面确认；没把握先解锁改，或看帮助「第一次怎么出单」。</li>
        </ul>
      </div>
    </div>
    <div class="gate" :class="{ ok: ack }">
      <n-checkbox v-model:checked="ack" :disabled="p.match_confirmed">
        {{ confirmHint }}
      </n-checkbox>
      <n-checkbox
        v-if="matchPath.needs_path_ack || matchPath.entry_options?.length"
        v-model:checked="ackMainPath"
        :disabled="p.match_confirmed"
      >
        我已看过用法：{{ matchPath.scene_label || '—' }}
        <template v-if="matchPath.entry_label"> · {{ matchPath.entry_label }}</template>
        <span v-if="matchPath.needs_path_ack" class="path-weak">（开题写得笼统，必勾）</span>
      </n-checkbox>
      <n-checkbox
        v-if="needsDomainAck"
        v-model:checked="ackDomainReview"
        :disabled="p.match_confirmed"
      >
        我已对照开题看过业务类型
        <span class="path-weak">（推荐把握不大，必勾）</span>
      </n-checkbox>
    </div>
    <div class="row mt-16">
      <n-button
        v-if="p.match_confirmed"
        size="large"
        secondary
        disabled
      >已确认匹配</n-button>
      <n-button
        v-else
        type="primary"
        size="large"
        :disabled="!ack || (matchPath.needs_path_ack && !ackMainPath) || (needsDomainAck && !ackDomainReview)"
        :loading="matchBusy"
        @click="confirmMatch"
      >
        {{ deviant ? '确认按当前选择继续' : '确认并继续' }}
      </n-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { bindPd } from './bindPd'
import CopyIconButton from '../../components/CopyIconButton.vue'

const GENERIC_SHELL_TIP =
  '通用壳：能落到具名领域时优先具名；盖不住多主路径时才用通用壳。' +
  '禁止为「看起来更行业」而静默改领域标签冒充具名域；行业词浅替换只改可见文案。'

const {
  FILL_UNIT_KIND_ZH, FILL_UNIT_STATUS_ZH, PORTAL_HOME_FALLBACK, TYPE_PAREN_KEY, _runtimeSettled, _tailLines, ack, ackMainPath, ackDomainReview, needsDomainAck,
  alreadyBaked, apiCopyText, apiGroupCopyText, apiQuery, apiSmokeBusy, apiSmokeFactoryHint, apiSmokeResult, apiSurface,
  apis, applyFillSnapshot, archDomainDeviant, archOptions, artifactLoading, artifactView, artifactsFrozen, artifactsFrozenReason,
  authEntryDisplay, backendAddr, canDownload, canDownloadAndDeliver, canMarkDelivered, canMarkReady, canUndoDelivery, cancelCurrent,
  catalog, checkCols, checkRows, chromeOptions, collapsedApis, collapsedTables, commitColZh, commitRelZh,
  commitTableZh, confirmDelete, confirmHint, confirmMatch, confirmPreGenerate, currentJob, deleteBlocked,
  deleteBlockedReason, deleting, deliveryBusy, deliveryMark, deviant, displayConf, domCascaderOptions, downloadAndDeliver,
  downloadBlockedReason, downloadZip, downloadZipLabel, entryOptions, erDownloadBase, erEntity, erEntityOptions, erLabelSaving,
  erLayoutKey, erLoading, erMode, erSvgSource, failedBannerTitle, fetchErSvg, fetchModSvg, fillEventSource,
  fillLiveCols, fillLiveRows, fillLiveSnap, fillLiveSummary, fillLiveVisible, fillPlanCols, fillPlanHint,
  fillPlanLoading, fillPlanRows, filteredApiGroups, filteredLog, form, formatSize, frontendAddr, gateCols,
  gateRows, genState, genSuccessBannerHint, genSuccessBannerTitle, goArtifacts, isApiCollapsed, isTableCollapsed, jobActing,
  jobInFlight, keepDb, keywordHits, labelLooksLatin, layoutOptions, llmOptions, load, loadApis,
  loadArtifactView, loadError, loadErrorCode, loadLog, loadSchema, logFilter, logLoading, logReqSeq,
  logSide, logSides, logText, markDelivery, matchAltsText, matchBusy, matchEvidence, matchFallback, matchMeta, matchPath,
  matchVerdict,
  evidencePct, evidenceTotal, evidenceLead, evidenceLeadTag,
  matchPillClass, matchPillText, matchSourceLabel, matchWarnings, modDownloadBase, modLayoutKey, modLoading, modSvgSource,
  modulesLayout, modulesMeta, modulesOk, narrativeDualText, normalizeStepStatus, onArchDomChange, onArtifactView, onDelete,
  onErEntity, onErMode, onModulesLayout, onPathChange, onTcFields, openEr, openFillPlan, openModules,
  openPreview, openTestcases, p, parseMysqlType, passwordHashOptions, pathEntryDeviant, pathSceneDeviant, persistenceDeviant,
  persistenceLabel, persistenceOptions, planSteps, pollFailStreak, pollInFlight, pollSyncHint, pollTimer, portalHomeOptions,
  preGenBusy, preGenReady, preGenStackWarnings, preGenTechDual, proposal, proposalDiff, putErLabelPatch, recommendedArchesText,
  refreshJob, refreshRuntime, reload, reloadErSvg, reloadModSvg, reloadTestcases, resetMatch, retryCurrent,
  roleSpecText, route, router, rt, rtAction, rtAllBusy, rtAnyBusy, rtAnyLive,
  rtBeLive, rtBothLive, rtBusyBe, rtBusyFe, rtCanRestartAll, rtCanStartAll, rtCanStopAll, rtFeLive,
  rtGenerating, rtPendingAll, rtStartBlockedReason, runApiSmoke, runGenerateJob, runtimeCanStop, runtimeLogView, runtimeStatusLabel,
  runtimeStatusPill, runtimeTransient, saveSoft, sceneOptions, schema, schemaErGapCount, securityDeviant, securityLabel,
  securityOn, securityOptions, aiAssistantDeviant, aiAssistantLabel, aiAssistantOn, aiAssistantOptions,
  showDelete, showEr, showFillPlan, showJobSteps, showModules, showPreGenerate,
  showSoftBakePanel, showSpec, showTestcases, smokeDetailFromAxios, smokeDetailText, smokePillClass, smokeRowClass, smokeStatusLabel,
  softApplying, softBakeHint, softSaving, softThemeWireStyle, softVisualWireStyle, specText, startFillEvents, startGenerate,
  startPoll, statusLabel, statusPill, stepStatusLabel, stepStatusMark, stopFillEvents, stopPoll, tab,
  tableCopyText, tcColumns, tcCount, tcDownloadBase, tcFields, tcLoading, tcMarkdown, tcRows,
  themeOptions, toggleApi, toggleTable, toggleUnlock, typeParenMode, typefaceOptions, undoDelivery, undoDeliveryLabel,
  unlocked, viewActive, viewEpoch, warningText, zipFileName, zipLockHint,
} = bindPd()

const materialWeakHint = computed(() => {
  const path = matchPath.value || {}
  return Boolean(path.entry_weak || path.needs_path_ack)
})

const addonSuggestions = computed(() => {
  const stack = matchMeta.value?.stack || {}
  const list = stack.addon_suggestions
  return Array.isArray(list) ? list : []
})

/** 生成前摘要风险：与下方细则不重复罗列全文 */
const preBakeRisks = computed(() => {
  const lines = []
  const path = matchPath.value || {}
  if (path.needs_path_ack) {
    lines.push('主路径入口依据较弱：请勾选「主路径已核对」，或解锁后明确提交方与审核方。')
  } else if (path.entry_weak) {
    lines.push('开题对主路径描述较笼统：确认前请对照题名与正文核清入口。')
  }
  if (deviant.value) {
    lines.push('当前选择已偏离系统推荐：确认后将按所选配置出包，请核对双显差异。')
  }
  if (needsDomainAck.value) {
    lines.push('置信度偏低或通用壳 · 勾选「已人工核域」后确认。')
  } else if (matchEvidence.value.downgradeKind === 'dual_path') {
    lines.push('规则已改用通用壳：请看说明再确认。只做一条请解锁改域。')
  }
  return lines
})

const genericShellTip = computed(() => {
  const dom = form.domain || p.value?.recommended_domain || p.value?.domain || ''
  return dom === 'DOM-GENERIC' ? GENERIC_SHELL_TIP : ''
})
</script>
