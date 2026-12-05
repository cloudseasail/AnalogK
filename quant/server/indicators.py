import polars as pl
from quant.rawk.zigzagv2 import ZigZag

def create_indicator(name):
    if name == 'ZigZag':
        return ZigZagIndicator()
    else:
        return Indicator()

class Indicator():
    def __init__(self):
        pass
    def build(self, datetimef):
        return []
    
class ZigZagIndicator(Indicator):
    def __init__(self ):
        super().__init__()
        self.zigzag = ZigZag()
        self.hqdata = []
        self.updated_datetimef = 0
        self.pivots = pl.DataFrame()
    
    def update(self, bars):
        if bars[-1, 'datetimef'] <= self.updated_datetimef:  # already updated
            return self.hqdata
        self.updated_datetimef = bars[-1, 'datetimef']
        print(f"update {bars[-1, 'datetimef']}")
        pivots = self.zigzag.update_bars(bars)
        if len(pivots) > 0:
            df = pivots.with_columns([
                pl.when(pl.col('pivot') > 0).then(pl.col('high')).otherwise(pl.col('low')).alias('value'),
                pl.col('datetimef').alias('datetime')
            ]).select(['value', 'datetime', 'pivot', 'count'])
            # self.pivots = self.pivots.vstack(df)
            self.hqdata.extend(df.to_dicts())
        
        return self.hqdata

    def build(self, bars):
        hqdata =  self.hqdata
        last_data = []
        if len(hqdata) > 0:
            if bars[-1, 'datetimef'] > hqdata[-1]['datetime']:
                pivot = hqdata[-1]['pivot']*-1
                last_data = [{
                    'datetime': bars[-1, 'datetimef'],
                    'value': bars[-1, 'high'] if pivot > 0 else bars[-1, 'low'],
                    'pivot': pivot,
                    'count': bars.filter(pl.col('datetimef') > hqdata[-1]['datetime']).shape[0]
                }]
            return hqdata + last_data
        else:
            return []
        
    def build_df(self, bars):
        pivots = self.zigzag.pivots.clone()
        if len(pivots) > 0:
            pivot = pivots[-1, 'pivot']*-1
            running_bars = bars.filter(pl.col('datetimef') > pivots[-1, 'datetimef'])
            if pivot > 0:
                pct = (running_bars['high'].max() - pivots[-1, 'low']) / pivots[-1, 'low']
            else:
                pct = (running_bars['low'].min() - pivots[-1, 'high']) / pivots[-1, 'high']
            new_pivot = pl.DataFrame({
                'datetimef': bars[-1, 'datetimef'],
                'pivot': pivot,
                'pct': pct,
                'count': running_bars.shape[0]
            }).with_columns([pl.col('pivot').cast(pl.Int32), pl.col('count').cast(pl.UInt32)])
            pivots = pivots.select(['datetimef', 'pivot', 'pct', 'count']).vstack(new_pivot)

        return pivots


    
