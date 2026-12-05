<script setup lang="ts">
defineProps<{
  logs: string[]
}>()

const emit = defineEmits<{
  (e: 'clear'): void
}>()

function handleClear() {
  emit('clear')
}

function getLogType(log: string): 'success' | 'error' | 'info' {
  if (log.includes('成功')) return 'success'
  if (log.includes('失败')) return 'error'
  return 'info'
}
</script>

<template>
  <div class="vector-db-log-panel">
    <!-- 标题栏 -->
    <div class="log-header">
      <h2 class="log-title">日志窗口</h2>
      <button class="clear-btn" @click="handleClear" :disabled="logs.length === 0" title="清除日志">
        [清除]
      </button>
    </div>
    
    <!-- 日志内容 -->
    <div class="log-content">
      <div v-if="logs.length === 0" class="empty-logs">
        暂无日志
      </div>
      <div v-else class="log-items">
        <div v-for="(log, index) in logs" :key="index" class="log-item" :class="getLogType(log)">
          {{ log }}
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.vector-db-log-panel {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  
  .log-header {
    padding: 12px 20px;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f8f9fa;
    
    .log-title {
      font-size: 16px;
      font-weight: 600;
      color: #333;
      margin: 0;
    }
    
    .clear-btn {
      padding: 6px 12px;
      border: 1px solid #6c757d;
      border-radius: 6px;
      background: white;
      cursor: pointer;
      font-size: 13px;
      font-weight: 500;
      transition: all 0.2s ease;
      
      &:hover:not(:disabled) {
        background: #6c757d;
        color: white;
      }
      
      &:disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }
    }
  }
  
  .log-content {
    flex: 1;
    padding: 16px;
    overflow-y: auto;
    background: #f8f9fa;
    
    .empty-logs {
      text-align: center;
      padding: 30px;
      color: #666;
      font-size: 14px;
    }
    
    .log-items {
      display: flex;
      flex-direction: column;
      gap: 6px;
      
      .log-item {
        padding: 6px 12px;
        border-radius: 6px;
        font-size: 14px;
        line-height: 1.5;
        
        &.success {
          background: #d4edda;
          color: #155724;
          border: 1px solid #c3e6cb;
          box-shadow: 0 2px 4px rgba(21, 87, 36, 0.1);
        }
        
        &.error {
          background: #f8d7da;
          color: #721c24;
          border: 1px solid #f5c6cb;
          box-shadow: 0 2px 4px rgba(114, 28, 36, 0.1);
        }
        
        &.info {
          background: #d1ecf1;
          color: #0c5460;
          border: 1px solid #bee5eb;
          box-shadow: 0 2px 4px rgba(12, 84, 96, 0.1);
        }
      }
    }
  }
}
</style>