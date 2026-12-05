# AnalogK 设计文档

期货 K 线相似形态分析系统的设计说明：数据流、行情源（`easy_tdx`）、核心模块与数据约定。

## 1. 数据流总览

```
通达信期货扩展行情(7727)
        │  easy_tdx.ExTdxClient（长连接 + 自动重连 + 内置主机选优）
        ▼
quant/provider/tdx_futures_cn.py   ProviderTdxFuturesCn（klines / symbols，polars DataFrame）
        ▼
quant/server/kline_engine.py        KlineEngine + KlineBuff（15s 后台线程刷新在线缓冲）
        ├── 本地落盘：quant/futures/futuredb.py → data/storage/（parquet）
        ├── 指标：quant/server/indicator_engine.py（zigzag 等，挂载在 K 线更新事件）
        └── 相似检索：quant/similar/{vector_engine,featuring,searching}.py → data/lance/（lancedb）
        ▼
webvue/server/app.py（Flask，:5000）→ webvue 前端（HQChart 渲染 + VectorDB 管理页）
```

## 2. 行情源：easy_tdx

### 2.1 选型

| 客户端 | 协议 | K 线返回 | 采用 |
|--------|------|---------|------|
| **`ExTdxClient`**（7727 标准扩展协议） | 与 pytdx exhq 同协议 | `get_instrument_bars` → `list[ExInstrumentBar]`，**含持仓 `position`** | ✅ |
| `MacExClient`（7727 MAC 协议） | 增强协议 | `goods_kline` → pandas DataFrame，`MacBar` **无持仓字段** | ❌ |

K 线管线硬性依赖持仓（`KlineBuff` 列、`FutureDb` 落盘、VP 计算均含 `position`），
故必须走标准扩展协议。数据字段与 pytdx 一一对应：
`open/high/low/close/position/trade/amount` + `year/month/day/hour/minute`（dataclass，非 dict）。

### 2.2 安装

- 发行包 **`easy-tdx-plus`**（v1.2.0，导入名 `easy_tdx`，MIT，Python ≥ 3.10；依赖 pandas/numpy/tzdata/click）。
- 私有发行版：`pip install /path/to/easy-tdx-plus`（不上 PyPI 时等价安装，不引入 .whl 工件）；
  已发布到索引则直接 `pip install easy-tdx-plus`。
- 兜底备选：PyPI 的 `tdxpy`（pytdx 社区维护分支，API 逐字同构）。

### 2.3 连接与主机选优

- 首次连接：`ExTdxClient.from_best_host(ping_timeout=2.0)` 全量测速内置 16 台 7727 服务器，
  结果经 `save_best_ex_host` 持久化；后续启动/重连走 `ExTdxClient()`（host=None → 持久化最优主机，轻量）。
- 断线恢复（`_reconnect`）：复用最优主机；连续失败 ≥ 3 次再全量测速。
- 覆盖：环境变量 `EASY_TDX_EX_HOST` 或 easy_tdx config 的 `ex_hosts`。
- 连接层持锁串行（线程安全），`auto_reconnect=True` 自动重建并重新扩展登录。

### 2.4 API 使用映射

| 用途 | 调用 | 说明 |
|------|------|------|
| K 线 | `client.get_instrument_bars(category, market, code, start, count)` | 分页 500/页（`BATCH_SIZE`）；`start` 为 0 基准偏移 |
| 市场表 | `client.get_markets()` → `list[ExMarketInfo]`（`market/category/name/short_name` 属性） | 按 `category==3`（商品）+ `short_name` 建 `market_maps` |
| 合约表 | `client.get_instrument_info(start, 500)` 翻页 + `client.get_instrument_count()` | 全合约约 2800 条 / 7s；过滤 `CATEGORY` 与 `market_maps` |
| 区间日线（可选） | `client.get_history_instrument_bars_range(market, code, start_date, end_date)` | 单命令取日期区间，可优化全量下载 |

### 2.5 周期映射

扩展行情 category 编码（`FrequencyMap`，与 pytdx 一致，原样保留）：

| 周期 | category | 周期 | category |
|------|---------|------|---------|
| 1m | 8 | 1h | 3 |
| 5m | 0 | 日 | 9 |
| 15m | 1 | 周 | 5 |
| 30m | 2 | 月 | 6（另有 q=10, y=11） |

- 前端 `PERIOD_UNITS` 发 `'1d'`，经 `PERIOD_ALIAS = {'1d': 'd'}` 归一（`_freq_code()` 统一解析）。
- `'4h'` 在扩展行情无对应在线 K 线：`_freq_code()` 返回 `None`，`klines()` 直接返回空 DataFrame（不崩溃、不抛异常）。
- 夜盘时间错位（周五 21:00 后首根 bar 归入周四）由基类 `fix_tdx_date` 修正，与协议库无关，保留。

### 2.6 数据与异常

- `klines(code, frequency, start_date, end_date, count)`：`tenacity` 3 次重试（结果为 `None` 时）；
  异常分层 `TdxConnectionError`（触发 `_reconnect`）/ `TdxError`（打印堆栈后按失败处理）。
- `symbols()` 结果缓存在 `all_symbols`；连接失败返回 `[]`。
- `to_polars` 适配：`dataclasses.asdict` 去 `_raw`，日期 5 字段拼回 `datetime` 字符串（秒固定 `:00`，
  扩展行情精度为分钟级），下游 `fix_tdx_date` 零改动。

## 3. quant 模块

| 模块 | 职责 | 关键类/函数 |
|------|------|------------|
| `similar/vector_engine.py` | lancedb 封装（`data/lance/` 每库一个文件夹） | `VectorEngine`：建表/删表/merge_insert/近似检索 |
| `similar/featuring.py` | K 线 → 特征向量（窗口滑动、zscore、加权） | `FEATURING_CLASS`（`ohlc` / `zigzag`）、`add_vector` |
| `similar/searching.py` | 相似检索与评分（corr / win / loss / wlr） | `Searching.search`、`pearsonr_fast`（扩展段尾部对齐） |
| `server/kline_engine.py` | K 线缓存引擎，15s 后台轮询刷新 | `KlineEngine().get_buff(symbol_ex, unit, online)` |
| `server/kline_buff.py` | 单品种缓冲：parquet 本地加载 + 在线增量 + VP | `KlineBuff`、`bars_to_hq_data` |
| `server/indicator_engine.py` | 指标（zigzag），挂 K 线更新事件，惰性创建 | `IndicatorEngine().get_buff(...).query(indicator, datetimef)` |
| `server/similar_klines.py` | 相似查询引擎：窗口 → featuring → 检索 → 卡片 | `SimilarKlinesEngine(database).query(...)` |
| `server/contract.py` / `cache.py` | 合约加载（本地 + 在线 TDX）、单例与线程引擎 | `load_contracts()`、`ContractCache`、`ThreadEngine` |
| `server/vector_db.py` | VectorDB HTTP 业务层 | `vectordb_create/list/update_data/download` 等 |
| `futures/futuredb.py` | 期货 parquet 读写 | `FutureDb` |
| `futures/future_bar_generator.py` | 自适应 bar 生成（tick→分钟/小时/日） | `load_data_with_generation` |
| `parquetdb/` | 通用 parquet 数据库 | `ParquetDb`、`ParquetdbOverview` |
| `provider/tdx_futures_cn.py` | 通达信期货扩展行情（`easy_tdx.ExTdxClient`，分页 500 + tenacity；主机选优内置） | `ProviderTdxFuturesCn` |
| `provider/tdx.py` | 代码互转 / 周期映射 / 夜盘修正（与协议库无关） | `symbolex_to_tdx`、`ContiCode`、`fix_tdx_date` |
| `rawk/zigzagv2.py` | zigzag 转折点识别 | `ZigZag` |
| `common/util_date.py` | `DatetimeF` 日期时间 ↔ float 互转 | – |

## 4. 数据约定

- **`DatetimeF`**：`datetimef = 日期整数 × 10⁶ + HHMMSS`（2026-12-05 09:30 → `20261205093000`），全程 float。
- **品种代号 `symbol_ex`**：`rb.9999.SHFE`；`9999`=主连、`8888`=加权、`7777`=连续（`ContiCode`）。
- **K 线列**：`datetimef, open, high, low, close, volume, turnover, position`（`volume` 来自协议 `trade`，`turnover` 恒 0）。
- **运行时目录**：`data/storage/`（parquet，含 `contract/` 合约清单）、`data/lance/`（向量库）——
  由 `data.get_storage_path()/get_lance_path()` 向上查找，不存在需手动创建。
- **交易所短名**：QS/QD/QZ/CZ/QG ↔ SHFE/DCE/CZCE/CFFEX/GZFE（`ExchangeMap`）。

## 5. 注意事项

- 页大小 500、分钟级无秒精度：与 pytdx 现网行为一致。
- 扩展市场不提供基本面数据。
- `SimilarKlines` 依赖 zigzag 预热：KlineBuff 由 15s 定时器首次拉取并喂给指标后才有 pivots，
  冷启动首调返回 `ready:false` 属正常。
- 服务默认监听 `0.0.0.0` 且无鉴权，仅限可信网络部署。
