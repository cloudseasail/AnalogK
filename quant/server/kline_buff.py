import polars as pl
from datetime import timedelta
from quant.common.util_date import datetime_now
from quant.futures.future_bar_generator import load_data_with_generation
from quant.parquetdb.utils import DatetimeF
from quant.futures import FutureDb
from .kline_vp import hq_kline_add_vp,load_vp_bars
from data import get_storage_path
from quant.provider import get_provider

DATABASE= FutureDb(get_storage_path())

OF_NONE = 0
OF_VP = 1
OF_DELTA = 2

class KlineBuff:
    TIMEOUT_SECONDS = 60*60
    def __init__(self, symbol_ex, unit, online):
        self.symbol_ex = symbol_ex
        self.symbol, self.exchange = symbol_ex.split('.')
        self.unit = unit
        self.online = online
        self.kline_df = None
        self.vp_bars = None
        self.kline_data = None
        # self.kline_vp_data = None
        self.query_dt_range = None
        self.valid_dt_range = (0,0)
        self.last_query_datetime = datetime_now()
        self.last_update_datetime = None
        self.timeout_seconds = self.TIMEOUT_SECONDS
        self.clients = []
        self.DataFeed = None
        self._alive = True
    
    def register_client(self, client):
        self.clients.append(client)
    def deregister_client(self, client):
        self.clients.remove(client)

    def update(self):
        if self.online:
            updated = self._query_online(start=None, end=None, vp=OF_NONE, count=None)
            if updated:
                for client in self.clients:
                    client.on_kline_update()

    def is_kline_ready(self, datetimef):
        if self.kline_df is None:
            return False
        if self.valid_dt_range is not None:
            # print(f"online {self.online}, is_kline_ready, datetimef: {datetimef}, valid_dt_range: {self.valid_dt_range}")
            return self.valid_dt_range[1] >= datetimef
        return False

    def try_expire(self):
        if len(self.clients) == 0:
            if self.is_timeout():
                if self.online:
                    if self.DataFeed is not None:
                        self.DataFeed.deregister(self)
                self._alive = False
                return True
        return False
    def query(self, start, end, vp=OF_NONE, count=None):
        if self.online == False:
            data = self.query_offline(start, end, vp, count)
        else:
            data = self.query_online(start, end, vp, count)
        self.last_query_datetime = datetime_now()
        return data
    
    def query_offline(self, start, end, vp, count):
        use_cache = False
        if self.query_dt_range is not None:
            if start >= self.query_dt_range[0]:
                if (end <= self.query_dt_range[1]) or (self.online==True):  # online latest data from datafeed, not update here
                    use_cache = True

        if use_cache:
            data = self.kline_data
        else:
            data = self.update_bars(start, end, count)
            self.vp_bars = None

        if vp:
            if self.vp_bars is None:
                self.vp_bars = load_vp_bars(self.symbol_ex, self.unit, start, end)
            if vp == OF_DELTA:
                self.vp_bars.calc_delta_recur_all()

            data = hq_kline_add_vp(data, self.vp_bars)
            self.kline_data = data

        self.update_dt_range(start, end)
        return self.kline_data

    def query_online(self, start, end, vp, count):
        if self.kline_df is None:
            self._query_online(start, end, vp, count)
        return bars_to_hq_data(self.kline_df)

    def _query_online(self, start, end, vp, count=None):
        updated = False
        provider = get_provider(self.symbol_ex)
        data = provider.klines(self.symbol_ex, self.unit, start, end, count)
        if len(data) > 0:
            if self.kline_df is None:
                self.kline_df = data
            else:
                self.kline_df = self.kline_df.filter(pl.col('datetimef') < data[0, 'datetimef']).vstack(data)
            if self.kline_df[-1, 'datetimef'] > self.valid_dt_range[1]:
                updated = True
            self.valid_dt_range = (self.kline_df[0, 'datetimef'], self.kline_df[-1, 'datetimef'])
            self.last_update_datetime = DatetimeF(datetime_now()).to_float()
        return updated

    def is_timeout(self):
        return (datetime_now() - self.last_query_datetime).total_seconds() > self.timeout_seconds
    def update_dt_range(self, start, end):
        if self.query_dt_range is None:
            self.query_dt_range = (start, end)
        else:
            self.query_dt_range = (min(self.query_dt_range[0], start), max(self.query_dt_range[1], end))
    def update_bars(self, start, end, count=None):
        if self.online == False:
            if (self.query_dt_range is None) or (len(self.kline_df) == 0):
                kline_df  = load_data_with_generation(self.symbol, self.exchange, self.unit, start, end, database=DATABASE)
                print("update_bars", self.symbol, self.exchange, self.unit, start, end, count, len(kline_df))
                if count:
                    kline_df = kline_df[-count:]
                kline_data = bars_to_hq_data(kline_df)
                self.kline_df = kline_df
                self.kline_data = kline_data

            else:
                if (start < self.query_dt_range[0]):
                    kline_df  = load_data_with_generation(self.symbol, self.exchange, self.unit, start, DatetimeF(self.kline_df[0, 'datetimef']).to_datetime()-timedelta(seconds=1), database=DATABASE)
                    if len(kline_df) > 0:
                        self.kline_df = kline_df.vstack(self.kline_df)
                        self.kline_data = bars_to_hq_data(kline_df) + self.kline_data
                if (end > self.query_dt_range[1]):
                    kline_df  = load_data_with_generation(self.symbol, self.exchange, self.unit, DatetimeF(self.kline_df[-1, 'datetimef']).to_datetime()+timedelta(seconds=1), end, database=DATABASE)
                    if len(kline_df) > 0:
                        pclose = self.kline_df[-1, 'close']
                        self.kline_df = self.kline_df.vstack(kline_df)
                        self.kline_data = self.kline_data + bars_to_hq_data(kline_df, pclose=pclose)
            if len(self.kline_df) > 0:
                self.valid_dt_range = (self.kline_df[0, 'datetimef'], self.kline_df[-1, 'datetimef'])
            else:
                print("update_bars no data", self.symbol, self.exchange, self.unit, start, end, count)
        else:
            pass
            # TODO: online data,  donot update right side which is for datafeed
        return self.kline_data

def bars_to_hq_data(bars:pl.DataFrame, pclose:float=None):
    data = []
    if bars is None:
        return data
    if len(bars) > 1:
        bars = bars.with_columns([
            (pl.col('datetimef')/DatetimeF.DATE_MULTIPLIER).cast(pl.Int64).alias('date'),
            (pl.col('datetimef')%DatetimeF.DATE_MULTIPLIER).cast(pl.Int64).alias('time'),
            pl.col('close').shift(1).alias('pclose')
        ]).select(['date', 'pclose', 'open', 'high', 'low', 'close', 'volume', 'turnover', 'time'])
        bars[0, 'pclose'] = pclose if pclose is not None else bars[0, 'open']
        data = bars.to_numpy().tolist()
    elif len(bars) == 1:
        bars = bars.with_columns([
            (pl.col('datetimef')/DatetimeF.DATE_MULTIPLIER).cast(pl.Int64).alias('date'),
            (pl.col('datetimef')%DatetimeF.DATE_MULTIPLIER).cast(pl.Int64).alias('time'),
            pl.lit(pclose if pclose is not None else bars[0, 'open']).alias('pclose')
        ]).select(['date', 'pclose', 'open', 'high', 'low', 'close', 'volume', 'turnover', 'time'])
        data = bars.to_numpy().tolist()
    return data