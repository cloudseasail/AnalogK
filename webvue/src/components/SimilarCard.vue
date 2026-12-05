<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useHQChart, datetimefSplit, drawRect } from '@/composables'
import { PERIOD_MAP } from '@/stores'
import type { PeriodUnit } from '@/stores/chartStore'
import type { CardInfo } from '@/api'

const props = defineProps<{
  card: {
    info: CardInfo
    klines: []
  }
  type: 'long' | 'short'
  index: number
  mode: string
}>()

const chartContainerRef = ref<HTMLElement | null>(null)
const chartInstance = ref<any>(null)
const highlightPic = ref<any>(null)

const COLORS: Record<string, string> = {
  fixed: '#e6e68aff',
  tracking: '#dc99c4ff',
  manual: '#116bc1ff'
}

const categoryTitles: Record<string, string> = {
  'corrTop1': '相似度 Top1',
  'corrTop2': '相似度 Top2',
  'corrTop3': '相似度 Top3',
  'winMax': '最大盈利',
  'lossMax': '最大亏损',
  'wlrMax': '最大盈亏比',
  'winMin': '最小盈利',
  'lossMin': '最小亏损',
  'wlrMin': '最小盈亏比'
}

function formatDate(dateNum: number): string {
  const str = dateNum.toString()
  if (str.length < 8) return str
  return `${str.substring(0, 4)}-${str.substring(4, 6)}-${str.substring(6, 8)}`
}

function getTitle(): string {
  return categoryTitles[props.card.info.category] || props.card.info.category
}

function getSymbolInfo(): string {
  const info = props.card.info
  return `${info.symbol} (${formatDate(info.start_date)} ~ ${formatDate(info.end_date)})`
}

function cleanupChart() {
  if (chartInstance.value) {
    // 清理绘制的图形
    if (highlightPic.value) {
      chartInstance.value.ClearChartDrawPicture(highlightPic.value)
      highlightPic.value = null
    }
    
    // 调用 ChartDestroy 方法销毁图表
    if (typeof chartInstance.value.ChartDestroy === 'function') {
      chartInstance.value.ChartDestroy()
    }
    
    // 清理图表实例
    chartInstance.value = null
  }
  
  // 清空容器内容，确保完全清除旧图表
  if (chartContainerRef.value) {
    chartContainerRef.value.innerHTML = ''
  }
}

function initMiniChart() {
  if (!chartContainerRef.value) {
    return
  }

  // 先清理旧图表
  cleanupChart()

  const { createKLineChart } = useHQChart()
  const klineData = {
    symbol: props.card.info.symbol,
    name: props.card.info.symbol,
    count: props.card.klines.length || 0,
    data: props.card.klines || [],
    code : 0
  }
  
  
  if (klineData.data.length === 0) {
    return
  }

  const unit = props.card.info.unit || '1d'
  const period: PeriodUnit = unit as PeriodUnit
  const periodCode = PERIOD_MAP[period] || 40001
  
  const localNetworkFilter = (data: any, callback: any) => {
    switch (data.Name) {
      case 'KLineChartContainer::RequestHistoryMinuteData':
      case 'KLineChartContainer::RequestHistoryData':
        callback({
          data: klineData.data,
          count: klineData.data.length,
          name: props.card.info.symbol,
          symbol: props.card.info.symbol
        })
        break
      default:
        break
    }
    data.PreventDefault = true
  }

  chartInstance.value = createKLineChart({
    container: chartContainerRef.value,
    symbol: props.card.info.symbol,
    period: period,
    isAutoUpdate: false,
    networkFilter: localNetworkFilter,
    windows: [{ Modify: false, Change: false }],
    klineOptions: {
      KLine: {
        Period: periodCode,
        MaxRequestDataCount: 100,
        PageSize: klineData.data.length,
        IsShowTooltip: false,
        DrawType: 0
      },
      Frame: [],
      ExtendChart: [],
      EnableZoomDown: false,
      CorssCursorTouchEnd: false,
      IsShowRightMenu: false
    }
  })

  setTimeout(() => {
    drawHighlight()
  }, 100)
}

function drawHighlight() {
  if (!chartInstance.value) return

  const info = props.card.info
  const color = COLORS[props.mode]

  // 先清理旧的图形
  if (highlightPic.value) {
    chartInstance.value.ClearChartDrawPicture(highlightPic.value)
    highlightPic.value = null
  }

  const PointX = { DateTime: datetimefSplit(info.start_date), YValue: info.low }
  const PointY = { DateTime: datetimefSplit(info.end_date), YValue: info.high }

  // 保存绘制的图形引用
  highlightPic.value = drawRect(chartInstance.value, PointX, PointY, color, 1)
}

onMounted(() => {
  setTimeout(initMiniChart, props.index * 100)
})

onBeforeUnmount(() => {
  cleanupChart()
})

// 监听 card 数据变化，重新初始化图表
watch(() => props.card, () => {
  setTimeout(initMiniChart, props.index * 100)
}, { deep: true })

watch(() => props.mode, () => {
  if (chartInstance.value) {
    drawHighlight()
  }
})
</script>

<template>
  <div class="chart-card">
    <div class="card-header-ultra-compact">
      <div class="header-left">
        <div class="chart-title">{{ getTitle() }}</div>
        <div class="chart-symbol">{{ getSymbolInfo() }}</div>
      </div>
      <div class="header-badges">
        <span class="badge-item">
          <span class="badge-label">相似度</span>
          <span class="badge-value">{{ (card.info.corr * 100).toFixed(1) }}%</span>
        </span>
        <span class="badge-item">
          <span class="badge-label">盈利</span>
          <span class="badge-value profit">{{ (card.info.win * 100).toFixed(1) }}%</span>
        </span>
        <span class="badge-item">
          <span class="badge-label">亏损</span>
          <span class="badge-value loss">-{{ (card.info.loss * 100).toFixed(1) }}%</span>
        </span>
        <span class="badge-item">
          <span class="badge-label">盈亏比</span>
          <span class="badge-value">{{ card.info.wlr.toFixed(2) }}</span>
        </span>
      </div>
    </div>
    <div :id="`mini-chart-${type}-${card.info.category}`" ref="chartContainerRef" class="mini-kline"></div>
  </div>
</template>

<style scoped lang="scss">
.chart-card {
  background: #ffffff;
  border-radius: 10px;
  overflow: hidden;
  transition: all 0.3s ease;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);

  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
    border-color: #d1d5db;
  }
}

.card-header-ultra-compact {
  padding: 12px 14px;
  background: linear-gradient(135deg, #f9fafb 0%, #f3f4f6 100%);
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.header-left {
  flex: 1;
  min-width: 0;
}

.chart-title {
  font-size: 15px;
  color: #374151;
  font-weight: 600;
  line-height: 1.4;
  margin-bottom: 3px;
}

.chart-symbol {
  font-size: 11px;
  color: #9ca3af;
  font-weight: 400;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.header-badges {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.badge-item {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  padding: 4px 8px;
  background: #ffffff;
  border-radius: 6px;
  border: 1px solid #e5e7eb;
  min-width: 48px;
}

.badge-label {
  color: #9ca3af;
  font-size: 10px;
  font-weight: 500;
  line-height: 1;
  margin-bottom: 3px;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

.badge-value {
  font-weight: 700;
  color: #1f2937;
  font-size: 14px;
  line-height: 1;

  &.profit {
    color: #ef4444;
  }

  &.loss {
    color: #10b981;
  }
}

.mini-kline {
  width: 100%;
  height: 300px;
  background: #fafbfc;
}
</style>