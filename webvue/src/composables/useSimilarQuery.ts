import { ref, Ref } from 'vue'
import { useChartStore, useSimilarStore, useUIStore, PERIOD_MAP } from '@/stores'
import { getSimilarKlines } from '@/api'
import type { MatchingMode } from '@/stores/similarStore'
import KLineChart from './KLineChart.vue'
export function useSimilarQuery(klineChartRef?: Ref<InstanceType<typeof KLineChart> | null>) {
  const chartStore = useChartStore()
  const similarStore = useSimilarStore()
  const uiStore = useUIStore()

  const timer = ref<ReturnType<typeof setTimeout> | null>(null)
  const requestSeq = ref(0)
  

  function querySimilarKlines(
    startDatetime: number = 0,
    endDatetime: number = 0
  ) {
    if (!similarStore.database) {
      uiStore.showToast('请先创建或选择一个数据库', 'error', 10000)
      return
    }

    requestSeq.value++
    const seq = requestSeq.value

    similarStore.setLoading(true)

    const period = chartStore.period
    const periodCode = PERIOD_MAP[period] || 20001

    const data = {
      symbol: chartStore.symbol,
      period: period,
      mode: similarStore.mode,
      start_datetime: startDatetime,
      end_datetime: endDatetime,
      database: similarStore.database,
      realtime: chartStore.realtime
    }

    getSimilarKlines(data)
      .then((result) => {
        if (seq !== requestSeq.value) {
          return
        }
        if (result.code < 0) {
          similarStore.setError(result.message || '查询失败')
          uiStore.showToast(`[${getModeText(similarStore.mode)}模式]: ${result.message || '查询失败'}`, 'error', 3000)
          return
        }
        
        if (result.ready){
          similarStore.setError(null)
          uiStore.showToast(`[${getModeText(similarStore.mode)}模式]: 查询成功，正在更新图表`, 'success', 3000)
          similarStore.setSimilarResult(result)
        }

        if (similarStore.autoUpdate && result.code >= 0) {
          var msToNext  = 1000
          if (result.ready){
            similarStore.lastQueryDatetime = result.datetime
            msToNext = chartStore.getMillisecondsToNext(periodCode)
          }
   
          timer.value = setTimeout(() => {
            modeUpdate()
          }, msToNext)
        }
      })
      .catch((error) => {
        if (seq !== requestSeq.value) {
          return
        }
        similarStore.setError(error.message || '查询失败')
        uiStore.showToast(`[${getModeText(similarStore.mode)}模式]: ${error.message || '查询失败'}`, 'error', 3000)
      })
      .finally(() => {
        similarStore.setLoading(false)
      })
  }

  function modeUpdate() {

    switch (similarStore.mode) {
      case 'tracking': {
        const currentWindow = klineChartRef?.value?.getCurrentWindow()
        if (currentWindow) {
          querySimilarKlines(currentWindow.start || 0, similarStore.lastQueryDatetime)
        }
        break
      }
      case 'manual': {
        const currentWindow = klineChartRef?.value?.getCurrentWindow()
        if (currentWindow) {
          querySimilarKlines(currentWindow.start || 0, currentWindow.end || 0)
        }
        break
      }
      case 'fixed':
      default: {
        querySimilarKlines(0, similarStore.lastQueryDatetime)
        break
      }
    }
  }

  function getModeText(mode: MatchingMode): string {
    const modeTexts: Record<MatchingMode, string> = {
      fixed: '滑动窗口',
      tracking: '锁定跟踪',
      manual: '手动回测'
    }
    return modeTexts[mode] || mode
  }

  function startAutoQuery() {
    if (!similarStore.database) {
      uiStore.showToast('请先创建或选择一个数据库', 'error', 10000)
      return
    }
    
    similarStore.autoUpdate = true
    if (timer.value) {
      clearTimeout(timer.value)
      timer.value = null
    }
    timer.value = setTimeout(modeUpdate, 1000)
    uiStore.showToast('正在启动自动更新...', 'info', 3000)
  }

  function stopAutoQuery() {
    similarStore.autoUpdate = false
    if (timer.value) {
      clearTimeout(timer.value)
      timer.value = null
    }
  }

  function manualRefresh() {
    if (similarStore.mode !== 'manual') {
      return
    }
    modeUpdate()
    uiStore.showToast('正在查询数据库，请不要重复刷新', 'info', 3000)
  }

  function reset() {
    similarStore.setMode('fixed')
    similarStore.lastQueryDatetime = 0
    requestSeq.value = 0

    if (timer.value) {
      clearTimeout(timer.value)
      timer.value = null
    }

    startAutoQuery()
  }

  function switchMode(newMode: MatchingMode) {
    const isReady = similarStore.highlightWindow !== null

    if (!isReady) {
      uiStore.showToast('请等待K线数据库加载完成, 再切换模式...', 'error', 3000)
      similarStore.modeResetTrigger++
      return
    }

    similarStore.setMode(newMode)

    if (timer.value) {
      clearTimeout(timer.value)
      timer.value = null
    }

    similarStore.lastQueryDatetime = 0

    // Force re-query to update highlight window color
    // modeUpdate()

    if (newMode === 'manual') {
      stopAutoQuery()
    } else {
      startAutoQuery()
    }
  }

  function cleanup() {
    if (timer.value) {
      clearTimeout(timer.value)
      timer.value = null
    }
  }

  return {
    querySimilarKlines,
    modeUpdate,
    startAutoQuery,
    stopAutoQuery,
    manualRefresh,
    reset,
    switchMode,
    cleanup
  }
}