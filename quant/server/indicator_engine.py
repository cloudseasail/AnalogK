from quant.server.cache import ThreadEngine,singleton
from threading import Lock
from quant.server.indicators import create_indicator

class IndicatorEvent:
    type = 'INDICATOR_EVENT'
    def __init__(self, data):
        self.data = data

@singleton
class IndicatorEngine(ThreadEngine):
    def __init__(self):
        super().__init__(start=True)
        self.indicator_buffs = {}
        self.last_key = ''
        self.lock = Lock()
        # self.register(IndicatorEvent.type, self.update)

    def get_buff(self, symbol_ex, unit, online):
        key = f"{symbol_ex}.{unit}.{'ONLINE' if online else 'OFFLINE'}"
        self.last_key = key
        with self.lock:
            if key not in self.indicator_buffs:
                self.indicator_buffs[key] = IndicatorBuff(symbol_ex, unit, online)
            self.clean_buff()  
        return self.indicator_buffs[key]
    def clean_buff(self):
        keys_to_delete = [
            key for key, buff in self.indicator_buffs.items()
            if key != self.last_key and buff.try_expire()
        ]
        for key in keys_to_delete:
            del self.indicator_buffs[key]
    def update(self, event):
        pass

from quant.server.kline_engine import KlineEngine
from quant.common.util_date import datetime_now

class IndicatorBuff:
    def __init__(self, symbol_ex, unit, online):
        self.symbol_ex = symbol_ex
        self.symbol, self.exchange = symbol_ex.split('.')
        self.unit = unit
        self.online = online
        self.indicators = {}
        # self.indicators_data = {}
        self.kline_buff = KlineEngine().get_buff(symbol_ex, unit, online)
        self.kline_buff.register_client(self)

        self.clients = []
        self.timeout_seconds = 60*60 # 1 hour

    def try_expire(self):
        if len(self.clients) == 0:
            if self.is_timeout():
                if self.online:
                    self.kline_buff.deregister_client(self)
                    self.kline_buff = None
                self._alive = False
                return True
        return False
    def is_timeout(self):
        return (datetime_now() - self.last_query_datetime).total_seconds() > self.timeout_seconds

    def _get_indicator(self, name):
        if name not in self.indicators:
            self.indicators[name] = create_indicator(name)
        return self.indicators[name]

    def on_kline_update(self):
        kline_df = self.kline_buff.kline_df.clone()
        for indicator in self.indicators.values():
            indicator.update(kline_df[:-1])
    
    def query(self, name, datetimef):
        self.last_query_datetime = datetime_now()
        indicator = self._get_indicator(name)
        if self.kline_buff.is_kline_ready(datetimef):
            kline_df = self.kline_buff.kline_df
            print(f"Query {name} {datetimef}, kline_df {kline_df[-1, 'datetimef']} , len {len(kline_df)}")
            data = indicator.build(kline_df)
            isready = True
        else:
            data = []
            isready = False
            
        return {
            'code': 0,
            'indicator': name,
            'ready': isready,
            'count':len(data),
            'data': data,
            'symbol': self.symbol_ex,
        }

    def get_df(self, name):
        indicator = self._get_indicator(name)
        return indicator.build_df(self.kline_buff.kline_df)
