/** 答辩 PPT 页内 figure → 可预览 src（与 SlidePreview / ComparePane 同源）。 */
export function resolvePptFigureSrc(fig, projectId, api) {
  if (!fig || fig.missing) return ''
  if (fig.url) return fig.url
  if (fig.path && projectId) {
    return `/api/projects/${projectId}/defense-ppt/figures/${fig.path}`
  }
  if (fig.project_svg === 'modules' && projectId && api?.modulesSvgUrl) {
    return api.modulesSvgUrl(projectId, { layout: 'identity' })
  }
  if (fig.project_svg === 'er' && projectId && api?.erSvgUrl) {
    return api.erSvgUrl(projectId, { mode: 'total' })
  }
  return ''
}
