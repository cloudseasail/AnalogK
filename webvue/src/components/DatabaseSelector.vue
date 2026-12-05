<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useSimilarStore, useUIStore } from '@/stores'
import { http } from '@/api'

const similarStore = useSimilarStore()
const uiStore = useUIStore()

const databases = ref<string[]>([])
const isLoading = ref(false)

const currentDatabase = computed({
  get: () => similarStore.database,
  set: (value: string) => {
    similarStore.setDatabase(value)
    uiStore.showToast(`已切换到数据库: ${value}`, 'info', 2000)
  }
})

async function loadDatabases() {
  isLoading.value = true
  try {
    const response = await http.post('/API/VectorDB/List')
    const result = response.data
    if (result.code === 0 && result.data) {
      databases.value = result.data.map((item: any) => item.dbname)
      
      // 如果当前数据库不存在于API返回的列表中（可能被删除了）
      if (databases.value.length > 0) {
        const storedDatabase = similarStore.database
        
        if (storedDatabase && !databases.value.includes(storedDatabase)) {
          // 数据库不存在，使用第一个
          similarStore.setDatabase(databases.value[0])
          uiStore.showToast(`数据库 "${storedDatabase}" 不存在，已切换到: ${databases.value[0]}`, 'warning', 3000)
        } else if (!storedDatabase) {
          // 没有存储的数据库，使用第一个
          similarStore.setDatabase(databases.value[0])
        }
      } else {
        // 没有数据库，清空当前选择
        similarStore.setDatabase('')
      }
    } else {
      databases.value = []
      similarStore.setDatabase('')
    }
  } catch (error) {
    console.error('加载数据库列表失败:', error)
    databases.value = []
    similarStore.setDatabase('')
  } finally {
    isLoading.value = false
  }
}

function openVectorDBPage() {
  window.open('/vectordb.html', '_blank', 'width=1400,height=800,scrollbars=yes')
}

onMounted(() => {
  loadDatabases()
})
</script>

<template>
  <div class="database-selector">
    <span class="selector-text">选择数据库:</span>
    <select v-model="currentDatabase" class="database-select" :disabled="isLoading">
      <option v-for="db in databases" :key="db" :value="db">
        {{ db }}
      </option>
    </select>
    <button class="vector-db-btn" @click="openVectorDBPage" title="数据库管理">
      数据库管理
    </button>
  </div>
</template>

<style scoped lang="scss">
.database-selector {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selector-text {
  font-size: 14px;
  color: #374151;
  font-weight: 500;
}

.database-select {
  padding: 8px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #ffffff;
  font-size: 14px;
  color: #374151;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: #d1d5db;
    background: #f9fafb;
  }

  &:focus {
    outline: none;
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
  }

  &:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
}

.vector-db-btn {
  padding: 8px 16px;
  border: 1px solid #10b981;
  border-radius: 6px;
  background: white;
  color: #10b981;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    background: #10b981;
    color: white;
  }

  &:focus {
    outline: none;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1);
  }
}
</style>