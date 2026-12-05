<script setup lang="ts">
import { computed } from 'vue'
import { useSimilarStore, useUIStore } from '@/stores'
import SimilarCard from './SimilarCard.vue'

const similarStore = useSimilarStore()
const uiStore = useUIStore()

const longCards = computed(() => {
  return similarStore.similarResult?.Long?.cards || []
})

const shortCards = computed(() => {
  return similarStore.similarResult?.Short?.cards || []
})

const hasLongData = computed(() => longCards.value.length > 0)
const hasShortData = computed(() => shortCards.value.length > 0)
</script>

<template>
  <div class="similar-cards-container">
    <div class="pattern-group long-group" :class="{ expanded: uiStore.isLongExpanded }">
      <h3 class="group-title">
        <span>做多机会分析</span>
        <button
          class="collapse-btn"
          :class="{ collapsed: !uiStore.isLongExpanded }"
          @click="uiStore.toggleLongExpanded()"
          title="收起/展开"
        >
          <svg class="collapse-icon" viewBox="0 0 24 24" width="20" height="20">
            <path fill="currentColor" d="M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z"/>
          </svg>
        </button>
      </h3>

      <div v-if="hasLongData" class="stats-panel">
        <div class="stat-item">
          <span class="stat-label">做多胜率</span>
          <span class="stat-value">{{ similarStore.longStats?.winRate || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均相似度</span>
          <span class="stat-value">{{ similarStore.longStats?.avgSimilarity || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均盈利</span>
          <span class="stat-value positive">{{ similarStore.longStats?.avgProfit || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均亏损</span>
          <span class="stat-value negative">{{ similarStore.longStats?.avgLoss || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均盈亏比</span>
          <span class="stat-value">{{ similarStore.longStats?.avgRatio || '--' }}</span>
        </div>
      </div>

      <div class="typical-charts" :class="{ expanded: uiStore.isLongExpanded }">
        <template v-if="hasLongData">
          <SimilarCard
            v-for="(card, index) in longCards"
            :key="`long-${card.info.category}`"
            :card="card"
            type="long"
            :index="index"
            :mode="similarStore.similarResult?.mode || 'fixed'"
          />
        </template>
        <div v-else class="loading">暂无数据</div>
      </div>
    </div>

    <div class="pattern-group short-group" :class="{ expanded: uiStore.isShortExpanded }">
      <h3 class="group-title">
        <span>做空机会分析</span>
        <button
          class="collapse-btn"
          :class="{ collapsed: !uiStore.isShortExpanded }"
          @click="uiStore.toggleShortExpanded()"
          title="收起/展开"
        >
          <svg class="collapse-icon" viewBox="0 0 24 24" width="20" height="20">
            <path fill="currentColor" d="M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z"/>
          </svg>
        </button>
      </h3>

      <div v-if="hasShortData" class="stats-panel">
        <div class="stat-item">
          <span class="stat-label">做空胜率</span>
          <span class="stat-value">{{ similarStore.shortStats?.winRate || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均相似度</span>
          <span class="stat-value">{{ similarStore.shortStats?.avgSimilarity || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均盈利</span>
          <span class="stat-value positive">{{ similarStore.shortStats?.avgProfit || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均亏损</span>
          <span class="stat-value negative">{{ similarStore.shortStats?.avgLoss || '--' }}</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">平均盈亏比</span>
          <span class="stat-value">{{ similarStore.shortStats?.avgRatio || '--' }}</span>
        </div>
      </div>

      <div class="typical-charts" :class="{ expanded: uiStore.isShortExpanded }">
        <template v-if="hasShortData">
          <SimilarCard
            v-for="(card, index) in shortCards"
            :key="`short-${card.info.category}`"
            :card="card"
            type="short"
            :index="index"
            :mode="similarStore.mode"
          />
        </template>
        <div v-else class="loading">暂无数据</div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.similar-cards-container {
  width: 100%;
}

.pattern-group {
  margin-bottom: 32px;
  padding: 24px;
  background: #f9fafb;
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  transition: all 0.3s ease;

  &:last-child {
    margin-bottom: 0;
  }
}

.short-group {
  border-left: 4px solid #10b981;
  background: linear-gradient(135deg, #f0fdf4 0%, #f9fafb 100%);

  .group-title {
    color: #059669;
  }
}

.long-group {
  border-left: 4px solid #ef4444;
  background: linear-gradient(135deg, #fef2f2 0%, #f9fafb 100%);

  .group-title {
    color: #dc2626;
  }
}

.group-title {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 18px;
  padding-bottom: 10px;
  border-bottom: 2px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  &::before {
    content: '▲';
    font-size: 14px;
    margin-right: 8px;
  }
}

.short-group .group-title::before {
  content: '▼';
}

.stats-panel {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
  padding: 20px;
  background: #ffffff;
  border-radius: 10px;
  border: 1px solid #e5e7eb;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 10px;
  background: #f9fafb;
  border-radius: 8px;
  transition: all 0.2s ease;
  font-size: 16px;
  font-weight: 600;

  &:hover {
    background: #f3f4f6;
    transform: translateY(-2px);
  }
}

.stat-label {
  font-size: 13px;
  color: #6b7280;
  margin-bottom: 6px;
  font-weight: 500;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #1505ec;

  &.positive {
    color: #ef4444;
  }

  &.negative {
    color: #10b981;
  }
}

.typical-charts {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-top: 20px;
  overflow: hidden;
  transition: all 0.3s ease;
  max-height: 3000px;
  opacity: 1;

  &:not(.expanded) {
    max-height: 0;
    opacity: 0;
    margin-top: 0;
    margin-bottom: 0;
  }
}

.collapse-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 6px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  color: currentColor;
  opacity: 0.6;

  &:hover {
    background: rgba(0, 0, 0, 0.05);
    opacity: 1;
  }

  &:active {
    transform: scale(0.95);
  }
}

.collapse-icon {
  transition: transform 0.3s ease;
}

.collapse-btn.collapsed .collapse-icon {
  transform: rotate(-180deg);
}

.loading {
  grid-column: 1 / -1;
  text-align: center;
  padding: 50px;
  color: #9ca3af;
  font-size: 14px;
}

@media (max-width: 1200px) {
  .typical-charts {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .pattern-group {
    padding: 16px;
  }

  .stats-panel {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
    padding: 16px;
  }

  .stat-item {
    padding: 10px 8px;
  }

  .stat-value {
    font-size: 18px;
  }

  .typical-charts {
    grid-template-columns: 1fr;
    gap: 16px;
  }
}
</style>