/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

interface Window {
  JSChart: any
  JSConsole: any
  JSNetwork: any
  MARKET_SUFFIX_NAME: any
}