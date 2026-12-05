from quant.similar.featuring import FEATURING_CLASS
from quant.similar.searching import SEARCHING_CLASS 
from quant.server.kline_engine import KlineEngine
from quant.server.indicator_engine import IndicatorEngine

from datetime import datetime
import polars as pl
import time

from quant.common.util_date import DatetimeF
from quant.server.kline_buff import bars_to_hq_data
from quant.similar.vector_engine import VectorEngine




class SimilarKlinesEngine:
    def __init__(self, name ='default'):
        self.name = name
        # config = get_vector_config(name)
        self.vector_engine = VectorEngine(name)
        feature_set = self.vector_engine.config['featuring']['feature_set']
        if feature_set not in FEATURING_CLASS:
            return None

        self.featuring = FEATURING_CLASS[feature_set](self.vector_engine)
        self.searching = SEARCHING_CLASS[feature_set](self.vector_engine, featuring=self.featuring)
        # self.featuring.verbose = True
        self.searching.verbose = True
        self.feature_raw = None

    def query(self, symbol_ex, unit, start_datetime=0, end_datetime=0, mode='fixed'):
        last_datetime = end_datetime
        if mode != 'manual':   #  auto update to latest K bar if not backtest manuallyy
            end_datetime = 0

        loaded = self.load_data(symbol_ex, unit, start_datetime, end_datetime, last_datetime)
        if loaded is None:
            return {
                'code': -1,
                'message': f'找不到要查询的K线数据 {symbol_ex} {unit}'
            }
        if loaded is False:
            return{
                'code': 1,
                'ready': False,
                'message': '原始数据还没有更新或准备好'
            }
        
        data = self.feature_raw.clone()  # 避免多线程polars死锁
        
        if start_datetime == 0:  # if start not provided, search window_size to end only. no extend
            start_datetime = data[-self.featuring.config['window_size'], 'datetimef']
        if end_datetime == 0:
            end_datetime = data[-1, 'datetimef']

        time_profile_start = time.time()
        df =  self.searching.search(symbol_ex, unit, data)
        if type(df) == str:
            return {
                'code': -1,
                'message': df
            }
        total = len(df)
        df = df.filter(pl.col('wlr') > self.searching.config['wlr_limit'])
        long = df.filter(pl.col('direction') > 0)
        short = df.filter(pl.col('direction') < 0)
        query_result=  {
            'code': 0,
            'message': '',
            'ready': True,
            'symbol': symbol_ex,
            'unit': unit,
            'datetime': self.searching.feature_raw[-1, 'datetimef'],
            'count': total,
            'window': len(self.searching.feature_raw),
            'Long': {
                'winRate': len(long) / total,
                'avgWin': long['win'].mean(),
                'avgLoss': long['loss'].mean(),
                'avgWlr': long['wlr'].mean(),
                'avgCorr': long['corr'].mean(),
                'cards': [],
            } if len(long) > 0 else {
                'avgWin': 0,
                'avgLoss': 0,
                'avgWlr': 0,
                'avgCorr': 0
            },
            'Short': {
                'winRate': len(short) / total,
                'avgWin': short['win'].mean(),
                'avgLoss': short['loss'].mean(),
                'avgWlr': short['wlr'].mean(),
                'avgCorr': short['corr'].mean(),
                'cards': [],
            } if len(short) > 0 else {
                'avgWin': 0,
                'avgLoss': 0,
                'avgWlr': 0,
                'avgCorr': 0
            },
        }
        for category in ['corrTop1', 'corrTop2', 'corrTop3', 'winMax', 'winMin', 'lossMax', 'lossMin', 'wlrMax', 'wlrMin']:
            if len(long) > 0:
                query_result['Long']['cards'].append(self.populate_card_data(category, long))
            if len(short) > 0:
                query_result['Short']['cards'].append(self.populate_card_data(category, short))

        # for highlight
        query_result['highlight'] = self.populate_highlight(symbol_ex, unit, start_datetime, end_datetime)
        query_result['time_cost'] = int(time.time() - time_profile_start)
        return query_result
    
    def populate_highlight(self, symbol_ex, unit, start_datetime, end_datetime):
        klineEngine = KlineEngine()
        online = True
        buff =  klineEngine.get_buff(symbol_ex, unit, online)
        data = buff.kline_df
        d = data.filter([pl.col('datetimef') >= start_datetime, pl.col('datetimef') <= end_datetime])
        return {
            'start': d[0, 'datetimef'],
            'end': d[-1, 'datetimef'],
            'low': d['low'].min(),
            'high': d['high'].max(),
            }

    def populate_card_data(self, category, result):
        
        if category == 'corrTop1':
            d = result.sort(by='corr', descending=True)[0]
        elif category == 'corrTop2':
            d = result.sort(by='corr', descending=True)[1]
        elif category == 'corrTop3':
            d = result.sort(by='corr', descending=True)[2]
        elif category == 'winMax':
            d = result.sort(by='win', descending=True)[0]
        elif category == 'winMin':
            d = result.sort(by='win', descending=False)[0]
        elif category == 'lossMax':
            d = result.sort(by='loss', descending=True)[0]
        elif category == 'lossMin':
            d = result.sort(by='loss', descending=False)[0]
        elif category == 'wlrMax':
            d = result.sort(by='wlr', descending=True)[0]
        elif category == 'wlrMin':
            d = result.sort(by='wlr', descending=False)[0]

        return {
            'info':{
                'symbol': d[0, 'symbol_ex'],
                'unit': d[0, 'unit'],
                'category' : category,
                'start_date':d[0, 'start'],
                'end_date':d[0, 'end'],
                'win':d[0, 'win'],
                'loss':d[0, 'loss'],
                'wlr':d[0, 'wlr'],
                'corr':d[0, 'corr'],
                'low':d[0, 'low'],
                'high':d[0, 'high'],
            },
            'klines': bars_to_hq_data(d[0, 'data'])
        }

    # # wait until new data arrive
    # def load_data_online(self, symbol_ex, unit, datetimef, wait=True):
    #     seconds = interval_timedelta(unit).total_seconds()
    #     start = time.time()
    #     while True:
    #         data = self._load_data_online(symbol_ex, unit)
    #         if not wait:
    #             return data
    #         if data is not None:
    #             if data[-1, 'datetimef'] > datetimef:
    #                 return data
    #         if time.time() - start > seconds:
    #             break
    #         time.sleep(min(seconds/10, 30))
    #     return data

    def load_data(self, symbol_ex, unit, start, end, last):
        feature_set = self.vector_engine.config['featuring']['feature_set']
        if feature_set == 'ohlc':
            raw = self.load_data_kline(symbol_ex, unit, last)
        elif feature_set == 'zigzag':
            raw = self.load_data_zigzag(symbol_ex, unit, last)
        else:
            return None
        if raw is None:
            return None
        if raw is False:
            return False
        if end == 0:
            end = raw[-1, 'datetimef']
        rawdf = raw.filter(pl.col('datetimef') >= start, pl.col('datetimef') <= end)
        if start == 0: 
            rawdf = rawdf.tail(self.featuring.config['window_size'])
        if len(rawdf) < self.featuring.config['window_size']:  # allign end for window size
            rawdf = raw.filter(pl.col('datetimef') <= end).tail(self.featuring.config['window_size'])
        if len(rawdf) >= self.featuring.config['window_size']:
            self.feature_raw = rawdf
            return True
        else:
            self.feature_raw = None
            return False

    def load_data_kline(self, symbol_ex, unit, datetimef):
        current_datetimef = DatetimeF(datetime.now()).to_float()
        klineEngine = KlineEngine()
        online = True
        buff =  klineEngine.get_buff(symbol_ex, unit, online)
        df = buff.kline_df
        if df is None:
            return False
        # remove unifinished klines
        if df[-1, 'datetimef'] > current_datetimef:
            df = df.filter(pl.col('datetimef') < current_datetimef)
        if df[-1, 'datetimef'] <= datetimef:
            return False
        raw = self.featuring.build_raw(df)
        return raw

    def load_data_zigzag(self, symbol_ex, unit, datetimef):
        indicatorEngine = IndicatorEngine()
        online = True
        buff =  indicatorEngine.get_buff(symbol_ex, unit, online)
        pivots = buff.get_df('ZigZag')
        if len(pivots) == 0:
            return False
        if pivots[-1, 'datetimef'] <= datetimef:
            return False
        raw = self.featuring.build_raw_from_pivots(pivots)
        return raw
