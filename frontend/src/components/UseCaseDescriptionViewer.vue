<template>
  <div class="ucd-viewer" :class="{ 'is-dark': isDark }">
    <div class="ucd-toolbar row mb-12">
      <n-button size="small" :loading="loading" @click="$emit('reload')">重新加载</n-button>
      <n-button size="small" type="primary" :disabled="rubricBad" :title="exportBlockTitle" @click="copyAll">复制全文</n-button>
      <n-button size="small" type="primary" secondary :disabled="rubricBad" :title="exportBlockTitle" @click="copyMarkdown">复制 Markdown</n-button>
      <n-button size="small" quaternary :disabled="rubricBad" :title="exportBlockTitle" @click="downloadMd">下载 .md</n-button>
    </div>
    <DiagramRubricBanner :gate="rubricGate" />
    <div class="ucd-frame">
      <ContentLoading v-if="loading && !cases.length" :rows="4" compact />
      <template v-else>
        <p v-if="intro" class="ucd-intro">{{ intro }}</p>
        <div v-for="(c, i) in cases" :key="c.id || i" class="ucd-case">
          <p class="ucd-cap">
            （{{ i + 1 }}）{{ c.name }}功能的用例说明，见表{{ c.table_no }}所示。
          </p>
          <div class="ucd-table-hd">
            <p class="ucd-table-title">表{{ c.table_no }} “{{ c.name }}”的用例描述表</p>
            <button
              type="button"
              class="ucd-copy-one"
              :disabled="rubricBad"
              :title="exportBlockTitle || '复制本表'"
              aria-label="复制本表"
              @click="copyOne(c, i)"
            >
              <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
                <path
                  fill="currentColor"
                  d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"
                />
              </svg>
            </button>
          </div>
          <table class="ucd-table thesis-three-line">
            <tbody>
              <tr>
                <th>用例名称</th>
                <td>{{ c.name }}</td>
              </tr>
              <tr>
                <th>执行者</th>
                <td>{{ c.actor }}</td>
              </tr>
              <tr>
                <th>简要说明</th>
                <td>{{ c.summary }}</td>
              </tr>
              <tr>
                <th>基本事件流</th>
                <td>
                  <ol class="ucd-flow">
                    <li v-for="(step, si) in c.flow || []" :key="si">{{ step }}</li>
                  </ol>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="!cases.length" class="small muted" style="padding:16px">暂无用例描述</p>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { message } from '../api'
import ContentLoading from './ContentLoading.vue'
import DiagramRubricBanner from './DiagramRubricBanner.vue'
import { isDark } from '../theme'
import {
  copyMaterialText,
  squeezeCjkAlnumSpaces,
  writeMaterialClipboard,
} from '../utils/zhCopy'
import {
  escapeHtml,
  kvTableHtml,
  wordCellParagraphs,
  wrapWordHtml,
} from '../utils/thesisTableHtml'

const props = defineProps({
  intro: { type: String, default: '' },
  sourceNote: { type: String, default: '' },
  cases: { type: Array, default: () => [] },
  markdown: { type: String, default: '' },
  count: { type: Number, default: 0 },
  downloadName: { type: String, default: 'usecase-descriptions' },
  loading: { type: Boolean, default: false },
  rubricGate: { type: Object, default: null },
})

const rubricBad = computed(() => props.rubricGate && props.rubricGate.ok === false)
const exportBlockTitle = computed(() =>
  rubricBad.value ? String(props.rubricGate?.note || '论文图规则红，不可导出') : undefined,
)

defineEmits(['reload'])

const fileBase = computed(
  () =>
    String(props.downloadName || 'usecase-descriptions').replace(/\.(md|txt)$/i, '') ||
    'usecase-descriptions',
)

const pStyle = 'margin:0 0 8pt;color:#000;font-size:12pt;font-family:宋体,SimSun,serif'

function htmlForOneCase(c, i) {
  const flowHtml = wordCellParagraphs(
    (c.flow || []).map((s, si) => `${si + 1}. ${escapeHtml(s)}`),
  )
  return [
    `<p style="${pStyle}">${escapeHtml(
      squeezeCjkAlnumSpaces(`（${i + 1}）${c.name}功能的用例说明，见表${c.table_no}所示。`),
    )}</p>`,
    `<p style="${pStyle};text-align:center">${escapeHtml(
      squeezeCjkAlnumSpaces(`表${c.table_no} “${c.name}”的用例描述表`),
    )}</p>`,
    kvTableHtml([
      ['用例名称', escapeHtml(c.name)],
      ['执行者', escapeHtml(c.actor)],
      ['简要说明', escapeHtml(c.summary)],
      ['基本事件流', flowHtml],
    ]),
  ].join('')
}

function plainForOneCase(c, i) {
  return [
    squeezeCjkAlnumSpaces(`（${i + 1}）${c.name}功能的用例说明，见表${c.table_no}所示。`),
    squeezeCjkAlnumSpaces(`表${c.table_no} “${c.name}”的用例描述表`),
    `用例名称\t${c.name}`,
    `执行者\t${c.actor}`,
    `简要说明\t${c.summary}`,
    `基本事件流\t${(c.flow || []).map((s, si) => `${si + 1}. ${s}`).join('\n')}`,
  ].join('\n')
}

function htmlForWord() {
  const parts = []
  if (props.intro) {
    parts.push(`<p style="${pStyle}">${escapeHtml(props.intro)}</p>`)
  }
  for (let i = 0; i < (props.cases || []).length; i++) {
    parts.push(htmlForOneCase(props.cases[i], i))
  }
  return wrapWordHtml(parts.join(''))
}

function plainText() {
  const lines = []
  if (props.intro) lines.push(props.intro, '')
  for (let i = 0; i < (props.cases || []).length; i++) {
    lines.push(plainForOneCase(props.cases[i], i), '')
  }
  return lines.join('\n')
}

async function copyHtmlText(html, text) {
  try {
    await writeMaterialClipboard({ html, text })
    message.success('已复制')
  } catch {
    try {
      await copyMaterialText(text)
      message.warning('已复制为纯文本')
    } catch {
      message.error('复制失败')
    }
  }
}

async function copyAll() {
  await copyHtmlText(htmlForWord(), plainText())
}

async function copyOne(c, i) {
  await copyHtmlText(wrapWordHtml(htmlForOneCase(c, i)), plainForOneCase(c, i))
}

async function copyMarkdown() {
  try {
    await copyMaterialText(props.markdown || '')
    message.success('已复制 Markdown')
  } catch {
    message.error('复制失败')
  }
}

function downloadMd() {
  const blob = new Blob([squeezeCjkAlnumSpaces(props.markdown || '')], {
    type: 'text/markdown;charset=utf-8',
  })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `${fileBase.value}.md`
  a.click()
  URL.revokeObjectURL(a.href)
}
</script>

<style scoped>
.ucd-toolbar {
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.ucd-frame {
  max-height: 72vh;
  overflow: auto;
  border: 1px solid var(--line);
  background: var(--surface-2, #fafafa);
  padding: 16px;
}
.ucd-intro {
  margin: 0 0 16px;
  font-size: 14px;
  line-height: 1.6;
}
.ucd-case {
  margin-bottom: 20px;
}
.ucd-cap {
  margin: 0 0 8px;
  font-size: 13px;
  line-height: 1.5;
}
.ucd-table-hd {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 22px;
  margin: 0 0 8px;
  padding: 0 28px;
}
.ucd-table-title {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  text-align: center;
  font-weight: 600;
}
.ucd-copy-one {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}
.ucd-copy-one:hover:not(:disabled) {
  color: var(--ink);
  background: var(--surface-2);
}
.ucd-copy-one:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.ucd-viewer.is-dark .ucd-copy-one:hover:not(:disabled) {
  background: #1e293b;
  color: #e8eef2;
}
.ucd-table {
  font-size: 13px;
  margin: 0;
}
.ucd-table th,
.ucd-table td {
  padding: 8px 10px;
  vertical-align: top;
  text-align: left;
}
.ucd-table th {
  width: 96px;
  text-align: center;
}
.ucd-flow {
  margin: 0;
  padding-left: 1.25em;
}
.ucd-flow li {
  margin: 2px 0;
}
/* 预览跟测例同一套日夜；复制 Word 仍走 htmlForWord 白底黑字 */
.ucd-viewer.is-dark .ucd-frame {
  background: #0f161e;
  border-color: #334155;
  color: #e8eef2;
}
.ucd-viewer.is-dark .ucd-intro,
.ucd-viewer.is-dark .ucd-cap,
.ucd-viewer.is-dark .ucd-table-title {
  color: inherit;
}
.ucd-viewer.is-dark .ucd-table {
  color: inherit;
}
</style>
