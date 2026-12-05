<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  dbName: string
  dbList: any[]
  isLoading: boolean
}>()

const currentDB = computed(() => {
  return props.dbList.find(db => db.dbname === props.dbName)
})

function formatConfig(config: any) {
  if (!config || Object.keys(config).length === 0) {
    return '默认配置'
  }
  return JSON.stringify(config, null, 2)
}
</script>

<template>
  <div class="vector-db-detail">
    <div class="detail-header">
      <h2 class="detail-title">数据库 详情</h2>
    </div>
    
    <div class="detail-content">
      <div v-if="isLoading" class="loading">
        加载中...
      </div>
      <div v-else-if="!currentDB" class="empty-state">
        请选择一个数据库查看详情
      </div>
      <div v-else class="db-details">
        <div class="detail-item">
          <div class="detail-label">DB 名称:</div>
          <div class="detail-value">{{ currentDB.dbname }}</div>
        </div>
        
        <div class="detail-item">
          <div class="detail-label">维度:</div>
          <div class="detail-value">{{ currentDB.dimension }}</div>
        </div>
        
        <div class="detail-item">
          <div class="detail-label">数据表:</div>
          <div class="detail-value">{{ currentDB.tables.length }}</div>
        </div>
        
        <div class="detail-section">
          <div class="section-title">Config 配置:</div>
          <div class="config-content">
            <pre>{{ formatConfig(currentDB.config) }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.vector-db-detail {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  
  .detail-header {
    padding: 20px;
    border-bottom: 1px solid #e0e0e0;
    background: #f8f9fa;
    
    .detail-title {
      font-size: 18px;
      font-weight: 600;
      color: #333;
      margin: 0;
    }
  }
  
  .detail-content {
    flex: 1;
    padding: 24px;
    overflow-y: auto;
    
    .loading,
    .empty-state {
      text-align: center;
      padding: 70px 24px;
      color: #666;
      font-size: 16px;
    }
    
    .db-details {
      display: flex;
      flex-direction: column;
      gap: 20px;
      
      .detail-item {
        display: flex;
        margin-bottom: 12px;
        
        .detail-label {
          width: 120px;
          font-weight: 500;
          color: #555;
          font-size: 16px;
        }
        
        .detail-value {
          flex: 1;
          color: #333;
          font-size: 16px;
        }
      }
      
      .detail-section {
        margin-top: 24px;
        
        .section-title {
          font-weight: 500;
          color: #333;
          margin-bottom: 12px;
          font-size: 16px;
        }
        
        .config-content {
          background: #f8f9fa;
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          padding: 16px;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
          
          pre {
            margin: 0;
            font-size: 15px;
            white-space: pre-wrap;
            color: #555;
            line-height: 1.6;
          }
        }
      }
    }
  }
}
</style>