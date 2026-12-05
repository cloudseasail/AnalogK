<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useSimilarStore, type MatchingMode } from '@/stores'

const similarStore = useSimilarStore()

const emit = defineEmits<{
  (e: 'mode-change', mode: MatchingMode): void
  (e: 'refresh'): void
}>()

const modeOptions = [
  { value: 'fixed', label: '[滑动] 固定窗口滑动更新' },
  { value: 'tracking', label: '[锁定] 锁定窗口自动跟踪' },
  { value: 'manual', label: '[回测] 手动窗口手动刷新' }
] as const

const localMode = ref<MatchingMode>(similarStore.mode)

watch(() => similarStore.mode, (newMode) => {
  localMode.value = newMode
})

watch(() => similarStore.modeResetTrigger, () => {
  localMode.value = 'fixed'
})

const showRefreshButton = computed(() => similarStore.mode === 'manual')

function handleModeChange(event: Event) {
  const target = event.target as HTMLSelectElement
  const newMode = target.value as MatchingMode
  emit('mode-change', newMode)
}

function handleRefresh() {
  emit('refresh')
}
</script>

<template>
  <div class="pattern-mode-selector">
    <span class="selector-text">匹配模式:</span>
    <select v-model="localMode" class="mode-select" @change="handleModeChange">
      <option
        v-for="option in modeOptions"
        :key="option.value"
        :value="option.value"
      >
        {{ option.label }}
      </option>
    </select>
    <button
      v-if="showRefreshButton"
      class="refresh-btn"
      @click="handleRefresh"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M21.5 2v6h-6M2.5 22v-6h6"/>
        <path d="M2 12a10 10 0 0 0 20 0 10 10 0 0 0-20 0z"/>
      </svg>
      刷新
    </button>
  </div>
</template>

<style scoped lang="scss">
.pattern-mode-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.selector-text {
  font-size: 14px;
  color: #374151;
  font-weight: 500;
}

.mode-select {
  padding: 8px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #ffffff;
  font-size: 14px;
  color: #374151;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: #d1d5db;
    background: #f9fafb;
  }

  &:focus {
    outline: none;
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
  }
}

.refresh-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #2962ff;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    background: #1e53e5;
    box-shadow: 0 2px 4px rgba(41, 98, 255, 0.3);
  }

  &:active {
    transform: scale(0.98);
  }

  svg {
    flex-shrink: 0;
  }
}
</style>