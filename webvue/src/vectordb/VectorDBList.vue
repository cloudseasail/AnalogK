<script setup lang="ts">
defineProps<{
  dbList: any[]
  selectedDb: string
  isLoading: boolean
}>()

const emit = defineEmits<{
  (e: 'select-db', dbname: string): void
  (e: 'add-db'): void
  (e: 'refresh'): void
  (e: 'delete-db', type: 'db', dbname: string): void
}>()

function handleSelectDB(dbname: string) {
  emit('select-db', dbname)
}

function handleAddDB() {
  emit('add-db')
}

function handleRefresh() {
  emit('refresh')
}

function handleDeleteDB(dbname: string) {
  emit('delete-db', 'db', dbname)
}
</script>

<template>
  <div class="vector-db-list">
    <!-- 标题栏 -->
    <div class="list-header">
      <h2 class="list-title">数据库 列表</h2>
      <div class="header-actions">
        <button class="refresh-btn" @click="handleRefresh" :disabled="isLoading" title="刷新">
          [刷新]
        </button>
        <button class="add-btn" @click="handleAddDB" :disabled="isLoading" title="添加数据库">
          [添加数据库]
        </button>
      </div>
    </div>
    
    <!-- 数据库列表 -->
    <div class="db-list-content">
      <div v-if="isLoading" class="loading">
        加载中...
      </div>
      <div v-else-if="dbList.length === 0" class="empty-state">
        暂无数据库
      </div>
      <div v-else class="db-items">
        <div 
          v-for="db in dbList" 
          :key="db.dbname"
          class="db-item"
          :class="{ active: selectedDb === db.dbname }"
          @click="handleSelectDB(db.dbname)"
        >
          <div class="db-info">
            <div class="db-name">{{ db.dbname }}</div>
            <div class="db-stats">
              维度: {{ db.dimension }}
              <span v-if="db.tables.length > 0">| 数据: {{ db.tables.length }} 个</span>
            </div>
          </div>
          <button class="delete-btn" @click.stop="handleDeleteDB(db.dbname)" title="删除">
            [删除]
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.vector-db-list {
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
      display: flex;
      gap: 12px;
      
      .refresh-btn {
        padding: 8px 16px;
        border: 1px solid #007bff;
        border-radius: 6px;
        background: white;
        color: #007bff;
        cursor: pointer;
        font-size: 14px;
        font-weight: 500;
        transition: all 0.2s ease;
        
        &:hover:not(:disabled) {
          background: #007bff;
          color: white;
        }
        
        &:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
      }
      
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
  
  .db-list-content {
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
    
    .db-items {
      display: flex;
      flex-direction: column;
      gap: 12px;
      
      .db-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 16px;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.2s ease;
        
        &:hover {
          background: #f8f9fa;
          border-color: #007bff;
        }
        
        &.active {
          background: #e3f2fd;
          border-color: #2196f3;
        }
        
        .db-info {
          flex: 1;
          
          .db-name {
            font-weight: 500;
            color: #333;
            margin-bottom: 6px;
            font-size: 16px;
          }
          
          .db-stats {
            font-size: 14px;
            color: #666;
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