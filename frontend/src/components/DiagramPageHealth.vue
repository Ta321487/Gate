<template>
  <div v-if="health" class="dph">
    <div class="dph-kicker">此页面</div>
    <div class="dph-line" :class="ok ? 'is-ok' : 'is-bad'">
      <span class="dph-mark">{{ ok ? '✓' : '!' }}</span>
      <span>{{ line }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  health: { type: Object, default: null },
})

const ok = computed(() => props.health?.ok !== false)
const line = computed(() => {
  if (ok.value) return '没有交叉或重叠'
  const note = props.health?.note
  return note ? String(note) : '有交叉或重叠'
})
</script>

<style scoped>
.dph {
  display: inline-flex;
  flex-direction: column;
  gap: 4px;
  margin: 0 0 8px;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(0, 0, 0, 0.04);
}
.dph-kicker {
  font-size: 12px;
  color: #666;
}
.dph-line {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}
.dph-line.is-ok {
  color: #1a7f37;
}
.dph-line.is-bad {
  color: #b45309;
}
.dph-mark {
  font-weight: 700;
}
</style>
