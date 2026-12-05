from quant.common.util_date import DatetimeF
from datetime import datetime, timedelta

FUTURES_EXCHANGE_CODE_MAP = {
    'SHFE': ['al', 'ao', 'cu', 'ni', 'pb', 'sn', 'ss', 'zn', 'ag', 'au', 'wr', 'ss', 'ad', 'rb', 'hc', 'bu', 'fu', 'br', 'ru', 'sp', 'op'],
    'DCE': ['y', 'p', 'a', 'b', 'm', 'c', 'cs', 'rr', 'lh', 'jd', 'i', 'j', 'jm', 'pg', 'pp', 'l', 'v', 'eg', 'eb', 'bz', 'fb', 'lg', 'bb'],
    'CZCE': ['RS', 'OI', 'RM', 'PK', 'SR', 'CF', 'CJ', 'AP', 'CY', 'SM', 'SF', 'PL', 'PX', 'TA', 'PF', 'PR', 'MA', 'UR', 'SH', 'SA', 'FG'],
    'INE': ['lu', 'sc', 'nr', 'ec', 'bc'],
    'GFEX': ['lc', 'si', 'ps', 'pd', 'pt'],
}

FUTURES_TRADING_TIME_TEMPLATE = {
    '1500': [('09:00:00', '10:15:00'), ('10:30:00', '11:30:00'), ('13:30:00', '15:00:00')],
    '2300': [('09:00:00', '10:15:00'), ('10:30:00', '11:30:00'), ('13:30:00', '15:00:00'), ('21:00:00', '23:00:00')],
    '0100': [('09:00:00', '10:15:00'), ('10:30:00', '11:30:00'), ('13:30:00', '15:00:00'), ('21:00:00', '24:00:00'), ('00:00:00', '01:00:00')],
    '0230': [('09:00:00', '10:15:00'), ('10:30:00', '11:30:00'), ('13:30:00', '15:00:00'), ('21:00:00', '24:00:00'), ('00:00:00', '02:30:00')],
}

FUTURES_TRADING_TIME = {
    # SHFE
    'al': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'ao': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'cu': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'ni': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'pb': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'sn': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'ss': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'zn': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'ag': FUTURES_TRADING_TIME_TEMPLATE['0230'],
    'au': FUTURES_TRADING_TIME_TEMPLATE['0230'],
    'wr': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    #INE
    'bc': FUTURES_TRADING_TIME_TEMPLATE['0100'],
    'sc': FUTURES_TRADING_TIME_TEMPLATE['0230'],
    'ec': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    #GFEX
    'lc': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'si': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    #DCE
    'bb': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'fb': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'jd': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'lh': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'lg': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    #CZCE
    'AP': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'CJ': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'JR': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'PK': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'PM': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'RI': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'RS': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'SF': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'SM': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'UR': FUTURES_TRADING_TIME_TEMPLATE['1500'],
    'WH': FUTURES_TRADING_TIME_TEMPLATE['1500'],

    'DEFAULT': FUTURES_TRADING_TIME_TEMPLATE['2300'],
}

import copy
def _get_future_trading_time(code):
    if code in FUTURES_TRADING_TIME:
        time_split = FUTURES_TRADING_TIME[code]
    else:
        time_split = FUTURES_TRADING_TIME['DEFAULT']
    time_split = copy.deepcopy(time_split)
    return time_split

def get_future_trading_time(code):
    time_split = _get_future_trading_time(code)
    # Do not corrupt the global 
    time_trading =[]
    for (t1, t2) in time_split:
        time_trading.append((int(t1.replace(':','')), int(t2.replace(':',''))))
    return time_trading

def is_in_trading_time(datetimef, trading_time_arr):
    time_valid = False
    timefloat = DatetimeF(datetimef).time()
    for (t1,t2) in trading_time_arr:
        if t2 < 90000 : #split
            if timefloat>=t1 and timefloat<=240000:
                time_valid = True
                break
            if timefloat>=0 and timefloat<=t2:
                time_valid = True
                break
        elif timefloat>=t1 and timefloat<=t2:
            time_valid = True
            break
    return time_valid


###########


FUTURES_HOUR_TIME_SPLIT_TEMPLATE = {
    '1500': ['10:00:00', '11:15:00', '14:15:00', '15:00:00'],
    '2300': ['10:00:00', '11:15:00', '14:15:00', '15:00:00', '22:00:00', '23:00:00'],
    '0100': ['10:00:00', '11:15:00', '14:15:00', '15:00:00', '22:00:00', '23:00:00', '00:00:00', '01:00:00'],
    '0230': ['09:30:00', '10:45:00', '13:45:00', '14:45:00', '15:00:00', '22:00:00', '23:00:00', '00:00:00', '01:00:00', '02:00:00'],
}
FUTURES_HOUR_TIME_SPLIT_TEMPLATE_LOGIC = {
    '1500': ['10:00:00', '11:30:00', '14:00:00', '15:00:00'],
    '2300': ['10:00:00', '11:30:00', '14:00:00', '15:00:00', '22:00:00', '23:00:00'],
    '0100': ['10:00:00', '11:30:00', '14:00:00', '15:00:00', '22:00:00', '23:00:00', '00:00:00', '01:00:00'],
    # '0230': ['09:30:00', '10:45:00', '13:45:00', '14:45:00', '15:00:00', '22:00:00', '23:00:00', '00:00:00', '01:00:00', '02:00:00'],
}

def get_hour_time_split(code, offset = 0):
    time_split = _get_future_trading_time(code)
    template = time_split[-1][1][:5].replace(':', '')
    if type(offset) == str:
        if offset =='logic':
            time_split = copy.deepcopy(FUTURES_HOUR_TIME_SPLIT_TEMPLATE_LOGIC[template])
        else:
            time_split = copy.deepcopy(FUTURES_HOUR_TIME_SPLIT_TEMPLATE[template])
    else:
        time_split = copy.deepcopy(FUTURES_HOUR_TIME_SPLIT_TEMPLATE[template])
        
    time_split = [int(t.replace(':','')) for t in time_split]
    if type(offset) == int:
        if offset != 0:
            time_split = [ DatetimeF(t).plus(timedelta(minutes=offset))  for t in time_split]
    return time_split
	

############################################  Future hots

from quant.common.utils import load_json
from data import get_storage_path
FUTURE_HOTS = load_json(str(get_storage_path().joinpath('contract/future_hots.json')))

from quant.common.util_date import datetime_from_str, DB_TZ

def timestr_plus_days(timestr, delta):
    if delta is None:
        return timestr
    FORMAT = "%Y-%m-%d %H:%M:%S"
    d = datetime.strptime(timestr, FORMAT)
    d = d + timedelta(days=delta)
    return d.strftime(FORMAT)

def get_main_months(code):
    MM = FUTURE_HOTS['MAIN_MONTHS']
    if code in MM:
        return copy.deepcopy(MM[code])
    else:
        return []

def get_hot_map(code, retrieve_more_days=0):
    hots = copy.deepcopy(FUTURE_HOTS[code])  # donot corrupt orignal hots
    for i in range(len(hots)):
        hots[i]['from'] = datetime_from_str(hots[i]['from']) - timedelta(days=retrieve_more_days)
        if hots[i]['to'] == 'NOW':
            hots[i]['to'] = datetime.now(DB_TZ)
        else:
            hots[i]['to'] = datetime_from_str(hots[i]['to']) + timedelta(days=retrieve_more_days)
    return hots


def get_hots_from_period(code, start_date:datetime, end_date:datetime):
    realhots = []
    hots = get_hot_map(code) 
    for hot in hots:
        if len(realhots) == 0:   # looking for start
            if start_date <= hot['to']:
                realhots.append({'symbol': hot['symbol'], 'from':start_date, 'to':hot['to']})
                if end_date <= hot['to']:
                    realhots[0]['to'] = end_date
                    break
        else:   # looking for end
            if end_date < hot['from']:
                break
            elif end_date <= hot['to']:
                realhots.append({'symbol': hot['symbol'], 'from':hot['from'], 'to':end_date})
            else:
                realhots.append({'symbol': hot['symbol'], 'from':hot['from'], 'to':hot['to']})

    return realhots

