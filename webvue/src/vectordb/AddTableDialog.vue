<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  visible: boolean
  dbName: string
}>()

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void
  (e: 'add', tableData: any): void
}>()

const tableData = ref({
  symbol_ex: '',
  unit: '1m',
  start: '',
  end: ''
})

const errors = ref({
  symbol_ex: '',
  start: '',
  end: ''
})

function closeDialog() {
  emit('update:visible', false)
  resetForm()
}

function resetForm() {
  tableData.value = { symbol_ex: '', unit: '1m', start: '', end: '' }
  errors.value = { symbol_ex: '', start: '', end: '' }
}

function validateForm(): boolean {
  let isValid = true
  if (!tableData.value.symbol_ex.trim()) {
    errors.value.symbol_ex = '交易对不能为空'
    isValid = false
  } else {
    errors.value.symbol_ex = ''
  }
  if (!tableData.value.start) {
    errors.value.start = '开始日期不能为空'
    isValid = false
  } else {
    errors.value.start = ''
  }
  if (!tableData.value.end) {
    errors.value.end = '结束日期不能为空'
    isValid = false
  } else if (new Date(tableData.value.end) < new Date(tableData.value.start)) {
    errors.value.end = '结束日期不能早于开始日期'
    isValid = false
  } else {
    errors.value.end = ''
  }
  return isValid
}

function formatDateTime(dateStr: string): number {
  const date = new Date(dateStr)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return parseInt(`${year}${month}${day}000000`)
}

function submitForm() {
  if (validateForm()) {
    emit('add', {
      symbol_ex: tableData.value.symbol_ex,
      unit: tableData.value.unit,
      start: formatDateTime(tableData.value.start),
      end: formatDateTime(tableData.value.end)
    })
  }
}

watch(() => props.visible, (newValue) => {
  if (newValue) resetForm()
})
</script>

<template>
  <div v-if="visible" class="dialog-overlay" @click="closeDialog">
    <div class="dialog-content" @click.stop>
      <div class="dialog-header">
        <h3 class="dialog-title">添加数据</h3>
        <button class="close-btn" @click="closeDialog">×</button>
      </div>
      
      <div class="dialog-body">
        <div class="dialog-layout">
          <div class="form-panel">
            <form @submit.prevent="submitForm">
              <div class="form-group">
                <label class="form-label">交易对</label>
                <input 
                  type="text" 
                  v-model="tableData.symbol_ex"
                  class="form-input"
                  :class="{ 'error': errors.symbol_ex }"
                  placeholder="例如: rb9999.SHFE"
                />
                <div v-if="errors.symbol_ex" class="error-message">{{ errors.symbol_ex }}</div>
              </div>
              
              <div class="form-group">
                <label class="form-label">周期</label>
                <select v-model="tableData.unit" class="form-input">
                  <option value="1m">1分钟</option>
                  <option value="5m">5分钟</option>
                  <option value="15m">15分钟</option>
                  <option value="1h">1小时</option>
                  <option value="4h">4小时</option>
                  <option value="1d">1天</option>
                </select>
              </div>
              
              <div class="form-group">
                <label class="form-label">开始日期</label>
                <input 
                  type="date" 
                  v-model="tableData.start"
                  class="form-input"
                  :class="{ 'error': errors.start }"
                />
                <div v-if="errors.start" class="error-message">{{ errors.start }}</div>
              </div>
              
              <div class="form-group">
                <label class="form-label">结束日期</label>
                <input 
                  type="date" 
                  v-model="tableData.end"
                  class="form-input"
                  :class="{ 'error': errors.end }"
                />
                <div v-if="errors.end" class="error-message">{{ errors.end }}</div>
              </div>
            </form>
          </div>
          
          <div class="help-panel">
            <h4 class="help-title">使用说明</h4>
            <div class="help-content">
              <div class="help-item">
                <strong>交易对格式</strong>
                <p>格式: 合约代码.交易所</p>
                <p>示例: rb9999.SHFE, TA2605.CZCE</p>
              </div>
              <div class="help-item">
                <strong>周期选择</strong>
                <p>支持: 1m, 5m, 15m, 1h, 4h, 1d</p>
              </div>
              <div class="help-item">
                <strong>时间范围</strong>
                <p>系统会禁止下载今天的数据，防止数据被污染</p>
                <p>系统会自动下载并更新向量数据</p>
              </div>
              <div class="help-item">
                <strong>操作流程</strong>
                <p>1. 点击确认后关闭窗口</p>
                <p>2. 系统自动下载数据</p>
                <p>3. 系统自动更新向量</p>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <div class="dialog-footer">
        <button class="cancel-btn" @click="closeDialog">取消</button>
        <button class="confirm-btn" @click="submitForm">确认</button>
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
  border-radius: 16px;
  width: 1000px;
  max-width: 95%;
  max-height: 90vh;
  overflow-y: hidden;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
  display: flex;
  flex-direction: column;
  
  .dialog-header {
    padding: 28px 32px;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .dialog-title {
      margin: 0;
      font-size: 26px;
      font-weight: 600;
      color: #333;
    }
    
    .close-btn {
      background: none;
      border: none;
      font-size: 36px;
      cursor: pointer;
      color: #999;
      &:hover { color: #333; }
    }
  }
  
  .dialog-body {
    padding: 32px;
    flex: 1;
    overflow-y: auto;
    
    .dialog-layout {
      display: flex;
      gap: 32px;
      height: 100%;
      
      .form-panel {
        flex: 1;
      }
      
      .help-panel {
        width: 360px;
        flex-shrink: 0;
        padding: 24px;
        background: #f8f9fa;
        border-radius: 12px;
        border: 1px solid #e0e0e0;
        
        .help-title {
          margin: 0 0 20px 0;
          font-size: 20px;
          font-weight: 600;
          color: #333;
          padding-bottom: 16px;
          border-bottom: 1px solid #e0e0e0;
        }
        
        .help-content {
          .help-item {
            margin-bottom: 20px;
            
            strong {
              display: block;
              margin-bottom: 8px;
              color: #333;
              font-size: 17px;
            }
            
            p {
              margin: 6px 0;
              font-size: 15px;
              color: #666;
              line-height: 1.7;
            }
          }
        }
      }
    }
    
    .form-group {
      margin-bottom: 28px;
      
      .form-label {
        display: block;
        margin-bottom: 14px;
        font-weight: 500;
        color: #333;
        font-size: 19px;
      }
      
      .form-input {
        width: 100%;
        padding: 16px 20px;
        border: 1px solid #d0d0d0;
        border-radius: 10px;
        font-size: 18px;
        &:focus {
          outline: none;
          border-color: #007bff;
          box-shadow: 0 0 0 4px rgba(0, 123, 255, 0.25);
        }
        &.error { border-color: #dc3545; }
      }
      
      .error-message {
        color: #dc3545;
        font-size: 16px;
        margin-top: 8px;
      }
    }
  }
  
  .dialog-footer {
    padding: 28px 32px;
    border-top: 1px solid #e0e0e0;
    display: flex;
    justify-content: flex-end;
    gap: 20px;
    
    .cancel-btn,
    .confirm-btn {
      padding: 16px 32px;
      border: 1px solid #d0d0d0;
      border-radius: 10px;
      cursor: pointer;
      font-size: 19px;
      font-weight: 500;
      transition: all 0.2s ease;
      &:hover { transform: translateY(-1px); }
    }
    
    .cancel-btn {
      background: white;
      color: #333;
      &:hover { background: #f8f9fa; }
    }
    
    .confirm-btn {
      background: #28a745;
      border-color: #28a745;
      color: white;
      &:hover { background: #218838; }
    }
  }
}
</style>