from datetime import timedelta
import polars as pl
from pathlib import Path
# pl.Config.set_fmt_float('full')

from .utils import DatetimeF
from .overview import ParquetdbOverview

class ParquetDb():
    def __init__(self,  storage_path ='storage'):
        self.storage_path = Path(storage_path)
     
    def _save_data(self, df, filepath):
        if not filepath.parent.exists():
            filepath.parent.mkdir(parents=True)

        if filepath.exists():  # combine old and new
            df_new = df
            df_old = pl.read_parquet(str(filepath))
            df = df_old.filter(pl.col('datetimef')<df_new[0,'datetimef'])
            df = df.vstack(df_new)
            df_after = df_old.filter(pl.col('datetimef')>df_new[-1,'datetimef'])
            if len(df_after) >0:
                df = df.vstack(df_after)
       
        df.write_parquet(str(filepath))

    def _get_file_path(self, symbol, exchange, interval='tick', tick_date=None):
        if tick_date:
            path = self.storage_path.joinpath(f'{interval}/{exchange}/{str(tick_date)}')
        else:
            path = self.storage_path.joinpath(f'{interval}/{exchange}')

        return path.joinpath(f'{symbol}.parquet')


    def save_tick_data(self, ticks, symbol=None, exchange=None):
        ticks = ticks.with_columns((pl.col('datetimef')/DatetimeF.DATE_MULTIPLIER).cast(pl.Int32).alias('datef'))
        dates = set(ticks['datef'])
        for date in dates:
            filepath =self._get_file_path(symbol, exchange, tick_date=date)
            self._save_data(ticks.filter(pl.col('datef')==date).drop('datef'), filepath)

    def load_tick_data(self, symbol, exchange, start, end):
        ticks = pl.DataFrame()
        step = timedelta(days=1)
        date = start.replace(hour=0, minute=0, second=0, microsecond=0)
        while date <= end:  
            filepath = self._get_file_path(symbol, exchange, tick_date=DatetimeF(date).date())
            if filepath.exists():
                ticks = ticks.vstack(pl.read_parquet(str(filepath)))
            date = date + step
        if len(ticks)>0:
            ticks = ticks.with_columns(pl.col('datetimef').set_sorted(descending=False))
            ticks = ticks.filter((pl.col('datetimef')>=DatetimeF(start).to_float()) & (pl.col('datetimef')<=DatetimeF(end).to_float()))

        return ticks
    

    def save_bar_data(self, bars, symbol=None, exchange=None, interval=None):
        filepath = self._get_file_path(symbol, exchange, interval=interval)
        self._save_data(bars, filepath)

    def load_bar_data(self, symbol, exchange, interval, start, end):
        filepath = self._get_file_path(symbol, exchange, interval=interval)
        if filepath.exists():
            bars_existing = pl.read_parquet(str(filepath))
        else:
            bars_existing = pl.DataFrame()
        bars = bars_existing
        if len(bars) > 0:
            bars = bars.with_columns(pl.col('datetimef').set_sorted(descending=False))
            bars = bars.filter((pl.col('datetimef')>=DatetimeF(start).to_float()) & (pl.col('datetimef')<=DatetimeF(end).to_float()))

        return bars
    

    def delete_bar_data(self, symbol, exchange, interval):
        filepath = self._get_file_path(symbol, exchange, interval=interval)
        print(f"delete bar data: {symbol} {str(filepath)}")
        try:
            if filepath.exists():
                filepath.unlink()
        except PermissionError:
            print(f"Error: Permission denied to remove file {str(filepath)}")
        except Exception as e:
            print(f"Error: Unable to remove file {str(filepath)}, {e}")


    def delete_tick_data(self, symbol, exchange):
        tickPath = self.storage_path.joinpath(f"tick/{exchange}")
        for dfile in tickPath.glob('*'):
            if dfile.is_dir():
                datef = str(dfile.name)
                filepath = tickPath.joinpath(f"{datef}/{symbol}.parquet")
                try:
                    if filepath.exists():
                        filepath.unlink()
                except PermissionError:
                    print(f"Error: Permission denied to remove file {str(filepath)}")
                except Exception as e:
                    print(f"Error: Unable to remove file {str(filepath)}, {e}")


    def get_bar_overview(self):
        return ParquetdbOverview(self.storage_path).get_bar_overview()
    
    def get_tick_overview(self):
        return ParquetdbOverview(self.storage_path).get_tick_overview()
