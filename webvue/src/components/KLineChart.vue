<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useChartStore, useKlineStore, PERIOD_MAP } from '@/stores'
import { useHQChart, createNetworkFilter, useMatchingWindow, useZigZagIndicator } from '@/composables'
import type { SimilarKlinesResponse } from '@/api'

const chartStore = useChartStore()
const klineStore = useKlineStore()
const containerRef = ref<HTMLElement | null>(null)
const chartInstance = ref<any>(null)
const matchingWindow = useMatchingWindow()

const networkFilter = createNetworkFilter(
  () => chartStore.symbol,
  () => chartStore.period,
  () => chartStore.realtime
)

const { redraw: redrawZigZag, clear: clearZigZag } = useZigZagIndicator(chartInstance)

onMounted(() => {
  if (containerRef.value) {
    const { createKLineChart } = useHQChart()

    const customNetworkFilter = (data: any, callback: any) => {
      networkFilter(data, (result: any) => {
        if (result && result.data && result.count && result.data.length > 0) {
          const lastBar = result.data[result.data.length - 1]
          const datetimef = lastBar[0]*1000000 + lastBar[8]
          klineStore.updateLastBarDate(datetimef)
        }
        callback(result)
      })
    }

    chartInstance.value = createKLineChart({
      container: containerRef.value,
      symbol: chartStore.symbol,
      period: chartStore.period,
      isAutoUpdate: true,
      autoUpdateFrequency: 10000,
      networkFilter: customNetworkFilter,
      windows: [
        { Modify: false, Change: false },
        { Index: 'VOL', Modify: false, Change: false },
      ]
    })

    window.addEventListener('resize', handleResize)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance.value) {
    chartInstance.value = null
  }
  matchingWindow.reset()
  clearZigZag()
})

function handleResize() {
  if (chartInstance.value) {
    chartInstance.value.OnSize()
  }
}

watch(() => chartStore.symbol, (newSymbol) => {
  if (chartInstance.value) {
    chartInstance.value.ChangeSymbol(newSymbol)
    matchingWindow.reset()
    clearZigZag()
  }
})

watch(() => chartStore.period, (newPeriod) => {
  if (chartInstance.value) {
    const periodCode = PERIOD_MAP[newPeriod] || 20001
    chartInstance.value.ChangePeriod(periodCode)
    matchingWindow.reset()
    clearZigZag()
  }
})

function updateHighlight(result: SimilarKlinesResponse) {
  if (result.highlight && chartInstance.value) {
    matchingWindow.update(chartInstance.value, result.highlight)
  }
}

function resetMatchingWindow() {
  if (chartInstance.value) {
    matchingWindow.reset()
  }
}

function redrawMatchingWindow() {
  if (chartInstance.value) {
    matchingWindow.redraw()
  }
}

defineExpose({
  chartInstance,
  updateHighlight,
  resetMatchingWindow,
  redrawMatchingWindow,
  getCurrentWindow: matchingWindow.getCurrentWindow,
  redrawZigZag,
  clearZigZag
})
</script>

<template>
  <div ref="containerRef" class="kline-chart-container"></div>
</template>

<style scoped lang="scss">
.kline-chart-container {
  width: 100%;
  height: 600px;
  background: #fafbfc;
  border-radius: 8px;
  position: relative;
}
</style>