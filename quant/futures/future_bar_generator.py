


import polars as pl
from datetime import timedelta
from .utils import future_symbol_split, future_code_from_symbol
from quant.parquetdb.utils import DatetimeF, interval_deltaseconds
from .future_facts import get_future_trading_time, is_in_trading_time
from data import get_storage_path



#############################  Entry:  Bar Generation self-adaptive ####################
from .futuredb import FutureDb
def load_data_with_generation(symbol, exchange, interval, start, end, database=None):
    database = database if database is not None else FutureDb(get_storage_path())
    bars = pl.DataFrame()
    if interval == 'tick':
        ticks = database.load_tick_data(symbol, exchange, start, end)
        return ticks
    else:
        bars = database.load_bar_data(symbol, exchange, interval, start, end)

    if len(bars) == 0:
        seconds = interval_deltaseconds(interval)
        if seconds <= 60:
            ticks = database.load_tick_data(symbol, exchange, start, end)
            if len(ticks) > 0:
                bars = bar_generation_seconds(ticks, seconds, symbol)
        else: 
            mins_window = int(interval_deltaseconds(interval)/60)
            if mins_window < 60:
                bars = database.load_bar_data(symbol, exchange, '1m', start, end)
                bars = bar_generation_mins(bars, mins_window)
            elif mins_window < 60*24:
                bars = database.load_bar_data(symbol, exchange, '1h', start, end)
                if len(bars) == 0:
                    bars = database.load_bar_data(symbol, exchange, '1m', start, end)
                bars = bar_generation_hours(bars, window = round(mins_window/60), code=future_symbol_split(symbol)[0])
            else:
                bars = database.load_bar_data(symbol, exchange, '1h', start, end)
                if len(bars) == 0:
                    bars = database.load_bar_data(symbol, exchange, '1m', start, end)
                bars = bar_generation_days(bars, window = round(mins_window/1440), code=future_symbol_split(symbol)[0])
    return bars


#####################  xs seconds bar generation from ticks ####################
def tick_agg_func(ticks_inbar, end):
    s = {
            'datetimef': end,
            'high': ticks_inbar['current'].max(),
            'open': ticks_inbar[0, 'current'],
            'low': ticks_inbar['current'].min(),
            'close': ticks_inbar[-1, 'current'],
            'volume': ticks_inbar['volume_change'].sum(),
            'turnover': float(0.0),
            'position': ticks_inbar[-1, 'position'],
        }
    return s
def tick_add_vol_change(ticks):
    if 'volume_change' not in ticks.columns:
        ticks = ticks.with_columns((pl.col('volume')-pl.col('volume').shift(1)).alias('volume_change'))
        ticks[0, 'volume_change'] = ticks[0, 'volume']
        ticks = ticks.with_columns(pl.when(pl.col('volume_change')<0).then(pl.col('volume')).otherwise(pl.col('volume_change')).alias('volume_change'))
    return ticks
def trading_valid_time(symbol):
    code=future_code_from_symbol(symbol)
    time_valid = get_future_trading_time(code)
    time_valid_start = []
    time_valid_end = []
    for (t1,t2) in time_valid:
        time_valid_start.append(t1)
        if t2 < 90000:
            time_valid_end.append(0)  # cross 0 clock, make 0 clock as end as well
        time_valid_end.append(t2)
    return time_valid, time_valid_start, time_valid_end

def bar_generation_seconds(ticks, seconds, symbol, agg_func=tick_agg_func):
    ticks = tick_add_vol_change(ticks)
    time_valid, time_valid_start, time_valid_end = trading_valid_time(symbol)
    bars = pl.DataFrame()
    bar_end = ticks[0, 'datetimef'] -1
    while True:
        bar_start = None
        bar_start_query = ticks.filter(pl.col('datetimef')>bar_end)
        if(len(bar_start_query)==0):
            break
        bar_start_query = bar_start_query[0, 'datetimef']
        if not is_in_trading_time(bar_start_query, time_valid):
            bar_end = bar_start_query
            continue
        bar_start = bar_start if bar_start is not None else bar_start_query
        seconds_round = DatetimeF(bar_start).to_datetime().second
        seconds_round = int(seconds_round/seconds) * seconds
        bar_start = int(bar_start/100)*100 + seconds_round
        bar_end = DatetimeF(bar_start).plus(timedelta(seconds=seconds)).to_float()
        
        if int(DatetimeF(bar_end).time()) in time_valid_end: 
            ticks_inbar = ticks.filter((pl.col('datetimef')>=bar_start_query) & (pl.col('datetimef')<=bar_end))
        else:
            ticks_inbar = ticks.filter((pl.col('datetimef')>=bar_start_query) & (pl.col('datetimef')< bar_end))
            bar_end = bar_end - 0.001 # to use in next loop which is next bar
        if len(ticks_inbar) ==0 :
            print(f"Error: ticks_inbar is empty, {bar_start_query}-{bar_end}")
            continue
        bars = bars.vstack(pl.DataFrame(agg_func(ticks_inbar, bar_end)))

    return bars

#####################  xm Minutes bar generation from mins bars ####################

def datetimef_align_mins(datetimef, window):
    dt = DatetimeF(datetimef).to_datetime()
    minute = dt.minute
    aligned_min = ((minute + window-1) // window) * window
    delta_min = aligned_min - minute
    aligned_dt = dt.replace(second=0, microsecond=0) + timedelta(minutes=delta_min)
    return DatetimeF(aligned_dt).to_float()

def bar_generation_mins(bars:pl.DataFrame, window):
    align_map = lambda x: datetimef_align_mins(x, window)
    return bar_generation_with_aligned_datetime(bars, align_map)

def bar_generation_with_aligned_datetime(bars:pl.DataFrame, align_func):
    bars = bars.with_columns(pl.col('datetimef').map_elements(align_func, return_dtype=pl.Float64).alias('datetimef'))
    bars = bars.group_by('datetimef').agg([
        pl.col('high').max(),
        pl.col('open').first(),
        pl.col('low').min(),
        pl.col('close').last(),
        pl.col('volume').sum(),
        pl.col('turnover').sum(),
        pl.col('position').last()
    ])
    bars= bars.sort(by='datetimef').select(['datetimef', 'high', 'open', 'low', 'close', 'volume', 'turnover', 'position'])
    return bars

#####################  Hours/Daily bar generation from bars ####################

def datetimef_align_hour_split(datetimef, time_split, window):
    def _cross_day(datetimef):
        dt = DatetimeF(datetimef).to_datetime() + timedelta(days=1)
        return DatetimeF(dt).to_float()

    _time = int(datetimef%DatetimeF.DATE_MULTIPLIER)

    for i in range(len(time_split)-1):
        if time_split[i] <  time_split[i+1]:
            if _time > time_split[i] and _time <= time_split[i+1]:
                return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[i+1]
            else:  # cross 24 
                if _time > time_split[i] and _time < 240000:
                    return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[i+1]
                elif _time >= 0 and _time <= time_split[i+1]:
                    datetimef = _cross_day(datetimef)
                    return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[i+1]
    if len(time_split) == 1:
        if _time <= time_split[0]:
            return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[0]
        else:
            datetimef = _cross_day(datetimef)
            return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[0]
    elif _time > time_split[-1] and _time <= time_split[0]:
        datetimef = _cross_day(datetimef)
        return int(datetimef/DatetimeF.DATE_MULTIPLIER)*DatetimeF.DATE_MULTIPLIER + time_split[0]
    else:
        print("datetimef_align_hour_split wrong", datetimef, time_split)

def bar_generation_hours(bars, window=1, code=''):
    allign_func = None
    return bar_generation_with_aligned_datetime(bars, allign_func)

def bar_generation_days(bars, window=1, code=''):
    allign_func = None
    return bar_generation_with_aligned_datetime(bars, allign_func)

