# VectorDB 管理模块设计文档

## 1. 文档概述

### 1.1 文档目的
本文档详细描述 VectorDB 管理模块的设计方案，包括前端页面设计和后台 API 实际实现。**注意：后台 API 已完成开发，本文档以实际代码实现为准。**

### 1.2 设计方案
为 VectorDB 设计一个新的管理页面，在主页面的数据库选择菜单右边添加一个按钮，点击后打开 VectorDB 的信息和操作页面。
这是一个独立的页面，采用全新的 HTML 页面（vectordb.html），整合到原工程中，和 VectorDB 相关的新组件放在 `vectordb` 文件夹下，共享的组件放在 `src/components` 下。

### 1.3 设计原则
- 尽量减少和其他模块的依赖和耦合
- 采用模块化设计，提高代码可维护性
- 界面友好，操作直观

---

## 2. 后台 API 实现

### 2.1 API 接口列表

| API 路径 | 方法 | 功能描述 | 请求参数 | 成功响应 |
|---------|------|---------|---------|---------|
| `/API/VectorDB/Create` | POST | 创建 VectorDB | `{ "dbname": string, "config": object }` | `{ "code": 0, "message": "Success" }` |
| `/API/VectorDB/List` | POST/GET | 获取 VectorDB 列表 | 无 | `{ "code": 0, "message": "Success", "data": [TableData] }` |
| `/API/VectorDB/Delete` | POST | 删除 VectorDB | `{ "dbname": string }` | `{ "code": 0, "message": "Database removed successfully" }` |
| `/API/VectorDB/DownloadData` | POST | 下载原始数据 | `{ "dbname": string, "dataset": TableData }` | `{ "code": 0/1, "message": "Success/Partial", "symbol_ex": string, "unit": string, "start": number, "end": number }` |
| `/API/VectorDB/UpdateData` | POST | 更新 Vector 数据 | `{ "dbname": string, "dataset": TableData }` | `{ "code": 0, "message": "Success" }` |
| `/API/VectorDB/DeleteData` | POST | 删除表数据 | `{ "dbname": string, "dataset": TableData }` | `{ "code": 0, "message": "Success" }` |

### 2.2 请求参数详解
config 参数请参考 default_config.json。

#### Create 请求
```json
{
  "dbname": "my_database",
  "config": {
  }
}
```

#### DownloadData/UpdateData/DeleteData 请求
```json
{
  "dbname": "my_database",
  "dataset": {
    "symbol_ex": "IF8888.CFFEX",
    "unit": "1m",
    "start": 20240101093000,
    "end": 20240131150000
  }
}
```

**注意**：`dataset` 参数是**单个对象**，不是数组。

### 2.3 返回数据结构

#### DatabaseList 返回的 data 数组元素
```json
{
  "dbname": "example_db",
  "config": {
  },
  "dimension": 250,
  "dataset": [
    {
      "symbol_ex": "IF8888.CFFEX",
      "unit": "1m",
      "start": 20240101093000,
      "end": 20240131150000,
      "size": 1000
    }
  ]
}
```

**说明**：
- `dimension` = `window_size` × `features.length`
- `dataset` 是数组，包含该数据库中的所有数据表信息
- 每个 dataset 元素的 `size` 字段表示该表的大小

#### DownloadData 响应码
| code | 含义 | 说明 |
|------|------|------|
| 0 | 成功 | 下载的数据完全覆盖请求的时间范围 |
| 1 | 部分成功 | 下载了数据，但未完全覆盖请求的时间范围 |
| -1 | 失败 | 未下载到任何数据 |

#### 错误响应
```json
{
  "code": -1,
  "message": "错误描述信息"
}
```

### 2.4 后端实现位置

- **路由定义**：`webvue/server/app.py`（第119-163行）
- **业务逻辑**：`quant/server/vector_db.py`
- **底层引擎**：`quant/iso/vector_engine.py`（VectorEngine 类）

### 2.5 数据处理流程

#### DownloadData 流程
1. 解析 `dataset` 参数中的 `symbol_ex`、`unit`、`start`、`end`
2. 调整下载时间（避开周末，调整到交易日）
3. 先从本地数据库查询数据
4. 如果本地数据不足，从数据提供商下载
5. 返回实际下载的数据时间范围

#### UpdateData 流程
1. 解析 `dataset` 参数
2. 调用 `Featuring.add_vector()` 生成向量数据
3. 存储到 VectorDB 中

---

## 3. 前端页面设计

### 3.1 页面布局

```
+------------------------------------------------------------------+
|  VectorDB 管理                                                    |
+------------------------------------------------------------------+
|                                                                      |
|  +-------------------+  +----------------------+  +------------------+ |
|  | 数据库 列表       |  | 数据库 详情          |  | 数据 列表        | |
|  | [刷新] [添加数据库] |  |                      |  | [添加数据]      | |
|  |-------------------|  |----------------------|  |------------------| |
|  | ● db1      [删除] |  | DB 名称: example_db  |  | IF8888.CFFEX 1m | |
|  | ○ db2      [删除] |  | 维度: 250            |  | IC8888.CFFEX 1m | |
|  | ○ db3      [删除] |  |                      |  |                  | |
|  |                   |  | Config 配置:         |  | [删除]           | |
|  |                   |  | - window_size: 50   |  |                  | |
|  |                   |  | - features: [...]   |  |                  | |
|  +-------------------+  +----------------------+  +------------------+ |
|                                                                      |
+------------------------------------------------------------------+
|  日志窗口                                                      [清除] |
|------------------------------------------------------------------|
|  [2024-01-01 10:00:00] 成功创建数据库 test_db                    |
|  [2024-01-01 10:01:00] 正在下载数据...                           |
|  [2024-01-01 10:02:00] 数据下载成功，开始更新向量...              |
+------------------------------------------------------------------+
```

### 3.2 功能流程

#### 3.2.1 初始化流程
1. 页面加载时，调用 `/API/VectorDB/List` 获取数据库列表
2. 默认选中第一个数据库，显示其详细信息和数据列表
3. 如果没有数据库，显示空状态提示

#### 3.2.2 添加数据库流程
1. 点击 "添加数据库" 按钮
2. 弹出添加表单，加载默认配置（从 `default_config.json`）
3. 用户填写数据库名称和配置参数
4. 提交表单，调用 `/API/VectorDB/Create`
5. 成功后调用 List 接口刷新数据库列表
6. 日志窗口显示操作结果

#### 3.2.3 查看数据库详情流程
1. 点击数据库名称
2. 中间面板显示数据库的配置信息
3. 右侧面板显示该数据库的所有数据表列表

#### 3.2.4 添加数据流程
**注意**：添加数据会自动执行两步操作（下载 + 更新）

1. 点击 "添加数据" 按钮
2. 弹出表单，填写数据参数（symbol_ex, unit, start, end）
3. 系统先调用 `/API/VectorDB/DownloadData` 下载数据
4. 如果下载成功（code = 0 或 1），再调用 `/API/VectorDB/UpdateData` 更新向量
5. 成功后刷新数据库列表和数据列表
6. 日志窗口显示操作结果

**DownloadData 响应处理**：
- `code = 0`：下载完全成功，继续 UpdateData
- `code = 1`：部分成功，提示用户后继续 UpdateData
- `code = -1`：下载失败，停止操作并显示错误

#### 3.2.5 删除数据流程
1. 点击数据表右侧的 "删除" 按钮
2. 弹出确认对话框
3. 用户确认后，调用 `/API/VectorDB/DeleteData`
4. 成功后刷新数据列表
5. 日志窗口显示操作结果

#### 3.2.6 删除数据库流程
1. 点击数据库右侧的 "删除" 按钮
2. 弹出确认对话框
3. 用户确认后，调用 `/API/VectorDB/Delete`
4. 成功后刷新数据库列表
5. 日志窗口显示操作结果

### 3.3 组件结构

```
VectorDBPage
├── VectorDBList (左侧数据库列表)
│   ├── HeaderBar (刷新 + 添加数据库按钮)
│   └── DBItem (数据库项 + 删除按钮)
├── VectorDBDetail (中间数据库详情)
│   └── ConfigSection (配置信息展示)
├── VectorDBTableList (右侧数据列表)
│   ├── HeaderBar (添加数据按钮)
│   └── TableItem (数据项 + 删除按钮)
├── VectorDBLogPanel (底部日志面板)
│   └── ClearButton (清除日志按钮)
├── AddDBDialog (添加数据库弹窗)
├── AddTableDialog (添加数据弹窗)
├── ConfirmDialog (确认删除弹窗)
└── TableInfoDialog (数据详情弹窗)
```

---

## 4. 用户界面交互

### 4.1 交互细节

| 操作 | 触发方式 | API 调用 | 反馈 |
|-----|---------|---------|------|
| 刷新列表 | 点击刷新按钮 | `/API/VectorDB/List` | 更新列表，日志显示结果 |
| 选中数据库 | 点击数据库项 | 无 | 高亮选中，显示详情和数据列表 |
| 添加数据库 | 点击添加按钮 | `/API/VectorDB/Create` | 弹窗表单，成功后刷新列表 |
| 删除数据库 | 点击删除按钮 | `/API/VectorDB/Delete` | 确认对话框，成功后刷新列表 |
| 添加数据 | 点击添加按钮 | `/API/VectorDB/DownloadData` → `/API/VectorDB/UpdateData` | 弹窗表单，自动两步操作 |
| 删除数据 | 点击删除按钮 | `/API/VectorDB/DeleteData` | 确认对话框，成功后刷新列表 |
| 查看日志 | 自动显示 | 无 | 所有操作实时显示 |
| 清除日志 | 点击清除按钮 | 无 | 清空日志内容 |

### 4.2 表单验证
- 数据库名称：必填，不能重复
- 数据参数：symbol_ex、unit、start、end 均为必填
- 删除操作：需要二次确认

### 4.3 日志窗口
- **位置**：页面底部
- **内容**：显示所有操作的时间戳和结果
- **格式**：`[YYYY-MM-DD HH:mm:ss] 操作结果`
- **类型**：成功信息（绿色）、错误信息（红色）、普通信息（默认颜色）
- **容量**：显示最近 100 条日志，超出后自动清除旧日志

---

## 5. 前端 API 调用实现

### 5.1 API 调用示例

```typescript
// 创建数据库
async function createDB(dbname: string, config: object) {
  const response = await http.post('/API/VectorDB/Create', {
    dbname,
    config
  })
  return response.data
}

// 获取数据库列表
async function listDB() {
  const response = await http.post('/API/VectorDB/List')
  return response.data
}

// 删除数据库
async function deleteDB(dbname: string) {
  const response = await http.post('/API/VectorDB/Delete', {
    dbname
  })
  return response.data
}

// 下载数据
async function downloadData(dbname: string, dataset: TableData) {
  const response = await http.post('/API/VectorDB/DownloadData', {
    dbname,
    dataset
  })
  return response.data
}

// 更新向量数据
async function updateData(dbname: string, dataset: TableData) {
  const response = await http.post('/API/VectorDB/UpdateData', {
    dbname,
    dataset
  })
  return response.data
}

// 删除数据
async function deleteData(dbname: string, dataset: TableData) {
  const response = await http.post('/API/VectorDB/DeleteData', {
    dbname,
    dataset
  })
  return response.data
}
```

### 5.2 TableData 类型定义

```typescript
interface TableData {
  symbol_ex: string    // 品种代码，如 "IF8888.CFFEX"
  unit: string         // 周期，如 "1m", "5m", "1d"
  start: number        // 开始时间，格式 20240101093000
  end: number          // 结束时间，格式 20240131150000
  size?: number        // 数据大小（仅 List 返回）
}
```

---

## 6. 实现计划

### 6.1 已完成

- ✅ 后台 API 开发（`quant/server/vector_db.py`）
- ✅ 后台路由定义（`webvue/server/app.py`）
- ✅ 前端页面框架（`vectordb.html` + `VectorDBPage.vue`）
- ✅ 前端组件开发（列表、详情、日志、弹窗等）

### 6.2 待完善

- 🔲 前端 API 调用对接
- 🔲 添加数据自动执行两步操作（Download + Update）
- 🔲 错误处理和用户提示优化
- 🔲 响应式布局适配
- 🔲 表单验证完善

---

## 7. 参考资料

- 默认配置：`default_config.json`
- 后端实现：`quant/server/vector_db.py`
- 路由定义：`webvue/server/app.py`
- 前端组件：`webvue/src/vectordb/`
