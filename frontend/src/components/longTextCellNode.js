import { h } from 'vue'
import LongTextCell from './LongTextCell.vue'
import { LONG_TEXT_PREVIEW_CHARS } from '../longTextDisplay'

/**
 * 表格 / h() 用长文单元格。
 * @param {unknown} value
 * @param {{ title?: string, empty?: string, previewChars?: number }} [opts]
 */
export function longTextCellNode(value, opts = {}) {
  return h(LongTextCell, {
    text: value == null ? '' : String(value),
    title: opts.title || '全文',
    empty: opts.empty || '—',
    previewChars: opts.previewChars ?? LONG_TEXT_PREVIEW_CHARS,
  })
}
