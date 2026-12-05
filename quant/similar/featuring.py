import polars as pl
import numpy as np
import types
from datetime import datetime, timedelta

from quant.common.util_date import DatetimeF
from quant.common.utils import vt_symbol_split
from quant.futures.future_bar_generator import load_data_with_generation
from quant.similar.vector_engine import VectorEngine

def load_klines(symbol_ex:str, unit:str, start:datetime|float, end:datetime|float, ahead_size:int=0, forcast_size:int=0):
    code, num, exchange = vt_symbol_split(symbol_ex)
    startF, endF = DatetimeF(start), DatetimeF(end)
    start_datetimef, end_datetimef = 0,0
    time_step = timedelta(days=1)
    data = load_data_with_generation(f"{code}{num}", exchange, unit, startF.to_datetime(), endF.to_datetime())
    if ahead_size > 0:
        _start = startF.to_datetime()
        for i in range(10):
            _end = _start
            _start = _start - time_step
            d = load_data_with_generation(f"{code}{num}", exchange, unit, _start, _end)
            if len(d) > 0:
                d = d.filter(pl.col('datetimef') < DatetimeF(_end).to_float())
                data = d.vstack(data)
            data_ahead = data.filter(pl.col('datetimef') < startF.to_float())
            if len(data_ahead) >= ahead_size:
                start_datetimef = data_ahead[-ahead_size, 'datetimef']
                break
    if forcast_size > 0:
        _end = endF.to_datetime()   
        for i in range(10):
            _start = _end
            _end = _end + time_step
            d = load_data_with_generation(f"{code}{num}", exchange, unit, _start, _end)
            if len(d) > 0:
                d = d.filter(pl.col('datetimef') > DatetimeF(_start).to_float())
                data = data.vstack(d)
            data_forcast = data.filter(pl.col('datetimef') > endF.to_float())
            if len(data_forcast) >= forcast_size:
                end_datetimef = data_forcast[forcast_size-1, 'datetimef']
                break
    if len(data) > 0:
        if start_datetimef == 0 :
            start_datetimef = data[0, 'datetimef']
        if end_datetimef == 0 :
            end_datetimef = data[-1, 'datetimef']
        data = data.filter(pl.col('datetimef') >= start_datetimef).filter(pl.col('datetimef') <= end_datetimef)
    return data

class Featuring:
    BatchSize = 1000
    features = []
    weights = []

    def __init__(self, vector_engine: VectorEngine):
        self.vector_engine = vector_engine
        self.config = vector_engine.config['featuring']
        self.verbose = False
        
    def log(self, msg):
        if self.verbose:
            print(msg)
    
    def build_raw(self, bars: pl.DataFrame):
        pass
    
    # 转成3维数组
    def build_3d(self, bars: pl.DataFrame, batch_size:int=0, meta=True):
        """
        构建3D数组
        - batch_size=0: 返回完整的3D numpy数组
        - batch_size>0: 返回generator，每次yield一个3D numpy数组批次
        """
        arr2 = bars.drop(['datetimef']).to_numpy()
        window_size = self.config['window_size']
        
        # 处理window_size大于数据长度的情况
        if len(arr2) < window_size:
            if self.verbose:
                print(f"[DEBUG] Not enough data: {len(arr2)} rows < window_size {window_size}")
            return np.empty((0, window_size, arr2.shape[1]), dtype='float32')
        
        # 计算3维数组的形状: (样本数, 窗口大小, 特征数)
        n_samples = len(arr2) - window_size + 1
        n_features = arr2.shape[1]
        
        if self.verbose:
            print(f"[DEBUG] Creating 3D array with shape: ({n_samples}, {window_size}, {n_features})")
        
        # 如果batch_size为0，直接构建并返回完整数组
        if batch_size == 0:
            return self._build_3d_array(arr2, window_size, n_samples, n_features, bars['datetimef'] if meta else None)
        
        # 如果batch_size>0，使用generator分批返回3D数组
        else:
            return self._build_3d_generator(arr2, window_size, n_samples, n_features, batch_size, bars['datetimef'] if meta else None)
    
    def _build_3d_array(self, arr2, window_size, n_samples, n_features, dt_series=None):
        """构建完整的3D数组"""
        arr3 = np.empty((n_samples, window_size, n_features), dtype='float32')
        meta = np.empty(n_samples, dtype=object)
        for i in range(n_samples):
            arr3[i] = arr2[i:i + window_size].astype('float32')
            if dt_series is not None:
                meta[i]= self.build_meta(arr2, dt_series, i, i+window_size-1)

        if len(meta) > 0 and meta[-1] is None:
            arr3 = arr3[:-1]
            meta = meta[:-1]

        return (arr3, meta)
    
    def _build_3d_generator(self, arr2, window_size, n_samples, n_features, batch_size, dt_series=None):
        """Generator：分批返回3D数组"""
        for start in range(0, n_samples, batch_size):
            end = min(start + batch_size, n_samples)
            batch_len = end - start
            
            # 创建当前批次的3D数组
            arr3_batch = np.empty((batch_len, window_size, n_features), dtype='float32')
            meta_batch = np.empty(batch_len, dtype=object)
            for i in range(batch_len):
                arr3_batch[i] = arr2[start + i:start + i + window_size].astype('float32')
                if dt_series is not None:
                    meta_batch[i]= self.build_meta(arr2, dt_series, start+i, start+i+window_size-1)
            
            if len(meta_batch) > 0 and meta_batch[-1] is None:
                arr3_batch = arr3_batch[:-1]
                meta_batch = meta_batch[:-1]
            if len(arr3_batch) == 0:
                continue
            yield (arr3_batch, meta_batch)

    def build_weights(self, bars: pl.DataFrame, weights:list):
        feature_exprs = []
        for i in range(len(self.features)):
            feature = self.features[i]
            feature_exprs.append((pl.col(feature) * weights[i]).alias(feature))
        bars = bars.with_columns(feature_exprs)
        return bars

    def zscore(self, bars: pl.DataFrame, rolling_window: int = 0):
        for col in bars.columns:
            if col not in self.features:
                continue
            if rolling_window > 0:
                mean_col = f"{col}_mean"
                bars = bars.with_columns(
                    pl.col(col).rolling_mean(window_size=rolling_window).alias(mean_col)
                )
                # 计算滚动标准差（默认 ddof=1，样本标准差）
                std_col = f"{col}_std"
                bars = bars.with_columns(
                    pl.col(col).rolling_std(window_size=rolling_window).alias(std_col)
                )
                # 计算 z-score
                bars = bars.with_columns(
                    ((pl.col(col) - pl.col(mean_col)) / pl.col(std_col)).alias(col)
                )
            else:
                bars = bars.with_columns(
                    ((pl.col(col) - bars[col].mean()) / bars[col].std()).alias(col))
        return bars

    def build_meta(self, arr2, dt_series, start, end):
        return {'start': dt_series[start], 'end': dt_series[end]}


    def add_vector(self, symbol_ex:str, unit:str, start:datetime, end:datetime):
        self.log(f"Adding vector for {symbol_ex} {unit} {start} {end}")
        ahead_size = self.get_ahead_size()
        data = load_klines(symbol_ex, unit, start, end, ahead_size=ahead_size)
        if len(data) <  (self.config['window_size'] + ahead_size):
            msg = f"[Error] Data length is too short for {symbol_ex}, {len(data)} <= {self.config['window_size']} + {ahead_size}"
            self.log(msg)
            return msg
        
        raw = self.build_raw(data)
        batch_size = self.BatchSize if len(raw)>self.BatchSize else 0
        d3 = self.build_3d(raw, batch_size)

        tbl = self.vector_engine.create_tbl(self.vector_engine.gen_table_name(symbol_ex, unit), self.get_schema())
        if isinstance(d3, types.GeneratorType):
            for batch in d3:
                self.vector_engine._add_vector_tbl(batch, symbol_ex, unit, tbl)
                self.log(f"Added {len(batch[0])} vectors for {symbol_ex} {unit} {batch[1][0]['start']} {batch[1][-1]['end']}")
        else:
            self.vector_engine._add_vector_tbl(d3, symbol_ex, unit, tbl)
            self.log(f"Added {len(d3[0])} vectors for {symbol_ex} {unit} {d3[1][0]['start']} {d3[1][-1]['end']}")
        return "Success"

    def raw_to_vector(self, raw, size=0):
        if size == 0:
            size = self.config['window_size']
        return raw.drop('datetimef').head(size).to_numpy().flatten()

    def get_ahead_size(self):
        return 0
    def get_schema(self):
        import pyarrow as pa
        vector_size = len(self.features) * self.config['window_size']
        return pa.schema(
            [
                pa.field("start", pa.float64()),
                pa.field("end", pa.float64()),
                pa.field("unit", pa.string()),
                pa.field("symbol_ex", pa.string()),
                pa.field("vector", pa.list_(pa.float32(), vector_size)),
            ]
        )


class FeaturingOhlc(Featuring):
    features = ['open', 'high', 'low', 'close', 'volume', 'MA20']
    weights = [90, 90, 90, 100, 50, 70]
    def __init__(self, vector_engine: VectorEngine):
        super().__init__(vector_engine)
        if 'close' in self.config['features']:
            self.features = self.config['features']
            self.weights = self.config['weights']
        else:
            self.vector_engine.config['featuring']['features'] = self.features
            self.vector_engine.config['featuring']['weights'] = self.weights
            self.vector_engine.save_config()

    def build_raw(self, bars: pl.DataFrame):
        if self.verbose:
            print(f"[DEBUG] Starting build with {len(bars)} rows, from {bars[0, 'datetimef']} to {bars[-1, 'datetimef']}")
        
        # Handle zero volume to 1,  to avoid division by zero
        bars = bars.with_columns(
            pl.when(pl.col("volume") <= 0)
              .then(1)
              .otherwise(pl.col("volume"))
              .alias("volume")
        )

        features = self.features

        # 收集所有需要添加的特征表达式
        feature_exprs = []
        for feature in features:
            if feature in ['close', 'open', 'high', 'low']:
                feature_exprs.append((pl.col(feature).pct_change()).alias(feature))
            if feature in [ 'volume']:
                feature_exprs.append((pl.col(feature).pct_change()).alias(feature))
            if feature.startswith('MA'):
                window = int(feature[2:])
                ma_expr = ((pl.col('close').ta.ma(window)).pct_change()).alias(feature)
                feature_exprs.append(ma_expr)
        
        if feature_exprs:
            bars = bars.with_columns(feature_exprs)

        bars = bars[features + ['datetimef']]
        bars = bars.drop_nans().drop_nulls()
        bars = self.zscore(bars, 0)   # Z-score normalization avoid samll/big values especially from volume
        if 'volume' in features:
            bars = bars.with_columns(
                pl.col('volume').clip(-3, 8).alias('volume'),
            )

        bars = self.build_weights(bars, self.weights)
        return bars

    def get_ahead_size(self):
        ahead_size = 0
        for feature in self.features:
            if feature.startswith('MA'):
                ahead_size = max(ahead_size, int(feature[2:]))
        return ahead_size+1  # pct_change


class FeaturingZigzag(Featuring):
    features = ['pct', 'count']
    weights = [100, 60]
    def __init__(self, vector_engine: VectorEngine):
        super().__init__(vector_engine)
        if 'zigzag' in self.config['features']:
            self.features = self.config['features']
            self.weights = self.config['weights']
        else:
            self.vector_engine.config['featuring']['features'] = self.features
            self.vector_engine.config['featuring']['weights'] = self.weights
            self.vector_engine.save_config()

    def build_zigzag(self, bars: pl.DataFrame):
        from quant.rawk.zigzagv2 import ZigZag
        zigzag = ZigZag()
        return zigzag.update_bars(bars)

    def build_raw(self, bars: pl.DataFrame):
        pivots = self.build_zigzag(bars)
        if len(pivots) == 0:
            return None
        return self.build_raw_from_pivots(pivots)
    
    def build_raw_from_pivots(self, pivots: pl.DataFrame):

        pivots = pivots[self.features + ['datetimef']]
        pivots = pivots.drop_nans().drop_nulls()
        pivots = self.zscore(pivots, 0)
        pivots = self.build_weights(pivots, self.weights)
        return pivots
        
    def get_ahead_size(self):
        return 50
    # def get_schema(self):
    #     import pyarrow as pa
    #     schema = super().get_schema()
    #     return pa.schema(list(schema) + [
    #         pa.field("next_pivot", pa.int32()),
    #         pa.field("next_count", pa.int32()),
    #     ])
    # def build_meta(self, arr2, dt_series, start, end):
    #     return {'start': dt_series[start], 'end': dt_series[end],
    #             'next_pivot': arr2[end+1, 0] if end+1 < len(arr2) else None,
    #             'next_count': arr2[end+1, 1] if end+1 < len(arr2) else None,
    #     }

FEATURING_CLASS = {
    'Ohlc': FeaturingOhlc,
    'zigzag': FeaturingZigzag,
}