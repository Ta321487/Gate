<template>
  <div>
    <div v-if="marketplace && isSuper" class="toolbar">
      <el-radio-group v-model="channel" size="default" @change="onChannel">
        <el-radio-button value="user">用户留言</el-radio-button>
        <el-radio-button value="merchant">商家留言</el-radio-button>
      </el-radio-group>
    </div>
    <p v-if="pageLead" class="lead">{{ pageLead }}</p>
    <section v-if="marketplace && !isSuper" ref="composerEl" class="composer">
      <el-input
        v-model="draft"
        type="textarea"
        :rows="3"
        maxlength="500"
        show-word-limit
        placeholder="写给平台管理员的说明或咨询…"
      />
      <el-button type="primary" :loading="posting" @click="submit">提交留言</el-button>
    </section>
    <div class="table-scroll">
    <el-table :data="list" stripe>
      <el-table-column prop="nickname" :label="nameCol" width="140">
        <template #default="{ row }">{{ row.nickname || row.username || '—' }}</template>
      </el-table-column>
      <el-table-column prop="body" label="内容" min-width="200" show-overflow-tooltip />
      <el-table-column prop="reply" label="平台回复" min-width="160" show-overflow-tooltip>
        <template #default="{ row }">{{ row.reply || '—' }}</template>
      </el-table-column>
      <el-table-column prop="createdAt" label="时间" width="170" />
      <el-table-column v-if="canModerate || canFollowUp" label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <div class="table-ops">
            <template v-if="canModerate">
              <el-button link type="primary" @click="openReply(row)">回复</el-button>
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
            <el-button
              v-else-if="canFollowUp"
              link
              type="primary"
              @click="followUp(row)"
            >继续留言</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    </div>
    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="size"
        background
        layout="total, sizes, prev, pager, next"
        :page-sizes="[10, 20, 50]"
        :total="total"
        @current-change="load"
        @size-change="load"
      />
    </div>
    <el-dialog v-model="visible" title="回复留言" width="520px">
      <p class="quote">{{ current.body }}</p>
      <p v-if="current.reply" class="quote prior">平台已回复：{{ current.reply }}</p>
      <el-input
        v-model="replyText"
        type="textarea"
        :rows="4"
        maxlength="500"
        show-word-limit
        :placeholder="current.reply ? '重新写一句回复' : '写一句回复'"
      />
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="saveReply">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
/** 留言管理：超管回复用户/商家留言；商家只能新开留言，不可改平台 reply */
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../api/http'
import { getSchema } from '../../utils/domainSchema.js'

const marketplace = computed(() => !!getSchema()?.shopMarketplace)
const isSuper = computed(() => localStorage.getItem('superAdmin') === 'true')
/** 超管看管理导语，商家看 Staff 导语；勿回落到买家 guestbookPageLead */
const pageLead = computed(() => {
  const labels = getSchema()?.labels || {}
  const adminLead = String(labels.guestbookAdminPageLead || '').trim()
  const staffLead = String(labels.guestbookStaffPageLead || '').trim()
  if (marketplace.value) {
    if (isSuper.value) return adminLead || '查看并回复买家与商家留言。'
    return staffLead || '向平台反馈店铺问题，管理员会尽快回复。'
  }
  return adminLead || staffLead || ''
})
/** 多店：仅平台总管可改平台回复；单店：后台办理岗可回复 */
const canModerate = computed(() => {
  if (marketplace.value) return isSuper.value
  return localStorage.getItem('role') === 'admin'
})
/** 多店商家：只能继续发新留言，禁止打开「回复」去改平台文案 */
const canFollowUp = computed(() => marketplace.value && !isSuper.value)
const channel = ref('user')
const nameCol = computed(() =>
  marketplace.value && isSuper.value && channel.value === 'merchant' ? '商家' : '留言人',
)

const list = ref([])
const page = ref(1)
const size = ref(20)
const total = ref(0)
const visible = ref(false)
const replyText = ref('')
const current = reactive({ id: null, body: '', reply: '' })
const draft = ref('')
const posting = ref(false)
const composerEl = ref(null)

function onChannel() {
  page.value = 1
  load()
}

async function load() {
  const params = { page: page.value, size: size.value }
  if (marketplace.value && isSuper.value) params.channel = channel.value
  const res = await http.get('/api/guestbook', { params })
  list.value = res.data?.list || []
  total.value = res.data?.total || 0
}

async function submit() {
  const body = draft.value.trim()
  if (!body) {
    ElMessage.warning('请填写留言内容')
    return
  }
  posting.value = true
  try {
    await http.post('/api/guestbook', { body })
    ElMessage.success('已提交，等待平台回复')
    draft.value = ''
    page.value = 1
    await load()
  } finally {
    posting.value = false
  }
}

function openReply(row) {
  Object.assign(current, {
    id: row.id,
    body: row.body || '',
    reply: row.reply || '',
  })
  // 不把平台旧回复填进编辑框，避免商家/误操作「回显」成自己在改平台话
  replyText.value = ''
  visible.value = true
}

/** 商家跟帖：新开一条留言，绝不把平台 reply 写入草稿 */
async function followUp(row) {
  draft.value = ''
  await nextTick()
  composerEl.value?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
  const tip = row?.reply
    ? '请在上方重新留言给平台（不会改动平台已回复的内容）'
    : '请在上方留言给平台'
  ElMessage.info(tip)
}

async function saveReply() {
  if (!replyText.value.trim()) {
    ElMessage.warning('请填写回复')
    return
  }
  await http.put(`/api/guestbook/${current.id}/reply`, { reply: replyText.value.trim() })
  ElMessage.success('已回复')
  visible.value = false
  load()
}

async function remove(row) {
  await ElMessageBox.confirm('确认删除该留言？', '删除')
  await http.delete(`/api/guestbook/${row.id}`)
  ElMessage.success('已删除')
  load()
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lead { margin: 0 0 10px; color: var(--portal-muted, #606266); font-size: 13px; }
.composer { margin-bottom: 14px; display: flex; flex-direction: column; gap: 8px; align-items: flex-start; }
.pager { margin-top: 16px; display: flex; justify-content: flex-end; }
.quote {
  margin: 0 0 12px;
  padding: 10px 12px;
  background: color-mix(in srgb, var(--portal-bg, #f5f7fa) 72%, var(--portal-surface, #fff));
  border: var(--portal-border-width, 1px) solid var(--portal-line, #e2e8f0);
  border-radius: var(--portal-radius-sm, 4px);
  white-space: pre-wrap;
  line-height: 1.55;
}
.quote.prior {
  color: var(--portal-muted, #606266);
  font-size: 13px;
}
</style>
