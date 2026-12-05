import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getIndicators } from '@/api'
import { useChartStore } from './chartStore'

export interface IndicatorPoint {
  datetime: number
  value: number
  pivot: number
  count: number
}

export interface IndicatorData {
  symbol: string
  period: string
  name: string
  points: IndicatorPoint[]
  lastUpdateDate: number
}

export const useKlineStore = defineStore('kline', () => {
  const chartStore = useChartStore()
  
  const lastBarDate = ref<number>(0)
  const indicatorData = ref<IndicatorData | null>(null)
  const isLoadingIndicator = ref(false)

  function updateLastBarDate(date: number) {
    if (date > lastBarDate.value) {
      lastBarDate.value = date
      checkIndicatorUpdate()
    }
  }

  async function checkIndicatorUpdate() {
    if (!indicatorData.value || lastBarDate.value > indicatorData.value.lastUpdateDate) {
      await loadIndicator('ZigZag')
    }
  }

  async function loadIndicator(indicatorName: string) {
    if (isLoadingIndicator.value) return
    
    isLoadingIndicator.value = true
    
    try {
      const response = await getIndicators({
        symbol: chartStore.symbol,
        period: chartStore.period,
        indicator: indicatorName,
        realtime: chartStore.realtime,
        datetimef: lastBarDate.value
      })

      if (response.code === 0 && response.data) {
        if (response.data.length === 0) {
          return
        }
                
        let newPoints: IndicatorPoint[] = response.data
        
        if (indicatorData.value && indicatorData.value.symbol === chartStore.symbol) {
          const existingPoints = indicatorData.value.points
          const firstNewDatetime = response.data[0].datetime
          
          const sliceIndex = existingPoints.findIndex(
            (p: IndicatorPoint) => p.datetime >= firstNewDatetime
          )
          
          if (sliceIndex !== -1) {
            newPoints = [...existingPoints.slice(0, sliceIndex), ...response.data]
          } else {
            newPoints = [...existingPoints, ...response.data]
          }
        }

        indicatorData.value = {
          symbol: chartStore.symbol,
          period: chartStore.period,
          name: indicatorName,
          points: newPoints,
          lastUpdateDate: lastBarDate.value
        }
      }
    } catch (error) {
      console.error('Failed to load indicator:', error)
    } finally {
      isLoadingIndicator.value = false
    }
  }

  function getIndicatorPoints(): IndicatorPoint[] {
    return indicatorData.value?.points || []
  }

  function reset() {
    lastBarDate.value = 0
    indicatorData.value = null
  }

  return {
    lastBarDate,
    indicatorData,
    isLoadingIndicator,
    updateLastBarDate,
    loadIndicator,
    getIndicatorPoints,
    reset
  }
})
