import { ref, watch, onBeforeUnmount } from 'vue'
import { useKlineStore, useChartStore } from '@/stores'
import { drawLine, datetimefSplit, clearPicture } from './useHQChart'

export function useZigZagIndicator(chartInstanceRef: any) {
  const klineStore = useKlineStore()
  const chartStore = useChartStore()

  const lineObjects = ref<any[]>([])
  const lastDrawnIndex = ref(-1)

  function clearAllLines() {
    if (!chartInstanceRef.value) return
    lineObjects.value.forEach(pic => {
      clearPicture(chartInstanceRef.value, pic)
    })
    lineObjects.value = []
    lastDrawnIndex.value = -1
  }

  function drawIndicatorLines() {
    if (!chartInstanceRef.value) return
    
    const points = klineStore.getIndicatorPoints()
    
    if (points.length < 2) return
    
    if (lastDrawnIndex.value === -1) {
      clearAllLines()
      
      for (let i = 0; i < points.length - 1; i++) {
        const point1 = points[i]
        const point2 = points[i + 1]
        
        const line = drawLine(
          chartInstanceRef.value,
          {
            DateTime: datetimefSplit(point1.datetime),
            YValue: point1.value
          },
          {
            DateTime: datetimefSplit(point2.datetime),
            YValue: point2.value
          },
          point2.pivot > 0 ? '#ef4444' : '#22c55e',
          1,
          false
        )
        
        if (line) {
          lineObjects.value.push(line)
        }
      }
      
      lastDrawnIndex.value = points.length - 1
    } else {
      const startIndex = lastDrawnIndex.value
      
      if (startIndex >= points.length - 1) return
      
      if (startIndex > 0) {
        clearPicture(chartInstanceRef.value, lineObjects.value[lineObjects.value.length - 1])
        lineObjects.value.pop()
      }
      
      for (let i = Math.max(0, startIndex - 1); i < points.length - 1; i++) {
        const point1 = points[i]
        const point2 = points[i + 1]
        
        const line = drawLine(
          chartInstanceRef.value,
          {
            DateTime: datetimefSplit(point1.datetime),
            YValue: point1.value
          },
          {
            DateTime: datetimefSplit(point2.datetime),
            YValue: point2.value
          },
          point1.pivot > 0 ? '#ef4444' : '#22c55e',
          1,
          false
        )
        
        if (line) {
          lineObjects.value.push(line)
        }
      }
      
      lastDrawnIndex.value = points.length - 1
    }
  }

  function redraw() {
    clearAllLines()
    lastDrawnIndex.value = -1
    drawIndicatorLines()
  }

  const unwatchIndicatorPoints = watch(() => klineStore.getIndicatorPoints(), () => {
    drawIndicatorLines()
  }, { deep: true })

  const unwatchSymbol = watch(() => chartStore.symbol, () => {
    clearAllLines()
    klineStore.reset()
  })

  const unwatchPeriod = watch(() => chartStore.period, () => {
    clearAllLines()
    klineStore.reset()
  })


  onBeforeUnmount(() => {
    unwatchIndicatorPoints()
    unwatchSymbol()
    unwatchPeriod()
    clearAllLines()
  })

  return {
    drawIndicatorLines,
    clearAllLines,
    redraw,
    clear: clearAllLines
  }
}
