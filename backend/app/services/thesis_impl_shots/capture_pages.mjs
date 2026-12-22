/**
 * 系统实现静默截图：读 THESIS_IMPL_PLAN，按角色注入 token，打开 path 截 PNG。
 * 依赖工厂 frontend/node_modules/playwright（与 layout smoke 同源）。
 */
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const feRoot =
  process.env.LAYOUT_SMOKE_FE_ROOT ||
  path.resolve(__dirname, '../../../../frontend')
const require = createRequire(path.join(feRoot, 'package.json'))
const { chromium } = require('playwright')

const planPath = process.env.THESIS_IMPL_PLAN
if (!planPath || !fs.existsSync(planPath)) {
  console.error('THESIS_IMPL_PLAN missing')
  process.exit(2)
}
const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'))
const baseURL = String(plan.base_url || '').replace(/\/$/, '')
const outDir = String(plan.out_dir || '')
const progressFile = String(plan.progress_file || '')
const sessions = plan.sessions && typeof plan.sessions === 'object' ? plan.sessions : {}
const shots = Array.isArray(plan.shots) ? plan.shots : []

function writeProgress( partial ) {
  if (!progressFile) return
  try {
    let prev = {}
    if (fs.existsSync(progressFile)) {
      try {
        prev = JSON.parse(fs.readFileSync(progressFile, 'utf8')) || {}
      } catch (_) {
        prev = {}
      }
    }
    const next = {
      ...prev,
      ...partial,
      updated_at: new Date().toISOString(),
    }
    fs.writeFileSync(progressFile, JSON.stringify(next, null, 2) + '\n', 'utf8')
  } catch (_) {}
}

function isLoginUrl(url) {
  const s = String(url || '')
  // hash / history 两种路由
  return (
    /\/(?:admin\/|staff\/)?login(?:\?|#|$)/i.test(s) ||
    /#\/(?:admin\/|staff\/)?login(?:\?|$)/i.test(s)
  )
}

/**
 * 学生包鉴权是 HttpSession：login 回包 token === sessionId，必须写入 Cookie。
 * 只写 localStorage 时 /api/auth/me 无会话 → 被踢回登录页，截图全是登录壳。
 */
async function applySession(context, page, blob, origin, { keepAuthGate = false } = {}) {
  const b = blob && typeof blob === 'object' ? blob : {}
  const token = String(b.token || '')
  const cookies = Array.isArray(b.cookies) ? b.cookies : []
  const jar = []
  if (cookies.length) {
    for (const c of cookies) {
      if (!c || !c.name || c.value == null) continue
      jar.push({
        name: String(c.name),
        value: String(c.value),
        url: origin,
      })
    }
  } else if (token) {
    jar.push({ name: 'JSESSIONID', value: token, url: origin })
  }
  if (jar.length) {
    try {
      await context.addCookies(jar)
    } catch (_) {}
  }
  await page.addInitScript(
    (s) => {
      try {
        localStorage.setItem('token', s.token || '')
        localStorage.setItem('role', s.role || 'user')
        localStorage.setItem('username', s.username || '')
        localStorage.setItem('nickname', s.nickname || '')
        localStorage.setItem('avatarUrl', s.avatarUrl || '')
        localStorage.setItem('profileEditable', s.profileEditable || 'true')
        localStorage.setItem('superAdmin', s.superAdmin || 'false')
        localStorage.setItem('staffPost', s.staffPost || '')
        localStorage.setItem('staffKind', s.staffKind || '')
        localStorage.setItem('sessionOk', '1')
        if (s.keepAuthGate) {
          localStorage.setItem('mustChangePassword', '1')
        } else {
          localStorage.removeItem('mustChangePassword')
          localStorage.removeItem('mustActivateEmail')
        }
      } catch (_) {}
    },
    { ...b, keepAuthGate: !!keepAuthGate },
  )
}

async function assertNotLoginWall(page, rel, keepGate) {
  if (keepGate || /login/i.test(String(rel || ''))) return
  const url = page.url()
  if (isLoginUrl(url)) {
    throw new Error(`落在登录页: ${url}`)
  }
  // 客户端跳转后 URL 偶发仍像业务路径：用登录壳兜底
  let authN = 0
  let mainN = 0
  try {
    authN = await page.locator('.auth-shell').count()
  } catch (_) {}
  try {
    mainN = await page.locator('.layout-main, .el-main, .portal-main, .admin-main').count()
  } catch (_) {}
  if (authN > 0 && mainN === 0) {
    throw new Error(`落在登录页(界面): ${url}`)
  }
}

async function dismissBlockers(page) {
  // 关掉可能挡画面的遮罩/弹层（不影响业务数据）
  try {
    await page.evaluate(() => {
      document.querySelectorAll('.el-loading-mask').forEach((el) => {
        try {
          el.remove()
        } catch (_) {}
      })
      document.querySelectorAll('.el-message-box__wrapper, .el-overlay.is-message-box').forEach((el) => {
        try {
          el.remove()
        } catch (_) {}
      })
      // 点掉右上角 message（不挡主区也清一下）
      document.querySelectorAll('.el-message .el-message__closeBtn').forEach((btn) => {
        try {
          btn.click()
        } catch (_) {}
      })
    })
  } catch (_) {}
  // Esc 关一层 dialog
  try {
    await page.keyboard.press('Escape')
  } catch (_) {}
}

async function settle(page) {
  try {
    await page.waitForLoadState('domcontentloaded', { timeout: 25000 })
  } catch (_) {}
  try {
    await page.waitForLoadState('networkidle', { timeout: 12000 })
  } catch (_) {}
  try {
    await page.waitForSelector(
      '.layout-main, .el-main, .portal-main, .admin-main, .page, main, .el-table, .auth-shell, .force-change, .change-password',
      { timeout: 8000 },
    )
  } catch (_) {}
  // 等常见加载圈消失
  try {
    await page.waitForSelector('.el-loading-mask', { state: 'detached', timeout: 6000 })
  } catch (_) {}
  await dismissBlockers(page)
  // 再等一截：列表/空态渲染
  await page.waitForTimeout(900)
  try {
    await page.waitForLoadState('networkidle', { timeout: 4000 })
  } catch (_) {}
  await dismissBlockers(page)
  await page.waitForTimeout(350)
}

async function main() {
  if (!baseURL || !outDir) {
    console.log(JSON.stringify({ ok: false, detail: 'base_url/out_dir missing' }))
    process.exit(1)
  }
  fs.mkdirSync(outDir, { recursive: true })
  const browser = await chromium.launch({ headless: true })
  const results = []
  writeProgress({
    status: 'running',
    done: 0,
    total: shots.length,
    current_id: '',
    detail: '浏览器已启动',
  })
  try {
    // 普通会话按角色复用；带 keep_auth_gate 的强制改密页单独开 context
    const byRole = new Map()
    for (let i = 0; i < shots.length; i++) {
      const shot = shots[i]
      const role = String(shot.role || 'user')
      const id = String(shot.id || '')
      const rel = String(shot.path || '')
      const outName = String(shot.out || `${id}.png`)
      const keepGate = !!shot.keep_auth_gate
      const t0 = Date.now()
      const row = { id, path: rel, role, out: outName, ok: false }
      writeProgress({
        status: 'running',
        done: i,
        total: shots.length,
        current_id: id,
        detail: `正在截 ${id} ${rel}`,
      })
      let tempSlot = null
      try {
        if (!rel) throw new Error('empty path')
        const sess = sessions[role]
        if (role !== 'anon' && (!sess || !sess.token)) {
          throw new Error(`no session for ${role}`)
        }
        let page
        let context
        if (keepGate) {
          context = await browser.newContext({
            viewport: { width: 1280, height: 800 },
            locale: 'zh-CN',
          })
          page = await context.newPage()
          if (role !== 'anon' && sess) {
            await applySession(context, page, sess, baseURL, { keepAuthGate: true })
          }
          tempSlot = { context, page }
        } else {
          let slot = byRole.get(role)
          if (!slot) {
            context = await browser.newContext({
              viewport: { width: 1280, height: 800 },
              locale: 'zh-CN',
            })
            page = await context.newPage()
            if (role !== 'anon' && sess) {
              await applySession(context, page, sess, baseURL, { keepAuthGate: false })
            }
            slot = { context, page }
            byRole.set(role, slot)
          }
          page = slot.page
          context = slot.context
        }
        const target = rel.startsWith('http')
          ? rel
          : `${baseURL}${rel.startsWith('/') ? '' : '/'}${rel}`
        await page.goto(target, { waitUntil: 'domcontentloaded', timeout: 35000 })
        await settle(page)
        await assertNotLoginWall(page, rel, keepGate)
        const dest = path.join(outDir, outName)
        await page.screenshot({ path: dest, fullPage: true, type: 'png' })
        row.ok = true
        row.ms = Date.now() - t0
      } catch (e) {
        row.ok = false
        row.detail = String(e && e.message ? e.message : e)
        row.ms = Date.now() - t0
      } finally {
        if (tempSlot) {
          try {
            await tempSlot.context.close()
          } catch (_) {}
        }
      }
      results.push(row)
      writeProgress({
        status: 'running',
        done: i + 1,
        total: shots.length,
        current_id: id,
        detail: row.ok ? `已采 ${id}` : `失败 ${id}`,
      })
    }
    for (const slot of byRole.values()) {
      try {
        await slot.context.close()
      } catch (_) {}
    }
  } finally {
    await browser.close()
  }
  const ok = results.length > 0 && results.every((r) => r.ok)
  writeProgress({
    status: ok ? 'done' : 'error',
    done: results.filter((r) => r.ok).length,
    total: shots.length,
    current_id: '',
    detail: ok ? '' : '部分失败',
  })
  console.log(JSON.stringify({ ok, shots: results }))
  process.exit(ok ? 0 : 1)
}

main().catch((e) => {
  writeProgress({
    status: 'error',
    detail: String(e && e.message ? e.message : e),
  })
  console.log(JSON.stringify({ ok: false, detail: String(e && e.message ? e.message : e) }))
  process.exit(1)
})
