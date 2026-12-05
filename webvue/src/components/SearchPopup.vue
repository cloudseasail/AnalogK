<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { useChartStore, useUIStore } from '@/stores'
import { searchSymbol, type SearchSymbolResponse } from '@/api'

const chartStore = useChartStore()
const uiStore = useUIStore()

const searchInput = ref('')
const searchResults = ref<SearchSymbolResponse[]>([])
const isSearching = ref(false)
const inputRef = ref<HTMLInputElement | null>(null)

const isVisible = computed(() => uiStore.isSearchPopupVisible)

// 监听弹窗显示，自动聚焦输入框
watch(isVisible, async (newValue) => {
  if (newValue) {
    await nextTick()
    inputRef.value?.focus()
  }
})

function close() {
  uiStore.hideSearchPopup()
  searchInput.value = ''
  searchResults.value = []
}

async function performSearch() {
  const keyword = searchInput.value.trim()
  if (!keyword) return

  isSearching.value = true
  try {
    const results = await searchSymbol({
      Keyword: keyword,
      Count: 10,
      Realtime: chartStore.realtime
    })
    searchResults.value = results
  } catch (error) {
    searchResults.value = []
  } finally {
    isSearching.value = false
  }
}

function selectSymbol(symbol: string) {
  const selected = searchResults.value.find(r => r.symbol === symbol)
  const name = selected ? selected.name : ''
  chartStore.changeSymbol(symbol, name)
  close()
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter') {
    performSearch()
  }
}

function handleOverlayClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('search-popup-overlay')) {
    close()
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="isVisible" class="search-popup-overlay" @click="handleOverlayClick">
      <div class="search-popup">
        <div class="search-popup-header">
          <span class="search-popup-title">搜索品种</span>
          <button class="search-popup-close" @click="close">×</button>
        </div>
        <div class="search-popup-body">
          <div class="search-popup-input-wrapper">
          <input
            ref="inputRef"
            v-model="searchInput"
            type="text"
            class="search-popup-input"
            placeholder="输入品种代码或名称..."
            @keydown="handleKeydown"
          />
            <button class="search-popup-btn" @click="performSearch">搜索</button>
          </div>
          <div class="search-results">
            <template v-if="isSearching">
              <div class="search-result-item">搜索中...</div>
            </template>
            <template v-else-if="searchResults.length === 0 && searchInput">
              <div class="search-result-item no-results">
                {{ chartStore.realtime ? '实时行情' : '本地数据库' }} 找不到相关品种
              </div>
            </template>
            <template v-else>
              <div
                v-for="result in searchResults"
                :key="result.symbol"
                class="search-result-item"
                @click="selectSymbol(result.symbol)"
              >
                <div class="result-symbol">{{ result.symbol }}</div>
                <div class="result-name">{{ result.name }}</div>
                <div class="result-type">{{ result.market }}</div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped lang="scss">
.search-popup-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.search-popup {
  width: 500px;
  max-width: 90vw;
  max-height: 80vh;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  overflow: hidden;
}

.search-popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: linear-gradient(135deg, #3b82f6, #2563eb);
  color: white;
}

.search-popup-title {
  font-size: 18px;
  font-weight: 600;
}

.search-popup-close {
  background: transparent;
  border: none;
  color: white;
  font-size: 24px;
  cursor: pointer;
  padding: 0;
  line-height: 1;

  &:hover {
    opacity: 0.8;
  }
}

.search-popup-body {
  padding: 20px;
}

.search-popup-input-wrapper {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.search-popup-input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;

  &:focus {
    border-color: #3b82f6;
  }
}

.search-popup-btn {
  padding: 12px 24px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: #2563eb;
  }
}

.search-results {
  max-height: 400px;
  overflow-y: auto;
}

.search-result-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: #f3f4f6;
  }

  &.no-results {
    color: #9ca3af;
    cursor: default;
    justify-content: center;

    &:hover {
      background: transparent;
    }
  }
}

.result-symbol {
  font-weight: 600;
  color: #374151;
  min-width: 120px;
}

.result-name {
  flex: 1;
  color: #6b7280;
}

.result-type {
  color: #9ca3af;
  font-size: 12px;
}
</style>