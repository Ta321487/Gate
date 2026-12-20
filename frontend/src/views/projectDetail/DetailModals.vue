<template>
  <div class="pd-modals">
    <n-modal
      v-model:show="showDelete"
      preset="dialog"
      title="删除项目"
      positive-text="确认删除"
      negative-text="取消"
      type="error"
      :loading="deleting"
      @positive-click="confirmDelete"
      @negative-click="showDelete = false"
    >
      <p style="margin:0 0 12px">将永久删除本机工程目录与交付包，此操作不可撤销。</p>
      <p v-if="p.db_name" class="small muted" style="margin:0 0 12px">
        学生库 <span class="mono">{{ p.db_name }}</span>
        {{ keepDb ? '将被保留' : '将一并删除' }}
      </p>
      <n-checkbox v-if="p.db_name" v-model:checked="keepDb">保留学生数据库</n-checkbox>
    </n-modal>
    <n-modal
      v-model:show="showPreGenerate"
      preset="card"
      title="生成前 · 开题措辞核对"
      class="pre-gen-modal"
      style="width:min(640px,96vw)"
    >
      <p class="small muted" style="margin-top:0;margin-bottom:8px">
        核对开题主流程是否由已选领域覆盖；下方为措辞对照，不阻断生成。
      </p>
      <n-alert
        type="warning"
        :bordered="false"
        title="弱匹配多 ≠ 可以甩锅给开题"
        style="margin-bottom:10px"
      >
        <p class="small" style="margin:0 0 4px">
          {{ preGenMaterialWeak
            ? '弱匹配或待核偏多：对照开题核域与主路径是否理解对；老师已确认的内容写不出来，责任在工厂。'
            : '措辞笼统时更要核清主路径再生成；禁止改开题，也禁止用「材料薄」给错包开脱。' }}
        </p>
        <p class="small muted" style="margin:0">
          <router-link to="/help#help-card-开题笼统时仍要写对">帮助 · 开题笼统时仍要写对</router-link>
        </p>
      </n-alert>
      <div
        v-if="proposalDiff"
        class="pre-gen-status"
        :class="{
          'pre-gen-ready': preGenReady,
          'pre-gen-review': proposalDiff && !preGenReady && proposalDiff.needs_review,
          'pre-gen-check': proposalDiff && !preGenReady && !proposalDiff.needs_review,
        }"
      >
        <div class="pre-gen-coverage">{{ proposalDiff.coverage_label || '—' }}</div>
        <div class="pre-gen-summary">{{ proposalDiff.summary }}</div>
        <p v-if="proposalDiff.operator_hint" class="small pre-gen-hint">{{ proposalDiff.operator_hint }}</p>
      </div>
      <div class="pre-gen-scroll">
        <n-alert v-if="preGenStackWarnings.length" type="warning" :bordered="false" style="margin-bottom:12px;margin-top:12px">
          <div class="parse-sec-hd" style="margin:0 0 4px">技术栈 · 开题与拟选</div>
          <div v-for="(w, i) in preGenStackWarnings" :key="'sw' + i" class="small">{{ w }}</div>
          <div v-if="preGenTechDual" class="small muted" style="margin-top:6px">{{ preGenTechDual }}</div>
        </n-alert>
        <div v-if="proposalDiff?.matched?.length" class="parse-sec-hd mt-12">已对照 · {{ proposalDiff.matched.length }} 项</div>
        <ul v-if="proposalDiff?.matched?.length" class="zone-list pre-gen-line-list">
          <li v-for="(line, i) in proposalDiff.matched" :key="'m'+i" :title="line">{{ line }}</li>
        </ul>
        <div v-if="proposalDiff?.review_proposal?.length" class="parse-sec-hd mt-12">措辞弱匹配 · 已纳入覆盖</div>
        <ul v-if="proposalDiff?.review_proposal?.length" class="zone-list pre-gen-line-list">
          <li v-for="(line, i) in proposalDiff.review_proposal" :key="'r'+i" :title="line">{{ line }}</li>
        </ul>
        <div v-if="proposalDiff?.unmatched_proposal?.length" class="parse-sec-hd mt-12">措辞待核 · 请确认领域是否正确</div>
        <ul v-if="proposalDiff?.unmatched_proposal?.length" class="zone-list pre-gen-warn-list pre-gen-line-list">
          <li v-for="(line, i) in proposalDiff.unmatched_proposal" :key="'u'+i" :title="line">{{ line }}</li>
        </ul>
        <div v-if="proposalDiff?.match_links?.length" class="parse-sec-hd mt-12 row-between" style="align-items:center">
          <span>对照解释 · {{ proposalDiff.match_links.length }} 条</span>
          <n-button text size="tiny" @click="preGenLinksOpen = !preGenLinksOpen">
            {{ preGenLinksOpen ? '收起' : '展开' }}
          </n-button>
        </div>
        <ul v-if="proposalDiff?.match_links?.length && preGenLinksOpen" class="zone-list match-link-list">
          <li v-for="(row, i) in proposalDiff.match_links" :key="'ml' + i">
            <div class="match-link-line muted" :title="row.line">{{ shortenLine(row.line) }}</div>
            <div class="match-link-hits">
              <span
                v-for="(hit, j) in row.hits || []"
                :key="j"
                class="hit-chip"
                :title="hit.reason || hit.feature"
              >{{ hit.feature }}</span>
            </div>
          </li>
        </ul>
        <div v-if="proposalDiff?.extra_checklist?.length" class="parse-sec-hd mt-12">工厂实现模块</div>
        <p v-if="proposalDiff?.extra_checklist?.length" class="small muted" style="margin:0 0 6px">
          开题合并表述会拆成下列可交付模块，通常不是多余功能。
        </p>
        <ul v-if="proposalDiff?.extra_checklist?.length" class="zone-list">
          <li v-for="(line, i) in proposalDiff.extra_checklist" :key="'e' + i">{{ line }}</li>
        </ul>
      </div>
      <div class="row pre-gen-actions" style="justify-content:flex-end;margin-top:12px;gap:8px">
        <n-button @click="showPreGenerate = false">取消</n-button>
        <n-button type="primary" :loading="preGenBusy || softApplying" @click="confirmPreGenerate">
          {{ preGenReady ? '确认并启动生成' : '仍要启动生成' }}
        </n-button>
      </div>
    </n-modal>
    <n-modal v-model:show="showFillPlan" preset="card" title="填岛拆解计划" style="width:min(960px,96vw)">
      <p class="small muted" style="margin-top:0">
        仅预览拆解结果，不会在此执行。与一键生成 step「业务配置填充」同源；生成前为预估，生成后可对照
        <span class="mono">islands/unit_flow/plan.json</span>。实际填岛仍在一键生成时跑。
      </p>
      <n-data-table
        size="small"
        :columns="fillPlanCols"
        :data="fillPlanRows"
        :bordered="false"
        :max-height="420"
        :loading="fillPlanLoading"
      />
      <div class="row" style="justify-content:flex-end;margin-top:16px;gap:8px">
        <n-button type="primary" @click="showFillPlan = false">关闭</n-button>
      </div>
    </n-modal>
    <n-modal v-model:show="showSpec" preset="card" title="生成配置" style="width:640px">
      <div class="row" style="justify-content:flex-end;margin:0 0 8px">
        <CopyIconButton :text="specText" tip="复制配置" />
      </div>
      <CodePreview :code="specText" lang="json" max-height="60vh" />
    </n-modal>
    <n-modal
      v-model:show="showThesisDbExport"
      preset="card"
      title="库表论文稿（概念 / 逻辑 / 物理设计）"
      style="width:min(880px,96vw)"
    >
      <p class="small muted" style="margin-top:0;margin-bottom:8px">
        同源 <span class="mono">sql/schema.sql</span>，禁止编造。概念设计只写实体、自身属性和外键基数。逻辑设计：横线=主键、波浪线=外键（MD 渲染）。预览跟测例日夜表色；复制可贴 Word；下载 .md 与测例统一。
      </p>
      <div class="row" style="margin:0 0 8px;gap:8px;flex-wrap:wrap;align-items:center">
        <n-radio-group v-model:value="thesisDbExportKind" size="small" :disabled="thesisDbExportBusy">
          <n-radio-button value="conceptual">概念设计</n-radio-button>
          <n-radio-button value="logical">逻辑设计</n-radio-button>
          <n-radio-button value="physical">物理设计</n-radio-button>
          <n-radio-button value="combined">全文</n-radio-button>
        </n-radio-group>
        <n-button
          size="small"
          :disabled="!(thesisDbExportHtml || thesisDbExportText) || artifactsFrozen"
          :loading="thesisDbExportBusy"
          @click="copyThesisDbExport()"
        >复制当前</n-button>
        <n-button
          size="small"
          quaternary
          :disabled="artifactsFrozen"
          :loading="thesisDbExportBusy"
          @click="downloadThesisDbExport"
        >下载物理表 .docx</n-button>
      </div>
      <div class="thesis-db-frame" :class="{ 'is-dark': isDark }">
        <div
          v-if="thesisDbExportPreviewHtml"
          class="thesis-db-paper"
          v-html="thesisDbExportPreviewHtml"
        />
        <pre v-else class="thesis-db-fallback">{{ thesisDbExportText || '（空）' }}</pre>
      </div>
    </n-modal>
    <n-modal
      v-model:show="showEr"
      preset="card"
      title="E-R 图（线框）"
      class="paper-diagram-modal"
      style="width:min(1280px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <ErDiagramViewer
        v-if="showEr"
        :key="erLayoutKey"
        :svg-source="erSvgSource"
        :download-name="erDownloadBase"
        :mode="erMode"
        :display-mode="erDisplay"
        :entity="erEntity"
        :entity-options="erEntityOptions"
        :loading="erLoading"
        :drawio-url="erDrawioUrl"
        :mermaid-url="erMmdUrl"
        :rubric-gate="erRubricGate"
        :geom-health="erGeomHealth"
        @update:mode="onErMode"
        @update:display-mode="onErDisplay"
        @update:entity="onErEntity"
        @save-view="saveErView"
        @reset-layout="resetErLayout"
        @reroute-edges="rerouteErView"
        @reload="reloadErSvg"
        @export-all-parts="exportAllErParts"
      />
    </n-modal>
    <n-modal
      v-model:show="showImpl"
      preset="card"
      title="系统实现"
      style="width:min(960px,96vw)"
    >
      <p class="small muted" style="margin-top:0;margin-bottom:8px">
        正文与功能结构图对齐。须用工厂「运行」起的预览（captcha-plain）；自行 mvn 起的会挂。账号下方可改；登录页仍带验证码图。无菜单 path 的模块标「无页面」不挡齐；缺可采图才算不齐。
      </p>
      <div
        class="impl-creds"
        :style="{
          display: 'grid',
          gridTemplateColumns: implHasStaff ? '1fr 1fr 1fr' : '1fr 1fr',
          gap: '10px',
          margin: '0 0 10px',
          alignItems: 'end',
        }"
      >
        <label class="small" style="display:flex;flex-direction:column;gap:4px">
          <span>用户端账号 <span class="muted">（建议 {{ implShots?.creds_suggest?.roles?.user?.source || '—' }}）</span></span>
          <n-input v-model:value="implCreds.user.username" size="small" placeholder="username" :disabled="artifactsFrozen" />
          <n-input
            v-model:value="implCreds.user.password"
            type="password"
            show-password-on="click"
            size="small"
            placeholder="password"
            :disabled="artifactsFrozen"
          />
        </label>
        <label
          v-if="implHasStaff"
          class="small"
          style="display:flex;flex-direction:column;gap:4px"
        >
          <span>岗位端账号 <span class="muted">（建议 {{ implShots?.creds_suggest?.roles?.staff?.source || '—' }}）</span></span>
          <n-input v-model:value="implCreds.staff.username" size="small" placeholder="staff" :disabled="artifactsFrozen" />
          <n-input
            v-model:value="implCreds.staff.password"
            type="password"
            show-password-on="click"
            size="small"
            placeholder="password"
            :disabled="artifactsFrozen"
          />
        </label>
        <label class="small" style="display:flex;flex-direction:column;gap:4px">
          <span>管理端账号 <span class="muted">（建议 {{ implShots?.creds_suggest?.roles?.admin?.source || '—' }}）</span></span>
          <n-input v-model:value="implCreds.admin.username" size="small" placeholder="admin" :disabled="artifactsFrozen" />
          <n-input
            v-model:value="implCreds.admin.password"
            type="password"
            show-password-on="click"
            size="small"
            placeholder="password"
            :disabled="artifactsFrozen"
          />
        </label>
      </div>
      <p v-if="implShots?.creds_suggest?.captcha_note" class="small muted" style="margin:0 0 4px">
        {{ implShots.creds_suggest.captcha_note }}
      </p>
      <p v-if="implShots?.creds_suggest?.force_change_note" class="small muted" style="margin:0 0 8px">
        {{ implShots.creds_suggest.force_change_note }}
      </p>
      <div class="row" style="margin:0 0 8px;gap:8px;flex-wrap:wrap;align-items:center">
        <n-button
          size="small"
          type="primary"
          :disabled="artifactsFrozen"
          :loading="implCaptureBusy"
          @click="captureImpl"
        >静默采图</n-button>
        <n-checkbox
          v-model:checked="implOnlyMissing"
          :disabled="artifactsFrozen || implCaptureBusy"
          size="small"
        >只采缺图</n-checkbox>
        <n-button
          size="small"
          quaternary
          :disabled="artifactsFrozen"
          :loading="modLoading"
          @click="refreshImplShots({ force: true })"
        >刷新齐度</n-button>
        <n-button
          size="small"
          :disabled="!implPlain || artifactsFrozen"
          @click="copyImpl"
        >复制全文</n-button>
        <span class="pill" :class="implShotsOk ? 'pill-green' : 'pill-amber'">
          {{ implShotsOk
            ? '图已齐'
            : (Number(implShots?.missing_count) > 0
              ? `缺图 ${implShots.missing_count}`
              : (Number(implShots?.need_count) === 0 ? '无可采图位' : '未齐')) }}
        </span>
        <span v-if="Number(implShots?.skipped_count) > 0" class="pill pill-gray">
          无页面 {{ implShots.skipped_count }}
        </span>
        <span v-if="implShots && !implShots.preview_ok" class="small text-danger">预览未就绪</span>
      </div>
      <p v-if="implCaptureBusy && implCaptureProgressText" class="small" style="margin:0 0 8px">
        {{ implCaptureProgressText }}
      </p>
      <n-progress
        v-if="implCaptureBusy && Number(implCaptureProgress?.total) > 0"
        type="line"
        :percentage="Math.min(100, Math.round(100 * Number(implCaptureProgress?.done || 0) / Number(implCaptureProgress.total)))"
        :show-indicator="true"
        style="margin:0 0 10px"
      />
      <p v-if="implShots?.error" class="small text-danger" style="margin:0 0 8px">{{ implShots.error }}</p>
      <div v-if="implFigures.length" class="impl-shot-grid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin-bottom:12px;max-height:40vh;overflow:auto">
        <div
          v-for="fig in implFigures"
          :key="fig.figure_id || fig.figure_no"
          class="impl-shot-card"
          style="border:1px solid var(--border-color,#ddd);border-radius:6px;padding:8px;background:var(--card-color,#fff)"
        >
          <div class="small" style="margin-bottom:6px">
            <strong>图{{ fig.figure_id }}</strong>
            · {{ fig.identity }} / {{ fig.name }}
            <span v-if="fig.status === 'skipped' || fig.status === 'unreachable'" class="muted"> · 无页面</span>
          </div>
          <img
            v-if="fig.available"
            :src="implShotImageSrc(fig.figure_no)"
            :alt="`图${fig.figure_id}`"
            style="width:100%;height:auto;display:block;border-radius:4px"
          />
          <p v-else class="small muted" style="margin:0">{{ fig.hint || fig.status }}</p>
          <p v-if="fig.path" class="small muted mono" style="margin:6px 0 0">{{ fig.path }}</p>
        </div>
      </div>
      <pre class="thesis-db-fallback">{{ implPlain || '（空）' }}</pre>
    </n-modal>
    <n-modal
      v-model:show="showModules"
      preset="card"
      title="功能模块图"
      class="paper-diagram-modal"
      style="width:min(1280px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <ModuleDiagramViewer
        v-if="showModules"
        :key="modLayoutKey"
        :svg-source="modSvgSource"
        :download-name="modDownloadBase"
        :layout="modulesLayout"
        :resolved-layout="modulesMeta?.layout || ''"
        :expand-details="modulesExpandDetails"
        :source-note="modulesMeta?.leaf_source_note || ''"
        :chapter-sentences="modulesMeta?.chapter_sentences || []"
        :align-note="modulesMeta?.chapter_align_note || ''"
        :label-gate-ok="modulesMeta?.label_gate?.ok !== false"
        :label-gate-findings="modulesLabelFindings"
        :loading="modLoading"
        :drawio-url="modDrawioUrl"
        :mermaid-url="modMmdUrl"
        :rubric-gate="modulesMeta?.rubric_gate"
        :function-links="modulesMeta?.function_links || []"
        :function-pending="modulesMeta?.function_pending || []"
        :project-id="p?.id || ''"
        :figures="modulesMeta?.figures || []"
        :figure-index="modFigureIndex"
        @update:figure-index="onModFigureIndex"
        @update:layout="onModulesLayout"
        @update:expand-details="onModulesExpandDetails"
        @reload="reloadModSvg"
      />
    </n-modal>
    <n-modal
      v-model:show="showArchitecture"
      preset="card"
      title="系统逻辑架构图"
      class="paper-diagram-modal"
      style="width:min(960px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <ArchitectureDiagramViewer
        v-if="showArchitecture"
        :key="archLayoutKey"
        :svg-source="archSvgSource"
        :download-name="archDownloadBase"
        :source-note="archMeta?.source_note || ''"
        :loading="archLoading"
        :drawio-url="archDrawioUrl"
        :mermaid-url="archMmdUrl"
        :rubric-gate="archMeta?.rubric_gate"
        @reload="reloadArchSvg"
      />
    </n-modal>
    <n-modal
      v-model:show="showSequences"
      preset="card"
      title="系统序列图"
      class="paper-diagram-modal"
      style="width:min(1100px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <SequenceDiagramViewer
        v-if="showSequences"
        :key="seqLayoutKey"
        :svg-source="seqSvgSource"
        :download-name="seqDownloadBase"
        :mermaid-url="seqMmdUrl"
        :rubric-gate="seqMeta?.rubric_gate"
        :source-note="seqMeta?.source_note || ''"
        :loading="seqLoading"
        :candidates="seqMeta?.candidates || []"
        :selected-ids="seqSelectedIds"
        :diagrams="seqMeta?.diagrams || []"
        :diagram-index="seqIndex"
        @reload="reloadSeqSvg"
        @apply-selection="onSeqApplySelection"
        @update:diagram-index="onSeqDiagramIndex"
      />
    </n-modal>
    <n-modal
      v-model:show="showActivities"
      preset="card"
      title="系统活动图"
      class="paper-diagram-modal"
      style="width:min(1100px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <ActivityDiagramViewer
        v-if="showActivities"
        :key="actLayoutKey"
        :svg-source="actSvgSource"
        :download-name="actDownloadBase"
        :mermaid-url="actMmdUrl"
        :rubric-gate="actMeta?.rubric_gate"
        :source-note="actMeta?.source_note || ''"
        :loading="actLoading"
        :candidates="actMeta?.candidates || []"
        :selected-ids="actSelectedIds"
        :diagrams="actMeta?.diagrams || []"
        :diagram-index="actIndex"
        @reload="reloadActSvg"
        @apply-selection="onActApplySelection"
        @update:diagram-index="onActDiagramIndex"
      />
    </n-modal>
    <n-modal
      v-model:show="showClasses"
      preset="card"
      title="系统类图"
      class="paper-diagram-modal"
      style="width:min(1280px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <ClassDiagramViewer
        v-if="showClasses"
        :key="classLayoutKey"
        :svg-source="classSvgSource"
        :download-name="classDownloadBase"
        :source-note="classMeta?.source_note || ''"
        :evidence-note="classEvidenceNote"
        :loading="classLoading"
        :display-mode="classDisplayMode"
        :display-modes="classDisplayModes"
        :drawio-url="classDrawioUrl"
        :mermaid-url="classMmdUrl"
        :rubric-gate="classMeta?.rubric_gate"
        @save-layout="saveClassLayout"
        @reset-layout="resetClassLayout"
        @update:display-mode="onClassDisplayMode"
      />
    </n-modal>
    <n-modal
      v-model:show="showUsecases"
      preset="card"
      title="用例图"
      class="paper-diagram-modal"
      style="width:min(1280px,96vw)"
      :content-style="paperDiagramContentStyle"
    >
      <UseCaseDiagramViewer
        v-if="showUsecases"
        :key="ucLayoutKey"
        :svg-source="ucSvgSource"
        :download-name="ucDownloadBase"
        :actor="usecaseActor"
        :actors="usecaseMeta?.actors || []"
        :description="usecaseMeta?.description || ''"
        :source-note="usecaseMeta?.source_note || ''"
        :style-rules="usecaseMeta?.style?.rules_zh || []"
        :mdj-url="ucMdjUrl"
        :drawio-url="ucDrawioUrl"
        :mermaid-url="ucMmdUrl"
        :rubric-gate="usecaseMeta?.rubric_gate"
        :loading="ucLoading"
        @update:actor="onUsecaseActor"
        @reload="reloadUsecases"
      />
    </n-modal>
    <n-modal v-model:show="showTestcases" preset="card" title="软件测试用例" style="width:min(1280px,96vw)">
      <TestcaseViewer
        v-if="showTestcases"
        :columns="tcColumns"
        :rows="tcRows"
        :markdown="tcMarkdown"
        :fields="tcFields"
        :count="tcCount"
        :download-name="tcDownloadBase"
        :loading="tcLoading"
        @update:fields="onTcFields"
        @reload="reloadTestcases"
      />
    </n-modal>
    <n-modal v-model:show="showUsecaseDescriptions" preset="card" title="用例描述表" style="width:min(960px,96vw)">
      <UseCaseDescriptionViewer
        v-if="showUsecaseDescriptions"
        :intro="ucdIntro"
        :source-note="ucdSourceNote"
        :cases="ucdCases"
        :markdown="ucdMarkdown"
        :count="ucdCount"
        :download-name="ucdDownloadBase"
        :loading="ucdLoading"
        :rubric-gate="ucdRubricGate"
        @reload="reloadUsecaseDescriptions"
      />
    </n-modal>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { bindPd } from './bindPd'
import { isDark } from '../../theme'
import CopyIconButton from '../../components/CopyIconButton.vue'
import CodePreview from '../../components/CodePreview.vue'
import ArchitectureDiagramViewer from '../../components/ArchitectureDiagramViewer.vue'
import SequenceDiagramViewer from '../../components/SequenceDiagramViewer.vue'
import ActivityDiagramViewer from '../../components/ActivityDiagramViewer.vue'
import ClassDiagramViewer from '../../components/ClassDiagramViewer.vue'
import ErDiagramViewer from '../../components/ErDiagramViewer.vue'
import ModuleDiagramViewer from '../../components/ModuleDiagramViewer.vue'
import TestcaseViewer from '../../components/TestcaseViewer.vue'
import UseCaseDescriptionViewer from '../../components/UseCaseDescriptionViewer.vue'
import UseCaseDiagramViewer from '../../components/UseCaseDiagramViewer.vue'
import { PAPER_DIAGRAM_CONTENT_STYLE } from '../../components/useDiagramFrameResize'

const paperDiagramContentStyle = PAPER_DIAGRAM_CONTENT_STYLE

const preGenLinksOpen = ref(false)

function shortenLine(s, max = 42) {
  const t = String(s || '').trim()
  if (t.length <= max) return t
  return `${t.slice(0, max)}…`
}

const {
  FILL_UNIT_KIND_ZH, FILL_UNIT_STATUS_ZH, PORTAL_HOME_FALLBACK, TYPE_PAREN_KEY, _runtimeSettled, _tailLines, ack, ackMainPath,
  alreadyBaked, apiCopyText, apiGroupCopyText, apiQuery, apiSmokeBusy, apiSmokeFactoryHint, apiSmokeResult, apiSurface,
  apis, applyFillSnapshot, archDomainDeviant, archOptions, artifactLoading, artifactView, artifactsFrozen, artifactsFrozenReason,
  authEntryDisplay, backendAddr, canDownload, canDownloadAndDeliver, canMarkDelivered, canMarkReady, canUndoDelivery, cancelCurrent,
  catalog, checkCols, checkRows, chromeOptions, collapsedApis, collapsedTables, commitColZh, commitRelZh,
  commitTableZh, confirmDelete, confirmHint, confirmMatch, confirmPreGenerate, currentJob, deleteBlocked,
  deleteBlockedReason, deleting, deliveryBusy, deliveryMark, deviant, displayConf, domCascaderOptions, downloadAndDeliver,
  downloadBlockedReason, downloadZip, downloadZipLabel, entryOptions, erDownloadBase, erDrawioUrl, erMmdUrl, erRubricGate, erGeomHealth, erDisplay, erEntity, erEntityOptions, erLabelSaving,
  erLayoutKey, erLoading, erMode, erSvgSource, exportAllErParts, failedBannerTitle, fetchErSvg, fetchModSvg, fillEventSource,
  fillLiveCols, fillLiveRows, fillLiveSnap, fillLiveSummary, fillLiveVisible, fillPlanCols, fillPlanHint,
  fillPlanLoading, fillPlanRows, filteredApiGroups, filteredLog, form, formatSize, frontendAddr, gateCols,
  gateRows, genState, genSuccessBannerHint, genSuccessBannerTitle, goArtifacts, isApiCollapsed, isTableCollapsed, jobActing,
  jobInFlight, keepDb, keywordHits, labelLooksLatin, layoutOptions, llmOptions, load, loadApis,
  loadArtifactView, loadError, loadErrorCode, loadLog, loadSchema, logFilter, logLoading, logReqSeq,
  logSide, logSides, logText, markDelivery, matchAltsText, matchBusy, matchMeta, matchPath,
  matchPillClass, matchPillText, matchSourceLabel, matchWarnings, modDownloadBase, modFigureIndex, onModFigureIndex, modDrawioUrl, modMmdUrl, modLayoutKey, modLoading, modSvgSource,
  modulesExpandDetails, modulesLayout, modulesMeta, modulesOk, modulesLabelFindings, narrativeDualText, normalizeStepStatus, onArchDomChange, onArtifactView, onDelete,
  onErDisplay, onErEntity, onErMode, onModulesExpandDetails, onModulesLayout, onPathChange, onTcFields, onUsecaseActor, openArchitecture, openClasses, openEr, openFillPlan, openImpl, openModules, copyImpl, captureImpl, refreshImplShots,
  openPreview, openTestcases, openUsecaseDescriptions, openUsecases, openSequences, onSeqApplySelection, onSeqDiagramIndex, openActivities, onActApplySelection, onActDiagramIndex, p, parseMysqlType, passwordHashOptions, pathEntryDeviant, pathSceneDeviant, persistenceDeviant,
  persistenceLabel, persistenceOptions, planSteps, pollFailStreak, pollInFlight, pollSyncHint, pollTimer, portalHomeOptions,
  preGenBusy, preGenReady, preGenStackWarnings, preGenTechDual, proposal, proposalDiff, putErLabelPatch, recommendedArchesText,
  refreshJob, refreshRuntime, reload, reloadArchSvg, reloadSeqSvg, reloadActSvg, reloadClassSvg, saveClassLayout, resetClassLayout, reloadErSvg, saveErView, rerouteErView, resetErLayout, reloadModSvg, reloadTestcases, reloadUsecases, resetMatch, retryCurrent,
  roleSpecText, route, router, rt, rtAction, rtAllBusy, rtAnyBusy, rtAnyLive,
  rtBeLive, rtBothLive, rtBusyBe, rtBusyFe, rtCanRestartAll, rtCanStartAll, rtCanStopAll, rtFeLive,
  rtGenerating, rtPendingAll, rtStartBlockedReason, runApiSmoke, runGenerateJob, runtimeCanStop, runtimeLogView, runtimeStatusLabel,
  runtimeStatusPill, runtimeTransient, saveSoft, sceneOptions, schema, schemaErGapCount, securityDeviant, securityLabel,
  securityOn, securityOptions, showArchitecture, showSequences, showActivities, showClasses, showDelete, showEr, showFillPlan, showJobSteps, showImpl, showModules, implPlain, implShots, implFigures, implShotsOk, implShotImageSrc, implCaptureBusy, implOnlyMissing, implCaptureProgress, implCaptureProgressText, implCreds, implHasStaff, showPreGenerate,
  showSoftBakePanel, showSpec, showTestcases, showUsecaseDescriptions, showUsecases, smokeDetailFromAxios, smokeDetailText, smokePillClass, smokeRowClass, smokeStatusLabel,
  softApplying, softBakeHint, softSaving, softThemeWireStyle, softVisualWireStyle, specText, startFillEvents, startGenerate,
  startPoll, statusLabel, statusPill, stepStatusLabel, stepStatusMark, stopFillEvents, stopPoll, tab,
  tableCopyText, thesisDbExportBusy, showThesisDbExport, thesisDbExportKind, thesisDbExportPayload, thesisDbExportText, thesisDbExportHtml, thesisDbExportPreviewHtml, copyThesisDbExport, downloadThesisDbExport, tcColumns, tcCount, tcDownloadBase, tcFields, tcLoading, tcMarkdown, tcRows,
  themeOptions, toggleApi, toggleTable, toggleUnlock, typeParenMode, typefaceOptions, ucDownloadBase, ucLayoutKey, ucLoading, ucDrawioUrl, ucMmdUrl, ucMdjUrl, ucSvgSource,
  ucdCases, ucdCount, ucdDownloadBase, ucdIntro, ucdLoading, ucdMarkdown, ucdRubricGate, ucdSourceNote,
  undoDelivery, undoDeliveryLabel, unlocked, usecaseActor, usecaseMeta, viewActive, viewEpoch, warningText, zipFileName, zipLockHint,
  reloadUsecaseDescriptions, archDownloadBase, archDrawioUrl, archMmdUrl, archLayoutKey, archLoading, archMeta, archSvgSource,
  seqDownloadBase, seqMmdUrl, seqIndex, seqLayoutKey, seqLoading, seqMeta, seqSelectedIds, seqSvgSource,
  actDownloadBase, actMmdUrl, actIndex, actLayoutKey, actLoading, actMeta, actSelectedIds, actSvgSource,
  classDownloadBase, classDrawioUrl, classMmdUrl, classEvidenceNote, classLayoutKey, classLoading, classMeta, classSvgSource,
  classDisplayMode, classDisplayModes, onClassDisplayMode,
} = bindPd()

const preGenMaterialWeak = computed(() => {
  const d = proposalDiff.value
  if (!d) return false
  const weak = (d.review_proposal?.length || 0) + (d.unmatched_proposal?.length || 0)
  const matched = d.matched?.length || 0
  if (d.needs_review) return true
  if (weak === 0) return false
  return weak >= matched || weak >= 3
})

watch(showPreGenerate, (open) => {
  if (!open) return
  const d = proposalDiff.value
  // 有待核/弱匹配时默认展开解释；全覆盖时收起，避免弹窗被长文撑爆
  preGenLinksOpen.value = !!(d?.unmatched_proposal?.length || d?.review_proposal?.length)
})
</script>
