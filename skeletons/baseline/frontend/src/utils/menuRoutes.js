/**
 * 菜单 key → 路径。
 * PortalLayout / AdminLayout / PortalHome 共用，勿再复制一份路由表。
 */

import { APP_DELIVERED } from '../appDelivered.js'


export const MALL_PORTAL_HOME_STYLES = new Set(['mall', 'mallrail', 'malldeck'])

export function isMallPortalHomeStyle(style) {
  return MALL_PORTAL_HOME_STYLES.has(String(style || '').trim())
}

/**
 * 门户「首页」路径：与顶栏品牌点击、登录「返回首页」、初启动根 redirect 一致。
 * 资讯/商城壳落 /home；有 userHomePath（如 /seats/shows）跟标签；否则 /.
 */
export function portalBrandHomePath() {
  const style = String(APP_DELIVERED?.portalHomeStyle || '').trim()
  if (style === 'editorial' || isMallPortalHomeStyle(style)) return '/home'
  const home = String(APP_DELIVERED?.schema?.labels?.userHomePath || '').trim()
  if (home.startsWith('/')) return home
  return '/'
}

export const USER_MENU_PATHS = {
  home: '/home',
  archive: '/archive',
  my_archive: '/my-archive',
  my_tickets: '/tickets',
  peer_tickets: '/peer-tickets',
  mutual_results: '/mutual-results',
  content: '/notices',
  help: '/help',
  guestbook: '/guestbook',
  book_suggest: '/book-suggest',
  parcel_ship: '/parcel-ship',
  ai_assistant: '/ai-assistant',
  exam_papers: '/exam/papers',
  exam_attempts: '/exam/attempts',
  exam_practice: '/exam/practice',
  exam_rank: '/exam/rank',
  exam_wrongbook: '/exam/wrongbook',
  grade_scores_mine: '/grade/scores',
  fund_publicity_mine: '/fund/publicity',
  survey_forms: '/survey/forms',
  survey_mine: '/survey/mine',
  vote_campaigns: '/vote/campaigns',
  vote_mine: '/vote/mine',
  doc_browse: '/doc/browse',
  doc_mine: '/doc/mine',
  tb_account: '/tb/account',
  tb_rank: '/tb/rank',
  tb_catalog: '/tb/catalog',
  tb_appeal: '/tb/appeal',
  tb_ledger: '/tb/ledger',
  seat_shows: '/seats/shows',
  e_sign_mine: '/e-sign',
  dm: '/dm',
  profile: '/profile',
  favorites: '/favorites',
  browse_history: '/browse-history',
  coupons: '/coupons',
  blind_draws: '/blind-draws',
  points_ledger: '/points-ledger',
  points_rules: '/points-rules',
  cart: '/cart',
  my_orders: '/orders',
  my_consigns: '/consigns',
  my_loss: '/loss',
  my_shots: '/shots',
  my_stay: '/stay',
  my_buybacks: '/buybacks',
  my_lessons: '/lessons',
  my_digital: '/digital',
  my_permits: '/permits',
  order_reviews: '/order-reviews',
  addresses: '/addresses',
  my_reservations: '/reservations',
  slots: '/slots',
  reserve_blacklist_appeal: '/reserve/blacklist-appeal',
  patient_profile: '/patient-profiles',
  parking_pass: '/parking-passes',
  week_calendar: '/week',
  balance_mine: '/balance/mine',
  balance_ledger_mine: '/balance/ledger',
  occupy_mine: '/occupy/mine',
  messages: '/messages',
}

export const ADMIN_MENU_PATHS = {
  dashboard: '/admin/dashboard',
  
  profile: '/admin/profile',
  messages: '/admin/messages',
  ticket_pending: '/admin/tickets',
  ticket_records: '/admin/ticket-records',
  users: '/admin/users',
  online_sessions: '/admin/online-sessions',
  invite_codes: '/admin/invite-codes',
  banners: '/admin/banners',
  schedule_jobs: '/admin/schedule-jobs',
  dict: '/admin/dict',
  site_settings: '/admin/site-settings',
  org: '/admin/org',
  role_menus: '/admin/role-menus',
  help_admin: '/admin/help',
  files: '/admin/files',
  commissions: '/admin/commissions',
  content: '/admin/notices',
  guestbook: '/admin/guestbook',
  item_comments: '/admin/item-comments',
  content_reports: '/admin/content-reports',
  blog_friend_links: '/admin/blog-friend-links',
  audit_logs: '/admin/audit-logs',
  message_templates: '/admin/message-templates',
  staff_roster: '/admin/staff-roster',
  book_suggest: '/admin/book-suggest',
  parcel_shelf: '/admin/parcel-shelf',
  parcel_ship: '/admin/parcel-ship',
  equipment_dict: '/admin/equipment-dict',
  ai_knowledge: '/admin/ai-knowledge',
  
  ai_assistant: '/ai-assistant',
  exam_questions: '/admin/exam/questions',
  exam_papers: '/admin/exam/papers',
  exam_mark: '/admin/exam/mark',
  survey_forms: '/admin/survey/forms',
  survey_stats: '/admin/survey/stats',
  vote_candidates: '/admin/vote/candidates',
  vote_results: '/admin/vote/results',
  doc_files: '/admin/doc/files',
  doc_logs: '/admin/doc/logs',
  tb_accounts: '/admin/tb/accounts',
  tb_ledger_admin: '/admin/tb/ledger',
  tb_catalog_admin: '/admin/tb/catalog',
  tb_appeal_admin: '/admin/tb/appeals',
  stock_moves: '/admin/stock/moves',
  stock_ledger: '/admin/stock/ledger',
  balance_accounts: '/admin/balance/accounts',
  balance_ledger_admin: '/admin/balance/ledger',
  occupy_admin: '/admin/occupy',
  material_checklist: '/admin/material/checklist',
  apply_blacklist: '/admin/apply/blacklist',
  reserve_blacklist: '/admin/reserve/blacklist',
  parking_pass_admin: '/admin/parking-passes',
  lost_clues: '/admin/lost/clues',
  e_sign_admin: '/admin/e-sign',
  grade_scores_admin: '/admin/grade/scores',
  fund_publicity_admin: '/admin/fund/publicity',
  fund_disburse_admin: '/admin/fund/disburse',
  listing_deal_admin: '/admin/listing/deal',
  archive_logs: '/admin/archive-logs',
  lookup_site: '/admin/sites',
  lookup_type: '/admin/types',
  archive: '/admin/archive',
  category: '/admin/categories',
  deadline: '/admin/overdue',
  coupons: '/admin/coupons',
  delivery_slots: '/admin/delivery/slots',
  price_spans: '/admin/delivery/spans',
  purchase_permits: '/admin/purchase-permits',
  group_campaigns: '/admin/group-buys',
  blind_pools: '/admin/blind-boxes',
  consigns: '/admin/consigns',
  loss_claims: '/admin/loss',
  shoot_bundles: '/admin/shoot-bundles',
  shoot_files: '/admin/shoot-files',
  care_options: '/admin/care-options',
  stay_logs: '/admin/stay-logs',
  buybacks: '/admin/buybacks',
  buyback_slots: '/admin/buyback-slots',
  lesson_packs: '/admin/lesson-packs',
  lesson_uses: '/admin/lesson-uses',
  rental_inspect: '/admin/rental-inspect',
  room_board: '/admin/room-board',
  front_checkin: '/admin/front-checkin',
  front_checkout: '/admin/front-checkout',
  clean_tasks: '/admin/clean-tasks',
  digital_codes: '/admin/digital-codes',
  line_specs: '/admin/line-specs',
  orders: '/admin/orders',
  order_reviews: '/admin/order-reviews',
  reservations: '/admin/reservations',
  dm: '/admin/dm',
}

export function userMenuPath(key) {
  return USER_MENU_PATHS[key] || ''
}

export function adminMenuPath(key) {
  return ADMIN_MENU_PATHS[key] || ''
}
