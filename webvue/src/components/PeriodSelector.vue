<script setup lang="ts">
import { useChartStore, PERIOD_UNITS, type PeriodUnit } from '@/stores'

const chartStore = useChartStore()

const periodLabels: Record<PeriodUnit, string> = {
  '1d': '日线',
  '4h': '4小时',
  '1h': '1小时',
  '30m': '30分钟',
  '15m': '15分钟',
  '5m': '5分钟',
  '1m': '1分钟',
}

function selectPeriod(period: PeriodUnit) {
  chartStore.changePeriod(period)
}

function isActive(period: PeriodUnit): boolean {
  return chartStore.period === period
}
</script>

<template>
  <div class="period-selector">
    <button
      v-for="period in PERIOD_UNITS"
      :key="period"
      class="period-btn"
      :class="{ active: isActive(period) }"
      @click="selectPeriod(period)"
    >
      {{ periodLabels[period] }}
    </button>
  </div>
</template>

<style scoped lang="scss">
.period-selector {
  display: flex;
  align-items: center;
  gap: 12px;
}

.period-btn {
  background: transparent;
  border: none;
  color: #787b86;
  padding: 8px 12px;
  cursor: pointer;
  border-radius: 4px;
  font-size: 13px;
  white-space: nowrap;
  transition: all 0.2s ease;

  &:hover {
    background: #e0e3eb;
    color: #131722;
  }

  &.active {
    background: #2962ff;
    color: white;
  }
}
</style>