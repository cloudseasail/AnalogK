
from quant.futures.future_vp_generator import load_vps_with_generation
from quant.parquetdb.utils import DatetimeF
import polars as pl
from quant.rawk.volume_pofile import VolumeProfileBars

def load_vp_bars(et_symbol, unit, start ,end):
    symbol, exchange = et_symbol.split('.')
    bars = load_vps_with_generation(symbol, exchange, unit, start, end)
    # print("hq_vp", symbol, exchange, unit, start, end, len(bars))
    vp_bars = VolumeProfileBars()
    if len(bars) > 0:
        datetimefs = bars['datetimef'].unique().sort()
        for datetimef in datetimefs:
            footprint = bars.filter([
                pl.col('datetimef') == datetimef
            ])
            vp_bars.add(footprint)
    return vp_bars

def hq_kline_add_vp(data, vp_bars: VolumeProfileBars):
    if len(data[-1])<100:
        pricetick = vp_bars.calc_price_tick()
        volM = vp_bars.calc_vol_mean()
        if len(vp_bars.vps) > 0:
            for i in range(len(data)):
                bar = data[i]
                datetimef = bar[0]*DatetimeF.DATE_MULTIPLIER + bar[8]
                if datetimef in vp_bars.vps:
                    vp = vp_bars.vps[datetimef].footprint
                    vp_data = hq_gen_vp_order(vp, pricetick, volM)
                    bar.extend([None]*(100-len(bar)))
                    bar[99] = vp_data

    if 'delta_recur' in vp_bars.vps[max(vp_bars.vps.keys())].footprint.columns:
        if 'Item' not in data[-1][99]['Order'][-1]:
            for i in range(len(data)):
                bar = data[i]
                datetimef = bar[0]*DatetimeF.DATE_MULTIPLIER + bar[8]
                if datetimef in vp_bars.vps:
                    vp = vp_bars.vps[datetimef]
                    hq_add_vp_order_item(bar, vp)
    return data
    
ColorMaps={
        'border': '#86909C',
        'bg': '#FFFFFF',
        'bgM':'#E5E6EB',
        'long': '#F53F3F',
        'short': '#00B42A',
        'text': '#1D2129',
        'textM': '#FF9F43',
    }
def hq_gen_vp_order(vp: pl.DataFrame, pricetick:float, volM:float):
    dvM = volM *2
    C =ColorMaps
    font = { 'Weight':"bold" }
    order = []
    pM = vp.with_columns(
        (pl.col('bid')+pl.col('ask')).alias('pM')
    ).sort('pM', descending=True)[0, 'price']
    vp = vp.with_columns(
        (pl.col('bid')-pl.col('ask').shift(-1)).alias('delta')
    )
    for i in range(len(vp)):
        order.append({
            'Price': vp[i, 'price'],
            'Ask': {'Value': vp[i, 'ask'], 'Text': vp_text_opt(vp[i, 'ask']), 
                    'Color':C['textM'] if (i > 1 and vp[i-1, 'delta'] < -dvM) else C['text'], 
                    'BG':C['bgM'] if vp[i, 'price'] == pM else C['bg'], 
                    'BorderColor':C['border'], 'Font':font},
            'Bid': {'Value': vp[i, 'bid'], 'Text': vp_text_opt(vp[i, 'bid']), 
                    'Color':C['textM'] if (i < len(vp)-1 and vp[i, 'delta'] > dvM) else C['text'], 
                    'BG':C['bgM'] if vp[i, 'price'] == pM else C['bg'], 
                    'BorderColor':C['border'], 'Font':font},
        })
    
    delta = vp['bid'].sum() - vp['ask'].sum()
    low =[{
        'Price': vp['price'].min()-1,
        'Value': delta,
        'Text': vp_text_opt(delta),
        'Color':C['long'] if delta > 0 else C['short'],
        # 'Font':font,
    },
    ]

    return {
        'PriceOffset': pricetick,
        'Order': order,
        'Low': low,
        # 'High': low,
    }

def vp_text_opt(value):
    if abs(value) < 1000:
        return f"{value:.4g}"
    elif abs(value) <1000000:
        return f"{(value/1000):.4g}K"
    else:
        return f"{(value/1000000):.4g}M"
    
def hq_add_vp_order_item(bar, vp):
    order =bar[99]['Order']
    for o in order:
        p = o['Price']
        delta_recur = vp.delta_recur_by_price(p)
        if delta_recur is None:
            o['Item'] = {
                'Value': delta_recur,
                'Text': vp_text_opt(delta_recur) if delta_recur is not None else '',
            }
        else:
            o['Item'] = {
                'Value': delta_recur,
                'Text': vp_text_opt(delta_recur) if delta_recur is not None else '',
                'Color':ColorMaps['long'] if delta_recur > 0 else ColorMaps['short'],
            }

