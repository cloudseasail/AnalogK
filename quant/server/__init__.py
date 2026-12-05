from quant.server.kline_engine import KlineEngine
from quant.server.indicator_engine import IndicatorEngine
from quant.server.similar_klines import SimilarKlinesEngine

def query_kline_data(symbol_ex, unit, start=None, end=None, vp=False, online=False, count=None):
    klineEngine = KlineEngine()
    return klineEngine.get_buff(symbol_ex, unit, online).query(start, end, vp, count)

def query_indicator_data(symbol_ex, unit, online, indicator, datetimef=0):
    indicatorEngine = IndicatorEngine()
    return indicatorEngine.get_buff(symbol_ex, unit, online).query(indicator, datetimef)


def query_similar_klines(symbol_ex, unit, start_datetime, end_datetime, mode, database):
    engine = SimilarKlinesEngine(database)
    return engine.query(symbol_ex, unit, start_datetime, end_datetime, mode)


from quant.server.vector_db import *
