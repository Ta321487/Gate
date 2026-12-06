<template>
  <div>
    <section class="hero">
      <div>
        <h1>{{ pageTitle }}</h1>
        <p>{{ defaultAddressHint }}</p>
      </div>
      <div class="tools">
        <el-button type="primary" @click="openCreate">新增地址</el-button>
      </div>
    </section>

    <p v-if="!list.length" class="empty muted">还没有收货地址，点右上角新增。</p>
    <div v-else class="addr-list">
      <article
        v-for="row in list"
        :key="row.id"
        class="card addr-card"
        :class="{ default: row.isDefault }"
      >
        <div class="addr-top">
          <span class="addr-name">{{ row.contactName }} {{ row.phone }}</span>
          <el-tag v-if="row.isDefault" size="small" type="warning" effect="plain">{{ defaultAddressLabel }}</el-tag>
          <el-tag v-if="row.tag" size="small" effect="plain">{{ row.tag }}</el-tag>
        </div>
        <p class="addr-line">{{ row.addressLine }}</p>
        <div class="card-acts">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button
            v-if="!row.isDefault"
            link
            type="primary"
            @click="setDefault(row)"
          >{{ defaultAddressLabel }}</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </div>
      </article>
    </div>

    <el-dialog v-model="visible" :title="form.id ? '编辑地址' : '新增地址'" width="480px" destroy-on-close>
      <el-form label-position="top" require-asterisk-position="right">
        <el-form-item label="标签" required>
          <el-select
            v-model="form.tag"
            filterable
            placeholder="请选择标签"
            style="width: 100%"
          >
            <el-option v-for="t in tagOptions" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <div class="grid">
          <el-form-item label="联系人" required>
            <el-input v-model="form.contactName" maxlength="32" />
          </el-form-item>
          <el-form-item label="手机" required>
            <el-input v-model="form.phone" maxlength="20" />
          </el-form-item>
        </div>
        <el-form-item v-if="regionOn" label="省市区" required>
          <el-cascader
            v-model="regionPath"
            :options="regionOptions"
            clearable
            style="width: 100%"
            placeholder="请选择省、市、区"
          />
        </el-form-item>
        <el-form-item label="详细地址" required>
          <el-input v-model="form.addressLine" type="textarea" :rows="2" maxlength="200" />
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="form.isDefault">{{ defaultAddressLabel }}</el-checkbox>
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
import { getSchema, menuLabel } from '../../utils/domainSchema.js'
import { addressTagOptions, normalizeAddressTag } from '../../utils/addressTags.js'
import { regionOptions } from '../../utils/regionOptions.js'
import { useUnsavedGuard } from '../../utils/unsavedGuard.js'

const pageTitle = computed(() => menuLabel('user', 'addresses', '收货地址'))
const defaultAddressLabel = computed(() => getSchema()?.labels?.defaultAddressLabel || '设为默认')
const defaultAddressHint = computed(
  () => getSchema()?.labels?.defaultAddressHint || '管理收货地址；下单时优先使用默认地址。',
)
const tagOptions = computed(() => addressTagOptions())
const regionOn = computed(() => !!getSchema()?.uxCrosscut?.region)
const regionPath = ref([])
const list = ref([])
const visible = ref(false)
useUnsavedGuard(visible)
const saving = ref(false)
const form = reactive({
  id: null,
  tag: '家',
  contactName: '',
  phone: '',
  addressLine: '',
  isDefault: false,
})

async function load() {
  const res = await http.get('/api/addresses')
  list.value = res.data || []
}

function resetForm() {
  form.id = null
  form.tag = tagOptions.value[0] || '家'
  form.contactName = ''
  form.phone = ''
  form.addressLine = ''
  form.isDefault = !list.value.length
  regionPath.value = []
}

function openCreate() {
  resetForm()
  visible.value = true
}

function openEdit(row) {
  form.id = row.id
  form.tag = row.tag || tagOptions.value[0] || '家'
  form.contactName = row.contactName || ''
  form.phone = row.phone || ''
  form.addressLine = row.addressLine || ''
  form.isDefault = !!row.isDefault
  regionPath.value = []
  visible.value = true
}

async function save() {
  const regionText = regionOn.value ? (regionPath.value || []).filter(Boolean).join('') : ''
  if (regionOn.value && !form.id && !regionText) {
    ElMessage.warning('请选择省、市、区')
    return
  }
  if (!form.contactName.trim() || !form.phone.trim() || !form.addressLine.trim()) {
    ElMessage.warning('请填写联系人、手机与详细地址')
    return
  }
  saving.value = true
  try {
    const body = {
      contactName: form.contactName.trim(),
      phone: form.phone.trim(),
      addressLine: regionText ? `${regionText}${form.addressLine.trim()}` : form.addressLine.trim(),
      tag: normalizeAddressTag(form.tag),
      isDefault: !!form.isDefault,
    }
    if (form.id) {
      await http.put(`/api/addresses/${form.id}`, body)
    } else {
      await http.post('/api/addresses', body)
    }
    ElMessage.success('已保存')
    visible.value = false
    await load()
  } finally {
    saving.value = false
  }
}

async function setDefault(row) {
  await http.put(`/api/addresses/${row.id}`, { isDefault: true })
  ElMessage.success(`已将「${row.tag || '地址'}」设为默认`)
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`删除地址「${row.tag || ''} ${row.addressLine}」？`, '删除', {
    type: 'warning',
  })
  await http.delete(`/api/addresses/${row.id}`)
  ElMessage.success('已删除')
  load()
}

onMounted(load)
</script>

<style scoped>
.hero {
  margin-bottom: 16px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}
.hero h1 { margin: 0 0 6px; font-size: 22px; }
.hero p { margin: 0; color: var(--portal-muted, #64748b); font-size: 13px; }
.tools { display: flex; gap: 8px; }
.muted { color: var(--portal-muted, #94a3b8); }
.empty { margin: 24px 0; font-size: 13px; }
.addr-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.addr-card {
  padding: 12px 14px;
  border: 1px solid var(--portal-line, #e2e8f0);
  border-radius: var(--portal-radius-sm, 8px);
  background: var(--portal-surface, #fff);
}
.addr-card.default {
  border-color: color-mix(in srgb, var(--el-color-primary) 45%, var(--portal-line, #e2e8f0));
  background: color-mix(in srgb, var(--el-color-primary) 5%, #fff);
}
.addr-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.addr-name { font-weight: 600; font-size: 14px; }
.addr-line {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--portal-muted, #64748b);
  line-height: 1.45;
  word-break: break-word;
}
.card-acts {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 12px;
}
@media (max-width: 520px) {
  .grid { grid-template-columns: 1fr; }
}
</style>
