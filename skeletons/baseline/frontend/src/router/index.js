import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import ForgotPassword from '../views/ForgotPassword.vue'
import ForceChangePassword from '../views/ForceChangePassword.vue'
import Home from '../views/Home.vue'
import Profile from '../views/Profile.vue'
import Notices from '../views/Notices.vue'
import NoticeDetail from '../views/NoticeDetail.vue'
import NoticesAdmin from '../views/admin/NoticesAdmin.vue'
import { APP_DELIVERED } from '../appDelivered.js'
import { hasTrait, getSchema } from '../utils/domainSchema.js'

/** 收货地址簿：仅带 addressBook 特征的交易壳，勿挂到酒店预约等 */
function domainNeedsAddressBook() {
  return hasTrait('addressBook')
}
import { adminLoginPath, isSplitEntry, staffLoginPath } from '../utils/authEntry.js'
import {
  canOpenAdminPath,
  currentStaffPost,
  homePathAfterLogin,
  isWorkerSession,
  workerAllowedPages,
} from '../utils/staffPosts.js'

function portalGuard(_to, _from, next) {
  if (localStorage.getItem('role') !== 'admin') {
    next()
    return
  }
  next(homePathAfterLogin({
    role: 'admin',
    superAdmin: localStorage.getItem('superAdmin') === 'true',
    staffKind: localStorage.getItem('staffKind') || '',
  }))
}

function adminGuard(to, _from, next) {
  if (localStorage.getItem('role') !== 'admin') {
    next('/')
    return
  }
  if (isWorkerSession()) {
    next('/staff')
    return
  }
  const path = String(to.path || '').split('?')[0]
  if (path === '/admin' || path === '/admin/') {
    next()
    return
  }
  if (!canOpenAdminPath(path)) {
    next('/admin/dashboard')
    return
  }
  next()
}

function staffGuard(to, _from, next) {
  if (localStorage.getItem('role') !== 'admin') {
    next(staffLoginPath())
    return
  }
  if (!isWorkerSession()) {
    next(homePathAfterLogin({
      role: 'admin',
      superAdmin: localStorage.getItem('superAdmin') === 'true',
      staffKind: localStorage.getItem('staffKind') || '',
    }))
    return
  }
  const pages = workerAllowedPages(currentStaffPost())
  const leaf = to.path.replace(/^\/staff\/?/, '') || pages[0] || 'tickets'
  if (pages.length && leaf && !pages.includes(leaf) && to.path !== '/staff') {
    next(`/staff/${pages[0]}`)
    return
  }
  next()
}

const staffRoutes = {
  path: '/staff',
  component: () => import('../layouts/WorkLayout.vue'),
  children: [
    { path: '', redirect: () => {
      const pages = workerAllowedPages(currentStaffPost())
      return `/staff/${pages[0] || 'tickets'}`
    } },
    { path: 'tickets', component: () => import('../views/staff/StaffTickets.vue') },
    { path: 'orders', component: () => import('../views/staff/StaffOrders.vue') },
    { path: 'slots', component: () => import('../views/staff/StaffSlots.vue') },
    { path: 'clean', component: () => import('../views/staff/StaffClean.vue') },
  ],
  beforeEnter: staffGuard,
}

function hasCap(id) {
  return (getSchema().capabilities || []).includes(id)
}

function useTicketShell() {
  return hasCap('ticket_flow') && !hasCap('archive')
}

function useArchiveTicketShell() {
  return hasCap('ticket_flow') && hasCap('archive') && !hasCap('order_lines') && !hasCap('slot_reserve')
}

function useOrderShell() {
  return hasCap('order_lines') && hasCap('archive') && !hasCap('ticket_flow') && !hasCap('slot_reserve')
}

function useSlotShell() {
  // TRADE+RESERVE：slotRoutes 已含 orders；允许带 order_lines
  return hasCap('slot_reserve') && hasCap('archive') && !hasCap('ticket_flow')
}

function useArchiveOnlyShell() {
  return hasCap('archive') && !hasCap('ticket_flow') && !hasCap('order_lines') && !hasCap('slot_reserve')
}

/** 浅拷贝路由树：保留 component / beforeEnter，structuredClone 无法克隆函数会白屏 */
function cloneRoutes(routes) {
  return (routes || []).map((r) => {
    const out = { ...r }
    if (r.meta) out.meta = { ...r.meta }
    if (r.props && typeof r.props === 'object') out.props = { ...r.props }
    if (r.children) out.children = cloneRoutes(r.children)
    return out
  })
}

/** 门户补首页 / 消息中心；管理端同步挂 /admin/messages */
function withPortalHub(baseRoutes) {
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const has = (p) => kids.some((c) => c.path === p)
    if (!has('home')) {
      kids.splice(1, 0, {
        path: 'home',
        component: () => import('../views/user/PortalHome.vue'),
      })
    }
    if (!has('messages')) {
      const noticeIdx = kids.findIndex((c) => c.path === 'notices')
      const at = noticeIdx >= 0 ? noticeIdx : kids.length
      kids.splice(at, 0, {
        path: 'messages',
        component: () => import('../views/user/Messages.vue'),
      })
    }
    
    if (has('archive') && !has('archive/item/:id')) {
      const archIdx = kids.findIndex((c) => c.path === 'archive')
      kids.splice(archIdx >= 0 ? archIdx + 1 : kids.length, 0, {
        path: 'archive/item/:id',
        component: () => import('../views/user/ArchiveItemDetail.vue'),
      })
    }
    const style = String(APP_DELIVERED?.portalHomeStyle || '').trim()
    const red = kids.find((c) => c.path === '' && c.redirect != null)
    if (red) {
      if (style === 'editorial' || style === 'mall') {
        red.redirect = '/home'
      } else {
        const home = String(APP_DELIVERED?.schema?.labels?.userHomePath || '').trim()
        if (home.startsWith('/')) red.redirect = home
      }
    }
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'messages')) {
    const dashIdx = adminKids.findIndex((c) => c.path === 'dashboard')
    const at = dashIdx >= 0 ? dashIdx + 1 : 1
    adminKids.splice(at, 0, {
      path: 'messages',
      component: () => import('../views/user/Messages.vue'),
    })
  }
  return routes
}

/** 留言板路由：有 guestbook 能力时挂门户与管理端入口 */
function withGuestbookRoutes(baseRoutes) {
  if (!hasCap('guestbook')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'guestbook')) {
    const noticeIdx = kids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : kids.length
    kids.splice(at, 0, {
      path: 'guestbook',
      component: () => import('../views/Guestbook.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'guestbook')) {
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'guestbook',
      component: () => import('../views/admin/GuestbookAdmin.vue'),
    })
  }
  return routes
}

/** 条下评论管理：有 item_comment 时挂管理端入口（详情区在 ArchiveBrowse） */
function withItemCommentRoutes(baseRoutes) {
  if (!hasCap('item_comment')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'item-comments')) {
    const gbIdx = adminKids.findIndex((c) => c.path === 'guestbook')
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = gbIdx >= 0 ? gbIdx : (noticeIdx >= 0 ? noticeIdx : adminKids.length)
    adminKids.splice(at, 0, {
      path: 'item-comments',
      component: () => import('../views/admin/ItemCommentAdmin.vue'),
    })
  }
  return routes
}



/** 站内消息模板：有 message_template 时挂管理端（总管） */
function withMessageTemplateRoutes(baseRoutes) {
  if (!hasCap('message_template')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'message-templates')) {
    const auditIdx = adminKids.findIndex((c) => c.path === 'audit-logs')
    const gbIdx = adminKids.findIndex((c) => c.path === 'guestbook')
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = auditIdx >= 0 ? auditIdx : gbIdx >= 0 ? gbIdx : noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'message-templates',
      component: () => import('../views/admin/MessageTemplatesAdmin.vue'),
    })
  }
  return routes
}

/** 图书荐购：有 book_suggest 时挂门户与管理端 */
function withBookSuggestRoutes(baseRoutes) {
  if (!hasCap('book_suggest')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'book-suggest')) {
    const ticketsIdx = kids.findIndex((c) => c.path === 'tickets')
    const at = ticketsIdx >= 0 ? ticketsIdx : kids.length
    kids.splice(at, 0, {
      path: 'book-suggest',
      component: () => import('../views/user/BookSuggest.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'book-suggest')) {
    const ticketsIdx = adminKids.findIndex((c) => c.path === 'tickets')
    const at = ticketsIdx >= 0 ? ticketsIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'book-suggest',
      component: () => import('../views/admin/BookSuggestAdmin.vue'),
    })
  }
  return routes
}

/** 驿站货架 / 寄件 */
function withParcelExtraRoutes(baseRoutes) {
  const needShelf = hasCap('parcel_shelf')
  const needShip = hasCap('parcel_ship')
  if (!needShelf && !needShip) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (needShip && kids && !kids.some((c) => c.path === 'parcel-ship')) {
    const ticketsIdx = kids.findIndex((c) => c.path === 'tickets')
    const at = ticketsIdx >= 0 ? ticketsIdx : kids.length
    kids.splice(at, 0, {
      path: 'parcel-ship',
      component: () => import('../views/user/ParcelShip.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (needShelf && !adminKids.some((c) => c.path === 'parcel-shelf')) {
      adminKids.push({
        path: 'parcel-shelf',
        component: () => import('../views/admin/ParcelShelfAdmin.vue'),
      })
    }
    if (needShip && !adminKids.some((c) => c.path === 'parcel-ship')) {
      const ticketsIdx = adminKids.findIndex((c) => c.path === 'tickets')
      const at = ticketsIdx >= 0 ? ticketsIdx : adminKids.length
      adminKids.splice(at, 0, {
        path: 'parcel-ship',
        component: () => import('../views/admin/ParcelShipAdmin.vue'),
      })
    }
  }
  return routes
}

/** 周排班：有 staff_roster 时挂管理端（总管） */
function withStaffRosterRoutes(baseRoutes) {
  if (!hasCap('staff_roster')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'staff-roster')) {
    const usersIdx = adminKids.findIndex((c) => c.path === 'users')
    const at = usersIdx >= 0 ? usersIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'staff-roster',
      component: () => import('../views/admin/StaffRosterAdmin.vue'),
    })
  }
  return routes
}

/** 会议室设备字典：有 room_equipment 时挂管理端（总管） */
function withRoomEquipmentRoutes(baseRoutes) {
  if (!hasCap('room_equipment')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'equipment-dict')) {
    const archIdx = adminKids.findIndex((c) => c.path === 'archive')
    const at = archIdx >= 0 ? archIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'equipment-dict',
      component: () => import('../views/admin/EquipmentDictAdmin.vue'),
    })
  }
  return routes
}

/** 操作审计日志：有 audit_log 时挂管理端（总管） */
function withAuditLogRoutes(baseRoutes) {
  if (!hasCap('audit_log')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'audit-logs')) {
    const gbIdx = adminKids.findIndex((c) => c.path === 'guestbook')
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = gbIdx >= 0 ? gbIdx : noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'audit-logs',
      component: () => import('../views/admin/AuditLogsAdmin.vue'),
    })
  }
  return routes
}

/** 内容举报管理：有 content_report 时挂管理端 */
function withContentReportRoutes(baseRoutes) {
  if (!hasCap('content_report')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'content-reports')) {
    const gbIdx = adminKids.findIndex((c) => c.path === 'guestbook')
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = gbIdx >= 0 ? gbIdx + 1 : noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'content-reports',
      component: () => import('../views/admin/ContentReportsAdmin.vue'),
    })
  }
  return routes
}

/** 博客友情链接管理：友情链接功能 */
function withBlogFriendLinkRoutes(baseRoutes) {
  if (!getSchema()?.contentThicken?.friendLinks) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'blog-friend-links')) {
    const catIdx = adminKids.findIndex((c) => c.path === 'categories')
    const at = catIdx >= 0 ? catIdx + 1 : adminKids.length
    adminKids.splice(at, 0, {
      path: 'blog-friend-links',
      component: () => import('../views/admin/BlogFriendLinksAdmin.vue'),
    })
  }
  return routes
}


function withHelpRoutes(baseRoutes) {
  if (!getSchema()?.uxCrosscut?.help) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'help')) {
    kids.push({ path: 'help', component: () => import('../views/Help.vue') })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'help')) {
    adminKids.push({ path: 'help', component: () => import('../views/admin/HelpAdmin.vue') })
  }
  return routes
}


function withFileRoutes(baseRoutes) {
  if (!getSchema()?.uxCrosscut?.files) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'files')) {
    adminKids.push({ path: 'files', component: () => import('../views/admin/FilesAdmin.vue') })
  }
  return routes
}


function withCommissionRoutes(baseRoutes) {
  if (!getSchema()?.uxCrosscut?.commission) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'commissions')) {
    adminKids.push({ path: 'commissions', component: () => import('../views/admin/CommissionAdmin.vue') })
  }
  return routes
}

/** AI 助手：对话页 + 管理端知识库 */
function withAiAssistantRoutes(baseRoutes) {
  if (!hasCap('ai_assistant')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'ai-assistant')) {
    const noticeIdx = kids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : kids.length
    kids.splice(at, 0, {
      path: 'ai-assistant',
      component: () => import('../views/AiAssistant.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'ai-knowledge')) {
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'ai-knowledge',
      component: () => import('../views/admin/AiKnowledgeAdmin.vue'),
    })
  }
  return routes
}

/** 问卷：有 survey 能力时挂门户与管理端入口 */
function withSurveyRoutes(baseRoutes) {
  if (!hasCap('survey')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    add('survey/forms', () => import('../views/SurveyForms.vue'))
    add('survey/fill/:id', () => import('../views/SurveyFill.vue'))
    add('survey/thanks/:id', () => import('../views/SurveyThanks.vue'))
    add('survey/mine', () => import('../views/SurveyMine.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'survey/forms')) {
      adminKids.push({
        path: 'survey/forms',
        component: () => import('../views/admin/SurveyFormsAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'survey/stats')) {
      adminKids.push({
        path: 'survey/stats',
        component: () => import('../views/admin/SurveyStatsAdmin.vue'),
      })
    }
  }
  return routes
}

/** 投票评选：有 vote 能力时挂门户与管理端入口 */
function withVoteRoutes(baseRoutes) {
  if (!hasCap('vote')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    add('vote/campaigns', () => import('../views/VoteCampaigns.vue'))
    add('vote/cast/:id', () => import('../views/VoteCast.vue'))
    add('vote/poster/:id', () => import('../views/VotePoster.vue'))
    add('vote/mine', () => import('../views/VoteMine.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'vote/candidates')) {
      adminKids.push({
        path: 'vote/candidates',
        component: () => import('../views/admin/VoteCandidatesAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'vote/results')) {
      adminKids.push({
        path: 'vote/results',
        component: () => import('../views/admin/VoteResultsAdmin.vue'),
      })
    }
  }
  return routes
}

/** 文库：有 doclib 能力时挂门户与管理端入口 */
function withDoclibRoutes(baseRoutes) {
  if (!hasCap('doclib')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    add('doc/browse', () => import('../views/DocBrowse.vue'))
    add('doc/mine', () => import('../views/DocMine.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'doc/files')) {
      adminKids.push({
        path: 'doc/files',
        component: () => import('../views/admin/DocFilesAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'doc/logs')) {
      adminKids.push({
        path: 'doc/logs',
        component: () => import('../views/admin/DocLogsAdmin.vue'),
      })
    }
  }
  return routes
}

/** 时间银行：有 timebank 能力时挂门户与管理端入口 */
function withTimebankRoutes(baseRoutes) {
  if (!hasCap('timebank')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    add('tb/account', () => import('../views/TimebankAccount.vue'))
    add('tb/ledger', () => import('../views/TimebankLedger.vue'))
    add('tb/rank', () => import('../views/TimebankRank.vue'))
    add('tb/catalog', () => import('../views/TimebankCatalog.vue'))
    add('tb/appeal', () => import('../views/TimebankAppeal.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'tb/accounts')) {
      adminKids.push({
        path: 'tb/accounts',
        component: () => import('../views/admin/TimebankAccountsAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'tb/ledger')) {
      adminKids.push({
        path: 'tb/ledger',
        component: () => import('../views/admin/TimebankLedgerAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'tb/catalog')) {
      adminKids.push({
        path: 'tb/catalog',
        component: () => import('../views/admin/TimebankCatalogAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'tb/appeals')) {
      adminKids.push({
        path: 'tb/appeals',
        component: () => import('../views/admin/TimebankAppealsAdmin.vue'),
      })
    }
  }
  return routes
}

/** 本地签章：有 e_sign 能力时挂门户与管理端 */
function withESignRoutes(baseRoutes) {
  if (!hasCap('e_sign')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    if (!kids.some((c) => c.path === 'e-sign')) {
      kids.push({ path: 'e-sign', component: () => import('../views/ESignMine.vue') })
    }
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'e-sign')) {
    adminKids.push({
      path: 'e-sign',
      component: () => import('../views/admin/ESignAdmin.vue'),
    })
  }
  return routes
}

/** 进销存：有 stock_io 能力时挂管理端入出库 */
function withStockIoRoutes(baseRoutes) {
  if (!hasCap('stock_io')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'stock/moves')) {
      adminKids.push({
        path: 'stock/moves',
        component: () => import('../views/admin/StockMovesAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'stock/ledger')) {
      adminKids.push({
        path: 'stock/ledger',
        component: () => import('../views/admin/StockLedgerAdmin.vue'),
      })
    }
  }
  return routes
}

/** 借用族加厚：额度 / 占用 / 材料清单。有对应能力才挂路由。 */
function withBorrowThickenRoutes(baseRoutes) {
  const needLedger = hasCap('balance_ledger')
  const needOccupy = hasCap('occupy_span')
  const needMaterial = hasCap('material_check')
  const needLostClue = hasCap('lost_clue')
  const needBlacklist = !!getSchema().applyBlacklist
  const needReserveBlacklist = !!getSchema().reserveBlacklist
  if (!needLedger && !needOccupy && !needMaterial && !needLostClue && !needBlacklist && !needReserveBlacklist) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    if (needLedger) {
      add('balance/mine', () => import('../views/BalanceMine.vue'))
      add('balance/ledger', () => import('../views/BalanceLedgerMine.vue'))
    }
    if (needOccupy) add('occupy/mine', () => import('../views/OccupyMine.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    const addAdmin = (path, loader) => {
      if (!adminKids.some((c) => c.path === path)) adminKids.push({ path, component: loader })
    }
    if (needLedger) {
      addAdmin('balance/accounts', () => import('../views/admin/BalanceAccountsAdmin.vue'))
      addAdmin('balance/ledger', () => import('../views/admin/BalanceLedgerAdmin.vue'))
    }
    if (needOccupy) addAdmin('occupy', () => import('../views/admin/OccupyAdmin.vue'))
    if (needMaterial) addAdmin('material/checklist', () => import('../views/admin/MaterialChecklistAdmin.vue'))
    if (hasCap('lost_clue')) addAdmin('lost/clues', () => import('../views/admin/LostCluesAdmin.vue'))
    if (getSchema().applyBlacklist) {
      addAdmin('apply/blacklist', () => import('../views/admin/ApplyBlacklistAdmin.vue'))
    }
    if (getSchema().reserveBlacklist) {
      addAdmin('reserve/blacklist', () => import('../views/admin/ReserveBlacklistAdmin.vue'))
    }
  }
  return routes
}

/** 影院选座：有 seat_select 时挂场次与座位图；默认剥购物车/地址簿。材料点名购物车（seatSelectKeepCart）则保留 /cart。 */
function withSeatSelectRoutes(baseRoutes) {
  if (!hasCap('seat_select')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const keepCart = !!getSchema()?.seatSelectKeepCart
    for (let i = kids.length - 1; i >= 0; i -= 1) {
      const p = kids[i].path
      if (p === 'addresses' || (p === 'cart' && !keepCart)) kids.splice(i, 1)
    }
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) kids.push({ path, component: loader })
    }
    add('seats/shows', () => import('../views/SeatShows.vue'))
    add('seats/map/:id', () => import('../views/SeatMap.vue'))
  }
  return routes
}

/** 在线考试：有 exam 能力时挂门户与管理端入口 */
function withExamRoutes(baseRoutes) {
  if (!hasCap('exam')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids) {
    const add = (path, loader) => {
      if (!kids.some((c) => c.path === path)) {
        kids.push({ path, component: loader })
      }
    }
    add('exam/papers', () => import('../views/ExamPapers.vue'))
    add('exam/attempts', () => import('../views/ExamAttempts.vue'))
    add('exam/take/:id', () => import('../views/ExamTake.vue'))
    add('exam/practice', () => import('../views/ExamPractice.vue'))
    add('exam/rank', () => import('../views/ExamRank.vue'))
    add('exam/wrongbook', () => import('../views/ExamWrongbook.vue'))
    add('exam/certificate/:id', () => import('../views/ExamCertificate.vue'))
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'exam/questions')) {
      adminKids.push({
        path: 'exam/questions',
        component: () => import('../views/admin/ExamQuestionsAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'exam/papers')) {
      adminKids.push({
        path: 'exam/papers',
        component: () => import('../views/admin/ExamPapersAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'exam/mark')) {
      adminKids.push({
        path: 'exam/mark',
        component: () => import('../views/admin/ExamMarkAdmin.vue'),
      })
    }
  }
  return routes
}

/** 教务成绩：登记、课内名次、CSV。教务成绩模块启用时注册。 */
function withGradeScoreRoutes(baseRoutes) {
  if (!getSchema().gradeScores) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'grade/scores')) {
    kids.push({
      path: 'grade/scores',
      component: () => import('../views/GradeScoresMine.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'grade/scores')) {
    adminKids.push({
      path: 'grade/scores',
      component: () => import('../views/admin/GradeScoresAdmin.vue'),
    })
  }
  return routes
}

/** 资助公示/发放旁路岛：登记、台账、公示查阅。资助模块启用时注册。 */
function withFundIslandRoutes(baseRoutes) {
  if (!getSchema().fundIsland) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'fund/publicity')) {
    kids.push({
      path: 'fund/publicity',
      component: () => import('../views/user/FundPublicity.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    if (!adminKids.some((c) => c.path === 'fund/publicity')) {
      adminKids.push({
        path: 'fund/publicity',
        component: () => import('../views/admin/FundPublicityAdmin.vue'),
      })
    }
    if (!adminKids.some((c) => c.path === 'fund/disburse')) {
      adminKids.push({
        path: 'fund/disburse',
        component: () => import('../views/admin/FundDisburseAdmin.vue'),
      })
    }
  }
  return routes
}

/** 房源成交台账：带看跟进办结后登记成交。房源模块启用时注册。 */
function withListingDealRoutes(baseRoutes) {
  if (!getSchema().listingDeal) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'listing/deal')) {
    adminKids.push({
      path: 'listing/deal',
      component: () => import('../views/admin/ListingDealAdmin.vue'),
    })
  }
  return routes
}

/** 收藏夹：有 favorites 能力时挂门户入口 */
function withFavoritesRoutes(baseRoutes) {
  if (!hasCap('favorites')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'favorites')) {
    const cartIdx = kids.findIndex((c) => c.path === 'cart')
    const at = cartIdx >= 0 ? cartIdx : kids.length
    kids.splice(at, 0, {
      path: 'favorites',
      component: () => import('../views/user/MyFavorites.vue'),
    })
  }
  return routes
}

/** 一对一私信：有 dm 能力时挂门户 + 管理端（办理岗回复） */
function withDmRoutes(baseRoutes) {
  if (!hasCap('dm')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'dm')) {
    const msgIdx = kids.findIndex((c) => c.path === 'messages')
    const at = msgIdx >= 0 ? msgIdx : kids.length
    kids.splice(at, 0, {
      path: 'dm',
      component: () => import('../views/user/Dm.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'dm')) {
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const ordersIdx = adminKids.findIndex((c) => c.path === 'orders')
    const at = noticeIdx >= 0 ? noticeIdx : ordersIdx >= 0 ? ordersIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'dm',
      component: () => import('../views/user/Dm.vue'),
    })
  }
  return routes
}

/** 我的主帖：archive.userPublish 时挂门户入口 */
function withMyArchiveRoutes(baseRoutes) {
  const archive = getSchema()?.entities?.archive || {}
  if (!archive.userPublish) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'my-archive')) {
    const archIdx = kids.findIndex((c) => c.path === 'archive')
    const at = archIdx >= 0 ? archIdx + 1 : kids.length
    kids.splice(at, 0, {
      path: 'my-archive',
      component: () => import('../views/user/MyArchive.vue'),
    })
  }
  return routes
}

/** 浏览历史：有 browse_history 能力时挂门户入口 */
function withBrowseHistoryRoutes(baseRoutes) {
  if (!hasCap('browse_history')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'browse-history')) {
    const favIdx = kids.findIndex((c) => c.path === 'favorites')
    const at = favIdx >= 0 ? favIdx : kids.length
    kids.splice(at, 0, {
      path: 'browse-history',
      component: () => import('../views/user/BrowseHistory.vue'),
    })
  }
  return routes
}

/** 监测打卡：有 archive_log 时挂管理端列表 */
function withArchiveLogRoutes(baseRoutes) {
  if (!hasCap('archive_log')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'archive-logs')) {
    const archIdx = adminKids.findIndex((c) => c.path === 'archive')
    const at = archIdx >= 0 ? archIdx + 1 : adminKids.length
    adminKids.splice(at, 0, {
      path: 'archive-logs',
      component: () => import('../views/admin/ArchiveLogsAdmin.vue'),
    })
  }
  return routes
}

/** 优惠券：领取 / 我的券 / 管理端 */
function withCouponRoutes(baseRoutes) {
  if (!hasCap('coupon')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'coupons')) {
    const cartIdx = kids.findIndex((c) => c.path === 'cart')
    const at = cartIdx >= 0 ? cartIdx : kids.length
    kids.splice(at, 0, {
      path: 'coupons',
      component: () => import('../views/user/MyCoupons.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'coupons')) {
    const ordIdx = adminKids.findIndex((c) => c.path === 'orders')
    const at = ordIdx >= 0 ? ordIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'coupons',
      component: () => import('../views/admin/CouponsAdmin.vue'),
    })
  }
  return routes
}

/** 订单评价：用户列表 + 管理端回复 */
function withOrderReviewRoutes(baseRoutes) {
  if (!hasCap('order_review')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'order-reviews')) {
    const ordIdx = kids.findIndex((c) => c.path === 'orders')
    const at = ordIdx >= 0 ? ordIdx + 1 : kids.length
    kids.splice(at, 0, {
      path: 'order-reviews',
      component: () => import('../views/user/MyOrderReviews.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'order-reviews')) {
    const ordIdx = adminKids.findIndex((c) => c.path === 'orders')
    const at = ordIdx >= 0 ? ordIdx + 1 : adminKids.length
    adminKids.splice(at, 0, {
      path: 'order-reviews',
      component: () => import('../views/admin/OrderReviewsAdmin.vue'),
    })
  }
  return routes
}

/** 在档案+单据壳上追加预约/订单子路由（多主路径，避免再抄一整套 routes） */
function withExtraBizRoutes(baseRoutes, { order = false, slot = false } = {}) {
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const admin = routes.find((r) => r.path === '/admin')
  const userKids = portal?.children
  const adminKids = admin?.children
  if (!userKids || !adminKids) return routes

  const has = (kids, p) => kids.some((c) => c.path === p)
  if (slot) {
    if (!has(userKids, 'slots')) {
      userKids.splice(2, 0, {
        path: 'slots',
        component: () => import('../views/user/SlotBook.vue'),
      })
    }
    if (!has(userKids, 'reservations')) {
      userKids.splice(3, 0, {
        path: 'reservations',
        component: () => import('../views/user/MyReservations.vue'),
      })
    }
    if (getSchema().patientProfile && !has(userKids, 'patient-profiles')) {
      userKids.push({
        path: 'patient-profiles',
        component: () => import('../views/user/PatientProfiles.vue'),
      })
    }
    if (getSchema().parkingPass && !has(userKids, 'parking-passes')) {
      userKids.push({
        path: 'parking-passes',
        component: () => import('../views/user/ParkingPasses.vue'),
      })
    }
    if (getSchema().parkingPass && !has(adminKids, 'parking-passes')) {
      adminKids.push({
        path: 'parking-passes',
        component: () => import('../views/admin/ParkingPassAdmin.vue'),
      })
    }
    if (!has(adminKids, 'reservations')) {
      adminKids.splice(4, 0, {
        path: 'reservations',
        component: () => import('../views/admin/ReservationsAdmin.vue'),
      })
    }
    if (getSchema().reserveBlacklist) {
      if (!has(userKids, 'reserve/blacklist-appeal')) {
        userKids.push({
          path: 'reserve/blacklist-appeal',
          component: () => import('../views/user/ReserveBlacklistAppeal.vue'),
        })
      }
      if (!has(adminKids, 'reserve/blacklist')) {
        adminKids.push({
          path: 'reserve/blacklist',
          component: () => import('../views/admin/ReserveBlacklistAdmin.vue'),
        })
      }
    }
  }
  if (order) {
    if (!has(userKids, 'cart')) {
      userKids.splice(2, 0, {
        path: 'cart',
        component: () => import('../views/user/Cart.vue'),
      })
    }
    if (!has(userKids, 'orders')) {
      userKids.splice(3, 0, {
        path: 'orders',
        component: () => import('../views/user/MyOrders.vue'),
      })
    }
    if (domainNeedsAddressBook() && !has(userKids, 'addresses')) {
      userKids.splice(4, 0, {
        path: 'addresses',
        component: () => import('../views/user/Addresses.vue'),
      })
    }
    if (!has(adminKids, 'orders')) {
      adminKids.splice(4, 0, {
        path: 'orders',
        component: () => import('../views/admin/OrdersAdmin.vue'),
      })
    }
  }
  return routes
}

const ticketRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  {
    path: '/',
    component: () => import('../layouts/PortalLayout.vue'),
    children: [
      { path: '', redirect: '/tickets' },
      { path: 'tickets', component: () => import('../views/user/MyTickets.vue') },
      { path: 'notices', component: Notices },
      { path: 'notices/:id', component: NoticeDetail },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: portalGuard,
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/TicketDashboard.vue') },
      { path: 'tickets', component: () => import('../views/admin/TicketsAdmin.vue') },
      { path: 'ticket-records', component: () => import('../views/admin/TicketRecordsAdmin.vue') },
      { path: 'users', component: () => import('../views/admin/UsersAdmin.vue') },
      { path: 'online-sessions', component: () => import('../views/admin/OnlineSessionsAdmin.vue') },
      { path: 'invite-codes', component: () => import('../views/admin/InviteCodesAdmin.vue') },
      { path: 'banners', component: () => import('../views/admin/BannersAdmin.vue') },
      { path: 'schedule-jobs', component: () => import('../views/admin/ScheduleJobsAdmin.vue') },
      { path: 'dict', component: () => import('../views/admin/DictAdmin.vue') },
      { path: 'site-settings', component: () => import('../views/admin/SiteSettingsAdmin.vue') },
      { path: 'org', component: () => import('../views/admin/OrgAdmin.vue') },
      { path: 'role-menus', component: () => import('../views/admin/RoleMenusAdmin.vue') },
      { path: 'notices', component: NoticesAdmin },
      { path: 'sites', component: () => import('../views/admin/LookupSitesAdmin.vue') },
      { path: 'types', component: () => import('../views/admin/LookupTypesAdmin.vue') },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: adminGuard,
  },
  staffRoutes,
]

const archiveTicketRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  {
    path: '/',
    component: () => import('../layouts/PortalLayout.vue'),
    children: [
      { path: '', redirect: '/archive' },
      { path: 'archive', component: () => import('../views/user/ArchiveBrowse.vue') },
      { path: 'tickets', component: () => import('../views/user/MyTickets.vue') },
      { path: 'peer-tickets', component: () => import('../views/user/PeerTickets.vue') },
      { path: 'mutual-results', component: () => import('../views/user/MutualResults.vue') },
      { path: 'week', component: () => import('../views/user/WeekCalendar.vue') },
      { path: 'notices', component: Notices },
      { path: 'notices/:id', component: NoticeDetail },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: portalGuard,
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/TicketDashboard.vue') },
      { path: 'archive', component: () => import('../views/admin/ArchiveAdmin.vue') },
      { path: 'categories', component: () => import('../views/admin/CategoriesAdmin.vue') },
      { path: 'tickets', component: () => import('../views/admin/TicketsAdmin.vue') },
      { path: 'ticket-records', component: () => import('../views/admin/TicketRecordsAdmin.vue') },
      { path: 'overdue', component: () => import('../views/admin/OverdueAdmin.vue') },
      { path: 'users', component: () => import('../views/admin/UsersAdmin.vue') },
      { path: 'online-sessions', component: () => import('../views/admin/OnlineSessionsAdmin.vue') },
      { path: 'invite-codes', component: () => import('../views/admin/InviteCodesAdmin.vue') },
      { path: 'banners', component: () => import('../views/admin/BannersAdmin.vue') },
      { path: 'schedule-jobs', component: () => import('../views/admin/ScheduleJobsAdmin.vue') },
      { path: 'dict', component: () => import('../views/admin/DictAdmin.vue') },
      { path: 'site-settings', component: () => import('../views/admin/SiteSettingsAdmin.vue') },
      { path: 'org', component: () => import('../views/admin/OrgAdmin.vue') },
      { path: 'role-menus', component: () => import('../views/admin/RoleMenusAdmin.vue') },
      { path: 'notices', component: NoticesAdmin },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: adminGuard,
  },
  staffRoutes,
]

const orderRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  {
    path: '/',
    component: () => import('../layouts/PortalLayout.vue'),
    children: [
      { path: '', redirect: '/archive' },
      { path: 'archive', component: () => import('../views/user/ArchiveBrowse.vue') },
      {
        path: 'archive/item/:id',
        component: () => import('../views/user/ArchiveItemDetail.vue'),
      },
      { path: 'cart', component: () => import('../views/user/Cart.vue') },
      { path: 'orders', component: () => import('../views/user/MyOrders.vue') },
      { path: 'addresses', component: () => import('../views/user/Addresses.vue') },
      { path: 'notices', component: Notices },
      { path: 'notices/:id', component: NoticeDetail },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: portalGuard,
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/TicketDashboard.vue') },
      { path: 'archive', component: () => import('../views/admin/ArchiveAdmin.vue') },
      { path: 'categories', component: () => import('../views/admin/CategoriesAdmin.vue') },
      { path: 'orders', component: () => import('../views/admin/OrdersAdmin.vue') },
      { path: 'users', component: () => import('../views/admin/UsersAdmin.vue') },
      { path: 'online-sessions', component: () => import('../views/admin/OnlineSessionsAdmin.vue') },
      { path: 'invite-codes', component: () => import('../views/admin/InviteCodesAdmin.vue') },
      { path: 'banners', component: () => import('../views/admin/BannersAdmin.vue') },
      { path: 'schedule-jobs', component: () => import('../views/admin/ScheduleJobsAdmin.vue') },
      { path: 'dict', component: () => import('../views/admin/DictAdmin.vue') },
      { path: 'site-settings', component: () => import('../views/admin/SiteSettingsAdmin.vue') },
      { path: 'org', component: () => import('../views/admin/OrgAdmin.vue') },
      { path: 'role-menus', component: () => import('../views/admin/RoleMenusAdmin.vue') },
      { path: 'notices', component: NoticesAdmin },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: adminGuard,
  },
  staffRoutes,
]

const slotRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  {
    path: '/',
    component: () => import('../layouts/PortalLayout.vue'),
    children: [
      { path: '', redirect: '/archive' },
      { path: 'archive', component: () => import('../views/user/ArchiveBrowse.vue') },
      { path: 'slots', component: () => import('../views/user/SlotBook.vue') },
      { path: 'reservations', component: () => import('../views/user/MyReservations.vue') },
      { path: 'reserve/blacklist-appeal', component: () => import('../views/user/ReserveBlacklistAppeal.vue') },
      { path: 'patient-profiles', component: () => import('../views/user/PatientProfiles.vue') },
      { path: 'parking-passes', component: () => import('../views/user/ParkingPasses.vue') },
      { path: 'orders', component: () => import('../views/user/MyOrders.vue') },
      { path: 'notices', component: Notices },
      { path: 'notices/:id', component: NoticeDetail },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: portalGuard,
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/TicketDashboard.vue') },
      { path: 'archive', component: () => import('../views/admin/ArchiveAdmin.vue') },
      { path: 'categories', component: () => import('../views/admin/CategoriesAdmin.vue') },
      { path: 'reservations', component: () => import('../views/admin/ReservationsAdmin.vue') },
      { path: 'reserve/blacklist', component: () => import('../views/admin/ReserveBlacklistAdmin.vue') },
      { path: 'parking-passes', component: () => import('../views/admin/ParkingPassAdmin.vue') },
      { path: 'orders', component: () => import('../views/admin/OrdersAdmin.vue') },
      { path: 'users', component: () => import('../views/admin/UsersAdmin.vue') },
      { path: 'online-sessions', component: () => import('../views/admin/OnlineSessionsAdmin.vue') },
      { path: 'invite-codes', component: () => import('../views/admin/InviteCodesAdmin.vue') },
      { path: 'banners', component: () => import('../views/admin/BannersAdmin.vue') },
      { path: 'schedule-jobs', component: () => import('../views/admin/ScheduleJobsAdmin.vue') },
      { path: 'dict', component: () => import('../views/admin/DictAdmin.vue') },
      { path: 'site-settings', component: () => import('../views/admin/SiteSettingsAdmin.vue') },
      { path: 'org', component: () => import('../views/admin/OrgAdmin.vue') },
      { path: 'role-menus', component: () => import('../views/admin/RoleMenusAdmin.vue') },
      { path: 'notices', component: NoticesAdmin },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: adminGuard,
  },
  staffRoutes,
]

const archiveOnlyRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  {
    path: '/',
    component: () => import('../layouts/PortalLayout.vue'),
    children: [
      { path: '', redirect: '/archive' },
      { path: 'archive', component: () => import('../views/user/ArchiveBrowse.vue') },
      { path: 'notices', component: Notices },
      { path: 'notices/:id', component: NoticeDetail },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: portalGuard,
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/TicketDashboard.vue') },
      { path: 'archive', component: () => import('../views/admin/ArchiveAdmin.vue') },
      { path: 'categories', component: () => import('../views/admin/CategoriesAdmin.vue') },
      { path: 'users', component: () => import('../views/admin/UsersAdmin.vue') },
      { path: 'online-sessions', component: () => import('../views/admin/OnlineSessionsAdmin.vue') },
      { path: 'invite-codes', component: () => import('../views/admin/InviteCodesAdmin.vue') },
      { path: 'banners', component: () => import('../views/admin/BannersAdmin.vue') },
      { path: 'schedule-jobs', component: () => import('../views/admin/ScheduleJobsAdmin.vue') },
      { path: 'dict', component: () => import('../views/admin/DictAdmin.vue') },
      { path: 'site-settings', component: () => import('../views/admin/SiteSettingsAdmin.vue') },
      { path: 'org', component: () => import('../views/admin/OrgAdmin.vue') },
      { path: 'role-menus', component: () => import('../views/admin/RoleMenusAdmin.vue') },
      { path: 'notices', component: NoticesAdmin },
      { path: 'profile', component: Profile },
    ],
    beforeEnter: adminGuard,
  },
  staffRoutes,
]

const baselineRoutes = [
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  { path: '/', component: Home },
  { path: '/profile', component: Profile },
  { path: '/notices', component: Notices },
  { path: '/notices/:id', component: NoticeDetail },
  { path: '/admin/notices', component: NoticesAdmin },
]

function pickRoutes() {
  const ticket = hasCap('ticket_flow') && hasCap('archive')
  const order = hasCap('order_lines') && hasCap('archive')
  const slot = hasCap('slot_reserve') && hasCap('archive')
  // 多主路径：单据壳 + 预约/订单（复用 archiveTicketRoutes，不另写三套）
  let routes
  if (ticket && (order || slot)) {
    routes = withPortalHub(withExtraBizRoutes(archiveTicketRoutes, { order, slot }))
  } else if (useArchiveTicketShell()) routes = withPortalHub(archiveTicketRoutes)
  else if (useTicketShell()) routes = withPortalHub(ticketRoutes)
  else if (useOrderShell()) routes = withPortalHub(orderRoutes)
  else if (useSlotShell()) routes = withPortalHub(slotRoutes)
  else if (useArchiveOnlyShell()) routes = withPortalHub(archiveOnlyRoutes)
  else routes = baselineRoutes
  // 能力补路由：用 reduce 串联，避免再嵌套括号漏加/多加导致 vite/esbuild 直接炸
  const enrichers = [
    withGuestbookRoutes,
    withItemCommentRoutes,
    withAuditLogRoutes,
    withMessageTemplateRoutes,
    withStaffRosterRoutes,
    withRoomEquipmentRoutes,
    withBookSuggestRoutes,
    withParcelExtraRoutes,
    withContentReportRoutes,
    withBlogFriendLinkRoutes,
    withHelpRoutes,
    withFileRoutes,
    withCommissionRoutes,
    withAiAssistantRoutes,
    withGradeScoreRoutes,
    withFundIslandRoutes,
    withListingDealRoutes,
    withExamRoutes,
    withSurveyRoutes,
    withVoteRoutes,
    withDoclibRoutes,
    withTimebankRoutes,
    withSeatSelectRoutes,
    withBorrowThickenRoutes,
    withStockIoRoutes,
    withESignRoutes,
    withDmRoutes,
    withFavoritesRoutes,
    withBrowseHistoryRoutes,
    withArchiveLogRoutes,
    withCouponRoutes,
    withOrderReviewRoutes,
    withMyArchiveRoutes,
    withDeliveryWindowRoutes,
    withPurchaseGateRoutes,
    withGroupBuyRoutes,
    withBlindBoxRoutes,
    withPointsLedgerRoutes,
    withAccountCenterRoutes,
    withLineSpecRoutes,
    withConsignRoutes,
    withWeighRoutes,
    withShootRoutes,
    withBoardingRoutes,
    withBuybackRoutes,
    withLessonRoutes,
    withRentalBondRoutes,
    withHotelPmsRoutes,
    withDigitalRoutes,
  ]
  return enrichers.reduce((acc, fn) => fn(acc), routes)
}

function withLessonRoutes(baseRoutes) {
  if (!hasCap('lesson_pack')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'lessons', () => import('../views/user/MyLessons.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'lesson-packs', () => import('../views/admin/LessonPacksAdmin.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'lesson-uses', () => import('../views/admin/LessonUsesAdmin.vue'))
  return routes
}

function withBuybackRoutes(baseRoutes) {
  if (!hasCap('buyback')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'buybacks', () => import('../views/user/MyBuybacks.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'buybacks', () => import('../views/admin/BuybacksAdmin.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'buyback-slots', () => import('../views/admin/BuybackSlotsAdmin.vue'))
  return routes
}

function withRentalBondRoutes(baseRoutes) {
  if (!hasCap('rental_bond')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/admin')?.children, 'rental-inspect', () => import('../views/admin/RentalInspectAdmin.vue'))
  return routes
}

function withHotelPmsRoutes(baseRoutes) {
  if (
    !hasCap('room_board')
    && !hasCap('front_desk')
    && !hasCap('housekeeping')
    && !hasCap('venue_clean')
  ) {
    return baseRoutes
  }
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  const adminKids = routes.find((r) => r.path === '/admin')?.children
  if (hasCap('room_board')) {
    add(adminKids, 'room-board', () => import('../views/admin/RoomBoardAdmin.vue'))
  }
  if (hasCap('front_desk')) {
    add(adminKids, 'front-checkin', () => import('../views/admin/FrontCheckinAdmin.vue'))
    add(adminKids, 'front-checkout', () => import('../views/admin/FrontCheckoutAdmin.vue'))
  }
  if (hasCap('housekeeping') || hasCap('venue_clean')) {
    add(adminKids, 'clean-tasks', () => import('../views/admin/CleanTasksAdmin.vue'))
  }
  return routes
}

function withDigitalRoutes(baseRoutes) {
  if (!hasCap('digital_goods')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'digital', () => import('../views/user/MyDigital.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'digital-codes', () => import('../views/admin/DigitalCodesAdmin.vue'))
  return routes
}

function withBoardingRoutes(baseRoutes) {
  if (!hasCap('boarding')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'stay', () => import('../views/user/MyStay.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'care-options', () => import('../views/admin/CareOptionsAdmin.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'stay-logs', () => import('../views/admin/StayLogsAdmin.vue'))
  return routes
}

function withShootRoutes(baseRoutes) {
  if (!hasCap('shoot')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'shots', () => import('../views/user/MyShots.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'shoot-bundles', () => import('../views/admin/ShootBundlesAdmin.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'shoot-files', () => import('../views/admin/ShootFilesAdmin.vue'))
  return routes
}

function withWeighRoutes(baseRoutes) {
  if (!hasCap('weigh_sale')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'loss', () => import('../views/user/MyLoss.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'loss', () => import('../views/admin/LossAdmin.vue'))
  return routes
}

function withConsignRoutes(baseRoutes) {
  if (!hasCap('consign')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'consigns', () => import('../views/user/MyConsigns.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'consigns', () => import('../views/admin/ConsignsAdmin.vue'))
  return routes
}

function withLineSpecRoutes(baseRoutes) {
  if (!hasCap('line_custom')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const adminKids = routes.find((r) => r.path === '/admin')?.children
  if (adminKids && !adminKids.some((c) => c.path === 'line-specs')) {
    adminKids.push({ path: 'line-specs', component: () => import('../views/admin/LineSpecsAdmin.vue') })
  }
  return routes
}

function withBlindBoxRoutes(baseRoutes) {
  if (!hasCap('blind_box')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const kids = routes.find((r) => r.path === '/')?.children
  if (kids && !kids.some((c) => c.path === 'blind-draws')) {
    const ordIdx = kids.findIndex((c) => c.path === 'orders')
    const at = ordIdx >= 0 ? ordIdx : kids.length
    kids.splice(at, 0, {
      path: 'blind-draws',
      component: () => import('../views/user/MyBlindDraws.vue'),
    })
  }
  const adminKids = routes.find((r) => r.path === '/admin')?.children
  if (adminKids && !adminKids.some((c) => c.path === 'blind-boxes')) {
    adminKids.push({ path: 'blind-boxes', component: () => import('../views/admin/BlindPoolsAdmin.vue') })
  }
  return routes
}

function withPointsLedgerRoutes(baseRoutes) {
  if (!hasCap('points')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const kids = routes.find((r) => r.path === '/')?.children
  if (kids && !kids.some((c) => c.path === 'points-ledger')) {
    const profileIdx = kids.findIndex((c) => c.path === 'profile')
    const at = profileIdx >= 0 ? profileIdx : kids.length
    kids.splice(at, 0, {
      path: 'points-ledger',
      component: () => import('../views/user/PointsLedger.vue'),
    })
  }
  if (getSchema()?.contentThicken?.pointsRulesPage && kids && !kids.some((c) => c.path === 'points-rules')) {
    const ledgerIdx = kids.findIndex((c) => c.path === 'points-ledger')
    const at = ledgerIdx >= 0 ? ledgerIdx + 1 : kids.length
    kids.splice(at, 0, {
      path: 'points-rules',
      component: () => import('../views/user/PointsRules.vue'),
    })
  }
  return routes
}

/** 账户向入口短页：头像「我的」落地，避免下拉平铺一长串 */
function withAccountCenterRoutes(baseRoutes) {
  const routes = cloneRoutes(baseRoutes)
  const kids = routes.find((r) => r.path === '/')?.children
  if (kids && !kids.some((c) => c.path === 'account')) {
    const profileIdx = kids.findIndex((c) => c.path === 'profile')
    const at = profileIdx >= 0 ? profileIdx : kids.length
    kids.splice(at, 0, {
      path: 'account',
      component: () => import('../views/user/AccountCenter.vue'),
    })
  }
  return routes
}

function withGroupBuyRoutes(baseRoutes) {
  if (!hasCap('group_buy')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const adminKids = routes.find((r) => r.path === '/admin')?.children
  if (adminKids && !adminKids.some((c) => c.path === 'group-buys')) {
    adminKids.push({ path: 'group-buys', component: () => import('../views/admin/GroupCampaignsAdmin.vue') })
  }
  return routes
}

function withPurchaseGateRoutes(baseRoutes) {
  if (!hasCap('purchase_gate')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const add = (kids, path, loader) => {
    if (kids && !kids.some((c) => c.path === path)) kids.push({ path, component: loader })
  }
  add(routes.find((r) => r.path === '/')?.children, 'permits', () => import('../views/user/MyPermits.vue'))
  add(routes.find((r) => r.path === '/admin')?.children, 'purchase-permits', () => import('../views/admin/PermitsAdmin.vue'))
  return routes
}

function withDeliveryWindowRoutes(baseRoutes) {
  if (!hasCap('delivery_window')) return baseRoutes
  const routes = cloneRoutes(baseRoutes)
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids) {
    const add = (path, loader) => {
      if (!adminKids.some((c) => c.path === path)) adminKids.push({ path, component: loader })
    }
    add('delivery/slots', () => import('../views/admin/DeliverySlotsAdmin.vue'))
    add('delivery/spans', () => import('../views/admin/PriceSpansAdmin.vue'))
  }
  return routes
}

const specialRoutes = [
  {
    path: '/cert-verify',
    component: () => import('../views/CertVerify.vue'),
  },
  {
    path: '/error',
    component: () => import('../views/special/SpecialPage.vue'),
    props: { kind: '500' },
  },
  {
    path: '/loading',
    component: () => import('../views/special/SpecialPage.vue'),
    props: { kind: 'loading' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('../views/special/SpecialPage.vue'),
    props: { kind: '404' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/admin/login', component: Login, props: { entrySide: 'admin' } },
    { path: '/staff/login', component: Login, props: { entrySide: 'staff' } },
    { path: '/forgot-password', component: ForgotPassword },
    { path: '/force-change-password', component: ForceChangePassword },
    { path: '/activate', component: () => import('../views/ActivateAccount.vue') },
    { path: '/agreement', component: () => import('../views/Agreement.vue') },
    { path: '/privacy', component: () => import('../views/Privacy.vue') },
    ...pickRoutes(),
    ...specialRoutes,
  ],
})

const publicPaths = new Set([
  '/login',
  '/admin/login',
  '/staff/login',
  '/register',
  '/forgot-password',
  // 注册成功尚未登录，激活页须能停留并返回登录
  '/activate',
  '/cert-verify',
  '/error',
  '/loading',
  // 注册页协议链（未登录 target=_blank）；勿拦到登录页
  '/agreement',
  '/privacy',
])

function safeRedirect(path) {
  if (!path || typeof path !== 'string') return ''
  if (!path.startsWith('/') || path.startsWith('//')) return ''
  if (path.startsWith('/login') || path.startsWith('/admin/login') || path.startsWith('/staff/login')) {
    return ''
  }
  return path
}

router.beforeEach(async (to, _from, next) => {
  if (publicPaths.has(to.path)) {
    next()
    return
  }
  const token = localStorage.getItem('token')
  const {
    probeSession,
    loginPathForRole,
    isGuestBrowseEnabled,
    isPortalPublicPath,
  } = await import('../utils/session.js')

  if (!token) {
    if (
      isGuestBrowseEnabled()
      && isPortalPublicPath(to.path)
      && !to.path.startsWith('/admin')
      && !to.path.startsWith('/staff')
    ) {
      next()
      return
    }
    if (to.path.startsWith('/admin') && isSplitEntry()) {
      next(adminLoginPath())
      return
    }
    if (to.path.startsWith('/staff') && isSplitEntry()) {
      next(staffLoginPath())
      return
    }
    const { loginRouteLocation } = await import('../utils/session.js')
    next(loginRouteLocation(to.fullPath))
    return
  }
  // 服务重启后 localStorage 仍有 token，须向服务端确认会话
  const role = localStorage.getItem('role')
  const staffKind = localStorage.getItem('staffKind') || ''
  const ok = await probeSession()
  if (!ok) {
    if (
      isGuestBrowseEnabled()
      && isPortalPublicPath(to.path)
      && !to.path.startsWith('/admin')
      && !to.path.startsWith('/staff')
    ) {
      next()
      return
    }
    next(loginPathForRole(role, staffKind))
    return
  }
  const { mustChangePassword, mustActivateEmail } = await import('../utils/session.js')
  if (mustChangePassword() && to.path !== '/force-change-password') {
    if (to.path === '/force-change-password') {
      next()
      return
    }
    const { stashPostLoginRedirect } = await import('../utils/session.js')
    stashPostLoginRedirect(to.fullPath)
    const pathOnly = String(to.fullPath || '').split(/[?#]/)[0] || '/'
    next({
      path: '/force-change-password',
      query: pathOnly.startsWith('/') ? { redirect: pathOnly } : {},
    })
    return
  }
  if (mustActivateEmail() && to.path !== '/activate') {
    next({
      path: '/activate',
      query: { u: localStorage.getItem('username') || '' },
    })
    return
  }
  next()
})

export { safeRedirect }
export default router
