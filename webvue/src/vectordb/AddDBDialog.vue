<script setup lang="ts">
import { ref, watch } from 'vue'
import defaultConfig from '../default_config.json'

const props = defineProps<{
  visible: boolean
}>()

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void
  (e: 'add', dbname: string, config: any): void
}>()

const dbname = ref('')
const configJson = ref(JSON.stringify(defaultConfig, null, 2))
const errors = ref({ dbname: '', config: '' })
const showHelp = ref(true)

function closeDialog() {
  emit('update:visible', false)
  resetForm()
}

function resetForm() {
  dbname.value = ''
  configJson.value = JSON.stringify(defaultConfig, null, 2)
  errors.value = { dbname: '', config: '' }
}

function validateForm(): boolean {
  let isValid = true
  if (!dbname.value.trim()) {
    errors.value.dbname = '数据库名称不能为空'
    isValid = false
  } else {
    errors.value.dbname = ''
  }
  try {
    JSON.parse(configJson.value)
    errors.value.config = ''
  } catch (e) {
    errors.value.config = 'JSON格式错误，请检查'
    isValid = false
  }
  return isValid
}

function submitForm() {
  if (validateForm()) {
    const config = JSON.parse(configJson.value)
    emit('add', dbname.value.trim(), config)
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
        <h3 class="dialog-title">添加数据库</h3>
        <button class="close-btn" @click="closeDialog">×</button>
      </div>
      
      <div class="dialog-body">
        <div class="dialog-layout">
          <div class="form-panel">
            <div class="form-group">
              <label class="form-label">数据库名称</label>
              <input 
                type="text" 
                v-model="dbname"
                class="form-input"
                :class="{ 'error': errors.dbname }"
                placeholder="请输入数据库名称"
              />
              <div v-if="errors.dbname" class="error-message">{{ errors.dbname }}</div>
            </div>
            
            <div class="form-group">
              <label class="form-label">
                配置信息 (JSON格式)
                <span class="help-toggle" @click="showHelp = !showHelp">
                  {{ showHelp ? '隐藏教程' : '显示教程' }}
                </span>
              </label>
              <textarea 
                v-model="configJson"
                class="config-textarea"
                :class="{ 'error': errors.config }"
                placeholder="请输入JSON格式的配置信息"
              ></textarea>
              <div v-if="errors.config" class="error-message">{{ errors.config }}</div>
            </div>
          </div>
          
          <div v-if="showHelp" class="help-panel">
            <h4 class="help-title">配置教程</h4>
            <div class="help-content">
              <div class="help-item">
                <strong>market</strong>
                <p>市场类型，例如：futures_cn（中国期货）</p>
              </div>
              <div class="help-item">
                <strong>featuring</strong>
                <p>特征提取配置：</p>
                <ul>
                  <li>window_size: 滑动窗口大小（默认30）</li>
                  <li>features: 特征列表</li>
                  <li>weights: 特征权重</li>
                  <li>compress: 压缩目标维度，0表示不压缩</li>
                </ul>
              </div>
              <div class="help-item">
                <strong>searching</strong>
                <p>特征搜索配置：</p>
                <ul>
                  <li>topN: 搜索返回前N个</li>
                  <li>metric: 距离度量（l2/cosine）</li>
                  <li>search_size: 用于计算胜率的样本数量</li>
                  <li>cross_symbol: 是否跨品种搜索</li>
                  <li>cross_unit: 是否跨周期搜索</li>
                  <li>corr_limit: 相关系数阈值</li>
                  <li>wlr_limit: 胜率阈值</li>
                </ul>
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
  width: 1500px;
  max-width: 98%;
  max-height: 95vh;
  height: 85vh;
  overflow-y: hidden;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
  display: flex;
  flex-direction: column;
  
  .dialog-header {
    padding: 24px 28px;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .dialog-title {
      margin: 0;
      font-size: 24px;
      font-weight: 600;
      color: #333;
    }
    
    .close-btn {
      background: none;
      border: none;
      font-size: 32px;
      cursor: pointer;
      color: #999;
      &:hover { color: #333; }
    }
  }
  
  .dialog-body {
    padding: 28px;
    flex: 1;
    display: flex;
    overflow-y: hidden;
    
    .dialog-layout {
      display: flex;
      gap: 28px;
      width: 100%;
      height: 100%;
      
      .form-panel {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 28px;
        height: 100%;
        
        .form-group:last-child {
          flex: 1;
          display: flex;
          flex-direction: column;
        }
        
        .form-group {
          .form-label {
            display: block;
            margin-bottom: 12px;
            font-weight: 500;
            color: #333;
            font-size: 18px;
            
            .help-toggle {
              color: #007bff;
              cursor: pointer;
              font-size: 14px;
              margin-left: 10px;
              &:hover { text-decoration: underline; }
            }
          }
          
          .form-input {
            width: 100%;
            padding: 14px 16px;
            border: 1px solid #d0d0d0;
            border-radius: 8px;
            font-size: 18px;
            &:focus {
              outline: none;
              border-color: #007bff;
              box-shadow: 0 0 0 3px rgba(0, 123, 255, 0.25);
            }
            &.error { border-color: #dc3545; }
          }
          
          .config-textarea {
            flex: 1;
            width: 100%;
            min-height: 400px;
            padding: 16px;
            border: 1px solid #d0d0d0;
            border-radius: 8px;
            font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
            font-size: 16px;
            line-height: 1.7;
            resize: none;
            &:focus {
              outline: none;
              border-color: #007bff;
              box-shadow: 0 0 0 3px rgba(0, 123, 255, 0.25);
            }
            &.error { border-color: #dc3545; }
          }
          
          .error-message {
            color: #dc3545;
            font-size: 15px;
            margin-top: 8px;
          }
        }
      }
      
      .help-panel {
        width: 360px;
        flex-shrink: 0;
        background: #f8f9fa;
        border-left: 1px solid #e0e0e0;
        padding: 20px;
        border-radius: 8px;
        
        .help-title {
          margin: 0 0 16px 0;
          font-size: 18px;
          font-weight: 600;
          color: #333;
        }
        
        .help-content {
          display: flex;
          flex-direction: column;
          gap: 20px;
          
          .help-item {
            strong {
              font-size: 16px;
            }
            p {
              margin: 6px 0 0 0;
              font-size: 15px;
              color: #666;
              line-height: 1.6;
            }
            ul {
              margin: 6px 0 0 0;
              padding-left: 20px;
              li {
                font-size: 15px;
                color: #666;
                margin-bottom: 4px;
                line-height: 1.6;
              }
            }
          }
        }
      }
    }
  }
  
  .dialog-footer {
    padding: 24px 28px;
    border-top: 1px solid #e0e0e0;
    display: flex;
    justify-content: flex-end;
    gap: 16px;
    
    .cancel-btn,
    .confirm-btn {
      padding: 14px 28px;
      border: 1px solid #d0d0d0;
      border-radius: 8px;
      cursor: pointer;
      font-size: 18px;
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