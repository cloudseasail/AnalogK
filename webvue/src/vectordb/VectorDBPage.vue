<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import VectorDBList from './VectorDBList.vue'
import VectorDBDetail from './VectorDBDetail.vue'
import VectorDBTableList from './VectorDBTableList.vue'
import VectorDBLogPanel from './VectorDBLogPanel.vue'
import AddDBDialog from './AddDBDialog.vue'
import AddTableDialog from './AddTableDialog.vue'
import ConfirmDialog from './ConfirmDialog.vue'
import TableInfoDialog from './TableInfoDialog.vue'
import { http } from '@/api'
import { useUIStore } from '@/stores'

const uiStore = useUIStore()

// 状态管理
const selectedDB = ref<string>('')
const dbList = ref<any[]>([])
const isLoading = ref(false)
const isAddingTable = ref(false)

// 弹窗状态
const showAddDBDialog = ref(false)
const showAddTableDialog = ref(false)
const showConfirmDialog = ref(false)
const showTableInfoDialog = ref(false)

// 确认对话框数据
const confirmData = ref({
  title: '',
  message: '',
  type: 'db' as 'db' | 'table',
  dbname: '',
  tablename: ''
})

// Table 详情数据
const tableInfo = ref<any>(null)

// 日志管理
const logs = ref<string[]>([])

function addLog(message: string) {
  const timestamp = new Date().toLocaleString('zh-CN')
  const logEntry = `[${timestamp}] ${message}`
  logs.value.unshift(logEntry)
  if (logs.value.length > 100) {
    logs.value = logs.value.slice(0, 100)
  }
}

// 加载 DB 列表
async function loadDBList() {
  isLoading.value = true
  try {
    addLog('正在加载数据库列表...')
    const response = await http.post('/API/VectorDB/List')
    const result = response.data
    if (result.code === 0) {
      // 将 dataset 转换为 tables 格式
      dbList.value = result.data.map((item: any) => ({
        ...item,
        tables: item.dataset || []
      }))
      if (dbList.value.length > 0) {
        selectedDB.value = dbList.value[0].dbname
      }
      addLog('数据库列表加载成功')
    } else {
      addLog(`数据库列表加载失败: ${result.message}`)
    }
  } catch (error) {
    addLog('数据库列表加载失败')
    console.error('加载 DB 列表失败:', error)
  } finally {
    isLoading.value = false
  }
}

// 选择 DB
function selectDB(dbname: string) {
  selectedDB.value = dbname
}

// 打开添加 DB 弹窗
function openAddDBDialog() {
  showAddDBDialog.value = true
}

// 打开添加 Table 弹窗
function openAddTableDialog() {
  if (isAddingTable.value) {
    uiStore.showToast('正在添加数据，请等待当前操作完成...', 'warning', 3000)
    return
  }
  if (!selectedDB.value) {
    addLog('请先选择一个数据库')
    return
  }
  showAddTableDialog.value = true
}

// 打开确认删除弹窗
function openConfirmDialog(type: 'db' | 'table', dbname: string, tablename?: string) {
  confirmData.value = {
    title: type === 'db' ? '删除数据库' : '删除数据',
    message: type === 'db'
      ? `确定要删除数据库 "${dbname}" 吗？此操作不可恢复。`
      : `确定要删除数据 "${tablename}" 吗？此操作不可恢复。`,
    type,
    dbname,
    tablename: tablename || ''
  }
  showConfirmDialog.value = true
}

// 打开 Table 详情弹窗
function openTableInfoDialog(table: any) {
  tableInfo.value = table
  showTableInfoDialog.value = true
}

// 处理删除操作
async function handleDelete() {
  isLoading.value = true
  try {
    if (confirmData.value.type === 'db') {
      addLog(`正在删除数据库: ${confirmData.value.dbname}...`)
      const response = await http.post('/API/VectorDB/Delete', {
        dbname: confirmData.value.dbname
      })
      const result = response.data
      if (result.code === 0) {
        dbList.value = dbList.value.filter(db => db.dbname !== confirmData.value.dbname)
        if (selectedDB.value === confirmData.value.dbname) {
          selectedDB.value = dbList.value.length > 0 ? dbList.value[0].dbname : ''
        }
        addLog(`数据库 ${confirmData.value.dbname} 删除成功`)
      } else {
        addLog(`删除数据库失败: ${result.message}`)
      }
    } else {
      addLog(`正在删除数据: ${confirmData.value.tablename}...`)
      const db = dbList.value.find(d => d.dbname === confirmData.value.dbname)
      if (db) {
        const table = db.tables.find((t: any) => t.symbol_ex === confirmData.value.tablename)
        if (table) {
          const response = await http.post('/API/VectorDB/DeleteData', {
            dbname: confirmData.value.dbname,
            dataset: {
              symbol_ex: table.symbol_ex,
              unit: table.unit,
              start: table.start,
              end: table.end
            }
          })
          const result = response.data
          if (result.code === 0) {
            db.tables = db.tables.filter((t: any) => t.symbol_ex !== confirmData.value.tablename)
            addLog(`数据 ${confirmData.value.tablename} 删除成功`)
          } else {
            addLog(`删除数据失败: ${result.message}`)
          }
        }
      }
    }
  } catch (error) {
    addLog('删除操作失败')
    console.error('删除操作失败:', error)
  } finally {
    isLoading.value = false
    showConfirmDialog.value = false
  }
}

// 处理添加 DB
async function handleAddDB(dbname: string, config: any) {
  isLoading.value = true
  try {
    addLog(`正在创建数据库: ${dbname}...`)
    const response = await http.post('/API/VectorDB/Create', {
      dbname,
      config: typeof config === 'string' ? JSON.parse(config) : config
    })
    const result = response.data
    if (result.code === 0) {
      await loadDBList()
      selectedDB.value = dbname
      addLog(`数据库 ${dbname} 创建成功`)
    } else {
      addLog(`创建数据库失败: ${result.message}`)
    }
  } catch (error) {
    addLog('创建数据库失败')
    console.error('创建 DB 失败:', error)
  } finally {
    isLoading.value = false
    showAddDBDialog.value = false
  }
}

// 处理添加 Table
async function handleAddTable(tableData: any) {
  // 设置添加中状态
  isAddingTable.value = true
  
  // 先关闭对话框
  showAddTableDialog.value = false
  
  // 显示提示（Toast）
  uiStore.showToast(`正在添加数据 ${tableData.symbol_ex}，请稍候...`, 'info', 5000)
  addLog(`正在添加数据 ${tableData.symbol_ex}，请稍候...`)
  
  try {
    // 第一步：下载数据
    const downloadRequest = {
      dbname: selectedDB.value,
      dataset: {
        symbol_ex: tableData.symbol_ex,
        unit: tableData.unit,
        start: tableData.start,
        end: tableData.end
      }
    }
    addLog(`下载数据请求: ${JSON.stringify(downloadRequest)}`)
    
    const downloadResponse = await http.post('/API/VectorDB/DownloadData', downloadRequest)
    const downloadResult = downloadResponse.data
    
    addLog(`下载数据响应: ${JSON.stringify(downloadResult)}`)
    
    if (downloadResult.code === -1) {
      addLog(`❌ 数据下载失败: ${downloadResult.message}`)
      uiStore.showToast(`数据下载失败: ${downloadResult.message}`, 'error', 3000)
      return
    }
    
    if (downloadResult.code === 1) {
      addLog(`⚠️ 数据部分下载成功: ${downloadResult.message}`)
    } else {
      addLog(`✅ 数据下载成功`)
    }
    
    // 第二步：更新向量数据
    const updateRequest = {
      dbname: selectedDB.value,
      dataset: {
        symbol_ex: tableData.symbol_ex,
        unit: tableData.unit,
        start: tableData.start,
        end: tableData.end
      }
    }
    addLog(`更新向量请求: ${JSON.stringify(updateRequest)}`)
    
    const updateResponse = await http.post('/API/VectorDB/UpdateData', updateRequest)
    const updateResult = updateResponse.data
    
    addLog(`更新向量响应: ${JSON.stringify(updateResult)}`)
    
    if (updateResult.code === 0) {
      addLog(`✅ 数据 ${tableData.symbol_ex} 添加成功`)
      uiStore.showToast(`数据 ${tableData.symbol_ex} 添加成功`, 'success', 3000)
      
      isLoading.value = true
      await loadDBList()
    } else {
      addLog(`❌ 更新向量数据失败: ${updateResult.message}`)
      uiStore.showToast(`更新向量数据失败: ${updateResult.message}`, 'error', 3000)
    }
  } catch (error) {
    addLog('❌ 添加数据失败')
    uiStore.showToast('添加数据失败', 'error', 3000)
    console.error('添加 Table 失败:', error)
  } finally {
    isAddingTable.value = false
  }
}

// 清除日志
function clearLogs() {
  logs.value = []
  addLog('日志已清除')
}

// 初始化
onMounted(() => {
  loadDBList()
  addLog('VectorDB 管理页面已加载')
})

// 清理
onUnmounted(() => {
  dbList.value = []
  selectedDB.value = ''
  logs.value = []
})
</script>

<template>
  <div class="vector-db-page">
    <h1 class="page-title">VectorDB 数据库 管理</h1>
    
    <div class="page-content">
      <!-- 三栏布局 -->
      <div class="layout-container">
        <!-- 左侧 DB 列表 -->
        <div class="left-panel">
          <VectorDBList
            :db-list="dbList"
            :selected-db="selectedDB"
            :is-loading="isLoading"
            @select-db="selectDB"
            @add-db="openAddDBDialog"
            @refresh="loadDBList"
            @delete-db="openConfirmDialog"
          />
        </div>
        
        <!-- 中间 DB 详情 -->
        <div class="center-panel">
          <VectorDBDetail
            :db-name="selectedDB"
            :db-list="dbList"
            :is-loading="isLoading"
          />
        </div>
        
        <!-- 右侧 Table 列表 -->
        <div class="right-panel">
          <VectorDBTableList
            :db-name="selectedDB"
            :db-list="dbList"
            :is-loading="isLoading"
            @add-table="openAddTableDialog"
            @delete-table="openConfirmDialog"
            @table-info="openTableInfoDialog"
          />
        </div>
      </div>
      
      <!-- 底部日志窗口 -->
      <div class="log-panel">
        <VectorDBLogPanel
          :logs="logs"
          @clear="clearLogs"
        />
      </div>
    </div>
    
    <!-- 弹窗 -->
    <AddDBDialog
      v-model:visible="showAddDBDialog"
      @add="handleAddDB"
    />
    
    <AddTableDialog
      v-model:visible="showAddTableDialog"
      :db-name="selectedDB"
      @add="handleAddTable"
    />
    
    <ConfirmDialog
      v-model:visible="showConfirmDialog"
      :title="confirmData.title"
      :message="confirmData.message"
      @confirm="handleDelete"
    />
    
    <TableInfoDialog
      v-model:visible="showTableInfoDialog"
      :table-info="tableInfo"
    />
  </div>
</template>

<style scoped lang="scss">
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

.vector-db-page {
  width: 100vw;
  height: 100vh;
  padding: 20px;
  background: #f5f7fa;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  font-size: 16px;
  line-height: 1.5;
  
  .page-title {
    font-size: 28px;
    font-weight: 600;
    color: #333;
    margin-bottom: 24px;
  }
  
  .page-content {
    display: flex;
    flex-direction: column;
    height: calc(100% - 70px);
    
    .layout-container {
      display: grid;
      grid-template-columns: 1.2fr 2fr 2fr;
      gap: 24px;
      flex: 1;
      overflow: hidden;
      
      .left-panel,
      .center-panel,
      .right-panel {
        background: white;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        overflow: hidden;
        border: 1px solid #e0e0e0;
        min-width: 0;
      }
    }
    
    .log-panel {
      margin-top: 24px;
      height: 280px;
      background: white;
      border-radius: 12px;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
      overflow: hidden;
      border: 1px solid #e0e0e0;
    }
  }
}

@media (max-width: 1200px) {
  .vector-db-page {
    .page-content {
      .layout-container {
        grid-template-columns: 20% 35% 45%;
      }
    }
  }
}

@media (max-width: 768px) {
  .vector-db-page {
    height: auto;
    min-height: 100vh;
    
    .page-content {
      .layout-container {
        grid-template-columns: 1fr;
        grid-template-rows: auto auto auto;
        gap: 10px;
      }
    }
  }
}
</style>