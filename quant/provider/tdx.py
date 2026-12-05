import datetime
from quant.common.util_date import datetime_from_str, DatetimeF
from quant.common.utils import vt_symbol_split, symbol_split_re


def symbolex_to_tdx(symbolex):
    (code, num, exchange) = vt_symbol_split(symbolex)
    ExchangeMapReverse = {v: k for k, v in ProviderTdx.ExchangeMap.items()}
    if exchange in ExchangeMapReverse:
        exchange = ExchangeMapReverse[exchange]
        ContiCodeReverse = {v: k for k, v in ProviderTdx.ContiCode.items()}
        if num in ContiCodeReverse:
            num = ContiCodeReverse.get(num, num)
        return f"{exchange}.{code.upper()}{num}"
    else:
        return f"{exchange}.{code}{num}"

def tdx_to_symbolex(tdx):
    try:
        (exchange, symbol) = tdx.split(".")
        if exchange in ProviderTdx.ExchangeMap:
            exchange = ProviderTdx.ExchangeMap[exchange]
        
            if symbol[-2:] in ProviderTdx.ContiCode:
                num = ProviderTdx.ContiCode.get(symbol[-2:], symbol)
                code = symbol[:-2]
            else:
                (code, num) = symbol_split_re(symbol)
            code = code.upper() if exchange == 'CZCE' else code.lower()
            return f"{code}{num}.{exchange}"
        else:
            return f"{symbol}.{exchange}"
    except:
        return ""
    
class ProviderTdx():
    FrequencyMap={
            "y": 11,
            "q": 10,
            "m": 6,
            "w": 5,
            "d": 9,
            "1h": 3,
            "30m": 2,
            "15m": 1,
            "5m": 0,
            # "3m": 8,
            # "2m": 8,
            "1m": 8,
        }

##########
# ({'market': 16, 'category': 3, 'name': '纽约COMEX', 'short_name': 'CO'})
# ({'market': 17, 'category': 3, 'name': '纽约NYMEX', 'short_name': 'NY'})
# ({'market': 18, 'category': 3, 'name': '芝加哥CBOT', 'short_name': 'CB'})
# ({'market': 23, 'category': 3, 'name': '香港金融期货', 'short_name': 'PR'})
# ({'market': 25, 'category': 3, 'name': '香港股票期货', 'short_name': 'PH'})
# ({'market': 28, 'category': 3, 'name': '郑州商品', 'short_name': 'QZ'})
# ({'market': 29, 'category': 3, 'name': '大连商品', 'short_name': 'QD'})
# ({'market': 30, 'category': 3, 'name': '上海期货', 'short_name': 'QS'})
# ({'market': 42, 'category': 3, 'name': '商品指数', 'short_name': 'TI'})
# ({'market': 47, 'category': 3, 'name': '中金所期货', 'short_name': 'CZ'})
# ({'market': 60, 'category': 3, 'name': '主力期货合约', 'short_name': 'MA'})
# ({'market': 65, 'category': 3, 'name': '广州套利期货', 'short_name': 'EG'})
# ({'market': 66, 'category': 3, 'name': '广州期货', 'short_name': 'QG'})
##########
    ExchangeMap = {
        'QS':'SHFE',
        'QD':'DCE',
        'QZ':'CZCE',
        'CZ':'CFFEX',
        'QG':'GZFE',
    }
    ContiCode = {
        'L7': 7777,  # 连续
        'L8': 9999,  # 主连
        'L9': 8888,  # 加权
    }
    def __init__(self):
        self.verbose = False

        
    @staticmethod
    def fix_tdx_date( dt: str):
        dt = datetime_from_str(dt)

        # if code.startswith("PR"):
        #     # TODO 香港金融期货时间修复
        #     # 小时数大于等于 17，则减去 1 天
        #     if dt.hour >= 17:
        #         dt = dt - datetime.timedelta(days=1)
        #     return datetime_to_str(dt)

        """
        修复夜盘的时间，tdx将夜盘的时间归类到了第二天，修复为前一天
        """
        if dt.weekday() == 0:
            if dt.hour >= 21:
                dt = dt - datetime.timedelta(days=3)
            elif dt.hour < 9:
                dt = dt - datetime.timedelta(days=2)
        else:
            if dt.hour >= 21:
                dt = dt - datetime.timedelta(days=1)

        # return datetime_to_str(dt)
        return DatetimeF(dt).to_float()

    def to_tdx_code(self, code):
        """
        转换为 tdx 对应的代码
        """
        code_infos = code.split(".")
        if code_infos[0] not in self.market_maps:
            code = symbolex_to_tdx(code)
            code_infos = code.split(".")
        market_info = self.market_maps[code_infos[0]]
        return market_info["market"], code_infos[1]