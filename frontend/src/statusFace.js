/**
 * 工厂控制台跨页状态脸（短/长）唯一真源。
 * opsShared / deliveryReadiness / deliveryStages 只引用这里，禁止平行造词。
 */

/** 人工履约标记（与机器可下载分层） */
export const DELIVERY_MARK_LABEL = {
  none: '未标记',
  ready: '已审待发',
  delivered: '已发出',
}

/** 生成失败页头：按任务原文里的检查名，先匹配更具体的。 */
const BAKE_FAIL_TITLES = [
  ['出包收口未过', ['交付包洁净检查', 'p3lean', 'factory_notes', '工厂注记']],
  ['布局未过', ['布局检查', 'p3layout']],
  ['控件未过', ['控件检查', 'p3controls']],
  ['库表未过', ['库表 3NF', '档案语义列', 'p3n', 'p3ac', 'p3t']],
  ['构建未过', ['编译失败', 'COMPILATION ERROR', 'BUILD FAILURE']],
  ['质量检查未通过', ['质量检查未通过', '门禁未放行', '门禁']],
]

export function bakeFailBannerTitle(error) {
  const err = String(error || '')
  if (err.includes('已取消')) return '任务已取消'
  for (const [title, keys] of BAKE_FAIL_TITLES) {
    if (keys.some((k) => err.includes(k))) return `${title} · 暂不可下载`
  }
  return '生成失败 · 暂不可下载'
}

export const STATUS_FACE = {
  needs_confirm: { full: '待确认匹配', short: '待匹配' },
  ready: { full: '待生成', short: '待生成' },
  generating: { full: '生成中', short: '生成中' },
  generated: { full: '已生成', short: '已生成' },
  failed: { full: '生成失败', short: '生成失败' },
  running: { full: '已生成', short: '已生成' },
  archived: { full: '已归档', short: '已归档' },
  gate_blocked: { full: '已生成 · 门禁未过', short: '门禁未过' },
  review_active: { full: '已生成 · 复审中', short: '复审中' },
  review_closed: { full: '复审已结束', short: '复审已结束' },
  review_none: { full: '未进入复审', short: '未进入复审' },
  repack: { full: '已生成 · 待重打包', short: '待重打包' },
  review_settle: { full: '已生成 · 待结案', short: '待结案' },
  review_revert: { full: '已生成 · 复审回退', short: '复审回退' },
  zip_blocked: { full: '已生成 · 暂不可下', short: '暂不可下' },
  zip_ok: { full: '已生成 · 质检通过', short: '可下载' },
  undelivered: { full: '可下未发', short: '可下未发' },
}
