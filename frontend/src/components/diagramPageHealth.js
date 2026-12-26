/** 当前画面上的交叉 / 重叠。拖动时用这一份，不等保存。 */

function boxOf(g) {
  const hw = Number(g.getAttribute('data-hw')) || 0
  const hh = Number(g.getAttribute('data-hh')) || 0
  let cx = Number(g.getAttribute('data-cx')) || 0
  let cy = Number(g.getAttribute('data-cy')) || 0
  const tr = g.getAttribute('transform') || ''
  const m = /translate\(\s*([-\d.]+)(?:[,\s]+([-\d.]+))?\s*\)/.exec(tr)
  if (m) {
    cx += Number(m[1]) || 0
    cy += Number(m[2]) || 0
  }
  return [cx - hw, cy - hh, cx + hw, cy + hh]
}

function boxes(svg, kind) {
  const out = []
  svg.querySelectorAll(`[data-kind="${kind}"]`).forEach((g) => {
    if (g.hasAttribute('data-cx')) out.push(boxOf(g))
  })
  return out
}

function overlapCount(list, pad = 1) {
  let n = 0
  for (let i = 0; i < list.length; i += 1) {
    const a = list[i]
    for (let j = i + 1; j < list.length; j += 1) {
      const b = list[j]
      if (a[0] < b[2] - pad && b[0] < a[2] - pad && a[1] < b[3] - pad && b[1] < a[3] - pad) n += 1
    }
  }
  return n
}

function orient(o, u, v) {
  return (u[1] - o[1]) * (v[0] - u[0]) - (u[0] - o[0]) * (v[1] - u[1])
}

function segCross(a, b) {
  const p = [a[0], a[1]]
  const q = [a[2], a[3]]
  const r = [b[0], b[1]]
  const s = [b[2], b[3]]
  if ((p[0] === r[0] && p[1] === r[1]) || (p[0] === s[0] && p[1] === s[1])
    || (q[0] === r[0] && q[1] === r[1]) || (q[0] === s[0] && q[1] === s[1])) return false
  return orient(p, q, r) * orient(p, q, s) < 0 && orient(r, s, p) * orient(r, s, q) < 0
}

function crossCount(segs) {
  let n = 0
  for (let i = 0; i < segs.length; i += 1) {
    for (let j = i + 1; j < segs.length; j += 1) {
      if (segCross(segs[i], segs[j])) n += 1
    }
  }
  return n
}

function outCode(x, y, xmin, ymin, xmax, ymax) {
  let code = 0
  if (x < xmin) code |= 1
  else if (x > xmax) code |= 2
  if (y < ymin) code |= 4
  else if (y > ymax) code |= 8
  return code
}

/** 线段进入框内部才算穿框。贴边、从端口向外走不算。 */
function segCutsBox(seg, box, eps = 1) {
  let x0 = seg[0]
  let y0 = seg[1]
  let x1 = seg[2]
  let y1 = seg[3]
  const xmin = box[0] + eps
  const ymin = box[1] + eps
  const xmax = box[2] - eps
  const ymax = box[3] - eps
  if (xmax <= xmin || ymax <= ymin) return false
  let c0 = outCode(x0, y0, xmin, ymin, xmax, ymax)
  let c1 = outCode(x1, y1, xmin, ymin, xmax, ymax)
  for (let step = 0; step < 8; step += 1) {
    if (c0 === 0 && c1 === 0) return true
    if (c0 & c1) return false
    const code = c0 || c1
    let x = x0
    let y = y0
    if (code & 8) {
      x = x0 + (x1 - x0) * (ymax - y0) / ((y1 - y0) || 1)
      y = ymax
    } else if (code & 4) {
      x = x0 + (x1 - x0) * (ymin - y0) / ((y1 - y0) || 1)
      y = ymin
    } else if (code & 2) {
      y = y0 + (y1 - y0) * (xmax - x0) / ((x1 - x0) || 1)
      x = xmax
    } else {
      y = y0 + (y1 - y0) * (xmin - x0) / ((x1 - x0) || 1)
      x = xmin
    }
    if (code === c0) {
      x0 = x
      y0 = y
      c0 = outCode(x, y, xmin, ymin, xmax, ymax)
    } else {
      x1 = x
      y1 = y
      c1 = outCode(x, y, xmin, ymin, xmax, ymax)
    }
  }
  return false
}

function throughCount(connectors, boxList) {
  let n = 0
  for (const segs of connectors) {
    let hit = false
    for (const seg of segs) {
      for (const box of boxList) {
        if (segCutsBox(seg, box)) {
          hit = true
          break
        }
      }
      if (hit) break
    }
    if (hit) n += 1
  }
  return n
}

function classConnectors(svg) {
  const connectors = []
  const flat = []
  const re = /([ML])\s*([-\d.]+)\s+([-\d.]+)/gi
  svg.querySelectorAll('path.uml-assoc').forEach((path) => {
    const pts = []
    const d = path.getAttribute('d') || ''
    re.lastIndex = 0
    let m = re.exec(d)
    while (m) {
      pts.push([Number(m[2]), Number(m[3])])
      m = re.exec(d)
    }
    const one = []
    for (let i = 0; i < pts.length - 1; i += 1) {
      const seg = [pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]]
      one.push(seg)
      flat.push(seg)
    }
    if (one.length) connectors.push(one)
  })
  return { connectors, flat }
}

function lineConnectors(svg) {
  const connectors = []
  const flat = []
  svg.querySelectorAll('line.er-edge').forEach((line) => {
    const seg = [
      Number(line.getAttribute('x1')),
      Number(line.getAttribute('y1')),
      Number(line.getAttribute('x2')),
      Number(line.getAttribute('y2')),
    ]
    connectors.push([seg])
    flat.push(seg)
  })
  return { connectors, flat }
}

function note(ok, parts) {
  if (ok) return '没有交叉或重叠'
  return `有交叉或重叠 · ${parts.join(' · ')}`
}

/** @param {'class'|'er'} kind */
export function auditLivePage(svg, kind) {
  if (!svg) return null
  if (kind === 'er') {
    const ents = boxes(svg, 'entity')
    const rels = boxes(svg, 'rel')
    const lines = lineConnectors(svg)
    const entOv = overlapCount(ents, 1)
    const diamOv = overlapCount(rels, 2)
    const cross = crossCount(lines.flat)
    const through = throughCount(lines.connectors, ents.concat(rels))
    const ok = entOv === 0 && diamOv === 0 && cross === 0 && through === 0
    const parts = []
    if (entOv) parts.push(`实体叠 ${entOv}`)
    if (diamOv) parts.push(`菱形叠 ${diamOv}`)
    if (through) parts.push(`线穿框 ${through}`)
    if (cross) parts.push(`线交叉 ${cross}`)
    return {
      ok,
      note: note(ok, parts),
      entity_overlap: entOv,
      diamond_overlap: diamOv,
      edge_crossings: cross,
      shape_crossings: through,
    }
  }
  const classBoxes = boxes(svg, 'class')
  const paths = classConnectors(svg)
  const overlap = overlapCount(classBoxes, 1)
  const cross = crossCount(paths.flat)
  const through = throughCount(paths.connectors, classBoxes)
  const ok = overlap === 0 && cross === 0 && through === 0
  const parts = []
  if (through) parts.push(`线穿框 ${through}`)
  if (cross) parts.push(`线交叉 ${cross}`)
  if (overlap) parts.push(`类框重叠 ${overlap}`)
  return { ok, note: note(ok, parts), class_overlap: overlap, edge_crossings: cross, shape_crossings: through }
}
