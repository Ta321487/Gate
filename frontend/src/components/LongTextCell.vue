<template>
  <div class="long-text-cell" @click.stop>
    <span v-if="!full" class="long-text-empty muted">{{ empty }}</span>
    <template v-else>
      <span
        class="long-text-preview"
        :title="long ? undefined : full"
      >{{ preview }}</span>
      <n-button
        v-if="long"
        text
        size="tiny"
        class="long-text-open"
        @click="show = true"
      >查看全文</n-button>
    </template>

    <n-modal
      v-model:show="show"
      preset="card"
      :title="title"
      class="long-text-modal"
      style="width:min(720px,94vw)"
      :bordered="false"
      :segmented="{ content: true }"
    >
      <pre class="long-text-body">{{ full }}</pre>
      <template #footer>
        <div class="long-text-footer">
          <n-button size="small" :disabled="!full" @click="onCopy">{{ copied ? '已复制' : '复制' }}</n-button>
          <n-button size="small" type="primary" @click="show = false">关闭</n-button>
        </div>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { computed, onUnmounted, ref } from 'vue'
import {
  isLongDisplayText,
  normalizeLongText,
  previewLongText,
} from '../longTextDisplay'

const props = defineProps({
  text: { type: [String, Number], default: '' },
  title: { type: String, default: '全文' },
  empty: { type: String, default: '—' },
  previewChars: { type: Number, default: 72 },
})

const show = ref(false)
const copied = ref(false)
let copyTimer = 0

const full = computed(() => normalizeLongText(props.text))
const long = computed(() => isLongDisplayText(props.text, props.previewChars))
const preview = computed(() => previewLongText(props.text, props.previewChars))

async function writeClipboard(value) {
  try {
    await navigator.clipboard.writeText(value)
    return true
  } catch {
    try {
      const ta = document.createElement('textarea')
      ta.value = value
      ta.setAttribute('readonly', '')
      ta.style.position = 'fixed'
      ta.style.left = '-9999px'
      document.body.appendChild(ta)
      ta.select()
      const ok = document.execCommand('copy')
      document.body.removeChild(ta)
      return ok
    } catch {
      return false
    }
  }
}

async function onCopy() {
  if (!full.value) return
  const ok = await writeClipboard(full.value)
  if (!ok) return
  copied.value = true
  window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copied.value = false
  }, 1400)
}

onUnmounted(() => window.clearTimeout(copyTimer))
</script>

<style scoped>
.long-text-cell {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  max-width: 100%;
}
.long-text-preview {
  min-width: 0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.long-text-empty {
  min-width: 0;
}
.long-text-open {
  flex-shrink: 0;
}
.long-text-body {
  margin: 0;
  max-height: min(60vh, 520px);
  overflow: auto;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font: inherit;
  font-size: 13px;
  line-height: 1.55;
}
.long-text-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
