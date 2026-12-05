import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { SimilarKlinesResponse, HighlightWindow } from '@/api'

export type MatchingMode = 'fixed' | 'tracking' | 'manual'

export const useSimilarStore = defineStore('similar', () => {
  const mode = ref<MatchingMode>('fixed')
  const database = ref<string>('')
  const autoUpdate = ref<boolean>(true)
  const lastQueryDatetime = ref<number>(0)
  const isLoading = ref<boolean>(false)
  const error = ref<string | null>(null)
  const similarResult = ref<SimilarKlinesResponse | null>(null)
  const highlightWindow = ref<HighlightWindow | null>(null)
  const modeResetTrigger = ref<number>(0)

  const modeText = computed(() => ({
    fixed: '滑动窗口',
    tracking: '锁定跟踪',
    manual: '手动回测'
  }))

  const isManualMode = computed(() => mode.value === 'manual')

  const longStats = computed(() => {
    if (!similarResult.value?.Long) return null
    const data = similarResult.value.Long
    return {
      winRate: (data.winRate * 100).toFixed(2) + '%',
      avgSimilarity: (data.avgCorr * 100).toFixed(2) + '%',
      avgProfit: (data.avgWin * 100).toFixed(2) + '%',
      avgLoss: '-' + (data.avgLoss * 100).toFixed(2) + '%',
      avgRatio: data.avgWlr.toFixed(2)
    }
  })

  const shortStats = computed(() => {
    if (!similarResult.value?.Short) return null
    const data = similarResult.value.Short
    return {
      winRate: (data.winRate * 100).toFixed(2) + '%',
      avgSimilarity: (data.avgCorr * 100).toFixed(2) + '%',
      avgProfit: (data.avgWin * 100).toFixed(2) + '%',
      avgLoss: '-' + (data.avgLoss * 100).toFixed(2) + '%',
      avgRatio: data.avgWlr.toFixed(2)
    }
  })

  const statusInfo = computed(() => {
    if (error.value) {
      return `❌ 查询错误: ${error.value}`
    }
    if (isLoading.value) return '正在查询数据库, 请稍候...'
    if (!similarResult.value) return '请选择数据库并开始查询...'
    const data = similarResult.value
    const modeName = modeText.value[data.mode as MatchingMode] || data.mode
    const datetime = formatDatetime(data.datetime)
    return `[${modeName}模式]: 最后查询时间: ${datetime}; 在数据库(${data.database})中共找到相似形态: ${data.count} 个; 窗口大小: ${data.window}; 耗时: ${data.time_cost} 秒`
  })

  function formatDatetime(datetimef: number): string {
    const str = datetimef.toString()
    return (
      str.substring(0, 4) + '-' +
      str.substring(4, 6) + '-' +
      str.substring(6, 8) + ' ' +
      str.substring(8, 10) + ':' +
      str.substring(10, 12) + ':' +
      str.substring(12, 14)
    )
  }

  function setMode(newMode: MatchingMode) {
    mode.value = newMode
    autoUpdate.value = newMode !== 'manual'
  }

  function setDatabase(db: string) {
    database.value = db
  }

  function setSimilarResult(result: SimilarKlinesResponse) {
    similarResult.value = result
    if (result.highlight) {
      highlightWindow.value = result.highlight
    }
    if (result.code < 0) {
      error.value = result.message || '查询失败'
    } else {
      error.value = null
      lastQueryDatetime.value = result.datetime
    }
  }

  function setHighlightWindow(highlight: HighlightWindow | null) {
    highlightWindow.value = highlight
  }

  function setLoading(loading: boolean) {
    isLoading.value = loading
  }

  function setError(err: string | null) {
    error.value = err
  }

  function reset() {
    mode.value = 'fixed'
    autoUpdate.value = true
    lastQueryDatetime.value = 0
    error.value = null
    similarResult.value = null
    highlightWindow.value = null
  }

  return {
    mode,
    database,
    autoUpdate,
    lastQueryDatetime,
    isLoading,
    error,
    similarResult,
    highlightWindow,
    modeResetTrigger,
    modeText,
    isManualMode,
    longStats,
    shortStats,
    statusInfo,
    setMode,
    setDatabase,
    setSimilarResult,
    setHighlightWindow,
    setLoading,
    setError,
    reset
  }
}, {
  persist: {
    paths: ['database']
  }
})