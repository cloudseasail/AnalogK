<script setup lang="ts">
import { useUIStore } from '@/stores'
import PeriodSelector from './PeriodSelector.vue'
import RealtimeSwitch from './RealtimeSwitch.vue'
import ModeSelector from './ModeSelector.vue'
import type { MatchingMode } from '@/stores'
import { useChartStore } from '@/stores'

const uiStore = useUIStore()
const chartStore = useChartStore()

const emit = defineEmits<{
  (e: 'mode-change', mode: MatchingMode): void
  (e: 'refresh'): void
}>()

function openSearch() {
  uiStore.showSearchPopup()
}

function handleModeChange(mode: MatchingMode) {
  emit('mode-change', mode)
}

function handleRefresh() {
  emit('refresh')
}
</script>

<template>
  <div class="top-toolbar">
    <div class="toolbar-item symbol-info">
      <span class="symbol-code">{{ chartStore.symbol }}</span>
      <span class="symbol-name" v-if="chartStore.symbolName">{{ chartStore.symbolName }}</span>
    </div>
    <!-- Centered group: search and period selector -->
    <div class="center-group">
      <div class="toolbar-item">
        <button class="search-box-btn" @click="openSearch">
          <span class="iconfont icon-sousuo"></span>
          <span class="search-text">搜索品种</span>
        </button>
      </div>

      <div class="toolbar-item">
        <PeriodSelector />
      </div>
    
      <div class="toolbar-item">
        <RealtimeSwitch />
      </div>
    </div>

    <div class="toolbar-item toolbar-item-right">
      <ModeSelector
        @mode-change="handleModeChange"
        @refresh="handleRefresh"
      />
    </div>
  </div>
</template>

<style scoped lang="scss">
  .top-toolbar {
    height: 56px;
    background: #f2f3f5;
    display: flex;
    align-items: center;
    /* Align items to the left, then push the last group to the right */
    justify-content: flex-start;
    padding: 0 16px;
    gap: 24px;
    overflow-x: auto;
    white-space: nowrap;
    width: 100%;
  }

/* Symbol display: keep on the same line (code + name) */
  .symbol-info {
    display: flex;
    align-items: baseline;
    font-size: 16px; /* larger font for visibility */
    color: #0a0a0a;
    gap: 6px;
  }

  .symbol-code {
    font-weight: 700;
    color: #2b6cb0;
  }

  .symbol-name {
    color: #4a5568;
  }

.toolbar-item {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-shrink: 0;
}

  .toolbar-item-right {
    /* keep it at the end of flex container */
    margin-left: auto;
  }

  /* Centered group (search + period selector) */
  .center-group {
    display: flex;
    align-items: center;
    gap: 24px;
    margin: 0 auto;
  }

.search-box-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #f2f3f5;
  border: 1px solid #e0e3eb;
  color: #131722;
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s ease;

  &:hover {
    background: #e0e3eb;
    border-color: #2962ff;
  }

  .iconfont {
    font-size: 16px;
  }
}

.icon-sousuo::before {
  content: '🔍';
}
</style>