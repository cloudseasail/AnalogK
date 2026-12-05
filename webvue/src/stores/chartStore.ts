import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export type PeriodUnit = '1m' | '5m' | '15m' | '30m' | '1h' | '4h' | '1d'

export const PERIOD_MAP: Record<string, number> = {
  '1m': 20001,
  '5m': 20005,
  '15m': 20015,
  '30m': 20030,
  '1h': 20060,
  '4h': 20240,
  '1d': 40001,
  '1w': 40007
}

export const PERIOD_UNITS: PeriodUnit[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']

export const useChartStore = defineStore('chart', () => {
  const symbol = ref<string>('ni2605.SHFE')
  // 新增用于展示品种名称的状态
  const symbolName = ref<string>('沪镍2605')
  const period = ref<PeriodUnit>('1m')
  const realtime = ref<boolean>(true)
  const klineDrawType = ref<number>(0)

  const periodCode = computed(() => PERIOD_MAP[period.value] || 20001)

  function unitFromPeriod(periodUnit: PeriodUnit): string {
    return periodUnit
  }

  function periodFromUnit(unit: string): number {
    return PERIOD_MAP[unit] || 20001
  }

  function periodToMinutes(periodCode: number): number {
    if (periodCode > 20000 && periodCode < 30000) {
      return periodCode - 20000
    } else if (periodCode > 30000 && periodCode < 40000) {
      return (periodCode - 30000) / 60
    } else if (periodCode > 40000 && periodCode < 50000) {
      return (periodCode - 40000) * 1440
    }
    return 0
  }

  function getMillisecondsToNext(periodCode: number): number {
    const now = new Date()
    const minutes = periodToMinutes(periodCode)
    const periodMs = minutes * 60 * 1000
    const currentMsInDay =
      now.getHours() * 3600000 +
      now.getMinutes() * 60000 +
      now.getSeconds() * 1000 +
      now.getMilliseconds()

    const elapsedInPeriod = currentMsInDay % periodMs
    let remainingMs = periodMs - elapsedInPeriod

    if (elapsedInPeriod === 0) {
      remainingMs = 0
    }

    return remainingMs
  }

  /**
   * 切换品种代码，同时可更新对应的名称
   * @param newSymbol 品种代码
   * @param newName   对应的品种名称（可选）
   */
  function changeSymbol(newSymbol: string, newName: string = '') {
    symbol.value = newSymbol
    if (newName) {
      symbolName.value = newName
    }
    saveSettings()
  }

  /**
   * 单独更新品种名称（在搜索结果中选中后使用）
   */
  function setSymbolName(newName: string) {
    symbolName.value = newName
    saveSettings()
  }

  function changePeriod(newPeriod: PeriodUnit) {
    period.value = newPeriod
    saveSettings()
  }

  function changeRealtime(isRealtime: boolean) {
    realtime.value = isRealtime
  }

  function changeKLineDrawType(type: number) {
    klineDrawType.value = type
    saveSettings()
  }

  function saveSettings() {
    const settings = {
      Symbol: symbol.value,
      Name: symbolName.value,
      Period: periodCode.value,
      DrawType: klineDrawType.value
    }
    localStorage.setItem('chartoption', JSON.stringify(settings))
  }

  function loadSettings() {
    const saved = localStorage.getItem('chartoption')
    if (saved) {
      const settings = JSON.parse(saved)
      if (settings.Symbol) {
        symbol.value = settings.Symbol
      }
      if (settings.Name) {
        symbolName.value = settings.Name
      }
      if (settings.Period) {
        const foundUnit = Object.entries(PERIOD_MAP).find(([_, v]) => v === settings.Period)
        if (foundUnit) {
          period.value = foundUnit[0] as PeriodUnit
        }
      }
      if (settings.DrawType !== undefined) {
        klineDrawType.value = settings.DrawType
      }
    }
  }

  loadSettings()

  return {
    symbol,
    symbolName,
    period,
    realtime,
    klineDrawType,
    periodCode,
    changeSymbol,
    setSymbolName,
    changePeriod,
    changeRealtime,
    changeKLineDrawType,
    unitFromPeriod,
    periodFromUnit,
    periodToMinutes,
    getMillisecondsToNext,
    loadSettings
  }
}, {
  persist: {
    paths: ['symbol', 'period', 'klineDrawType']
  }
})