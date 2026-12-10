/** 汉字与数字/字母之间不留空格（表 3.1→表3.1，使用 Vue →使用Vue）。
 * 题注「表4.1 分类表（en）」保留普通空格；勿用不间断空格（Word 显示为°）。
 */
export function squeezeCjkAlnumSpaces(text) {
  return String(text || '')
    .replace(/([\u4e00-\u9fff])[ \t]+(?=[A-Za-z0-9])/g, '$1')
    .replace(/([A-Za-z0-9.])[ \t]+(?=[\u4e00-\u9fff])/g, '$1')
    .replace(/(表\d+\.\d+)([\u4e00-\u9fff]+表)/g, '$1 $2')
}

/**
 * Word/WPS 认的 CF_HTML：部分环境只吃带 Fragment 标记的 HTML，
 * 纯 text/html 粘贴后常见格子拦腰断词。
 */
export function toCfHtml(html) {
  const src = String(html || '')
  if (!src) return ''
  const pad = (n) => String(n).padStart(10, '0')
  const headerTpl =
    'Version:0.9\r\n' +
    'StartHTML:<<<<<<<1\r\n' +
    'EndHTML:<<<<<<<2\r\n' +
    'StartFragment:<<<<<<<3\r\n' +
    'EndFragment:<<<<<<<4\r\n'
  const body =
    '<html><body>\r\n<!--StartFragment-->' +
    src +
    '<!--EndFragment-->\r\n</body></html>'
  // 先用占位算长度，再回填十位偏移
  const startHTML = headerTpl.length
  const startFrag =
    startHTML + body.indexOf('<!--StartFragment-->') + '<!--StartFragment-->'.length
  const endFrag = startHTML + body.indexOf('<!--EndFragment-->')
  const endHTML = startHTML + body.length
  const header = headerTpl
    .replace('<<<<<<<1', pad(startHTML))
    .replace('<<<<<<<2', pad(endHTML))
    .replace('<<<<<<<3', pad(startFrag))
    .replace('<<<<<<<4', pad(endFrag))
  return header + body
}

function writeViaExecCommand(html, plain) {
  return new Promise((resolve, reject) => {
    const el = document.createElement('div')
    el.setAttribute('contenteditable', 'true')
    el.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;'
    el.innerHTML = String(html || '')
    document.body.appendChild(el)
    const range = document.createRange()
    range.selectNodeContents(el)
    const sel = window.getSelection()
    sel.removeAllRanges()
    sel.addRange(range)
    try {
      if (!document.execCommand('copy')) throw new Error('execCommand copy failed')
      resolve()
    } catch (e) {
      navigator.clipboard.writeText(plain).then(resolve).catch(reject)
    } finally {
      sel.removeAllRanges()
      el.remove()
    }
  })
}

/** 可贴论文材料：纯文本 / HTML 一律贴边后再进剪贴板（标签名无汉字，整串处理安全）。 */
export async function writeMaterialClipboard({ html = '', text = '' } = {}) {
  const plain = squeezeCjkAlnumSpaces(text)
  const rich = squeezeCjkAlnumSpaces(html)
  if (!plain && !rich) throw new Error('empty')
  if (rich && navigator.clipboard?.write && typeof ClipboardItem !== 'undefined') {
    try {
      await navigator.clipboard.write([
        new ClipboardItem({
          'text/html': new Blob([rich], { type: 'text/html' }),
          'text/plain': new Blob([plain || rich], { type: 'text/plain' }),
        }),
      ])
      return
    } catch {
      // fall through
    }
  }
  if (rich) {
    await writeViaExecCommand(rich, plain || rich)
    return
  }
  await navigator.clipboard.writeText(plain || rich)
}

export async function copyMaterialText(text) {
  const plain = squeezeCjkAlnumSpaces(text)
  if (!plain) throw new Error('empty')
  await navigator.clipboard.writeText(plain)
}
