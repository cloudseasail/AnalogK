# AnalogK — 期货 K 线相似形态分析系统

输入一段期货 K 线形态，在向量数据库中检索历史上"长得像"的片段，并用这些相似片段的**后续走势统计**（胜率 / 平均盈亏 / 赔率）辅助判断当前走势。

核心能力：

- **相似引擎**：`lancedb` 向量库 + K 线特征化（ZigZag 转折点 / OHLC 特征，滑动窗口 + z-score + 加权）+ 相似度检索（Pearson corr / wlr 评分、方向与后续盈亏统计）
- **行情数据**：本地 `parquet` 存储 + 通达信期货扩展行情在线增量（`easy_tdx`，含持仓 `position`）
- **服务端**：Flask API（`webvue/server/app.py`，端口 5000）
- **前端**：Vue 3 + TypeScript + Vite + HQChart，主分析页 + VectorDB 管理页

设计细节见 [`docs/DESIGN.md`](docs/DESIGN.md)。

## 安装

要求 Python ≥ 3.10（工程内测试 3.13）。

```bash
cd AnalogK
python -m venv .venv && source .venv/bin/activate
pip install -r deploy/requirements.txt
# 通达信行情依赖 easy-tdx-plus（私有发行版，不在默认 PyPI）：
pip install /path/to/easy-tdx-plus   # 私有发行版本地源码目录；或已配置私有索引时：pip install easy-tdx-plus
```

首次启动前创建运行时数据目录（必做，导入链依赖它；`contract/future_hots.json` 缺失时会自动创建空文件）：

```bash
mkdir -p data/storage/contract data/lance
```

## 启动

### 后端（端口 5000）

```bash
cd webvue/server
python app.py
# 启动流程：加载离线合约 + 通达信在线拉取合约表 → 监听 0.0.0.0:5000
```

> 必须从 `webvue/server/` 目录启动（CWD 相对导入 `quant` / `data` 包）。
> 默认监听 `0.0.0.0` 且无鉴权，仅限可信网络。

### 前端

```bash
cd webvue
npm install
npm run dev        # 开发：http://localhost:3000
npm run build      # 生产：vue-tsc 类型检查 + vite 构建到 dist/
```

两个入口页（`webvue/index.html`、`webvue/vectordb.html`，开发模式由 Vite 提供）：

| 页面 | 说明 |
|------|------|
| `index.html` | 主分析页：K 线 + 相似形态检索卡片 |
| `vectordb.html` | VectorDB 管理页：建库/删库、dataset 管理、行情下载、索引向量预生成 |

前端 API 地址为 `http://127.0.0.1:5000`（`webvue/src/api/index.ts`），跨机器部署请修改或反代。

## 使用方法

### 1. 预生成索引向量数据库（VectorDB）

相似检索只能命中**已建过索引**的库，所以使用前需要先把目标合约 / 周期 / 时间段的 K 线生成特征向量并写入 `lancedb`（存放于 `data/lance/<库名>/`）。

流程（可在 VectorDB 管理页操作，也可直接调 API / 脚本）：

1. **建库**：`/API/VectorDB/Create`，传 `{dbname, config}`。config 模板见 `webvue/src/default_config.json`，关键字段：
   - `featuring.window_size`：特征窗口 K 线数（默认 30，向量维度 = `window_size × 特征数`）
   - `featuring.feature_set`：`zigzag`（ZigZag 转折点形态，默认）或 `Ohlc`（开高低收 + 量 + MA）
   - `searching.topN / metric / corr_limit / wlr_limit`：检索数量、距离度量与相关性 / 赔率阈值
   - `searching.cross_symbol / cross_unit`：是否跨合约 / 跨周期检索
2. **下载行情**（可选但建议）：`/API/VectorDB/DownloadData`，传 `{dbname, dataset: {symbol_ex, unit, start, end}}`，从通达信拉取 K 线并落盘到 `data/storage/`（parquet）；已有全量数据时返回 `Data already exist`。
3. **预生成索引向量**：`/API/VectorDB/UpdateData`，对 dataset 读本地 K 线（缺口自动由 tick 生成），做特征化后批量写入向量表。

也可以用 Python 直接预生成（等价于 UpdateData）：

```python
from quant.similar.vector_engine import VectorEngine
from quant.similar.featuring import FEATURING_CLASS
from datetime import datetime

db = VectorEngine('default', config={
    "market": "futures_cn",
    "featuring": {"window_size": 30, "feature_set": "zigzag"},
    "searching": {"topN": 100, "metric": "l2", "search_size": 30,
                  "cross_symbol": True, "cross_unit": False,
                  "corr_limit": 0.2, "wlr_limit": 1.2},
})
featuring = FEATURING_CLASS['zigzag'](db)
featuring.add_vector('rb9999.SHFE', '1d', datetime(2015, 1, 1), datetime(2025, 12, 31))
```

注意事项：

- `zigzag` 特征需要约 50 根 K 线预热（`ahead_size`），检索接口在 K 线缓存首次喂入指标前会返回 `ready: false`，属正常冷启动现象；
- 预生成耗时随数据量增长（每 `window_size` 滑移一步产一个向量），建议按合约 × 周期分 dataset 分批执行；
- 库 / 表管理：`/API/VectorDB/List`（含每个 dataset 的向量数）、`/API/VectorDB/DeleteData`（删某合约表）、`/API/VectorDB/Delete`（删整个库）。

### 2. 主分析页（`index.html`）

| 功能 | 说明 |
|------|------|
| 合约搜索 | 顶部搜索框：本地合约表 + 通达信在线搜索（`/API/SearchSymbol`），支持模糊匹配 |
| 周期切换 | tick / 1m / 5m / 15m / 30m / 1h / 4h / 1d 等；`4h` 无在线源，仅用本地数据 |
| 实时开关 | 打开后 K 线由 15s 后台线程自动增量刷新，并触发相似自动查询 |
| VectorDB 选择 | 选择参与相似检索的向量库（需在管理页预先建库并生成向量） |
| K 线图表 | HQChart 渲染：OHLC + 成交量 + 持仓；可叠加 ZigZag 转折点指标；`klineDrawType ≥ 5` 时叠加 Volume Profile / footprint |
| 匹配窗口 | 三种模式——**滑动窗口**（以最新 K 线为终点、`window_size` 长的窗口，自动刷新）、**锁定跟踪**（锁定用户选定的窗口起点，随时间推进）、**手动回测**（用户手动框选起止，不自动刷新）；当前匹配窗口以彩色矩形高亮 |
| 相似结果卡片 | 每次检索返回 topN 历史相似片段卡片：历史时间段、`corr`（Pearson 相关度）/ `wlr`（盈亏赔率）评分与方向；按 corrTop1~3、winMax、lossMax、wlrMax 等类别展示；Long / Short 分组统计胜率、平均盈利 / 亏损 |

典型工作流：选合约（如 `rb9999.SHFE`）→ 切周期 → 选 VectorDB → 实时模式下系统自动对最新窗口做相似检索，图表上高亮匹配窗口并展示相似历史卡片。

### 3. VectorDB 管理页（`vectordb.html`）

- 数据库列表：创建 / 删除 / 刷新，查看库配置与各 dataset 向量数；
- 数据集管理：添加 dataset（合约 + 周期 + 起止时间）、删除向量表；
- 数据操作：行情下载落盘（DownloadData）、索引向量预生成（UpdateData）；
- 日志面板：实时查看服务端处理日志。

## API 一览

除 `List` 外均为 `POST`，JSON 请求/响应：

| 接口 | 请求体 | 说明 |
|------|--------|------|
| `/API/GetKlines` | `{symbol, period, klineDrawType, realtime, count}` | 取 K 线（含 volume/持仓） |
| `/API/GetKlinesUpdate` | `{symbol, period, klineDrawType, dateRange}` | 增量更新 |
| `/API/GetIndicators` | `{symbol, period, indicator, realtime, datetime}` | 指标数据（如 ZigZag） |
| `/API/SimilarKlines` | `{database, symbol, period, start_datetime, end_datetime, mode}` | 相似形态检索 |
| `/API/SearchSymbol` | `{Keyword, Count, Realtime}` | 合约模糊搜索 |
| `/API/VectorDB/Create` | `{dbname, config}` | 建向量库（config 见 `webvue/src/default_config.json`） |
| `/API/VectorDB/Delete` | `{dbname}` | 删向量库 |
| `/API/VectorDB/List` | – | 列出所有库 |
| `/API/VectorDB/UpdateData` | `{dbname, dataset}` | 预生成/更新索引向量 |
| `/API/VectorDB/DeleteData` | `{dbname, dataset}` | 删除某 dataset 向量表 |
| `/API/VectorDB/DownloadData` | `{dbname, dataset}` | 从通达信下载行情并落盘 |

## License

Apache-2.0（见 [`LICENSE`](LICENSE)）。行情数据接口仅供学习交流。
