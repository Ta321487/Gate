/**
 * 运营台超长文案：列表只留一行摘要，全文走弹层。
 * 禁止把长正文塞进 Naive ellipsis tooltip / native title。
 * 表格 render 用 `longTextCellNode`（见 components/longTextCellNode.js）。
 */

/** 超过此长度（或含换行）视为长文 → 「查看全文」 */
export const LONG_TEXT_PREVIEW_CHARS = 72

export function normalizeLongText(value) {
  return String(value ?? '').trim()
}

export function isLongDisplayText(value, limit = LONG_TEXT_PREVIEW_CHARS) {
  const raw = String(value ?? '')
  if (/[\r\n]/.test(raw)) return true
  return normalizeLongText(raw).length > limit
}

/** 单行预览；不截断时返回原文压白后的一行 */
export function previewLongText(value, limit = LONG_TEXT_PREVIEW_CHARS) {
  const raw = String(value ?? '')
    .replace(/\s+/g, ' ')
    .trim()
  if (!raw) return ''
  return raw.length > limit ? `${raw.slice(0, limit)}…` : raw
}
