import { ref } from 'vue'
import { DOMAIN } from '@/api'
import { PERIOD_MAP, type PeriodUnit } from '@/stores/chartStore'

declare global {
  interface Window {
    JSChart: any
    JSConsole: any
    JSNetwork: any
    MARKET_SUFFIX_NAME: any
  }
}

export interface KLineChartOptions {
  container: HTMLElement
  symbol: string
  period: PeriodUnit
  isAutoUpdate?: boolean
  autoUpdateFrequency?: number
  networkFilter?: (data: any, callback: any) => void
  windows?: any[]
  klineOptions?: any
}

export function useHQChart() {
  const chart = ref<any>(null)
  const isReady = ref(false)

  function setDomain() {
    if (window.JSChart) {
      window.JSChart.SetDomain(DOMAIN, DOMAIN)
    }
  }

  function disableHQChartDebug() {
    if (window.JSConsole) {
      window.JSConsole.Chart.Log = function () { }
      window.JSConsole.Complier.Log = function () { }
    }
    if (window.MARKET_SUFFIX_NAME) {
      window.MARKET_SUFFIX_NAME.GetMarketStatus = function () { return 2; }
    }
  }

  function createKLineChart(options: KLineChartOptions): any {
    setDomain()
    disableHQChartDebug()

    const periodCode = PERIOD_MAP[options.period] || 20001

    const defaultOptions = {
      Type: '历史K线图',
      Windows: [
        { Modify: false, Change: false },
        { Index: 'VOL', Modify: false, Change: false }
      ],
      Symbol: options.symbol,
      IsAutoUpdate: options.isAutoUpdate ?? false,
      AutoUpdateFrequency: options.autoUpdateFrequency ?? 5000,
      IsApiPeriod: true,
      TradeIndex: { Index: [] },
      KLine: {
        Right: 1,
        Period: periodCode,
        MaxRequestDataCount: 200,
        MaxRequestMinuteDayCount: 200,
        PageSize: 200,
        IsShowTooltip: true,
        RightSpaceCount: 3,
        DrawType: 0,
        ZoomType: 1
      },
      EnableYDrag: {
        Right: true,
        Left: false
      },
      Frame: [
        { SplitCount: 5, StringFormat: 0, IsShowLeftText: false },
        { SplitCount: 2, StringFormat: 0, IsShowLeftText: false }
      ],
      ExtendChart: [],
      EnableZoomDown: true,
      CorssCursorTouchEnd: true,
      NetworkFilter: options.networkFilter
    }

    const mergedOptions = { ...defaultOptions, ...options.klineOptions }


    const chartInstance = window.JSChart.Init(options.container, false, true)
    chartInstance.SetOption(mergedOptions)

    // 只在主图表时更新全局状态
    if (!options.klineOptions) {
      chart.value = chartInstance
      isReady.value = true
    }

    return chartInstance
  }

  function changeSymbol(symbol: string) {
    if (chart.value) {
      chart.value.ChangeSymbol(symbol)
    }
  }

  function changePeriod(period: PeriodUnit) {
    if (chart.value) {
      const periodCode = PERIOD_MAP[period] || 20001
      chart.value.ChangePeriod(periodCode)
    }
  }

  function changeKLineType(drawType: number) {
    if (chart.value) {
      chart.value.SetOption({ KLine: { DrawType: drawType } })
    }
  }

  function onSize() {
    if (chart.value) {
      chart.value.OnSize()
    }
  }

  function destroy() {
    if (chart.value) {
      chart.value = null
      isReady.value = false
    }
  }

  return {
    chart,
    isReady,
    createKLineChart,
    changeSymbol,
    changePeriod,
    changeKLineType,
    onSize,
    destroy
  }
}

export function datetimefSplit(datetimef: number): { Date: number; Time: number } {
  return {
    Date: Math.floor(datetimef / 1000000),
    Time: datetimef % 1000000
  }
}

export function drawRect(
  chart: any,
  PointX: { DateTime: { Date: number; Time: number }; YValue: number },
  PointY: { DateTime: { Date: number; Time: number }; YValue: number },
  color: string,
  lineWidth: number = 1
) {
  if (!chart) return null

  const Data = {
    ClassName: 'ChartDrawPictureRect',
    FrameID: 0,
    Value: [PointX, PointY],
    EnableUpdateXValue: true,
    LineColor: color,
    LineWidth: lineWidth,
    LineDash: []
  }

  return chart.AddChartDrawPicture(Data, { Save: false })
}



export function drawLine(chart: any,
  PointX: { DateTime: { Date: number; Time: number }; YValue: number },
  PointY: { DateTime: { Date: number; Time: number }; YValue: number },
  color: string, lineWidth: number = 1, dash: boolean = false
) {
  if (!chart) return null

  const Data = {
    ClassName: 'ChartDrawPictureLine', // 线段类名
    FrameID: 0, // 框架ID，0表示主框架
    Value: [PointX, PointY],
    EnableUpdateXValue: true, // 启用通过日期时间更新XValue的功能
    LineColor: color, // 线段颜色
    // Color: color,
    LineWidth: lineWidth, // 线宽
    LineDash: dash ? [3, 6] : [],

  };
  return chart.AddChartDrawPicture(Data, { Save: false });
}

export function clearPicture(chart: any, pic: any) {
  if (chart && pic) {
    chart.ClearChartDrawPicture(pic)
  }
}