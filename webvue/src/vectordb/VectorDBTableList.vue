<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  dbName: string
  dbList: any[]
  isLoading: boolean
}>()

const emit = defineEmits<{
  (e: 'add-table'): void
  (e: 'delete-table', type: 'table', dbname: string, tablename: string): void
  (e: 'table-info', table: any): void
}>()

const currentDB = computed(() => {
  return props.dbList.find(db => db.dbname === props.dbName)
})

const tables = computed(() => {
  return currentDB.value?.tables || []
})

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

function handleAddTable() {
  emit('add-table')
}

function handleDeleteTable(tablename: string) {
  if (props.dbName) {
    emit('delete-table', 'table', props.dbName, tablename)
  }
}

function handleTableInfo(table: any) {
  emit('table-info', table)
}
</script>

<template>
  <div class="vector-db-table-list">
    <!-- 标题栏 -->
    <div class="list-header">
      <h2 class="list-title">数据 列表</h2>
      <div class="header-actions">
        <button class="add-btn" @click="handleAddTable" :disabled="isLoading || !dbName" title="添加数据">
          [添加数据]
        </button>
      </div>
    </div>
    
    <!-- 数据列表 -->
    <div class="table-list-content">
      <div v-if="isLoading" class="loading">
        加载中...
      </div>
      <div v-else-if="!dbName" class="empty-state">
        请选择一个数据库
      </div>
      <div v-else-if="tables.length === 0" class="empty-state">
        暂无数据
      </div>
      <div v-else class="table-items">
        <div v-for="table in tables" :key="table.symbol_ex" class="table-item">
          <div class="table-info" @click="handleTableInfo(table)">
              <div class="table-name">{{ table.symbol_ex }}</div>
              <div class="table-stats">
                周期: {{ table.unit }} | 大小: {{ table.size }}
              </div>
              <div class="table-time">
                {{ formatDateTime(table.start) }} - {{ formatDateTime(table.end) }}
              </div>
            </div>
          <button class="delete-btn" @click="handleDeleteTable(table.symbol_ex)" title="删除">
            [删除]
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.vector-db-table-list {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  
  .list-header {
    padding: 20px;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f8f9fa;
    
    .list-title {
      font-size: 18px;
      font-weight: 600;
      color: #333;
      margin: 0;
    }
    
    .header-actions {
      .add-btn {
        padding: 8px 16px;
        border: 1px solid #28a745;
        border-radius: 6px;
        background: white;
        color: #28a745;
        cursor: pointer;
        font-size: 14px;
        font-weight: 500;
        transition: all 0.2s ease;
        
        &:hover:not(:disabled) {
          background: #28a745;
          color: white;
        }
        
        &:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
      }
    }
  }
  
  .table-list-content {
    flex: 1;
    padding: 20px;
    overflow-y: auto;
    
    .loading,
    .empty-state {
      text-align: center;
      padding: 50px 24px;
      color: #666;
      font-size: 16px;
    }
    
    .table-items {
      display: flex;
      flex-direction: column;
      gap: 12px;
      
      .table-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 16px;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        overflow: visible;
        
        .table-info {
            flex: 1;
            cursor: pointer;
            min-width: 0;
            
            &:hover {
              color: #007bff;
            }
            
            .table-name {
              font-weight: 500;
              color: #333;
              margin-bottom: 6px;
              font-size: 16px;
              white-space: nowrap;
              overflow: hidden;
              text-overflow: ellipsis;
            }
            
            .table-stats {
              font-size: 14px;
              color: #666;
              white-space: nowrap;
              overflow: hidden;
              text-overflow: ellipsis;
              margin-bottom: 4px;
            }
            
            .table-time {
              font-size: 13px;
              color: #888;
              white-space: nowrap;
              overflow: hidden;
              text-overflow: ellipsis;
            }
          }
        
        .delete-btn {
          padding: 6px 12px;
          border: 1px solid #dc3545;
          border-radius: 6px;
          background: white;
          color: #dc3545;
          cursor: pointer;
          font-size: 13px;
          font-weight: 500;
          transition: all 0.2s ease;
          white-space: nowrap;
          flex-shrink: 0;
          
          &:hover {
            background: #dc3545;
            color: white;
          }
        }
      }
    }
  }
}
</style>