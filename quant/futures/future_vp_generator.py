import polars as pl
from datetime import datetime

from quant.futures.futuredb import FutureDb
from quant.futures.future_bar_generator import bar_generation_seconds
from quant.parquetdb.utils import interval_deltaseconds
from data import get_storage_path

def tick_agg_func_v2(ticks_inbar, end):
    # 计算每个价格的bid和ask成交量
    vps = ticks_inbar.group_by("price").agg([
        pl.lit(end).alias("datetimef"),
        pl.col("volume_change").filter(pl.col("direction") > 0).sum().cast(pl.Float64).alias("bid"),     
        pl.col("volume_change").filter(pl.col("direction") < 0).sum().cast(pl.Float64).alias("ask"),
        pl.col("datetimef").max().alias("last_datetime")
    ])
    
    # 计算delta_cum：对于每个价格，计算截至其最后交易时间的累计delta
    # 1. 先计算所有tick的delta（根据direction计算）
    ticks_with_delta = ticks_inbar.with_columns(
        pl.when(pl.col("direction") > 0)
          .then(pl.col("volume_change"))
          .when(pl.col("direction") < 0)
          .then(-pl.col("volume_change"))
          .otherwise(0)
          .alias("delta")
    )
    # 2. 计算每个时间点的累计delta
    ticks_with_cumdelta = ticks_with_delta.sort(by="datetimef").with_columns(
        pl.col("delta").cum_sum().alias("cumulative_delta")
    )
    # 3. 为每个价格找到其最后交易时间的累计delta
    def get_cumulative_delta(last_datetime):
        return ticks_with_cumdelta.filter(pl.col("datetimef") <= last_datetime)[-1, 'cumulative_delta']
    # 4. 应用到每个价格
    vps = vps.with_columns(
        pl.col("last_datetime").map_elements(get_cumulative_delta, return_dtype=pl.Float64).alias("delta_cum")
    )
    vps = vps.select(['datetimef', 'price', 'bid', 'ask', 'delta_cum']).sort(by='price', descending=False)
    return vps
def vp_generation_seconds(ticks, seconds, symbol, agg_func=tick_agg_func_v2):
    return bar_generation_seconds(ticks, seconds, symbol, agg_func=agg_func)


def load_vps_with_generation(symbol:str, exchange:str, interval:str, start:datetime=None, end:datetime=None, database=None):
    database = database if database is not None else FutureDb(get_storage_path())
    vps = pl.DataFrame()
    vps = database.load_vp_data(symbol, exchange, interval, start, end)

    if len(vps) == 0:
        seconds = interval_deltaseconds(interval)
        if seconds <= 60:
            ticks = database.load_vp_data(symbol, exchange, 'tick', start, end)
            print(f'load_vps_with_generation {symbol} {exchange} {interval} {start} {end} {seconds} {len(ticks)}')
            if len(ticks) > 0:
                vps = vp_generation_seconds(ticks, seconds, symbol)
        else: 
            mins_window = int(interval_deltaseconds(interval)/60)
            # 注意：跨周期 VP 再采样（vp_generation_mins/hours/days）尚未实现，
            # 此处直接返回更细粒度的已有 VP 数据（1m/1h），不做窗口聚合。
            if mins_window < 60:
                vps = database.load_vp_data(symbol, exchange, '1m', start, end)
            elif mins_window < 60*24:
                vps = database.load_vp_data(symbol, exchange, '1h', start, end)
                if len(vps) == 0:
                    vps = database.load_vp_data(symbol, exchange, '1m', start, end)
            else:
                vps = database.load_vp_data(symbol, exchange, '1h', start, end)
                if len(vps) == 0:
                    vps = database.load_vp_data(symbol, exchange, '1m', start, end)
    return vps