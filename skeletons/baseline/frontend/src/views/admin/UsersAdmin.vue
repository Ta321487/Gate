<template>
  <div>
    <div class="toolbar">
      <el-radio-group v-model="scope" size="default" @change="onScopeChange">
        <el-radio-button value="users">用户管理</el-radio-button>
        <el-radio-button v-if="marketplace" value="merchants">{{ merchantScopeLabel }}</el-radio-button>
        <el-radio-button v-else value="subadmins">{{ subLabel }}</el-radio-button>
        <el-radio-button v-if="!marketplace" value="all">全部</el-radio-button>
        <el-radio-button value="cancels">注销申请</el-radio-button>
      </el-radio-group>
      <el-input v-model="keyword" clearable placeholder="用户名 / 昵称 / 手机 / 资料" style="width:240px" @keyup.enter="load" />
      <el-input
        v-if="scope !== 'cancels'"
        v-model="tagFilter"
        clearable
        :placeholder="tagsFilterPlaceholder"
        style="width:160px"
        @keyup.enter="load"
      />
      <el-select
        v-if="scope !== 'cancels' && orgFeatureOn"
        v-model="orgFilter"
        clearable
        filterable
        :placeholder="orgFilterPlaceholder"
        style="width:160px"
        @change="load"
      >
        <el-option v-for="o in orgOptions" :key="o.id" :label="o.name" :value="o.id" />
      </el-select>
      <el-button type="primary" @click="load">查询</el-button>
      <el-button @click="load">刷新</el-button>
      <template v-if="scope !== 'cancels' && selected.length">
        <span class="batch-hint">{{ batchHint }}</span>
        <el-button type="success" @click="batchSet(true)">{{ batchEnableLabel }}</el-button>
        <el-button type="danger" @click="batchSet(false)">{{ batchDisableLabel }}</el-button>
      </template>
    </div>
    <p v-if="marketplace && adminLead && scope !== 'cancels'" class="page-lead">{{ adminLead }}</p>
    <div v-if="scope === 'cancels'" class="table-scroll">
      <el-table :data="cancelList" stripe v-loading="loading">
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="reason" label="原因" min-width="180" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100" />
        <el-table-column prop="createdAt" label="申请时间" width="170" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button link type="danger" @click="reviewCancel(row, true)">通过并停用</el-button>
              <el-button link @click="reviewCancel(row, false)">驳回</el-button>
            </template>
            <span v-else>—</span>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <div v-else class="table-scroll">
    <el-table :data="list" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="44" />
      <el-table-column label="" width="56">
        <template #default="{ row }">
          <el-avatar :size="32" :src="row.avatarUrl || undefined">
            {{ String(row.nickname || row.username || '?').slice(0, 1) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="username" label="用户名" width="110" />
      <el-table-column label="姓名" width="100">
        <template #default="{ row }">{{ extraOf(row, 'realName') || row.nickname || '—' }}</template>
      </el-table-column>
      <el-table-column label="手机" width="130">
        <template #default="{ row }">{{ displayPhone(row.phone) }}</template>
      </el-table-column>
      <el-table-column :label="tagsLabel" min-width="120" show-overflow-tooltip>
        <template #default="{ row }">{{ row.adminTags || '—' }}</template>
      </el-table-column>
      <el-table-column
        v-for="col in adminCols"
        :key="col.key"
        :label="col.label"
        min-width="110"
        show-overflow-tooltip
      >
        <template #default="{ row }">{{ extraOf(row, col.key) || '—' }}</template>
      </el-table-column>
      <el-table-column label="身份" width="140">
        <template #default="{ row }">
          <el-tag size="small" :type="isSub(row) ? 'warning' : 'info'" effect="plain">
            {{ identityLabel(row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="enabled" label="状态" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled ? 'success' : 'info'" effect="plain">
            {{ statusLabel(row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column v-if="muteOn" label="禁言至" width="160" show-overflow-tooltip>
        <template #default="{ row }">{{ muteUntilLabel(row) }}</template>
      </el-table-column>
      <el-table-column label="操作" min-width="220" fixed="right">
        <template #default="{ row }">
          <div class="table-ops flex-wrap">
          <el-button link type="primary" @click="openEdit(row)">
            {{ isPendingMerchant(row) ? '审核' : '编辑' }}
          </el-button>
          <el-button
            v-if="walletOn && !isSub(row)"
            link
            type="success"
            @click="recharge(row)"
          >充值</el-button>
          <el-button
            v-if="pointsOn && !isSub(row)"
            link
            type="success"
            @click="creditPoints(row)"
          >加积分</el-button>
          <el-button link type="warning" @click="resetPwd(row)">重置密码</el-button>
          <el-button
            v-if="muteOn && !isSub(row)"
            link
            type="warning"
            @click="openMute(row)"
          >{{ muteActionLabel(row) }}</el-button>
          <el-button link :type="row.enabled ? 'danger' : 'success'" @click="toggle(row)">
            {{ enableActionLabel(row) }}
          </el-button>
          <el-button
            v-if="canAppointUser && !isSub(row) && scope === 'all'"
            link
            type="primary"
            @click="openAppoint(row)"
          >{{ appointActionLabel }}</el-button>
          <el-button
            v-else-if="canAppoint && isSub(row) && canRevokeRow(row) && !marketplace"
            link
            type="danger"
            @click="revoke(row)"
          >撤销任命</el-button>
          <el-tooltip
            v-else-if="canAppoint && isSub(row) && !canRevokeRow(row) && !marketplace"
            content="该岗位唯一账号，撤销后无法再任命门户用户顶替"
            placement="top"
          >
            <el-button link type="info" disabled>撤销任命</el-button>
          </el-tooltip>
          </div>
        </template>
      </el-table-column>
    </el-table>
    </div>

    <el-dialog v-model="appointVisible" :title="appointActionLabel" width="420px" destroy-on-close>
      <p class="appoint-tip">将「{{ appointTarget?.nickname || appointTarget?.username }}」任命为：</p>
      <el-select v-model="appointPostId" placeholder="选择岗位" style="width: 100%">
        <el-option
          v-for="p in postOptions"
          :key="p.id"
          :label="`${p.label}（${p.kind === 'worker' ? '作业岗' : '子管理'}）`"
          :value="p.id"
        />
      </el-select>
      <template #footer>
        <el-button @click="appointVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!appointPostId" @click="confirmAppoint">确认任命</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="visible" :title="dialogTitle" width="640px" destroy-on-close>
      <el-form :model="form" label-position="top" require-asterisk-position="right" class="edit-form">
        <div class="grid">
          <el-form-item label="用户名"><el-input :model-value="form.username" disabled /></el-form-item>
          <el-form-item label="昵称">
            <el-input v-model="form.nickname" maxlength="32" :disabled="auditMode" />
          </el-form-item>
          <el-form-item v-if="!auditMode" :label="tagsLabel">
            <el-input v-model="form.adminTags" maxlength="255" :placeholder="tagsHint" />
          </el-form-item>
          <el-form-item v-if="!auditMode && orgFeatureOn" :label="orgPickLabel">
            <el-select v-model="form.orgId" clearable filterable style="width: 100%" :placeholder="orgPickPlaceholder">
              <el-option v-for="o in orgOptions" :key="o.id" :label="o.name" :value="o.id" />
            </el-select>
          </el-form-item>
          <el-form-item
            v-for="f in visibleFields"
            :key="f.key"
            :label="f.label"
            :required="!auditMode && isProfileFieldRequired(f, form.extras)"
          >
            <el-select
              v-if="f.type === 'select' && f.storage !== 'phone'"
              v-model="form.extras[f.key]"
              clearable
              style="width: 100%"
              :disabled="auditMode"
              @change="onIdentityMaybe(f)"
            >
              <el-option v-for="opt in f.options || []" :key="opt" :label="opt" :value="opt" />
            </el-select>
            <el-input
              v-else-if="f.storage === 'phone'"
              v-model="form.phone"
              maxlength="20"
              :disabled="auditMode"
            />
            <el-input
              v-else
              v-model="form.extras[f.key]"
              :maxlength="f.maxLength || 64"
              :disabled="auditMode"
            />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">{{ auditMode ? '关闭' : '取消' }}</el-button>
        <el-button v-if="auditMode" type="success" @click="approveFromDialog">审核通过</el-button>
        <el-button v-else type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../api/http'
import {
  emptyProfileExtras,
  getSchema,
  hasCap,
  isWalletEnabled,
  isPointsEnabled,
  profileAdminColumns,
  profileAudienceOf,
  profileFieldsForAudience,
  roleLabel,
  schemaLabels,
} from '../../utils/domainSchema.js'
import { isProfileFieldRequired, isProfileFieldVisible } from '../../utils/profileValidate.js'
import { findStaffPost, staffPostLabel, staffPosts } from '../../utils/staffPosts.js'

const roles = computed(() => getSchema()?.roles || {})
const marketplace = computed(() => !!getSchema()?.shopMarketplace)
const labels = schemaLabels()
const adminLead = computed(() => labels.usersAdminLead || '')
const tagsLabel = computed(() => labels.userTagsLabel || '管理标签')
const tagsHint = computed(() => labels.userTagsHint || '多个标签用逗号分隔，便于筛选')
const tagsFilterPlaceholder = computed(() => labels.userTagsFilterPlaceholder || '按标签筛选')
const batchEnableLabel = computed(() => labels.batchEnableLabel || '批量启用')
const batchDisableLabel = computed(() => labels.batchDisableLabel || '批量停用')
const maskPhoneOn = ref(false)
const selected = ref([])
const tagFilter = ref('')
const orgFilter = ref(null)
const orgOptions = ref([])
const orgFeatureOn = computed(() => !!getSchema()?.orgCrosscut?.org)
const siteSettingsOn = computed(() => !!getSchema()?.orgCrosscut?.siteSettings)
const orgFilterPlaceholder = computed(() => labels.orgFilterPlaceholder || '按组织筛选')
const orgPickLabel = computed(() => labels.orgPickLabel || '所属组织')
const orgPickPlaceholder = computed(() => labels.orgPickPlaceholder || '请选择组织')
const batchHint = computed(() =>
  (labels.batchSelectedHint || '已选 {n} 人').replace('{n}', String(selected.value.length)),
)
const userLabel = computed(() => roleLabel('user', '用户'))
const subLabel = computed(() => roleLabel('subadmin', '子管'))
/** 多商家/多主办方：页签跟岗位皮（商家 / 主办方），禁写死「商家管理」 */
const merchantScopeLabel = computed(() => {
  const fromLab = (labels.usersMerchantTabLabel || '').toString().trim()
  if (fromLab) return fromLab
  const sub = (subLabel.value || '').toString().trim()
  return sub ? `${sub}管理` : '商家管理'
})
const route = useRoute()
const postOptions = computed(() => staffPosts())
/** 有岗位表；撤销仍可用 */
const canAppoint = computed(() => postOptions.value.length > 0)
/** 是否允许把业务用户升为岗位。 */
const allowAppointFromUsers = computed(() => roles.value.allowAppointFromUsers === true)
const canAppointUser = computed(() => canAppoint.value && allowAppointFromUsers.value)
const walletOn = computed(() => isWalletEnabled())
const pointsOn = computed(() => isPointsEnabled())
const muteOn = computed(() => hasCap('post_mute'))
const moderatorAppointOn = computed(() => !!getSchema()?.contentThicken?.moderatorAppoint)
const appointActionLabel = computed(() =>
  moderatorAppointOn.value
    ? labels.moderatorAppointLabel || '任命版主'
    : '任命岗位',
)
/** 仅「用户」tab 摊业务档案列；商家 tab 摊店铺资料；子管理 / 全部与资料页一致不摊 */
const adminCols = computed(() => {
  if (scope.value === 'users') return profileAdminColumns('user')
  if (scope.value === 'merchants') return profileAdminColumns('staff')
  return profileAdminColumns('staff')
})
const editAudience = computed(() => profileAudienceOf(form))
const allFields = computed(() => profileFieldsForAudience(editAudience.value))
const visibleFields = computed(() =>
  allFields.value.filter((f) => isProfileFieldVisible(f, form.extras)),
)
const appointVisible = ref(false)
const appointTarget = ref(null)
const appointPostId = ref('')

/** 禁任命域：同岗仅剩一名启用中账号时不可撤/停用（与后端 assertNotSoleActiveStaff 一致） */
function isSoleActiveStaff(row) {
  if (allowAppointFromUsers.value) return false
  if (!isSub(row) || !row.enabled) return false
  const post = (row.staffPost || '').toString()
  const peers = list.value.filter(
    (r) => isSub(r) && r.enabled && (r.staffPost || '').toString() === post,
  )
  return peers.length <= 1
}

function canRevokeRow(row) {
  if (!isSub(row)) return false
  if (allowAppointFromUsers.value) return true
  return !isSoleActiveStaff(row)
}

function isMerchant(row) {
  return isSub(row) && (row.staffPost || '').toString() === 'shop_merchant'
}

function isPendingMerchant(row) {
  return marketplace.value && isMerchant(row) && !row.enabled
}

function statusLabel(row) {
  if (row.enabled) return '正常'
  if (marketplace.value && isMerchant(row)) return '待审核'
  return '已停用'
}

function enableActionLabel(row) {
  if (row.enabled) return '停用'
  if (marketplace.value && isMerchant(row)) return '审核通过'
  return '启用'
}

async function toggle(row) {
  const next = !row.enabled
  if (!next && isSoleActiveStaff(row)) {
    ElMessage.warning(`该岗位唯一启用账号，停用后无法再任命${userLabel.value}顶替`)
    return
  }
  const tip =
    next && marketplace.value && isMerchant(row)
      ? '确认审核通过并启用该商家？'
      : next
        ? '确认启用？'
        : '停用后将无法登录，确认？'
  await ElMessageBox.confirm(tip, '状态')
  await http.put(`/api/admin/users/${row.username}`, { enabled: next })
  ElMessage.success(
    next && marketplace.value && isMerchant(row)
      ? '已审核通过'
      : next
        ? '已更新'
        : '已停用，对方将被强制下线',
  )
  load()
}

async function approveFromDialog() {
  const row = { username: form.username, enabled: false, staffPost: form.staffPost, role: form.role, superAdmin: form.superAdmin }
  await toggle(row)
  visible.value = false
}

function onIdentityMaybe(f) {
  const drivers = new Set(['identityType', 'readerType', 'ownerType', 'deliveryType', 'pickupType'])
  if (!drivers.has(f?.key)) return
  for (const x of allFields.value) {
    if (x.key === f.key || !x.visibleWhen) continue
    if (!isProfileFieldVisible(x, form.extras)) form.extras[x.key] = ''
  }
}

const list = ref([])
const cancelList = ref([])
const loading = ref(false)
const keyword = ref('')
const scope = ref('users')
const visible = ref(false)
const form = reactive({
  username: '',
  nickname: '',
  phone: '',
  role: '',
  superAdmin: false,
  staffPost: '',
    adminTags: '',
    orgId: null,
    extras: emptyProfileExtras(),
})

function onSelectionChange(rows) {
  selected.value = rows || []
}

function displayPhone(phone) {
  const s = (phone || '').toString().trim()
  if (!s || !maskPhoneOn.value) return s || '—'
  if (/^\d{11}$/.test(s)) return `${s.slice(0, 3)}****${s.slice(7)}`
  if (s.length <= 4) return '****'
  return `${s.slice(0, 2)}****${s.slice(-2)}`
}

async function batchSet(enabled) {
  const names = selected.value.map((r) => r.username).filter(Boolean)
  if (!names.length) return
  await ElMessageBox.confirm(
    enabled ? `确认启用选中的 ${names.length} 个账号？` : `确认停用选中的 ${names.length} 个账号？停用后将被强制下线。`,
    enabled ? '批量启用' : '批量停用',
  )
  const res = await http.post('/api/admin/users/batch-enabled', { usernames: names, enabled })
  const n = res.data?.count ?? 0
  ElMessage.success(enabled ? `已启用 ${n} 人` : `已停用 ${n} 人`)
  selected.value = []
  load()
}

const auditMode = computed(() => isPendingMerchant(form))

const dialogTitle = computed(() => {
  if (auditMode.value) return '审核商家入驻'
  return '编辑' + (isSub(form) ? identityLabel(form) : userLabel.value)
})

function isSub(row) {
  return row && row.role === 'admin' && !row.superAdmin
}

function identityLabel(row) {
  if (!isSub(row)) return userLabel.value
  return staffPostLabel(row.staffPost, subLabel.value)
}

function extraOf(row, key) {
  if (!row) return ''
  if (row.extras && row.extras[key] != null) return row.extras[key]
  return row[key] || ''
}

function onScopeChange() {
  load()
}

async function loadCancels() {
  loading.value = true
  try {
    const res = await http.get('/api/admin/cancel-requests', { params: { status: 'pending' } })
    cancelList.value = res.data || []
  } finally {
    loading.value = false
  }
}

async function reviewCancel(row, approve) {
  const tip = approve ? '通过后将停用账号并踢下线，确认？' : '确认驳回该注销申请？'
  await ElMessageBox.confirm(tip, '注销申请')
  await http.post(`/api/admin/cancel-requests/${row.id}/review`, { approve })
  ElMessage.success(approve ? '已通过并停用' : '已驳回')
  loadCancels()
}

async function load() {
  if (scope.value === 'cancels') {
    await loadCancels()
    return
  }
  const res = await http.get('/api/admin/users', {
    params: {
      keyword: keyword.value || undefined,
      tag: tagFilter.value || undefined,
      orgId: orgFilter.value || undefined,
      scope: scope.value,
    },
  })
  list.value = res.data
  selected.value = []
}

function openEdit(row) {
  const audience = profileAudienceOf(row)
  Object.assign(form, {
    username: row.username,
    nickname: row.nickname || '',
    phone: row.phone || '',
    role: row.role || '',
    superAdmin: !!row.superAdmin,
    staffPost: row.staffPost || '',
    adminTags: row.adminTags || '',
    orgId: row.orgId || null,
    extras: { ...emptyProfileExtras(profileFieldsForAudience(audience)), ...(row.extras || {}) },
  })
  visible.value = true
}

async function save() {
  const payload = {
    nickname: form.nickname,
    phone: form.phone,
    adminTags: form.adminTags,
    extras: form.extras,
  }
  if (orgFeatureOn.value) payload.orgId = form.orgId || null
  await http.put(`/api/admin/users/${form.username}`, payload)
  ElMessage.success('已保存')
  visible.value = false
  load()
}

async function resetPwd(row) {
  const { value } = await ElMessageBox.prompt('请输入新密码', '重置密码', {
    inputValue: '123456',
    inputPattern: /.{6,}/,
    inputErrorMessage: '至少 6 位',
  })
  await http.post(`/api/admin/users/${row.username}/reset-password`, { password: value })
  ElMessage.success('已重置，对方下次登录需修改密码')
}

function muteUntilLabel(row) {
  const u = (row?.postMuteUntil || row?.extras?.postMuteUntil || '').toString().trim()
  return u || '—'
}

function isMutedNow(row) {
  const u = (row?.postMuteUntil || row?.extras?.postMuteUntil || '').toString().trim()
  if (!u) return false
  const end = Date.parse(u.replace(/-/g, '/'))
  return Number.isFinite(end) && end > Date.now()
}

function muteActionLabel(row) {
  return isMutedNow(row) ? '改禁言/解除' : '禁言'
}

async function openMute(row) {
  const muted = isMutedNow(row)
  const { value } = await ElMessageBox.prompt(
    muted
      ? `当前禁言至 ${muteUntilLabel(row)}。输入禁言天数（1～90），或输入 0 解除禁言。`
      : '输入禁言天数（1～90）。禁言期内不可发帖或回复，账号仍可登录。',
    labels.postMuteVerb || '禁言',
    {
      inputValue: muted ? '0' : '7',
      inputPattern: /^(0|[1-9]\d?)$/,
      inputErrorMessage: '请输入 0～90 的整数',
    },
  )
  const days = Number(value)
  if (days > 90) {
    ElMessage.warning('最多 90 天')
    return
  }
  await http.post(`/api/admin/users/${row.username}/post-mute`, { days })
  ElMessage.success(days <= 0 ? '已解除禁言' : `已禁言 ${days} 天`)
  load()
}

async function recharge(row) {
  const { value } = await ElMessageBox.prompt(
    `为「${row.nickname || row.username}」充值账户余额（元）`,
    '账户余额充值',
    {
      inputValue: '100',
      inputPattern: /^\d+(\.\d{1,2})?$/,
      inputErrorMessage: '请输入有效金额',
    },
  )
  const amount = Number(value)
  if (!(amount > 0)) {
    ElMessage.warning('金额须大于 0')
    return
  }
  await http.post('/api/admin/loyalty/recharge', { username: row.username, amount })
  ElMessage.success(`已充值 ¥${amount.toFixed(2)}`)
}

async function creditPoints(row) {
  const { value } = await ElMessageBox.prompt(
    `为「${row.nickname || row.username}」增加积分`,
    '加积分',
    {
      inputValue: '100',
      inputPattern: /^[1-9]\d*$/,
      inputErrorMessage: '请输入正整数',
    },
  )
  const points = Number(value)
  if (!(points > 0)) {
    ElMessage.warning('积分须大于 0')
    return
  }
  await http.post('/api/admin/loyalty/credit-points', { username: row.username, points })
  ElMessage.success(`已加 ${points} 积分`)
}

function openAppoint(row) {
  appointTarget.value = row
  appointPostId.value = postOptions.value[0]?.id || ''
  appointVisible.value = true
}

async function confirmAppoint() {
  const row = appointTarget.value
  const post = findStaffPost(appointPostId.value) || postOptions.value.find((p) => p.id === appointPostId.value)
  if (!row || !post) return
  await http.post(`/api/admin/users/${row.username}/appoint`, {
    staffPost: post.id,
    staffKind: post.kind || 'clerk',
  })
  ElMessage.success(`已任命为${post.label}`)
  appointVisible.value = false
  scope.value = 'subadmins'
  load()
}

async function revoke(row) {
  const label = identityLabel(row)
  await ElMessageBox.confirm(`撤销「${row.nickname || row.username}」的${label}？`, '撤销', {
    type: 'warning',
  })
  await http.post(`/api/admin/users/${row.username}/revoke`)
  ElMessage.success('已撤销任命')
  load()
}

async function loadMaskFlag() {
  if (!siteSettingsOn.value) {
    maskPhoneOn.value = false
    return
  }
  try {
    const res = await http.get('/api/admin/site-settings')
    maskPhoneOn.value = !!res.data?.maskPhone
  } catch {
    maskPhoneOn.value = false
  }
}

onMounted(() => {
  const q = String(route.query.scope || '').trim()
  if (q === 'merchants') {
    scope.value = marketplace.value ? 'merchants' : 'subadmins'
  } else if (q === 'cancels' || q === 'users' || q === 'subadmins' || q === 'all') {
    scope.value = q
  }
  loadMaskFlag()
  if (orgFeatureOn.value) {
    http.get('/api/org/options').then((res) => {
      orgOptions.value = res.data || []
    }).catch(() => {})
  }
  load()
})
</script>

<style scoped>
.toolbar { margin-bottom: 8px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.table-ops { display: flex; gap: 4px; flex-wrap: wrap; align-items: center; }
.batch-hint { font-size: 13px; color: var(--portal-muted, #606266); }
.page-lead { margin: 0 0 10px; color: var(--portal-muted, #606266); font-size: 13px; }
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 16px;
  row-gap: 2px;
}
.edit-form :deep(.el-form-item) { margin-bottom: 12px; }
.edit-form :deep(.el-form-item__label) { margin-bottom: 4px !important; }
.appoint-tip { margin: 0 0 12px; color: var(--portal-muted, #606266); font-size: 14px; }
@media (max-width: 560px) {
  .grid { grid-template-columns: 1fr; }
}
</style>
