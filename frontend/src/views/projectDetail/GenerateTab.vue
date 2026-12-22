<template>
  <div>
    <div v-if="genState === 'running'" class="panel panel-quiet mb-16">
      <div class="panel-bd">
        <div class="row-between" style="margin-bottom:10px">
          <div style="font-weight:600">{{ jobInFlight && p.status !== 'generating' ? '正在启动生成…' : '正在生成…' }}</div>
          <div class="small muted">任务 #{{ currentJob?.id }} · {{ currentJob?.progress || 0 }}%</div>
        </div>
        <div class="progress" style="height:8px"><i :style="{ width: (currentJob?.progress || 0) + '%' }" /></div>
    <p v-if="pollSyncHint" class="small muted mt-12">{{ pollSyncHint }}</p>
        <p v-if="fillLiveSummary" class="small muted mt-8">{{ fillLiveSummary }}</p>
        <template v-if="buildLiveHint">
          <p class="small muted mt-8">{{ buildLiveHint }}</p>
          <div class="sub-progress mt-8" aria-hidden="true"><i /></div>
        </template>
        <div v-if="fillLiveVisible" class="mt-12">
          <n-data-table
            size="small"
            :columns="fillLiveCols"
            :data="fillLiveRows"
            :bordered="false"
            :max-height="220"
            :pagination="false"
          />
        </div>
        <div class="row mt-12">
          <n-button size="small" type="error" secondary :loading="jobActing === 'cancel'" @click="cancelCurrent">取消任务</n-button>
          <n-button size="small" @click="openTools('logs')">打开日志</n-button>
        </div>
      </div>
    </div>

    <template v-if="genState !== 'running'">
      <div v-if="(genState === 'success' || genState === 'live') && canDownload" class="banner success mb-16">
        <h4>{{ genSuccessBannerTitle }}</h4>
        <p class="small muted">{{ genSuccessBannerHint }}</p>
        <p class="small mt-8"><strong>能否下载：</strong>可以下载 ZIP · 请跟页头顶栏「交付就绪」主操作</p>
        <div class="row mt-12">
          <n-button size="small" secondary @click="goArtifacts('gates')">查看质量检查</n-button>
          <n-button size="small" secondary @click="tab = 'runtime'">前往运行</n-button>
        </div>
      </div>
      <div v-else-if="genState === 'success' || genState === 'live'" class="banner fail mb-16">
        <h4>已生成，但暂不可下载</h4>
        <p class="small muted"><strong>原因：</strong>{{ downloadBlockedReason || '质量检查未通过或交付包未就绪' }}</p>
        <p class="small muted mt-8"><strong>能否下载：</strong>暂不可下载 ZIP</p>
        <p class="small muted mt-8">到「质检交付」处理未通过项，或验收后重打包。</p>
        <div class="row mt-12">
          <n-button size="small" type="primary" @click="goArtifacts('thesis')">下一步：论文材料</n-button>
          <n-button size="small" secondary @click="goArtifacts('gates')">去质检交付</n-button>
          <n-button size="small" secondary @click="tab = 'runtime'">打开预览</n-button>
        </div>
      </div>
      <div v-else-if="genState === 'failed'" class="banner fail mb-16">
        <h4>{{ failedBannerTitle }}</h4>
        <p class="small muted"><strong>原因：</strong>{{ currentJob?.error || '生成未完成' }}</p>
        <p class="small muted mt-8"><strong>能否下载：</strong>暂不可下载 ZIP</p>
        <p class="small muted mt-8">从失败步骤重试；同错反复则改生成逻辑。</p>
        <div class="row mt-12">
          <n-button type="primary" size="small" :loading="jobActing === 'retry'" @click="retryCurrent">下一步：从失败步骤重试</n-button>
          <n-button size="small" secondary @click="goArtifacts('gates')">查看质量检查</n-button>
          <n-button size="small" secondary @click="openTools('logs')">查看日志</n-button>
        </div>
      </div>
    </template>

    <div v-if="showJobSteps" class="panel panel-quiet mb-16">
      <div class="panel-hd">
        <h3>流水线进度</h3>
        <span class="small muted">{{ jobStepsHeadMeta }}</span>
      </div>
      <div class="panel-bd">
        <ol class="step-rail">
          <li
            v-for="s in (currentJob?.steps || [])"
            :key="s.key"
            :class="normalizeStepStatus(s.status)"
          >
            <div class="step-rail-track" aria-hidden="true">
              <span class="step-ico">{{ stepStatusMark(s.status) }}</span>
            </div>
            <div class="step-body">
              <div class="step-title">{{ s.title }}</div>
              <div class="meta">{{ s.meta || stepStatusLabel(s.status) }}</div>
              <div
                v-if="normalizeStepStatus(s.status) === 'run' && s.key === 'build_verify'"
                class="sub-progress mt-8"
                aria-hidden="true"
              ><i /></div>
            </div>
          </li>
        </ol>
      </div>
    </div>

    <div v-if="genState !== 'running' && showSoftBakePanel" class="panel panel-quiet mb-16">
        <div class="panel-hd">
          <h3>视觉与生成选项</h3>
          <span class="small muted">{{ softBakeHint }}</span>
        </div>
        <div class="panel-bd">
          <div class="soft-theme-block">
            <div class="soft-live-preview">
              <div class="soft-live-preview-label">{{ softColorPreviewLabel }}</div>
              <div
                class="layout-shell-wire soft-visual-wire soft-live-wire"
                :data-layout="form.layout || 'topbar'"
                :data-chrome="form.chrome || 'soft'"
                :data-home="form.portalHomeStyle || 'cards'"
                :data-typeface="form.typeface || 'clean'"
                :style="softVisualWireStyle"
              >
                <div class="lsw-chrome">
                  <span class="lsw-brand" />
                  <span class="lsw-nav"><i /><i /><i /></span>
                </div>
                <div class="lsw-body">
                  <template v-if="(form.portalHomeStyle || 'cards') === 'editorial'">
                    <div class="lsw-editorial">
                      <div class="lsw-main">
                        <span class="lsw-card" />
                        <span class="lsw-card short" />
                      </div>
                      <div class="lsw-side">
                        <span class="lsw-card" />
                        <span class="lsw-card" />
                      </div>
                    </div>
                  </template>
                  <template v-else-if="['mall', 'mallrail', 'malldeck'].includes(form.portalHomeStyle || 'cards')">
                    <div
                      class="lsw-mall"
                      :class="{
                        'lsw-mall--rail': (form.portalHomeStyle || '') === 'mallrail',
                        'lsw-mall--deck': (form.portalHomeStyle || '') === 'malldeck',
                      }"
                    >
                      <div v-if="(form.portalHomeStyle || '') !== 'malldeck'" class="lsw-mall-rail">
                        <span class="lsw-card" />
                        <span class="lsw-card short" />
                        <span class="lsw-card" />
                      </div>
                      <div class="lsw-mall-main">
                        <div v-if="(form.portalHomeStyle || '') === 'malldeck'" class="lsw-mall-deck">
                          <span class="lsw-card lsw-mall-search" />
                          <div class="lsw-mall-chips">
                            <span class="lsw-card" />
                            <span class="lsw-card" />
                            <span class="lsw-card short" />
                          </div>
                        </div>
                        <span class="lsw-card lsw-mall-banner" />
                        <div class="lsw-mall-grid">
                          <span class="lsw-card" />
                          <span class="lsw-card" />
                          <span class="lsw-card" />
                          <span class="lsw-card" />
                        </div>
                      </div>
                    </div>
                  </template>
                  <template v-else>
                    <div class="lsw-cards">
                      <span class="lsw-card" />
                      <span class="lsw-card" />
                      <span class="lsw-card" />
                    </div>
                  </template>
                </div>
                <div class="lsw-type">
                  <span class="lsw-type-main">主按钮</span>
                  <span class="lsw-type-price">¥128</span>
                  · 标题 Aa
                </div>
              </div>
            </div>
            <div class="soft-theme-head">
              <span class="soft-theme-label">行业底皮</span>
              <span class="small muted">{{ softThemeHeadHint }}</span>
            </div>
            <div
              class="theme-chip-row"
              :class="{ 'theme-chip-row--overridden': shellColorCustomized }"
              role="listbox"
              aria-label="行业底皮"
            >
              <button
                v-for="t in themeChipOptions"
                :key="t.id"
                type="button"
                class="theme-chip"
                role="option"
                :aria-selected="form.theme === t.id"
                :class="{ active: form.theme === t.id }"
                :disabled="softSaving"
                :title="shellColorCustomized ? `${t.label}（底皮；壳色已自配覆盖）` : t.label"
                @click="pickThemeChip(t.id)"
              >
                <span class="theme-chip-swatch" :style="{ background: `linear-gradient(135deg, ${t.accent}, ${t.brand})` }" />
                <span class="theme-chip-name">{{ t.label }}</span>
              </button>
            </div>
          </div>
          <div class="soft-shell-color panel-nested">
            <button
              type="button"
              class="soft-shell-toggle"
              :disabled="softSaving"
              @click="shellColorCustomOpen = !shellColorCustomOpen"
            >
              <span>壳色自配（可选）</span>
              <span class="small muted">{{ shellColorCustomOpen ? '收起' : (shellColorCustomized ? '已盖住底皮主色/点缀' : '不配则整页跟底皮') }}</span>
            </button>
            <div v-show="shellColorCustomOpen" class="soft-shell-body">
              <p class="small muted soft-shell-hint">
                只改导航/主按钮（主色）和价签强调（点缀）。不是第三套配色；上面示意只会显示这一套生效结果。
              </p>
              <div class="shell-swatch-group">
                <div class="shell-swatch-label">主色</div>
                <div class="shell-swatch-row">
                  <button
                    v-for="s in shellBrandSwatchOptions"
                    :key="'b-' + s.id"
                    type="button"
                    class="shell-swatch"
                    :class="{ active: form.shellBrandSwatch === s.id }"
                    :style="{ background: s.hex }"
                    :title="shellSwatchTitle(s)"
                    :disabled="softSaving"
                    @click="pickShellSwatch('brand', s.id)"
                  />
                </div>
              </div>
              <div class="shell-swatch-group">
                <div class="shell-swatch-label">点缀</div>
                <div class="shell-swatch-row">
                  <button
                    v-for="s in shellAccentSwatchOptions"
                    :key="'a-' + s.id"
                    type="button"
                    class="shell-swatch"
                    :class="{ active: form.shellAccentSwatch === s.id }"
                    :style="{ background: s.hex }"
                    :title="shellSwatchTitle(s)"
                    :disabled="softSaving"
                    @click="pickShellSwatch('accent', s.id)"
                  />
                </div>
              </div>
              <div class="row mt-8">
                <n-button size="tiny" quaternary :disabled="softSaving || !shellColorCustomized" @click="clearShellSwatches">
                  清除自配，跟回底皮
                </n-button>
              </div>
            </div>
          </div>
          <div class="grid-2">
            <n-form-item label="界面质感">
              <n-select v-model:value="form.chrome" :options="chromeOptions" :loading="softSaving" :disabled="softSaving" @update:value="saveSoft" />
            </n-form-item>
            <n-form-item label="门户布局">
              <n-select v-model:value="form.layout" :options="layoutOptions" :loading="softSaving" :disabled="softSaving" @update:value="saveSoft" />
            </n-form-item>
            <n-form-item label="字体配对">
              <n-select v-model:value="form.typeface" :options="typefaceOptions" :loading="softSaving" :disabled="softSaving" @update:value="saveSoft" />
            </n-form-item>
            <n-form-item label="门户首页">
              <n-select
                v-model:value="form.portalHomeStyle"
                :options="portalHomeOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showContentSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  内容列表构图
                  <SurfaceStyleTip group="content" :style-id="form.contentSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.contentSurfaceStyle"
                :options="contentSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showTradeSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  商品列表构图
                  <SurfaceStyleTip group="trade" :style-id="form.tradeSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.tradeSurfaceStyle"
                :options="tradeSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showReserveSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  预约列表构图
                  <SurfaceStyleTip group="reserve" :style-id="form.reserveSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.reserveSurfaceStyle"
                :options="reserveSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showBorrowSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  借用列表构图
                  <SurfaceStyleTip group="borrow" :style-id="form.borrowSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.borrowSurfaceStyle"
                :options="borrowSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showApplySurface">
              <template #label>
                <span class="soft-label-with-tip">
                  报名列表构图
                  <SurfaceStyleTip group="apply" :style-id="form.applySurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.applySurfaceStyle"
                :options="applySurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showInteractSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  互动列表构图
                  <SurfaceStyleTip group="interact" :style-id="form.interactSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.interactSurfaceStyle"
                :options="interactSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showFollowSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  跟进列表构图
                  <SurfaceStyleTip group="follow" :style-id="form.followSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.followSurfaceStyle"
                :options="followSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showRepairSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  报修列表构图
                  <SurfaceStyleTip group="repair" :style-id="form.repairSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.repairSurfaceStyle"
                :options="repairSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item v-if="showApproveSurface">
              <template #label>
                <span class="soft-label-with-tip">
                  审批列表构图
                  <SurfaceStyleTip group="approve" :style-id="form.approveSurfaceStyle" />
                </span>
              </template>
              <n-select
                v-model:value="form.approveSurfaceStyle"
                :options="approveSurfaceOptions"
                :loading="softSaving"
                :disabled="softSaving"
                @update:value="saveSoft"
              />
            </n-form-item>
            <n-form-item label="智能业务填充">
              <n-select v-model:value="form.llm" :options="llmOptions" :loading="softSaving" :disabled="softSaving" @update:value="saveSoft" />
            </n-form-item>
            <n-form-item label="密码">
              <n-select v-model:value="form.passwordHash" :options="passwordHashOptions" :loading="softSaving" :disabled="softSaving" @update:value="saveSoft" />
            </n-form-item>
          </div>
          <div v-if="genState !== 'idle'" class="row mt-16" style="gap:8px;flex-wrap:wrap">
            <n-button
              secondary
              :loading="softApplying"
              title="按当前选项重写工程与交付包；履约标记会清掉。主路径请跟页头顶栏"
              @click="startGenerate"
            >按当前选项重新生成</n-button>
            <n-button
              text
              size="small"
              :disabled="!p.workspace_path"
              :loading="fillPlanLoading"
              title="只预览拆解计划，不执行写入"
              @click="openFillPlan"
            >预览业务配置拆解</n-button>
          </div>
        </div>
      </div>

      <div v-if="genState === 'idle'">
        <div class="panel panel-quiet mb-16">
          <div class="panel-bd">
            <div class="row-between">
              <div>
                <div style="font-weight:600;margin-bottom:4px">{{ p.match_confirmed ? '匹配已确认 · 可以生成' : '待确认匹配' }}</div>
                <div class="small muted">以基线工程生成为主，AI 仅补业务配置；质量检查未通过前不可下载交付包</div>
                <n-button
                  text
                  size="tiny"
                  class="mt-8"
                  :disabled="!p.match_confirmed"
                  :loading="fillPlanLoading"
                  title="只预览拆解计划，不执行写入"
                  @click="openFillPlan"
                >预览业务配置拆解</n-button>
              </div>
              <span
                class="btn-tip-wrap"
                :title="p.match_confirmed ? '按匹配结果落地工程；AI 只填业务配置' : '待确认匹配'"
              >
                <n-button type="primary" size="large" :disabled="!p.match_confirmed" :loading="softApplying" @click="startGenerate">一键生成</n-button>
              </span>
            </div>
          </div>
        </div>
        <div class="panel panel-quiet">
          <div class="panel-hd">
            <h3>生成流水线</h3>
            <span class="small muted">{{ planSteps.length }} 步 · 顺序执行</span>
          </div>
          <div class="panel-bd">
            <ol class="step-rail">
              <li v-for="(s, i) in planSteps" :key="i" class="pending">
                <div class="step-rail-track" aria-hidden="true">
                  <span class="step-ico">{{ i + 1 }}</span>
                </div>
                <div class="step-body">
                  <div class="step-title">{{ s.t }}</div>
                  <div class="meta">{{ s.m }}</div>
                </div>
              </li>
            </ol>
          </div>
        </div>
      </div>

  </div>
</template>

<script setup>
import { computed } from 'vue'
import SurfaceStyleTip from './SurfaceStyleTip.vue'
import { bindPd } from './bindPd'
const {
  FILL_UNIT_KIND_ZH, FILL_UNIT_STATUS_ZH, PORTAL_HOME_FALLBACK, TYPE_PAREN_KEY, _runtimeSettled, _tailLines, ack, ackMainPath,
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
  logSide, logSides, logText, markDelivery, matchAltsText, matchBusy, matchMeta, matchPath,
  matchPillClass, matchPillText, matchSourceLabel, matchWarnings, modDownloadBase, modLayoutKey, modLoading, modSvgSource,
  modulesLayout, modulesMeta, modulesOk, narrativeDualText, normalizeStepStatus, onArchDomChange, onArtifactView, onDelete,
  onErEntity, onErMode, onModulesLayout, onPathChange, onTcFields, openEr, openFillPlan, openModules,
  openPreview, openTestcases, openTools, p, parseMysqlType, passwordHashOptions, pathEntryDeviant, pathSceneDeviant, persistenceDeviant,
  persistenceLabel, persistenceOptions, planSteps, pollFailStreak, pollInFlight, pollSyncHint, pollTimer, portalHomeOptions,
  showContentSurface, contentSurfaceOptions,
  showTradeSurface, tradeSurfaceOptions,
  showReserveSurface, reserveSurfaceOptions,
  showBorrowSurface, borrowSurfaceOptions,
  showApplySurface, applySurfaceOptions,
  showInteractSurface, interactSurfaceOptions,
  showFollowSurface, followSurfaceOptions,
  showRepairSurface, repairSurfaceOptions,
  showApproveSurface, approveSurfaceOptions,
  preGenBusy, preGenReady, preGenStackWarnings, preGenTechDual, proposal, proposalDiff, putErLabelPatch, recommendedArchesText,
  refreshJob, refreshRuntime, reload, reloadErSvg, reloadModSvg, reloadTestcases, resetMatch, retryCurrent,
  roleSpecText, route, router, rt, rtAction, rtAllBusy, rtAnyBusy, rtAnyLive,
  rtBeLive, rtBothLive, rtBusyBe, rtBusyFe, rtCanRestartAll, rtCanStartAll, rtCanStopAll, rtFeLive,
  rtGenerating, rtPendingAll, rtStartBlockedReason, runApiSmoke, runGenerateJob, runtimeCanStop, runtimeLogView, runtimeStatusLabel,
  runtimeStatusPill, runtimeTransient, saveSoft, sceneOptions, schema, schemaErGapCount, securityDeviant, securityLabel,
  securityOn, securityOptions, showDelete, showEr, showFillPlan, showJobSteps, showModules, showPreGenerate,
  showSoftBakePanel, showSpec, showTestcases, smokeDetailFromAxios, smokeDetailText, smokePillClass, smokeRowClass, smokeStatusLabel,
  softApplying, softBakeHint, softSaving, softThemeWireStyle, softVisualWireStyle,
  softColorPreviewLabel, softThemeHeadHint, shellColorCustomized,
  shellColorCustomOpen, shellBrandSwatchOptions, shellAccentSwatchOptions,
  themeChipOptions, pickThemeChip, pickShellSwatch, clearShellSwatches,
  specText, startFillEvents, startGenerate,
  startPoll, statusLabel, statusPill, stepStatusLabel, stepStatusMark, stopFillEvents, stopPoll, tab,
  tableCopyText, tcColumns, tcCount, tcDownloadBase, tcFields, tcLoading, tcMarkdown, tcRows,
  themeOptions, toggleApi, toggleTable, toggleUnlock, typeParenMode, typefaceOptions, undoDelivery, undoDeliveryLabel,
  unlocked, viewActive, viewEpoch, warningText, zipFileName, zipLockHint,
} = bindPd()

/** 壳色悬停：池 note 已是中文；不经 bindPd，避免注入丢函数 */
function shellSwatchTitle(s) {
  if (!s) return ''
  const note = String(s.note || '').trim()
  const hex = String(s.hex || '').trim()
  if (note) return hex ? `${note} ${hex}` : note
  return hex || String(s.id || '')
}

/** 构建验证进行中：顶栏展示编译子进度文案（轮询 steps.meta） */
const buildLiveHint = computed(() => {
  const steps = currentJob.value?.steps || []
  const s = steps.find(
    (x) => x?.key === 'build_verify' && normalizeStepStatus(x.status) === 'run',
  )
  return (s?.meta || '').trim()
})

/** 流水线头：步序计数，禁止再抄顶栏总进度 % */
const jobStepsHeadMeta = computed(() => {
  const job = currentJob.value
  const steps = job?.steps || []
  const idBit = job?.id != null ? `任务 #${job.id}` : ''
  if (!steps.length) return idBit || '—'
  const total = steps.length
  const done = steps.filter((s) => normalizeStepStatus(s.status) === 'done').length
  const runIdx = steps.findIndex((s) => normalizeStepStatus(s.status) === 'run')
  if (genState.value === 'running') {
    const cur = runIdx >= 0 ? runIdx + 1 : Math.min(done + 1, total)
    return `${cur}/${total} 步`
  }
  if (done >= total) return idBit ? `${idBit} · 已完成` : '已完成'
  return idBit || `${done}/${total} 步`
})
</script>
