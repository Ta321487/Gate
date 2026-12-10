<template>
  <div class="page">
    <div class="hd">
      <div>
        <h2>{{ pageTitle }}</h2>
        <p class="muted">维护 FAQ / 科普条目。分类从本站已有分类里选，没有单独的知识分类。写清关键词更易命中。</p>
      </div>
      <el-button v-if="tab === 'knowledge'" type="primary" @click="openEdit()">新增条目</el-button>
    </div>

    <el-row :gutter="12" class="stats">
      <el-col :span="6">
        <button
          type="button"
          class="stat-hit"
          :class="{ 'is-on': tab === 'knowledge' }"
          @click="openInbox('knowledge')"
        >
          <el-statistic title="知识条目" :value="stats.knowledgeCount || 0" />
        </button>
      </el-col>
      <el-col :span="6">
        <button
          type="button"
          class="stat-hit"
          :class="{ 'is-on': tab === 'messages' }"
          @click="openInbox('messages')"
        >
          <el-statistic title="对话消息" :value="stats.messageCount || 0" />
        </button>
      </el-col>
      <el-col :span="6">
        <button
          type="button"
          class="stat-hit"
          :class="{ 'is-on': tab === 'feedback' }"
          @click="openInbox('feedback')"
        >
          <el-statistic title="反馈数" :value="stats.feedbackCount || 0" />
        </button>
      </el-col>
      <el-col :span="6">
        <button
          type="button"
          class="stat-hit"
          :class="{ 'is-on': tab === 'feedback' }"
          @click="openInbox('feedback')"
        >
          <el-statistic title="满意率%" :value="stats.satisfiedRate || 0" />
        </button>
      </el-col>
    </el-row>

    <div v-if="tab === 'knowledge'" class="toolbar">
      <el-select
        v-model="category"
        clearable
        filterable
        placeholder="按分类筛选"
        style="width: 200px"
        @change="load"
      >
        <el-option v-for="c in categoryOptions" :key="c" :label="c" :value="c" />
      </el-select>
      <el-button @click="load">查询</el-button>
    </div>

    <template v-if="tab === 'knowledge'">
      <el-table :data="list" stripe>
        <el-table-column prop="id" label="编号" width="70" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="title" label="标题" min-width="140" />
        <el-table-column prop="keywords" label="关键词" min-width="120" />
        <el-table-column prop="hitCount" label="热度" width="80" />
        <el-table-column label="启用" width="80">
          <template #default="{ row }">{{ row.enabled ? '是' : '否' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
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
    </template>

    <template v-else-if="tab === 'messages'">
      <el-table :data="msgList" stripe empty-text="还没有对话记录">
        <el-table-column prop="id" label="编号" width="70" />
        <el-table-column prop="username" label="账号" width="120" />
        <el-table-column prop="role" label="角色" width="90">
          <template #default="{ row }">{{ row.role === 'assistant' ? '助手' : '用户' }}</template>
        </el-table-column>
        <el-table-column prop="content" label="内容" min-width="220" show-overflow-tooltip />
        <el-table-column prop="source" label="来源" width="110" />
        <el-table-column prop="createdAt" label="时间" width="170" />
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="msgPage"
          v-model:page-size="msgSize"
          background
          layout="total, sizes, prev, pager, next"
          :page-sizes="[10, 20, 50]"
          :total="msgTotal"
          @current-change="loadMessages"
          @size-change="loadMessages"
        />
      </div>
    </template>

    <template v-else>
      <el-table :data="fbList" stripe empty-text="还没有用户反馈">
        <el-table-column prop="id" label="编号" width="70" />
        <el-table-column prop="username" label="账号" width="120" />
        <el-table-column label="评价" width="90">
          <template #default="{ row }">{{ row.satisfied ? '满意' : '不满意' }}</template>
        </el-table-column>
        <el-table-column prop="comment" label="备注" min-width="140" show-overflow-tooltip />
        <el-table-column prop="messageContent" label="对应回复" min-width="200" show-overflow-tooltip />
        <el-table-column prop="createdAt" label="时间" width="170" />
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="fbPage"
          v-model:page-size="fbSize"
          background
          layout="total, sizes, prev, pager, next"
          :page-sizes="[10, 20, 50]"
          :total="fbTotal"
          @current-change="loadFeedback"
          @size-change="loadFeedback"
        />
      </div>
    </template>

    <el-dialog v-model="visible" :title="form.id ? '编辑知识' : '新增知识'" width="560px">
      <el-form label-width="80px">
        <el-form-item label="分类">
          <el-select v-model="form.category" filterable placeholder="选择分类" style="width: 100%">
            <el-option v-for="c in categoryOptions" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="form.title" maxlength="128" />
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="form.keywords" placeholder="逗号分隔" maxlength="255" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="6" maxlength="2000" show-word-limit />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../api/http'
import { schemaLabels } from '../../utils/domainSchema.js'

const labels = computed(() => schemaLabels())
const pageTitle = computed(() => labels.value.aiKnowledgePageTitle || 'AI知识库')

const tab = ref('knowledge')
const list = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const msgList = ref([])
const msgTotal = ref(0)
const msgPage = ref(1)
const msgSize = ref(20)
const fbList = ref([])
const fbTotal = ref(0)
const fbPage = ref(1)
const fbSize = ref(20)
const category = ref('')
const categoryOptions = ref([])
const stats = ref({})
const visible = ref(false)
const saving = ref(false)
const form = reactive({
  id: null,
  category: '',
  title: '',
  content: '',
  keywords: '',
  enabled: true,
})

function firstCategory() {
  return categoryOptions.value[0] || ''
}

async function loadCategoryOptions() {
  const names = new Set()
  try {
    const res = await http.get('/api/categories')
    const rows = res.data || res || []
    for (const c of Array.isArray(rows) ? rows : []) {
      const n = String(c?.name || '').trim()
      if (n) names.add(n)
    }
  } catch {
    /* 无分类维时只靠知识表里已有的类 */
  }
  try {
    const res = await http.get('/api/ai-assistant/knowledge', {
      params: { page: 1, size: 200 },
    })
    for (const row of res.data?.list || []) {
      const n = String(row?.category || '').trim()
      if (n) names.add(n)
    }
  } catch {
    /* ignore */
  }
  categoryOptions.value = [...names].sort()
}

async function loadStats() {
  const res = await http.get('/api/ai-assistant/stats')
  stats.value = res.data || {}
}

async function load() {
  const res = await http.get('/api/ai-assistant/knowledge', {
    params: { page: page.value, size: size.value, category: category.value || undefined },
  })
  list.value = res.data?.list || []
  total.value = res.data?.total || 0
  for (const row of list.value) {
    const n = String(row?.category || '').trim()
    if (n && !categoryOptions.value.includes(n)) {
      categoryOptions.value = [...categoryOptions.value, n]
    }
  }
}

async function loadMessages() {
  const res = await http.get('/api/ai-assistant/admin/messages', {
    params: { page: msgPage.value, size: msgSize.value },
  })
  msgList.value = res.data?.list || []
  msgTotal.value = res.data?.total || 0
}

async function loadFeedback() {
  const res = await http.get('/api/ai-assistant/admin/feedback', {
    params: { page: fbPage.value, size: fbSize.value },
  })
  fbList.value = res.data?.list || []
  fbTotal.value = res.data?.total || 0
}

function openInbox(name) {
  tab.value = name
  onTab(name)
}

function onTab(name) {
  if (name === 'messages') loadMessages()
  else if (name === 'feedback') loadFeedback()
  else load()
}

function openEdit(row) {
  if (row) {
    form.id = row.id
    form.category = row.category || firstCategory()
    form.title = row.title || ''
    form.content = row.content || ''
    form.keywords = row.keywords || ''
    form.enabled = row.enabled !== false
    const n = String(form.category || '').trim()
    if (n && !categoryOptions.value.includes(n)) {
      categoryOptions.value = [...categoryOptions.value, n]
    }
  } else {
    form.id = null
    form.category = firstCategory()
    form.title = ''
    form.content = ''
    form.keywords = ''
    form.enabled = true
  }
  visible.value = true
}

async function save() {
  if (!form.category) {
    ElMessage.warning('请选择已有分类')
    return
  }
  if (!form.title.trim() || !form.content.trim()) {
    ElMessage.warning('标题与内容不能为空')
    return
  }
  saving.value = true
  try {
    const payload = {
      category: form.category,
      title: form.title,
      content: form.content,
      keywords: form.keywords,
      enabled: form.enabled,
    }
    if (form.id) await http.put(`/api/ai-assistant/knowledge/${form.id}`, payload)
    else await http.post('/api/ai-assistant/knowledge', payload)
    ElMessage.success('已保存')
    visible.value = false
    await load()
    await loadStats()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`删除「${row.title}」？`, '确认')
  await http.delete(`/api/ai-assistant/knowledge/${row.id}`)
  ElMessage.success('已删除')
  await load()
  await loadStats()
}

onMounted(async () => {
  await loadCategoryOptions()
  await loadStats()
  await load()
})
</script>

<style scoped>
.page { padding: 4px 2px 24px; }
.hd {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}
.hd h2 { margin: 0 0 6px; font-size: 20px; }
.muted { margin: 0; color: #64748b; font-size: 13px; }
.stats { margin-bottom: 14px; }
.stat-hit {
  display: block;
  width: 100%;
  margin: 0;
  padding: 8px 10px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}
.stat-hit:hover { border-color: #86efac; }
.stat-hit.is-on { border-color: #22c55e; background: #f0fdf4; }
.toolbar { display: flex; gap: 8px; margin-bottom: 12px; }
.pager { margin-top: 14px; display: flex; justify-content: flex-end; }
</style>
