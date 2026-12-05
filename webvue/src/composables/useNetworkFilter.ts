import type { PeriodUnit } from '@/stores/chartStore'
import { getKlines, getKlinesUpdate } from '@/api'

export function createNetworkFilter(
  symbol: () => string,
  period: () => PeriodUnit,
  isRealtime: () => boolean,
  onDataReceived?: (result: any) => void
) {
  return function networkFilter(data: any, callback: any) {
    switch (data.Name) {
      case 'KLineChartContainer::RequestHistoryMinuteData':
      case 'KLineChartContainer::RequestHistoryData': {
        const requestData = data.Request.Data
        const periodUnit = period()
        const realtime = isRealtime()

        getKlines({
          symbol: requestData.symbol || symbol(),
          period: periodUnit,
          klineDrawType: requestData.kLineDrawType || 0,
          realtime: realtime,
          count: requestData.count || 0
        }).then((result) => {
          if (onDataReceived) {
            onDataReceived(result)
          }
          callback(result)
        }).catch((error) => {
          console.error('KLine request error:', error)
          callback({ code: -1, message: error.message })
        })
        break
      }
      case 'KLineChartContainer::RequestRealtimeData':
      case 'KLineChartContainer::RequestMinuteRealtimeData': {
        const requestData = data.Request.Data
        const periodUnit = period()

        getKlinesUpdate({
          symbol: Array.isArray(requestData.symbol) ? requestData.symbol[0] : requestData.symbol,
          period: periodUnit,
          klineDrawType: requestData.kLineDrawType || 0,
          realtime: true,
          dateRange: requestData.dateRange
        }).then((result) => {
          if (onDataReceived) {
            onDataReceived(result)
          }
          callback(result)
        }).catch((error) => {
          console.error('Realtime request error:', error)
          callback({ code: -1, message: error.message })
        })
        break
      }
      default:
        break
    }
    data.PreventDefault = true
  }
}