<template>
  <div>
    <p v-if="artifactsFrozen" class="small muted artifacts-frozen-hint">
      工程重新生成中 · 导出类操作暂不可用
    </p>

    <!-- 质检交付：工作台 + 产物排障 -->
    <template v-if="pane === 'delivery'">
      <DeliveryWorkbench
        :project-id="p.id"
        :delivery-review="p.delivery_review || {}"
        :disabled="artifactsFrozen || !p.workspace_path"
        :can-download="canDownload"
        :download-blocked-reason="downloadBlockedReason"
        :gate-cols="gateCols"
        :gate-rows="gateRows"
        :check-cols="checkCols"
        :check-rows="checkRows"
        :copy-gate-hits="copyGateHits"
        :show-scrub-copy="copyGateNeedsScrub"
        :scrub-busy="copyScrubBusy"
        :scrub-copy="scrubStudentCopy"
        :reload="refreshDeliveryReviewPanel"
        :apply-review="applyDeliveryReviewPanel"
        :go-generate="() => { tab = 'generate' }"
        @scrub="scrubStudentCopy"
      />
    </template>

    <!-- 论文材料主轨：库表 / 论文图 / API（答辩 PPT 已升为主轨独立步） -->
    <template v-else>
      <p class="small muted mb-12">
        对着实包写论文用：库表与 E-R、系统设计/需求/测试图、学生端 API。写完再去「质检交付」打包给老师。
      </p>
      <n-tabs v-model:value="artifactView" type="line" size="small" @update:value="onArtifactView">
          <n-tab-pane name="db" tab="数据库">
            <div class="artifact-pane stack">
              <ContentLoading v-if="artifactLoading && !schema" :rows="4" compact />
              <template v-else>
              <div class="row" style="justify-content:space-between;align-items:center;gap:12px">
                <div class="small">
                  <span class="muted">库名</span> · <span class="mono">{{ p.db_name || '—' }}</span>
                  <CopyIconButton v-if="p.db_name" :text="p.db_name" tip="复制库名" />
                  <span class="pill" :class="schema ? 'pill-green' : 'pill-neutral'" style="margin-left:8px">
                    {{ schema ? '已解析' : (p.workspace_path ? '暂无表结构' : '未生成') }}
                  </span>
                </div>
                <div class="row" style="margin:0;gap:8px;flex-wrap:wrap">
                  <label v-if="schema?.tables?.length" class="type-mode-switch small">
                    <n-switch v-model:value="typeParenMode" size="small" :disabled="artifactsFrozen" />
                    <span class="muted">{{ typeParenMode ? '类型 varchar(60)' : '类型分列 varchar | 60' }}</span>
                  </label>
                  <n-button
                    size="small"
                    :disabled="!schema?.tables?.length || artifactsFrozen"
                    :loading="thesisDbExportBusy"
                    :title="artifactsFrozen ? artifactsFrozenReason : '同源 schema.sql · 预览概念/逻辑/物理设计，再复制或下载'"
                    @click="openThesisDbExport"
                  >库表论文稿</n-button>
                  <n-button
                    size="small"
                    :disabled="!schema?.tables?.length || artifactsFrozen"
                    :loading="erLoading"
                    :title="artifactsFrozen ? artifactsFrozenReason : undefined"
                    @click="openEr"
                  >E-R 图</n-button>
                </div>
              </div>
              <div class="small muted">数据表结构（物理全量）· 概念/逻辑/物理设计同源 schema.sql · 中文名保存进列 COMMENT（英文列名不动）· 有建议可直接确认 · 库设计阶段在此补洞</div>
              <template v-if="schema?.tables?.length">
                <div class="small">
                  物理全量 <strong>{{ schemaTableSummary.physical }}</strong> 张
                  <span class="muted">（业务 {{ schemaTableSummary.business }} · 辅助 {{ schemaTableSummary.shell }}）</span>
                  <span class="muted"> · 概念实体 <strong>{{ schemaTableSummary.comfort_n }}</strong></span>
                  <span :class="schemaTableSummary.comfort_ok ? 'muted' : 'text-danger'">
                    （{{ schemaTableSummary.comfort_ok ? '符合' : '不符合' }} 6~15）
                  </span>
                  <span
                    v-if="schemaErGapCount > 0"
                    class="pill pill-amber"
                    style="margin-left:8px"
                    :title="schemaErGapTitle"
                  >中文缺口 {{ schemaErGapCount }}</span>
                  <span v-else class="pill pill-green" style="margin-left:8px">中文名齐全</span>
                </div>
                <div class="table-list">
                  <div v-for="t in schema.tables" :key="t.name" class="table-card">
                    <div
                      class="table-card-hd"
                      :class="{ collapsed: isTableCollapsed(t.name) }"
                      role="button"
                      tabindex="0"
                      :title="isTableCollapsed(t.name) ? '展开列' : '折叠列'"
                      @click="toggleTable(t.name)"
                      @keyup.enter="toggleTable(t.name)"
                    >
                      <span class="table-caret" aria-hidden="true">{{ isTableCollapsed(t.name) ? '▸' : '▾' }}</span>
                      <span class="mono">{{ t.name }}</span>
                      <span class="zh-edit-wrap" @click.stop>
                        <input
                          class="zh-edit table-zh"
                          :class="{ 'zh-gap': labelLooksLatin(t.label || t.name) }"
                          :value="t.label || ''"
                          :placeholder="t.name"
                          :disabled="artifactsFrozen || erLabelSaving"
                          :title="artifactsFrozen ? artifactsFrozenReason : '改中文实体名'"
                          @keydown.enter.prevent="($event) => commitTableZh(t, $event.target)"
                        />
                        <button
                          type="button"
                          class="zh-ok-btn"
                          :disabled="artifactsFrozen || erLabelSaving"
                          title="保存中文名"
                          aria-label="保存中文名"
                          @mousedown.prevent
                          @click="($event) => commitTableZh(t, $event.currentTarget.previousElementSibling)"
                        >
                          <svg viewBox="0 0 24 24" width="12" height="12" aria-hidden="true">
                            <path fill="currentColor" d="M9.55 17.6 4.9 12.95l1.4-1.4 3.25 3.25 7.15-7.15 1.4 1.4z" />
                          </svg>
                        </button>
                      </span>
                      <span class="small muted">{{ t.columns?.length || 0 }} 列</span>
                      <CopyIconButton class="table-copy" :text="tableCopyText(t)" tip="复制本表（可贴 Word 转表格）" />
                    </div>
                    <ul
                      v-show="!isTableCollapsed(t.name)"
                      class="table-cols"
                      :class="{ 'split-type': !typeParenMode }"
                    >
                      <li class="table-cols-hd">
                        <span>字段名</span>
                        <span>中文名</span>
                        <span>类型</span>
                        <span v-if="!typeParenMode">长度</span>
                      </li>
                      <li v-for="c in t.columns" :key="c.name" :class="{ pk: c.pk, fk: c.fk }">
                        <span class="col-name">{{ c.name }}</span>
                        <span class="zh-edit-wrap zh-edit-wrap--col">
                          <input
                            class="zh-edit col-zh"
                            :class="{
                              // 有建议中文未点勾时 label 仍是英文：必须标黄，否则徽章有缺口、格子却不黄
                              'zh-gap': !c.page_missing && labelLooksLatin(c.label || c.name),
                              'zh-unbound': c.page_missing && !colZhDisplay(c),
                            }"
                            :value="colZhDisplay(c)"
                            :placeholder="colZhPlaceholder(c)"
                            :disabled="artifactsFrozen || erLabelSaving"
                            :title="colZhTitle(c)"
                            @keydown.enter.prevent="($event) => commitColZh(t, c, $event.target)"
                          />
                          <button
                            type="button"
                            class="zh-ok-btn"
                            :disabled="artifactsFrozen || erLabelSaving"
                            title="保存中文名（写入 COMMENT）"
                            aria-label="保存中文名"
                            @mousedown.prevent
                            @click="($event) => commitColZh(t, c, $event.currentTarget.previousElementSibling)"
                          >
                            <svg viewBox="0 0 24 24" width="12" height="12" aria-hidden="true">
                              <path fill="currentColor" d="M9.55 17.6 4.9 12.95l1.4-1.4 3.25 3.25 7.15-7.15 1.4 1.4z" />
                            </svg>
                          </button>
                          <span v-if="c.page_missing && !colZhDisplay(c)" class="zh-unbound-note">库注释未写 · 可留英文</span>
                          <span v-else-if="c.suggested_zh && labelLooksLatin(c.label || c.name)" class="zh-unbound-note">建议 · 点勾写入</span>
                        </span>
                        <template v-if="typeParenMode">
                          <span class="col-type muted">{{ parseMysqlType(c.type).full }}</span>
                        </template>
                        <template v-else>
                          <span class="col-type muted">{{ parseMysqlType(c.type).base }}</span>
                          <span class="col-len muted">{{ parseMysqlType(c.type).len || '—' }}</span>
                        </template>
                      </li>
                    </ul>
                  </div>
                </div>
                <div v-if="schema.relations?.length" class="rel-list">
                  <div class="parse-sec-hd">推断联系</div>
                  <p class="small muted" style="margin:0 0 8px">
                    联系名须两端实体在图上；类型为推荐值，可选手改（1 / n / m）。
                  </p>
                  <div v-for="(r, i) in schema.relations" :key="i" class="rel-row">
                    <span class="mono">{{ r.left }}</span>
                    <select
                      class="zh-edit rel-card"
                      :value="r.card_left || '1'"
                      :disabled="artifactsFrozen || erLabelSaving"
                      :title="cardTitle(r, 'left')"
                      @change="($event) => commitRelCard(r, 'card_left', $event.target.value)"
                    >
                      <option v-for="c in cardOptions" :key="`L-${c}`" :value="c">{{ c }}</option>
                    </select>
                    —〈
                    <span class="zh-edit-wrap zh-edit-wrap--rel">
                      <input
                        class="zh-edit rel-zh"
                        :class="{ 'zh-gap': labelLooksLatin(r.label || r.name) }"
                        :value="r.label || r.name || ''"
                        :placeholder="r.name"
                        :disabled="artifactsFrozen || erLabelSaving"
                        :title="artifactsFrozen ? artifactsFrozenReason : '改中文联系名（两端实体须可见）'"
                        @keydown.enter.prevent="($event) => commitRelZh(r, $event.target)"
                      />
                      <button
                        type="button"
                        class="zh-ok-btn"
                        :disabled="artifactsFrozen || erLabelSaving"
                        title="保存中文名"
                        aria-label="保存中文名"
                        @mousedown.prevent
                        @click="($event) => commitRelZh(r, $event.currentTarget.previousElementSibling)"
                      >
                        <svg viewBox="0 0 24 24" width="12" height="12" aria-hidden="true">
                          <path fill="currentColor" d="M9.55 17.6 4.9 12.95l1.4-1.4 3.25 3.25 7.15-7.15 1.4 1.4z" />
                        </svg>
                      </button>
                    </span>
                    〉—
                    <select
                      class="zh-edit rel-card"
                      :value="r.card_right || 'n'"
                      :disabled="artifactsFrozen || erLabelSaving"
                      :title="cardTitle(r, 'right')"
                      @change="($event) => commitRelCard(r, 'card_right', $event.target.value)"
                    >
                      <option v-for="c in cardOptions" :key="`R-${c}`" :value="c">{{ c }}</option>
                    </select>
                    <span class="mono">{{ r.right }}</span>
                    <span class="small muted">via {{ r.via }}</span>
                  </div>
                </div>
              </template>
              <p v-else class="small muted">生成工作区后可查看表结构与 E-R 图。</p>
              </template>
            </div>

          </n-tab-pane>

          <n-tab-pane name="thesis" tab="论文材料">
            <div class="artifact-pane stack">
              <ContentLoading v-if="artifactLoading" :rows="2" compact block />
              <template v-else-if="thesisSurface === 'overrides'">
                <div class="row mb-8" style="justify-content:space-between;align-items:center;gap:8px">
                  <n-button size="small" quaternary @click="closeThesisOverrides">← 返回材料卡</n-button>
                  <span class="small muted">只改展示文字与材料勾选；重 bake 后补丁会叠回</span>
                </div>
                <OverridesTab />
              </template>
              <template v-else>
              <p class="small muted mb-8">
                贴说明书用：系统设计（功能模块图 / 系统逻辑架构图 / 系统类图 / 系统序列图 / 系统活动图）· 需求分析（用例图 / 用例描述表）· 系统测试（软件测试用例）。模块图按身份时以交付菜单为叶子真源，开题「功能模块划分为」只辅助命名（未交付模块不进图，差项以弱提醒施工清单列出、不挡导出）；架构图按交付角色画 B/S 分层；类图实体与外键来自 schema.sql，属性/方法与可见性来自 bake 包 Java（六种关系线、零交叉；默认论文示例可切代码全量，拖拽后回拉重选折线），并与开题 domain.schema 对照；序列图固定 3 张核心功能（可勾选），四槽位与六条画法，文案取自 bake；活动图固定 3 张（可与序列同勾选），三泳道用户/控制器/数据库，判断条件写在菱形外侧箭头上；用例图按角色走查交付菜单；用例描述表从交付菜单与开题选用 4 个主路径并对照实包操作；测例按交付菜单推导，不发明功能。
              </p>
              <div class="row mb-8" style="justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                <n-button
                  size="small"
                  type="primary"
                  secondary
                  :loading="thesisAuditBusy"
                  :disabled="artifactsFrozen || !p.workspace_path"
                  title="确定性规则 + 可选大模型假宣称扫描；只审不改图"
                  @click="runThesisDiagramAudit"
                >论文图对账</n-button>
                <span class="small muted">有 Key 时补假宣称扫描；无 Key 只跑规则闸。不改图、不每 bake 自动打。</span>
              </div>
              <div v-if="thesisAuditBusy" class="panel panel-quiet mb-8">
                <div class="panel-bd">
                  <LongOpWait
                    title="正在对账论文图…"
                    :phases="thesisAuditPhases"
                    :phase-seconds="[20, 45, 30]"
                    hint="规则闸与假宣称扫描进行中"
                  />
                </div>
              </div>
              <div v-if="thesisAuditReport" class="banner mb-8" :class="thesisAuditMustFix.length ? 'fail' : ''">
                <h4>
                  对账
                  <span class="pill" :class="thesisAuditMustFix.length ? 'pill-red' : 'pill-green'" style="margin-left:6px">
                    须改 {{ thesisAuditMustFix.length }}
                  </span>
                  <span class="pill pill-amber" style="margin-left:4px">
                    待核 {{ thesisAuditVerify.length }}
                  </span>
                  <template v-if="thesisAuditReport.llm_used"> · 含 LLM</template>
                  <template v-else-if="thesisAuditReport.llm_skip_reason"> · 仅规则</template>
                </h4>
                <p class="small">{{ thesisAuditReport.summary }}</p>
                <p v-if="!thesisAuditReport.llm_used && thesisAuditReport.llm_skip_reason" class="small muted">
                  {{ thesisAuditReport.llm_skip_reason }} · 规则闸仍有效；配 Key 后可补 LLM 扫描。
                </p>
                <p class="small muted" style="margin:4px 0 0">
                  <strong>须改</strong>＝规则闸须处理；
                  <strong>待核</strong>＝打开材料卡核对。「去处理」进手调。
                </p>
                <div v-if="thesisAuditMustFix.length" style="margin-top:10px">
                  <h4 style="margin:0 0 6px;font-size:13px">须改 · {{ thesisAuditMustFix.length }}</h4>
                  <ul class="small" style="margin:0;padding-left:1.2em">
                    <li v-for="(f, i) in thesisAuditMustFix" :key="'m'+i" style="margin:6px 0">
                      <span class="pill pill-red" style="margin-right:6px">{{ f.badge || '须改' }}</span>
                      <strong>错</strong>
                      <span v-if="f.where" class="muted"> · {{ f.where }}</span>
                      · {{ f.msg }}
                      <div v-if="f.fix || f.goto" class="muted" style="margin-top:2px">
                        <span v-if="f.fix">路径：{{ f.fix }}</span>
                        <a href="#" style="margin-left:8px" @click.prevent="jumpThesisAuditFinding(f)">去处理</a>
                      </div>
                    </li>
                  </ul>
                </div>
                <div v-if="thesisAuditVerify.length" style="margin-top:10px">
                  <h4 style="margin:0 0 6px;font-size:13px">待核 · {{ thesisAuditVerify.length }}</h4>
                  <ul class="small" style="margin:0;padding-left:1.2em">
                    <li v-for="(f, i) in thesisAuditVerify" :key="'v'+i" style="margin:6px 0">
                      <span class="pill pill-amber" style="margin-right:6px">{{ f.badge || '待核' }}</span>
                      <strong>{{ f.level === 'error' ? '错' : (f.level === 'warn' ? '警' : '提示') }}</strong>
                      <span v-if="f.where" class="muted"> · {{ f.where }}</span>
                      · {{ f.msg }}
                      <div v-if="f.fix || f.goto" class="muted" style="margin-top:2px">
                        <span v-if="f.fix">路径：{{ f.fix }}</span>
                        <a href="#" style="margin-left:8px" @click.prevent="jumpThesisAuditFinding(f)">去处理</a>
                      </div>
                    </li>
                  </ul>
                </div>
              </div>
              <div class="thesis-groups">
                <div v-for="g in thesisGroups" :key="g.id" class="thesis-group">
                  <div
                    class="thesis-group-hd"
                    role="button"
                    tabindex="0"
                    @click="toggleThesisGroup(g.id)"
                    @keyup.enter="toggleThesisGroup(g.id)"
                  >
                    <div class="thesis-group-title">
                      <span class="thesis-group-caret" aria-hidden="true">{{ isThesisGroupOpen(g.id) ? '▾' : '▸' }}</span>
                      <span>{{ g.title }}</span>
                      <span class="thesis-group-count">{{ g.cards.length }} 项</span>
                    </div>
                  </div>
                  <div v-show="isThesisGroupOpen(g.id)" class="thesis-group-bd">
                    <div class="thesis-cards">
                      <div v-for="card in g.cards" :key="card.id" class="thesis-card">
                        <div class="thesis-card-hd">
                          <strong>{{ card.title }}</strong>
                          <span class="pill" :class="thesisCardPillClass(card)">
                            {{ thesisCardPillText(card) }}
                          </span>
                        </div>
                        <LongTextCell
                          class="thesis-card-desc"
                          :text="card.desc || ''"
                          :title="card.title || '说明'"
                          empty=""
                          :preview-chars="64"
                        />
                        <div class="thesis-card-actions">
                          <n-button
                            size="small"
                            type="primary"
                            :disabled="!thesisCardOpenable(card) || artifactsFrozen"
                            :loading="card.loading"
                            :title="artifactsFrozen ? artifactsFrozenReason : ((card.id === 'modules' && modulesLabelRed) || thesisRubricRed(card) ? '规则/文案红仍可打开：看 findings 与工厂提示' : undefined)"
                            @click="card.open"
                          >{{ card.action }}</n-button>
                          <n-button
                            v-if="card.overrideSection"
                            size="small"
                            quaternary
                            :disabled="artifactsFrozen"
                            title="在本材料下改展示文字；重 bake 后会叠回"
                            @click="openThesisOverrides(card.overrideSection)"
                          >手调文字</n-button>
                        </div>
                      </div>
                    </div>
                    <div v-if="g.id === 'design' && modulesDeliveryGapWarn" class="banner warn" style="margin:12px 0 0">
                      <h4>开题对账 · 弱提醒（不挡导出）</h4>
                      <p class="small">
                        开题点名、当前交付对不上的模块未进功能模块图
                        <span v-if="modulesDeliveryGapCount">（{{ modulesDeliveryGapCount }} 项）</span>。
                        打开图看施工清单 → 补匹配/能力后重 bake → 图内「重新加载」。
                        不挡导出；完善工厂后同类会变少。
                      </p>
                    </div>
                    <div v-if="g.id === 'design' && modulesLabelRed" class="banner fail" style="margin:12px 0 0">
                      <h4>工厂提示 · 功能模块图文案红</h4>
                      <p class="small">
                        叶子短签未过闸（散文/超长/「模块」尾/角色前缀等），不当可贴论文图发出。
                        findings 标「机器」→ 修工厂
                        <code>backend/app/bake/schema/modules.py</code>
                        清洗；标「手调」→
                        <a href="#" @click.prevent="openThesisOverrides('modules')">手调文字</a>
                        改短签或恢复机器名。热重载后端后打开图可「重新加载」强制重算。
                        仅当交付菜单 / domain.schema 叶子本身错了才重 bake。
                      </p>
                    </div>
                  </div>
                </div>
              </div>
              </template>
            </div>

          </n-tab-pane>

          <n-tab-pane name="api" tab="学生端 API">
            <div class="artifact-pane stack">
              <ContentLoading v-if="artifactLoading && !apis" :rows="4" compact />
              <template v-else>
              <div class="row" style="justify-content:space-between;align-items:center;gap:12px">
                <div class="small">
                  <template v-if="apis">
                    <strong>{{ apis.count }}</strong> 条 ·
                    <span class="muted">{{ apis.controller_count }} 个接口模块</span>
                    <span v-if="apis.flow_marked" class="pill pill-green" style="margin-left:8px">
                      主流程 {{ apis.flow_marked }}
                    </span>
                  </template>
                  <span v-else class="pill pill-neutral">{{ p.workspace_path ? '暂无接口清单' : '未生成' }}</span>
                </div>
                <div class="row" style="margin:0;gap:8px;flex-wrap:nowrap;align-items:center">
                  <n-input
                    v-model:value="apiQuery"
                    size="small"
                    clearable
                    placeholder="筛选路径 / 方法 / 处理函数"
                    style="width:220px;flex:0 0 auto"
                    :disabled="!apis"
                  />
                  <CopyIconButton
                    v-if="apiCopyText"
                    :text="apiCopyText"
                    tip="复制接口地址"
                  />
                </div>
              </div>
              <div class="row api-smoke-creds" style="margin:0;gap:8px;flex-wrap:wrap;align-items:center">
                <span class="small muted" style="flex:0 0 auto">门户登录</span>
                <n-input
                  v-model:value="apiSmokeUsername"
                  size="small"
                  clearable
                  placeholder="用户名"
                  style="width:128px;flex:0 0 auto"
                  :disabled="!apis || apiSmokeBusy"
                  @update:value="onApiSmokeCredFieldEdit"
                />
                <n-input
                  v-model:value="apiSmokePassword"
                  size="small"
                  type="password"
                  show-password-on="click"
                  clearable
                  placeholder="密码"
                  style="width:128px;flex:0 0 auto"
                  :disabled="!apis || apiSmokeBusy"
                  @update:value="onApiSmokeCredFieldEdit"
                />
                <n-select
                  v-model:value="apiSmokeLoginAs"
                  size="small"
                  :options="apiSmokeRoleOptions"
                  label-field="label"
                  value-field="value"
                  style="width:132px;flex:0 0 auto"
                  :disabled="!apis || apiSmokeBusy"
                  @update:value="onApiSmokeLoginAsChange"
                />
                <span
                  class="btn-tip-wrap"
                  style="flex:0 0 auto"
                  :title="apis && p.workspace_path ? '对已启动预览跑主路径探测，不启停进程；验证码由工厂自动拉取' : '需有工作区与接口清单；预览请到运行页启动'"
                >
                  <n-button
                    size="small"
                    type="primary"
                    :loading="apiSmokeBusy"
                    :disabled="!apis || !p.workspace_path"
                    @click="runApiSmoke"
                  >全量冒烟</n-button>
                </span>
              </div>
              <div class="small muted">
                按工作区 Controller 源码列出实有接口（不是 Swagger 运行时文档），便于对照主流程验收；仅供运营端查看，不含于交付包。
                复制为「方法 + 路径」；联调请用「运行」页的后端地址（需先登录预览）。
                「全量冒烟」按本域主路径探测已启动预览（不启停进程；启停在「运行」）。
                凭据条覆盖门户登录；验证码由预览明文回显自动带上，无需手填。
                全量表「可达」= 打到学生后端；业务成败看上方「主流程」。
              </div>
              <div v-if="apiSmokeFactoryHint" class="banner fail" style="margin:0">
                <h4>工厂提示</h4>
                <p class="small">{{ apiSmokeFactoryHint }}</p>
                <div class="row mt-12">
                  <n-button size="small" type="primary" @click="tab = 'runtime'">前往运行</n-button>
                </div>
              </div>
              <div v-if="apiSmokeResult" class="stack" style="gap:10px">
                <div class="row" style="margin:0;gap:8px;flex-wrap:wrap;align-items:center">
                  <span class="pill" :class="apiSmokeResult.ok ? 'pill-green' : 'pill-red'">
                    {{ apiSmokeResult.ok ? '冒烟通过' : '冒烟未过' }}
                  </span>
                  <span class="small muted">{{ apiSmokeResult.summary }}</span>
                </div>
                <div class="row" style="margin:0;gap:8px;flex-wrap:wrap">
                  <span class="pill pill-red">学生失败 {{ apiSmokeResult.student_failures ?? 0 }}</span>
                  <span class="pill pill-amber">工厂错 {{ apiSmokeResult.factory_errors ?? 0 }}</span>
                  <span class="pill pill-neutral">跳过 {{ apiSmokeResult.skipped ?? 0 }}</span>
                </div>
                <div v-if="apiSmokeResult.main_flow?.length" class="table-list">
                  <div class="table-card">
                    <div class="table-card-hd">
                      <span>主流程</span>
                      <span class="small muted">{{ apiSmokeResult.main_flow.length }} 步</span>
                    </div>
                    <ul class="api-cols api-smoke-cols">
                      <li class="api-cols-hd">
                        <span>步骤</span>
                        <span>结果</span>
                        <span>来源</span>
                        <span>说明</span>
                      </li>
                      <li
                        v-for="(s, i) in apiSmokeResult.main_flow"
                        :key="'mf-' + i"
                        :class="smokeRowClass(s)"
                      >
                        <span class="mono">{{ s.name }}</span>
                        <span>
                          <span class="pill" :class="smokePillClass(s)">{{ smokeStatusLabel(s) }}</span>
                        </span>
                        <span class="small">{{ s.error_source || '—' }}</span>
                        <span class="small smoke-detail">{{ smokeDetailText(s) }}</span>
                      </li>
                    </ul>
                  </div>
                </div>
                <div v-if="smokeEndpointGroups.length" class="table-list">
                  <div class="small" style="font-weight:600">
                    全量探测
                    <span class="muted" style="font-weight:500;margin-left:8px">{{ smokeEndpointTotal }} 条 · {{ smokeEndpointGroups.length }} 组 · 失败的组在前并展开</span>
                  </div>
                  <div v-for="g in smokeEndpointGroups" :key="'smoke-' + g.controller" class="table-card">
                    <div
                      class="table-card-hd"
                      :class="{ collapsed: !smokeGroupExpanded(g) }"
                      role="button"
                      tabindex="0"
                      @click="toggleSmokeGroup(g)"
                      @keyup.enter="toggleSmokeGroup(g)"
                    >
                      <span class="table-caret" aria-hidden="true">{{ smokeGroupExpanded(g) ? '▾' : '▸' }}</span>
                      <span class="mono">{{ g.controller }}</span>
                      <span v-if="g.base" class="table-zh mono">{{ g.base }}</span>
                      <span class="small muted">{{ g.endpoints.length }} 条</span>
                      <span class="pill" :class="g.fail ? 'pill-red' : 'pill-green'">失败 {{ g.fail }}</span>
                    </div>
                    <ul v-show="smokeGroupExpanded(g)" class="api-cols api-smoke-cols">
                      <li class="api-cols-hd">
                        <span>方法</span>
                        <span>路径</span>
                        <span>结果</span>
                        <span>说明</span>
                      </li>
                      <li
                        v-for="(e, i) in g.endpoints"
                        :key="g.controller + '-' + i"
                        :class="smokeRowClass(e)"
                      >
                        <span class="api-method" :data-m="e.method">{{ e.method }}</span>
                        <span class="mono api-path">{{ e.filled_path || e.path }}</span>
                        <span>
                          <span class="pill" :class="smokePillClass(e)">{{ smokeStatusLabel(e) }}</span>
                          <span v-if="e.http_status" class="small muted" style="margin-left:6px">{{ e.http_status }}</span>
                        </span>
                        <span class="small smoke-detail">{{ smokeDetailText(e) }}</span>
                      </li>
                    </ul>
                  </div>
                </div>
              </div>
              <div v-if="apis?.api_style_notes?.length" class="small muted" style="padding:10px 12px;border:1px solid var(--border-color);border-radius:8px;line-height:1.55">
                <div style="margin-bottom:6px;color:var(--fg)">
                  <strong>本课题传参风格</strong>
                  <span v-if="apis.api_style" class="mono" style="margin-left:8px">
                    item_ref={{ apis.api_style.item_ref }} · cart_mutate={{ apis.api_style.cart_mutate }}
                  </span>
                  <span
                    v-if="apis.style_mismatch || apis.style_hidden"
                    class="pill pill-amber"
                    style="margin-left:8px"
                    title="源码里仍有与宣称 api_style 不一致的传参变体；清单已按源码实列，未隐藏"
                  >
                    源码变体 {{ apis.style_mismatch || apis.style_hidden }}
                  </span>
                </div>
                <ul style="margin:0;padding-left:1.2em">
                  <li v-for="(n, i) in apis.api_style_notes" :key="i">{{ n }}</li>
                </ul>
              </div>
              <div v-if="apis?.surfaces?.length" class="api-surface-bar row" style="margin:0;gap:6px">
                <button
                  type="button"
                  class="api-chip"
                  :class="{ active: apiSurface === 'all' }"
                  @click="apiSurface = 'all'"
                >全部 {{ apis.count }}</button>
                <button
                  v-for="s in apis.surfaces"
                  :key="s.id"
                  type="button"
                  class="api-chip"
                  :class="{ active: apiSurface === s.id }"
                  @click="apiSurface = s.id"
                >{{ s.label }} {{ s.count }}</button>
              </div>
              <template v-if="filteredApiGroups.length">
                <div class="table-list">
                  <div v-for="g in filteredApiGroups" :key="g.controller" class="table-card">
                    <div
                      class="table-card-hd"
                      :class="{ collapsed: isApiCollapsed(g.controller) }"
                      role="button"
                      tabindex="0"
                      @click="toggleApi(g.controller)"
                      @keyup.enter="toggleApi(g.controller)"
                    >
                      <span class="table-caret" aria-hidden="true">{{ isApiCollapsed(g.controller) ? '▸' : '▾' }}</span>
                      <span class="mono">{{ g.controller }}</span>
                      <span v-if="g.base" class="table-zh mono">{{ g.base }}</span>
                      <span class="small muted">{{ g.endpoints.length }} 条</span>
                      <CopyIconButton
                        class="table-copy"
                        :text="apiGroupCopyText(g)"
                        tip="复制本组地址"
                      />
                    </div>
                    <ul v-show="!isApiCollapsed(g.controller)" class="api-cols">
                      <li class="api-cols-hd">
                        <span>方法</span>
                        <span>路径</span>
                        <span>处理函数</span>
                        <span>面</span>
                        <span>契约</span>
                      </li>
                      <li v-for="(ep, i) in g.endpoints" :key="i">
                        <span class="api-method" :data-m="ep.method">{{ ep.method }}</span>
                        <span class="mono api-path">{{ ep.path }}</span>
                        <span class="muted">{{ ep.handler }}</span>
                        <span class="small">{{ ep.surface_label }}</span>
                        <span>
                          <span
                            v-for="k in ep.flow_keys"
                            :key="k"
                            class="api-flow-tag"
                          >{{ k }}</span>
                          <span v-if="!ep.flow_keys?.length" class="muted">—</span>
                        </span>
                      </li>
                    </ul>
                  </div>
                </div>
              </template>
              <p v-else-if="apis" class="small muted">无匹配接口，试试清空筛选。</p>
              <p v-else class="small muted">生成完成后可在此对照学生端接口清单。</p>
              </template>
            </div>

          </n-tab-pane>
        </n-tabs>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { bindPd } from './bindPd'
import CopyIconButton from '../../components/CopyIconButton.vue'
import ContentLoading from '../../components/ContentLoading.vue'
import LongOpWait from '../../components/LongOpWait.vue'
import LongTextCell from '../../components/LongTextCell.vue'
import DeliveryWorkbench from '../../components/DeliveryWorkbench.vue'

function colZhDisplay(c) {
  const label = String(c?.label || '').trim()
  const suggested = String(c?.suggested_zh || '').trim()
  // 与 labelLooksLatin 同口径（允许 IP/AI 等缩写+中文）
  if (label && !labelLooksLatin(label)) return label
  if (suggested && !labelLooksLatin(suggested)) return suggested
  return label
}

function colZhPlaceholder(c) {
  if (String(c?.suggested_zh || '').trim()) return `建议：${c.suggested_zh}`
  if (c?.page_missing) return '库注释未写 · 可留英文'
  return c?.name || ''
}

function colZhTitle(c) {
  if (artifactsFrozen?.value) return artifactsFrozenReason?.value || ''
  if (String(c?.suggested_zh || '').trim() && /[A-Za-z]/.test(String(c?.label || c?.name || ''))) {
    return '已给建议中文，点勾写入 COMMENT'
  }
  if (c?.page_missing) return '库设计阶段可补中文并写入 COMMENT；无把握可留英文'
  return '改中文属性名（写入 COMMENT）'
}
import OverridesTab from './OverridesTab.vue'

defineProps({
  /** delivery=质检交付工作台；thesis=论文材料主轨 */
  pane: { type: String, default: 'delivery' },
})

const thesisAuditPhases = [
  { key: 'rules', label: '确定性规则闸' },
  { key: 'llm', label: '可选假宣称扫描' },
  { key: 'summary', label: '汇总对账结果' },
]

const THESIS_GROUP_KEY = 'gf.thesisGroupsOpen'
const thesisOpen = ref({ design: true, analysis: false, test: false })
try {
  const raw = localStorage.getItem(THESIS_GROUP_KEY)
  if (raw) {
    const parsed = JSON.parse(raw)
    if (parsed && typeof parsed === 'object') {
      thesisOpen.value = { ...thesisOpen.value, ...parsed }
    }
  }
} catch {
  /* ignore */
}

function isThesisGroupOpen(id) {
  return !!thesisOpen.value[id]
}

function toggleThesisGroup(id) {
  thesisOpen.value = { ...thesisOpen.value, [id]: !thesisOpen.value[id] }
  try {
    localStorage.setItem(THESIS_GROUP_KEY, JSON.stringify(thesisOpen.value))
  } catch {
    /* ignore */
  }
}

const {
  FILL_UNIT_KIND_ZH, FILL_UNIT_STATUS_ZH, PORTAL_HOME_FALLBACK, TYPE_PAREN_KEY, _runtimeSettled, _tailLines, ack, ackMainPath,
  alreadyBaked, apiCopyText, apiGroupCopyText, apiQuery, apiSmokeBusy, apiSmokeFactoryHint, apiSmokeLoginAs,
  apiSmokePassword, apiSmokeResult, apiSmokeRoleOptions, apiSmokeUsername, apiSurface,
  onApiSmokeCredFieldEdit, onApiSmokeLoginAsChange,
  apis, applyFillSnapshot, archDomainDeviant, archOptions, artifactLoading, artifactView, artifactsFrozen, artifactsFrozenReason,
  authEntryDisplay, backendAddr, canDownload, canDownloadAndDeliver, canMarkDelivered, canMarkReady, canUndoDelivery, cancelCurrent,
  catalog, checkCols, checkRows, chromeOptions, collapsedApis, collapsedTables, cardOptions, cardTitle, commitColZh, commitRelCard, commitRelZh,
  commitTableZh, confirmDelete, confirmHint, confirmMatch, confirmPreGenerate, currentJob, deleteBlocked,
  deleteBlockedReason, deleting, deliveryBusy, deliveryMark, deviant, displayConf, domCascaderOptions, downloadAndDeliver,
  downloadBlockedReason, downloadZip, downloadZipLabel, entryOptions, erDownloadBase, erEntity, erEntityOptions, erLabelSaving,
  erLayoutKey, erLoading, erMode, erSvgSource, failedBannerTitle, fetchErSvg, fetchModSvg, fillEventSource,
  fillLiveCols, fillLiveRows, fillLiveSnap, fillLiveSummary, fillLiveVisible, fillPlanCols, fillPlanHint,
  fillPlanLoading, fillPlanRows, filteredApiGroups, filteredLog, form, formatSize, frontendAddr, gateCols,
  copyGateHits, copyGateNeedsScrub, copyScrubBusy, scrubStudentCopy,
  applyDeliveryReviewPanel, refreshDeliveryReviewPanel,
  gateRows, genState, genSuccessBannerHint, genSuccessBannerTitle, goArtifacts, isApiCollapsed, isTableCollapsed, jobActing,
  jobInFlight, keepDb, keywordHits, labelLooksLatin, layoutOptions, llmOptions, load, loadApis,
  loadArtifactView, loadError, loadErrorCode, loadLog, loadSchema, logFilter, logLoading, logReqSeq,
  logSide, logSides, logText, markDelivery, matchAltsText, matchBusy, matchMeta, matchPath,
  matchPillClass, matchPillText, matchSourceLabel, matchWarnings, modDownloadBase, modLayoutKey, modLoading, modSvgSource,
  modulesLayout, modulesMeta, modulesOk, modulesLabelOk, modulesLabelPending, modulesLabelRed, modulesDeliveryGapWarn, modulesDeliveryGapCount, narrativeDualText, normalizeStepStatus, onArchDomChange, onArtifactView, onDelete,
  onErEntity, onErMode, onModulesLayout, onPathChange, onTcFields, openArchitecture, openClasses, openSequences, openActivities, openEr, openFillPlan, openModules,
  openPreview, openTestcases, openThesisOverrides, closeThesisOverrides, openUsecaseDescriptions, openUsecases, p, parseMysqlType, passwordHashOptions, pathEntryDeviant, pathSceneDeviant, persistenceDeviant,
  thesisSurface,
  persistenceLabel, persistenceOptions, planSteps, pollFailStreak, pollInFlight, pollSyncHint, pollTimer, portalHomeOptions,
  preGenBusy, preGenReady, preGenStackWarnings, preGenTechDual, proposal, proposalDiff, putErLabelPatch, recommendedArchesText,
  refreshJob, refreshRuntime, reload, reloadErSvg, reloadModSvg, reloadTestcases, resetMatch, retryCurrent,
  roleSpecText, route, router, rt, rtAction, rtAllBusy, rtAnyBusy, rtAnyLive,
  rtBeLive, rtBothLive, rtBusyBe, rtBusyFe, rtCanRestartAll, rtCanStartAll, rtCanStopAll, rtFeLive,
  rtGenerating, rtPendingAll, rtStartBlockedReason, runApiSmoke, runGenerateJob, runtimeCanStop, runtimeLogView, runtimeStatusLabel,
  runtimeStatusPill, runtimeTransient, saveSoft, sceneOptions, schema, schemaErGapCount, schemaErGapTitle, securityDeviant, securityLabel,
  securityOn, securityOptions, showDelete, showEr, showFillPlan, showJobSteps, showModules, showPreGenerate,
  showSoftBakePanel, showSpec, showTestcases, smokeDetailFromAxios, smokeDetailText, smokePillClass, smokeRowClass, smokeStatusLabel,
  softApplying, softBakeHint, softSaving, softThemeWireStyle, softVisualWireStyle, specText, startFillEvents, startGenerate,
  startPoll, statusLabel, statusPill, stepStatusLabel, stepStatusMark, stopFillEvents, stopPoll, tab,
  tableCopyText, thesisDbExportBusy, openThesisDbExport, schemaTableSummary, tcColumns, tcCount, tcDownloadBase, tcFields, tcLoading, tcMarkdown, tcRows,
  themeOptions, toggleApi, toggleTable, toggleUnlock, typeParenMode, typefaceOptions, ucLoading, ucdLoading, undoDelivery, undoDeliveryLabel,
  unlocked, viewActive, viewEpoch, warningText, zipFileName, zipLockHint, archLoading, classLoading, seqLoading, actLoading,
  archMeta, classMeta, seqMeta, actMeta, usecaseMeta, ucdRubricGate,
  runThesisDiagramAudit, thesisAuditBusy, thesisAuditReport,
} = bindPd()

const smokeGroupOpen = ref({})

watch(apiSmokeResult, () => {
  smokeGroupOpen.value = {}
})

function smokeRowFailed(row) {
  if (!row || row.skip || row.error_source === 'skip') return false
  if (!row.ok) return true
  if (row.business_ok === false) return true
  return false
}

const smokeEndpointGroups = computed(() => {
  const raw = apiSmokeResult.value?.endpoints
  const rows = Array.isArray(raw) ? raw.filter((e) => e && typeof e === 'object') : []
  if (!rows.length) return []
  const lookup = new Map()
  const controllers = apis.value?.controllers
  for (const c of Array.isArray(controllers) ? controllers : []) {
    const eps = Array.isArray(c?.endpoints) ? c.endpoints : []
    for (const ep of eps) {
      if (!ep || typeof ep !== 'object') continue
      lookup.set(`${String(ep.method || '').toUpperCase()} ${ep.path}`, {
        controller: c.controller,
        base: c.base || '',
      })
    }
  }
  const groups = []
  const byName = new Map()
  for (const e of rows) {
    const key = `${String(e.method || '').toUpperCase()} ${e.path}`
    const hit = lookup.get(key)
    const name = String(e.controller || hit?.controller || '未归组')
    let g = byName.get(name)
    if (!g) {
      g = {
        controller: name,
        base: String(hit?.base || ''),
        endpoints: [],
        fail: 0,
      }
      byName.set(name, g)
      groups.push(g)
    } else if (!g.base && hit?.base) {
      g.base = hit.base
    }
    g.endpoints.push(e)
    if (smokeRowFailed(e)) g.fail += 1
  }
  return groups.filter((g) => g.fail > 0).concat(groups.filter((g) => g.fail === 0))
})

const smokeEndpointTotal = computed(() =>
  smokeEndpointGroups.value.reduce((n, g) => n + (g.endpoints?.length || 0), 0),
)

function smokeGroupExpanded(g) {
  const name = g?.controller
  if (name && Object.prototype.hasOwnProperty.call(smokeGroupOpen.value, name)) {
    return !!smokeGroupOpen.value[name]
  }
  return (g?.fail || 0) > 0
}

function toggleSmokeGroup(g) {
  const name = g?.controller
  if (!name) return
  smokeGroupOpen.value = { ...smokeGroupOpen.value, [name]: !smokeGroupExpanded(g) }
}

const thesisAuditFindings = computed(() => {
  const raw = thesisAuditReport.value?.findings
  return Array.isArray(raw) ? raw.filter((f) => f && f.msg) : []
})
const thesisAuditMustFix = computed(() => {
  const raw = thesisAuditReport.value?.must_fix
  if (Array.isArray(raw) && raw.length) return raw.filter((f) => f && f.msg)
  return thesisAuditFindings.value.filter((f) => f.trust === 'must_fix' || f.badge === '须改')
})
const thesisAuditVerify = computed(() => {
  const raw = thesisAuditReport.value?.verify
  if (Array.isArray(raw) && raw.length) return raw.filter((f) => f && f.msg)
  const mustIds = new Set(thesisAuditMustFix.value.map((f) => `${f.where}|${f.msg}`))
  return thesisAuditFindings.value.filter((f) => !mustIds.has(`${f.where}|${f.msg}`))
})

/** 对账 finding → 打开手调并带上字段定位 */
function jumpThesisAuditFinding(f) {
  const goto = String(f?.goto || '').trim()
  const where = String(f?.where || '').trim().toLowerCase()
  const key = goto || where.split(/[\[.]/)[0] || ''
  const hint = {
    query: String(f?.focus_query || '').trim(),
    index: f?.focus_index != null && f?.focus_index !== '' ? Number(f.focus_index) : null,
    key: String(f?.focus_key || '').trim(),
  }
  // 无后端定位时，从 where / 文案再抽一次
  if (!hint.query) {
    const m = where.match(/^[a-z_]+(?:\[\d+\])?\.(.+)$/i)
    if (m) {
      const tail = m[1].split('.').pop()
      if (tail && !['diagrams', 'cases', 'roles', 'root'].includes(tail)) hint.query = tail
      else if (tail === 'root') hint.query = 'root'
      hint.key = m[1]
    }
  }
  if (hint.index == null || Number.isNaN(hint.index)) {
    const im = where.match(/\[(\d+)\]/)
    if (im) hint.index = Number(im[1])
  }
  if (!hint.query) {
    const qm = String(f?.msg || '').match(/[「『]([^」』]{1,48})[」』]/)
    if (qm) hint.query = qm[1]
  }
  const openers = {
    usecase_desc: () => openUsecaseDescriptions(),
    usecase: () => openUsecases(),
    usecases: () => openUsecases(),
    sequence: () => openSequences(),
    sequences: () => openSequences(),
    activity: () => openActivities(),
    activities: () => openActivities(),
    classes: () => openClasses(),
    architecture: () => openArchitecture(),
    modules: () => openModules(),
    testcases: () => openTestcases(),
    er: () => openEr(),
  }
  // 手调优先（有 override section）
  const overrideKeys = new Set([
    'usecase_desc', 'usecase', 'sequence', 'activity', 'classes',
    'architecture', 'modules', 'testcases',
  ])
  if (overrideKeys.has(key)) {
    openThesisOverrides(key === 'usecases' ? 'usecase' : key, hint)
    return
  }
  const open = openers[key]
  if (open) {
    open()
    return
  }
  // 未知 where：至少回到论文材料卡面
  thesisSurface.value = 'cards'
  artifactView.value = 'thesis'
  tab.value = 'thesis'
}

function thesisMetaForCard(card) {
  if (!card) return null
  if (card.id === 'modules') return modulesMeta.value
  if (card.id === 'architecture') return archMeta.value
  if (card.id === 'classes') return classMeta.value
  if (card.id === 'sequences') return seqMeta.value
  if (card.id === 'activities') return actMeta.value
  if (card.id === 'usecases') return usecaseMeta.value
  if (card.id === 'usecase-desc') return ucdRubricGate.value ? { rubric_gate: ucdRubricGate.value } : null
  return null
}

function thesisRubricRed(card) {
  const gate = thesisMetaForCard(card)?.rubric_gate
  return !!(gate && gate.ok === false)
}

function thesisCardOk(card) {
  if (!card) return false
  if (thesisRubricRed(card)) return false
  if (card.id === 'modules') return !!modulesOk.value && !!modulesLabelOk.value
  return !!modulesOk.value
}

/** 文案/规则红仍可打开诊断；可导出仍看 thesisCardOk */
function thesisCardOpenable(card) {
  if (!card) return false
  if (card.id === 'modules') return !!modulesOk.value
  if (thesisMetaForCard(card)) return true
  return thesisCardOk(card)
}

function thesisCardPillClass(card) {
  if (artifactsFrozen.value) return 'pill-amber'
  if (card.id === 'modules' && modulesLabelRed.value) return 'pill-amber'
  if (thesisRubricRed(card)) return 'pill-amber'
  if (card.id === 'modules' && modulesDeliveryGapWarn.value) return 'pill-amber'
  if (thesisCardOk(card)) return 'pill-green'
  return 'pill-neutral'
}

function thesisCardPillText(card) {
  if (artifactsFrozen.value) return '生成中'
  if (card.id === 'modules' && modulesLabelRed.value) return '文案红'
  if (thesisRubricRed(card)) return '规则红'
  if (card.id === 'modules' && modulesLabelPending.value) return '待核验'
  if (card.id === 'modules' && modulesDeliveryGapWarn.value) return '开题差账'
  if (thesisCardOk(card)) return '可导出'
  return p.value?.workspace_path ? '待生成' : '未生成'
}

const thesisGroups = computed(() => [
  {
    id: 'design',
    title: '系统设计',
    cards: [
      {
        id: 'modules',
        title: '功能模块图',
        desc: '按身份 / 按业务 · 开题未交付项弱提醒施工清单 · 复制 PNG / 矢量',
        action: '打开模块图',
        overrideSection: 'modules',
        loading: modLoading.value,
        open: openModules,
      },
      {
        id: 'architecture',
        title: '系统逻辑架构图',
        desc: '角色 → 界面 → Vue → SpringBoot → MySQL · HTTPS · PNG/SVG · Draw.io / Mermaid 同源导出',
        action: '打开架构图',
        overrideSection: 'architecture',
        loading: archLoading.value,
        open: openArchitecture,
      },
      {
        id: 'classes',
        title: '系统类图',
        desc: '三栏 UML（+/-/#）· 关联/依赖/继承/实现/聚合/组合 · 零交叉 · 成员取自 Java · 可拖拽导出',
        action: '打开类图',
        overrideSection: 'classes',
        loading: classLoading.value,
        open: openClasses,
      },
      {
        id: 'sequences',
        title: '系统序列图',
        desc: '固定 3 张 · 勾选交付功能 · 角色/页面/控制器/数据库 · 实线() / 虚线无() · bake 文案',
        action: '打开序列图',
        overrideSection: 'sequence',
        loading: seqLoading.value,
        open: openSequences,
      },
      {
        id: 'activities',
        title: '系统活动图',
        desc: '固定 3 张 · 可与序列同勾选 · 用户/控制器/数据库 · 菱形条件在箭头上 · bake 文案',
        action: '打开活动图',
        overrideSection: 'activity',
        loading: actLoading.value,
        open: openActivities,
      },
    ],
  },
  {
    id: 'analysis',
    title: '需求分析',
    cards: [
      {
        id: 'usecases',
        title: '用例图',
        desc: '按角色（含岗位）· 序号对齐一级圈数 · include/extend · 预览 PNG/SVG · StarUML .mdj',
        action: '打开用例图',
        overrideSection: 'usecase',
        loading: ucLoading.value,
        open: openUsecases,
      },
      {
        id: 'usecase-desc',
        title: '用例描述表',
        desc: '默认 4 个主路径 · 对照交付菜单操作 · 复制可贴 Word',
        action: '打开用例描述',
        overrideSection: 'usecase_desc',
        loading: ucdLoading.value,
        open: openUsecaseDescriptions,
      },
    ],
  },
  {
    id: 'test',
    title: '系统测试',
    cards: [
      {
        id: 'testcases',
        title: '软件测试用例',
        desc: '5～9 字段模板可选（默认 6）· 复制表格 / Markdown',
        action: '打开测试用例',
        overrideSection: 'testcases',
        loading: tcLoading.value,
        open: openTestcases,
      },
    ],
  },
])
</script>
