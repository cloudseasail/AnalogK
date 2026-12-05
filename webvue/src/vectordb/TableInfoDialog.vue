<script setup lang="ts">
defineProps<{
  visible: boolean
  tableInfo: any
}>()

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void
}>()

function formatDateTime(dateNum: number | undefined): string {
  if (!dateNum || isNaN(dateNum)) return '未知'
  
  const dateStr = String(Math.floor(dateNum))
  if (dateStr.length < 14) return '未知'
  
  const year = dateStr.substring(0, 4)
  const month = dateStr.substring(4, 6)
  const day = dateStr.substring(6, 8)
  const hour = dateStr.substring(8, 10)
  const minute = dateStr.substring(10, 12)
  const second = dateStr.substring(12, 14)
  
  return `${year}-${month}-${day} ${hour}:${minute}:${second}`
}

function closeDialog() {
  emit('update:visible', false)
}
</script>

<template>
  <div v-if="visible" class="dialog-overlay" @click="closeDialog">
    <div class="dialog-content" @click.stop>
      <div class="dialog-header">
        <h3 class="dialog-title">数据详情</h3>
        <button class="close-btn" @click="closeDialog">×</button>
      </div>
      
      <div class="dialog-body">
        <div v-if="!tableInfo" class="empty-state">
          无数据详情
        </div>
        <div v-else class="table-details">
          <div class="detail-item">
            <div class="detail-label">交易对:</div>
            <div class="detail-value">{{ tableInfo.symbol_ex }}</div>
          </div>
          <div class="detail-item">
            <div class="detail-label">周期:</div>
            <div class="detail-value">{{ tableInfo.unit }}</div>
          </div>
          <div class="detail-item">
            <div class="detail-label">开始时间:</div>
            <div class="detail-value">{{ formatDateTime(tableInfo.start) }}</div>
          </div>
          <div class="detail-item">
            <div class="detail-label">结束时间:</div>
            <div class="detail-value">{{ formatDateTime(tableInfo.end) }}</div>
          </div>
          <div class="detail-item">
            <div class="detail-label">大小:</div>
            <div class="detail-value">{{ tableInfo.size }}</div>
          </div>
        </div>
      </div>
      
      <div class="dialog-footer">
        <button class="close-btn" @click="closeDialog">关闭</button>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.dialog-overlay {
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

.dialog-content {
  background: white;
  border-radius: 8px;
  width: 400px;
  max-width: 90%;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  
  .dialog-header {
    padding: 16px 20px;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .dialog-title {
      margin: 0;
      font-size: 18px;
      font-weight: 600;
      color: #333;
    }
    
    .close-btn {
      background: none;
      border: none;
      font-size: 24px;
      cursor: pointer;
      color: #999;
      &:hover { color: #333; }
    }
  }
  
  .dialog-body {
    padding: 20px;
    
    .empty-state {
      text-align: center;
      padding: 40px 20px;
      color: #666;
    }
    
    .table-details {
      display: flex;
      flex-direction: column;
      gap: 12px;
      
      .detail-item {
        display: flex;
        
        .detail-label {
          width: 100px;
          font-weight: 500;
          color: #555;
        }
        
        .detail-value {
          flex: 1;
          color: #333;
        }
      }
    }
  }
  
  .dialog-footer {
    padding: 16px 20px;
    border-top: 1px solid #e0e0e0;
    display: flex;
    justify-content: center;
    
    button {
      padding: 8px 16px;
      border: 1px solid #d0d0d0;
      border-radius: 4px;
      background: white;
      cursor: pointer;
      font-size: 14px;
      transition: all 0.2s ease;
      &:hover { background: #f8f9fa; }
    }
  }
}
</style>