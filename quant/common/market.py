
from enum import Enum

class Market(Enum):
    CN_Stock= '国内A股'
    HK_Stock = '港股'
    CN_Future = '国内期货'
    NY_Future = '纽约期货'
    Crypto = '加密货币'
    US_Stock = '美股'
    FX = '外汇'

class Exchange(Enum):
    SHSE = '上交所'
    SZSE = '深交所'
    HKEX = '香港交易所'
    NYSE = '纽约交易所'
    SHFE = '上海期货交易所'
    DCE = '大连商品交易所'
    CZCE = '郑州商品交易所'
    CFFEX = '中国金融期货交易所'
    GZFE = '广州期货交易所'
    OKEX = 'OKEX'
    BINANCE = 'Binance'

class MarketStatus(Enum):
    Open = 2     # 盘中
    Close = 0    # 闭市
    Ahead = 1    # 盘前
    After = 3    # 盘后

Market_from_Exchange = {
    Exchange.SHSE: Market.CN_Stock,
    Exchange.SZSE: Market.CN_Stock,
    Exchange.HKEX: Market.HK_Stock,
    Exchange.NYSE: Market.US_Stock,
    Exchange.SHFE: Market.CN_Future,
    Exchange.DCE: Market.CN_Future,
    Exchange.CZCE: Market.CN_Future,
    Exchange.CFFEX: Market.CN_Future,
    Exchange.GZFE: Market.CN_Future,
    
    Exchange.OKEX: Market.Crypto,
    Exchange.BINANCE: Market.Crypto,
}

