import axios, { AxiosInstance, AxiosResponse } from 'axios'

const DOMAIN = 'http://127.0.0.1:5000'

const http: AxiosInstance = axios.create({
  baseURL: DOMAIN,
  timeout: 100000,
  headers: {
    'Content-Type': 'application/json'
  }
})

http.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

http.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export { http, DOMAIN }

export interface KLineRequest {
  symbol: string
  period: string
  klineDrawType?: number
  realtime?: boolean
  count?: number
  dateRange?: number[]
}

export interface KLineResponse {
  code: number
  count: number
  data: any[]
  name: string
  symbol: string
}

export interface SimilarKlinesRequest {
  symbol: string
  period: string
  mode: string
  start_datetime: number
  end_datetime: number
  database?: string
  realtime?: boolean
}

export interface SimilarKlinesResponse {
  code: number
  message?: string
  ready?: boolean
  mode: string
  symbol: string
  database: string
  datetime: number
  count: number
  window: number
  time_cost: number
  Long?: SimilarData
  Short?: SimilarData
  highlight?: HighlightWindow
}

export interface SimilarData {
  winRate: number
  avgWin: number
  avgLoss: number
  avgWlr: number
  avgCorr: number
  cards: SimilarCard[]
}

export interface SimilarCard {
  info: CardInfo
  klines: []
}

export interface CardInfo {
  symbol: string
  category: string
  start_date: number
  end_date: number
  start: number
  end: number
  low: number
  high: number
  corr: number
  win: number
  loss: number
  wlr: number
  unit: string
}

export interface HighlightWindow {
  start: number
  end: number
  low: number
  high: number
}

export interface SearchSymbolRequest {
  Keyword: string
  Count?: number
  Realtime?: boolean
}

export interface SearchSymbolResponse {
  symbol: string
  name: string
  market: string
}

export interface IndicatorRequest {
  symbol: string
  period: string
  indicator: string
  realtime?: boolean
  datetimef?: number
}

export async function getKlines(data: KLineRequest): Promise<KLineResponse> {
  const response: AxiosResponse<KLineResponse> = await http.post('/API/GetKlines', data)
  return response.data
}

export async function getKlinesUpdate(data: KLineRequest): Promise<KLineResponse> {
  const response: AxiosResponse<KLineResponse> = await http.post('/API/GetKlinesUpdate', data)
  return response.data
}

export async function getSimilarKlines(data: SimilarKlinesRequest): Promise<SimilarKlinesResponse> {
  const response: AxiosResponse<SimilarKlinesResponse> = await http.post('/API/SimilarKlines', data)
  return response.data
}

export async function searchSymbol(data: SearchSymbolRequest): Promise<SearchSymbolResponse[]> {
  const response: AxiosResponse<SearchSymbolResponse[]> = await http.post('/API/SearchSymbol', data)
  return response.data
}

export async function getIndicators(data: IndicatorRequest): Promise<any> {
  const response: AxiosResponse<any> = await http.post('/API/GetIndicators', data)
  return response.data
}