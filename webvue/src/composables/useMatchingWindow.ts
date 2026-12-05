import { ref, computed } from 'vue'
import { useSimilarStore } from '@/stores'
import type { MatchingMode } from '@/stores/similarStore'
import { datetimefSplit, drawRect, clearPicture } from './useHQChart'

const COLORS: Record<MatchingMode, string> = {
  fixed: '#e6e68aff',
  tracking: '#dc99c4ff',
  manual: '#116bc1ff'
}

export function useMatchingWindow() {
  const similarStore = useSimilarStore()
  const pic = ref<any>(null)
  const chartRef = ref<any>(null)
  const highlightRef = ref<{ start: number; end: number; low: number; high: number } | null>(null)

  const currentColor = computed(() => COLORS[similarStore.mode])

  function reset() {
    pic.value = null
    chartRef.value = null
    highlightRef.value = null
  }

  function update(chart: any, highlight: { start: number; end: number; low: number; high: number }) {
    chartRef.value = chart
    highlightRef.value = highlight

    if (!chart || !highlight || !highlight.start || !highlight.end) {
      return
    }

    redraw()
  }

  function drawHighlightRect() {
    if (!chartRef.value || !highlightRef.value) return
    const { start, end, low, high } = highlightRef.value
    if (!start || !end) return

    const PointX = { DateTime: datetimefSplit(start), YValue: low }
    const PointY = { DateTime: datetimefSplit(end), YValue: high }
    pic.value = drawRect(chartRef.value, PointX, PointY, currentColor.value, 1)
  }

  function redraw() {
    if (pic.value) {
      clearPicture(chartRef.value, pic.value)
      pic.value = null
    }
    drawHighlightRect()
  }

  function getCurrentWindow(): { start: number | null; end: number | null; low?: number; high?: number } {
    if (!pic.value) {
      return { start: null, end: null }
    }

    const dt = pic.value.Value[0].DateTime
    const start = dt.Date * 1000000 + dt.Time
    const dt2 = pic.value.Value[1].DateTime
    const end = dt2.Date * 1000000 + dt2.Time

    return {
      start,
      end,
      low: pic.value.Value[0].YValue,
      high: pic.value.Value[1].YValue
    }
  }

  return {
    pic,
    currentColor,
    reset,
    update,
    redraw,
    getCurrentWindow
  }
}