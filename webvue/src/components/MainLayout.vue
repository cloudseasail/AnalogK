<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useChartStore, useSimilarStore, type MatchingMode } from '@/stores'
import { useSimilarQuery } from '@/composables'
import TopToolbar from './TopToolbar.vue'
import KLineChart from './KLineChart.vue'
import SimilarCards from './SimilarCards.vue'
import SearchPopup from './SearchPopup.vue'
import Toast from './Toast.vue'
import DatabaseSelector from './DatabaseSelector.vue'

const klineChartRef = ref<InstanceType<typeof KLineChart> | null>(null)
  
const similarStore = useSimilarStore()
const chartStore = useChartStore()
const similarQuery = useSimilarQuery(klineChartRef)



onMounted(() => {
  similarQuery.startAutoQuery()
})

onBeforeUnmount(() => {
  similarQuery.cleanup()
})

watch(() => similarStore.similarResult, (result) => {
  if (result && klineChartRef.value) {
    klineChartRef.value.updateHighlight(result)
  }
})

watch(() => similarStore.highlightWindow, (window) => {
  if (window && klineChartRef.value) {
    klineChartRef.value.updateHighlight(similarStore.similarResult!)
  }
})

watch(() => similarStore.database, () => {
  similarQuery.reset()
})

watch(() => chartStore.symbol, () => {
  similarQuery.reset()
})

watch(() => chartStore.period, () => {
  similarQuery.reset()
})

watch(() => similarStore.mode, () => {
  klineChartRef.value?.redrawMatchingWindow()
})

function handleModeChange(mode: MatchingMode) {
  similarQuery.switchMode(mode)
}

function handleRefresh() {
  similarQuery.manualRefresh()
}
</script>

<template>
  <div class="main-layout">
    <section class="realtime-section">
      <div class="realtime-header">
        <h2 class="section-title">行情图表</h2>
        <TopToolbar
          @mode-change="handleModeChange"
          @refresh="handleRefresh"
        />
      </div>
      <KLineChart ref="klineChartRef" />
    </section>

    <section class="similar-patterns-section">
      <div class="section-header">
        <h2 class="section-title">历史相似形态分析</h2>
        <DatabaseSelector />
      </div>
      <div class="status-info">
        <span class="status-text">{{ similarStore.statusInfo }}</span>
      </div>
      <SimilarCards />
    </section>

    <SearchPopup />
    <Toast />
  </div>
</template>

<style scoped lang="scss">
.main-layout {
  width: 100%;
  min-height: 100vh;
  padding: 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
}

.realtime-section {
  background: #ffffff;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  border: 1px solid #e5e7eb;
  margin-bottom: 24px;
}

.realtime-header {
  display: flex;
  flex-direction: column;
  margin-bottom: 20px;
}

.section-title {
  font-size: 26px;
  font-weight: 600;
  color: #1a202c;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 3px solid #3b82f6;
  display: flex;
  align-items: center;
  gap: 10px;

  &::before {
    content: '';
    width: 4px;
    height: 24px;
    background: linear-gradient(180deg, #3b82f6, #2563eb);
    border-radius: 2px;
  }
}

.similar-patterns-section {
  background: #ffffff;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  border: 1px solid #e5e7eb;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;

  .section-title {
    margin-bottom: 0;
    border-bottom: none;
    padding-bottom: 0;
  }
}

.status-info {
  display: flex;
  gap: 24px;
  padding: 12px 16px;
  margin-bottom: 20px;
  background: #FFFACD;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  font-size: 14px;
  color: #6b7280;
}

.status-text {
  font-weight: 600;
  color: #374151;
}

@media (max-width: 768px) {
  .main-layout {
    padding: 12px;
  }

  .section-title {
    font-size: 22px;
  }

  .realtime-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .similar-patterns-section {
    padding: 16px;
    border-radius: 12px;
  }
}
</style>