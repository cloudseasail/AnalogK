from quant.parquetdb.parquetdb import ParquetDb
from .utils import future_full_symbol
from quant.common.util_date import DatetimeF
import polars as pl
from datetime import timedelta

class FutureDb(ParquetDb):
    def __init__(self,  storage_path ='storage'):
        super().__init__(storage_path)
        self.market = 'future'
        self.vp_generation_ticks = None

    def _get_file_path(self, symbol, exchange, interval='tick', tick_date=None):
        if tick_date:
            path = self.storage_path.joinpath(f'{interval}/{exchange}/{str(tick_date)}')
        else:
            path = self.storage_path.joinpath(f'{interval}/{exchange}')
        vp = '.vp' if symbol.endswith('.vp') else ''
        return path.joinpath(f'{future_full_symbol(symbol)}{vp}.parquet')

    def load_vp_data(self, symbol, exchange, interval='tick', start=None, end=None):
        vps = pl.DataFrame()
        if interval == 'tick':
            vps =  self.load_vp_ticks(symbol, exchange, start, end)
        else:
            filepath = self._get_file_path(symbol, exchange, interval).with_suffix('.vp.parquet')
            if filepath.exists():
                vps = pl.read_parquet(str(filepath))
        if len(vps)>0:
            vps = vps.with_columns(pl.col('datetimef').set_sorted(descending=False))
            vps = vps.filter((pl.col('datetimef')>=DatetimeF(start).to_float()) & (pl.col('datetimef')<=DatetimeF(end).to_float()))
        return vps
        
    def load_vp_ticks(self, symbol, exchange, start=None, end=None):
        vps = pl.DataFrame()
        step = timedelta(days=1)
        date = start.replace(hour=0, minute=0, second=0, microsecond=0)
        while date <= end:  
            tick_filepath = self._get_file_path(symbol, exchange, tick_date=DatetimeF(date).date())
            vp_filepath = tick_filepath.with_suffix('.vp.parquet')
            if vp_filepath.exists():
                vps = vps.vstack(pl.read_parquet(str(vp_filepath)))
            else:
                if self.vp_generation_ticks and tick_filepath.exists():
                    ticks = pl.read_parquet(str(tick_filepath))
                    if len(ticks) > 0:
                        vp = self.vp_generation_ticks(ticks)
                        self._save_data(vp, vp_filepath)
                        vps = vps.vstack(vp)
            date = date + step
        return vps

    def save_vp_data(self, vps, symbol, exchange, interval='tick'):
        filepath = self._get_file_path(symbol, exchange, interval)
        self._save_data(vps, filepath.with_suffix('.vp.parquet'))

    def delete_vp_data(self, symbol, exchange, interval):
        if interval == 'tick':
            self.delete_tick_data(f'{symbol}.vp', exchange)
        else:
            self.delete_bar_data(f'{symbol}.vp', exchange, interval)
