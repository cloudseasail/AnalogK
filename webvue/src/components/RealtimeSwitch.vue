<script setup lang="ts">
import { computed } from 'vue'
import { useChartStore } from '@/stores'

const chartStore = useChartStore()

const isRealtime = computed(() => chartStore.realtime)

function setRealtime(realtime: boolean) {
  chartStore.changeRealtime(realtime)
}
</script>

<template>
  <div class="mode-switch-container">
    <button
      class="mode-btn"
      :class="{ active: !isRealtime }"
      @click="setRealtime(false)"
    >
      本地数据
    </button>
    <button
      class="mode-btn"
      :class="{ active: isRealtime }"
      @click="setRealtime(true)"
    >
      实时行情
    </button>
  </div>
</template>

<style scoped lang="scss">
.mode-switch-container {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px;
  background: #e0e3eb;
  border-radius: 8px;
  min-width: 140px;
}

.mode-btn {
  flex: 1;
  padding: 8px 16px;
  background: transparent;
  border: none;
  border-radius: 6px;
  color: #787b86;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  text-align: center;

  &:hover {
    color: #2962ff;
    background: #e0e3eb;
  }

  &.active {
    background: #2962ff;
    color: white;
    box-shadow: 0 2px 4px rgba(41, 98, 255, 0.3);
  }
}
</style>