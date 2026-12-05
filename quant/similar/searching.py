import numpy as np
import polars as pl
from quant.common.util_date import DatetimeF

from .vector_engine import VectorEngine
from .featuring import Featuring, load_klines
from quant.common.utils import symbol_split_re, vt_symbol_split



def pearsonr(x, y):
    return np.corrcoef(x, y)[0, 1]
def pearsonr_fast(x, y):
    """
    优化的皮尔逊相关系数计算
    比np.corrcoef快2-3倍，因为避免了完整的协方差矩阵计算
    """
    n = len(x)
    if n == 0:
        return 0.0
    mean_x = np.mean(x)
    mean_y = np.mean(y)
    diff_x = x - mean_x
    diff_y = y - mean_y
    
    # 相关系数分子和分母
    numerator = np.sum(diff_x * diff_y)
    denominator = np.sqrt(np.sum(diff_x**2) * np.sum(diff_y**2))
    if denominator == 0:
        return 0.0
    
    return numerator / denominator

class Searching():
    def __init__(self, vector_engine: VectorEngine, featuring: Featuring = None):
        self.vector_engine = vector_engine
        self.config = vector_engine.config['searching']
        self.featuring = featuring
        self.verbose = False
    
    def log(self, msg):
        if self.verbose:
            print(msg)

    # start, end should not be 0,  must have valid value here
    # if end-start > window_size, it will extend tracking to end
    def search(self, symbol_ex:str, unit:str, feature_raw:pl.DataFrame):
        self.feature_raw = feature_raw
        ext_window_size = len(self.feature_raw)
        if ext_window_size < self.featuring.config['window_size']:
            return f"[Error] Data length is too short for {symbol_ex}, Len of Raw data {ext_window_size} < {self.featuring.config['window_size']}"
        elif ext_window_size > self.featuring.config['window_size']:
            self._vector_ext = self.featuring.raw_to_vector(self.feature_raw, size=ext_window_size)
        self._vector = self.featuring.raw_to_vector(self.feature_raw)
 
        search_tables = self._search_table_names(symbol_ex, unit)
        if len(search_tables) == 0:
            return f"[Error] Data table not found for {symbol_ex} {unit}"
        
        topN = self.config['topN'] * ((len(self.feature_raw)/self.featuring.config['window_size']) + 0.1)
        if len(search_tables) > 1:
            topN = int(topN*1.5/len(search_tables))+1

        result = self.vector_engine.search(self._vector, int(topN), search_tables)

        if len(result) == 0:
            return f"[Error] No similar Klines found in database for {symbol_ex} {unit}"
        result = self.populate(result)
        result = [r for r in result if r is not None]

        if len(result) == 0:
            return f"[Error] No valid Klines entries in database for {symbol_ex} {unit}"
        df = pl.DataFrame(result).drop('vector')
        df = df.filter([pl.col('corr') > self.config['corr_limit'],
                        pl.col('direction') != 0]).sort(by='corr', descending=True)
        return df.head(self.config['topN'])

    def _search_table_names(self, symbol_ex, unit):
        table_names = self.vector_engine._db.table_names()
        (code, num, exchange) = vt_symbol_split(symbol_ex)
        cross_symbol = self.config['cross_symbol']
        cross_unit = self.config['cross_unit']
        if cross_symbol==True and cross_unit==True:
            return table_names

        search_names = []
        for name in table_names:
            (s, e, u) = name.split('_')
            (c, _) = symbol_split_re(s)
            if not cross_symbol and c != code:
                continue
            if not cross_unit and u != unit:
                continue
            search_names.append(name)
        return search_names

    def populate(self, result):
        symbol_cache = {}
        for entry in result:
            key = f"{entry['symbol_ex']}_{entry['unit']}"
            if key not in symbol_cache:
                symbol_cache[key] = {
                    'symbol_ex': entry['symbol_ex'], 'unit': entry['unit'],
                    'start_dates': [entry['start']], 'end_dates': [entry['end']]
                }
            else:
                symbol_cache[key]['start_dates'].append(entry['start'])
                symbol_cache[key]['end_dates'].append(entry['end'])
        
        ahead_size = self.featuring.get_ahead_size() 
        extend_size = int(len(self.feature_raw) - self.featuring.config['window_size'])
        search_size = self.config['search_size'] + extend_size
        for key, group in symbol_cache.items():
            group['start'] = DatetimeF(min(group['start_dates'])).to_datetime()
            group['end'] = DatetimeF(max(group['end_dates'])).to_datetime()
            group['klines'] = load_klines(group['symbol_ex'], group['unit'], group['start'], group['end'], ahead_size, search_size)
            if extend_size > 0:
                group['raw'] = self.featuring.build_raw(group['klines'])
            else:
                group['raw'] = None

        for entry in result:
            key = f"{entry['symbol_ex']}_{entry['unit']}"
            self.populate_one(entry, symbol_cache[key]['klines'], symbol_cache[key]['raw'])

        return result

    def populate_one(self, entry, klines:pl.DataFrame, raw:pl.DataFrame=None):
        ahead_size = self.featuring.get_ahead_size()
        window_size = self.featuring.config['window_size']
        extend_size = int(len(self.feature_raw) - window_size)
        search_size = self.config['search_size']

        startIdx = klines['datetimef'].search_sorted(DatetimeF(entry['start']).to_float())
        endIdx  = klines['datetimef'].search_sorted(DatetimeF(entry['end']).to_float())
        fdata = klines[endIdx+1: endIdx+1+search_size]
        if len(fdata) < search_size:
            return None
        wdata = klines[startIdx: endIdx+1]
        if len(wdata) < window_size:
            return None
        entry['end'] = wdata[-1, 'datetimef']
        entry['data'] = klines[startIdx-ahead_size: endIdx+search_size+1]

        P = wdata[-1, 'close']
        high, low = fdata['high'].max(), fdata['low'].min()

        long, short = (high-P)/P, (P-low)/P
        if long>0  and long > short:  # LONG
            entry['direction'] = 1
            entry['win'] = long
            entry['loss'] = short if short>0 else 0
        elif short>0  and short > long:  # SHORT
            entry['direction'] = -1
            entry['win'] = short
            entry['loss'] = long if long>0 else 0
        else:
            entry['direction'] = 0
            entry['win'] = 0
            entry['loss'] = 0
        entry['wlr'] = (entry['win'] / entry['loss']) if entry['loss']>0 else 100

        if extend_size  == 0:
            entry['corr'] = pearsonr_fast(entry['vector'], self._vector)
        else:
            raw = raw.filter([pl.col('datetimef') >= entry['start']])
            # 与查询侧 feature_raw 尾部对齐（entry 数据不足时跳过，避免向量长度不齐导致广播错误）
            raw = raw.tail(len(self.feature_raw))
            if len(raw) < len(self.feature_raw):
                return None
            vector_ext = self.featuring.raw_to_vector(raw, size=len(self.feature_raw))
            entry['corr'] = pearsonr_fast(vector_ext, self._vector_ext)

        
        # For highlight
        entry['low'] = wdata['low'].min()
        entry['high'] = wdata['high'].max()
        return entry

    #  min_size:  ahead_size + window_size
    def generate_feature_raw(self, symbol_ex, unit, start, end, data):
        if data is None:
            ahead_size = self.featuring.get_ahead_size() + self.featuring.config['window_size']
            data = load_klines(symbol_ex, unit, start, end, ahead_size=ahead_size, forcast_size=0)
        
        raw = self.featuring.build_raw(data)
        rawdf = raw.filter(pl.col('datetimef') >= start, pl.col('datetimef') <= end)
        if len(rawdf) < self.featuring.config['window_size']:  # allign end for window size
            rawdf = raw.filter(pl.col('datetimef') <= end).tail(self.featuring.config['window_size'])
        return rawdf
 
        # return  raw.drop('datetimef').to_numpy().flatten()


SearchingOhlc = SearchingZigzag = Searching
SEARCHING_CLASS = {
    'Ohlc': SearchingOhlc,
    'zigzag': SearchingZigzag,
}
