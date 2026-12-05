from quant.futures import FutureDbOverview
from data import get_storage_path
FO = FutureDbOverview(get_storage_path())


from quant.common.market import Market_from_Exchange, Exchange
from quant.server.cache import ContractCache

class Contract():
    def __init__(self, symbol, exchange, name='', market='', source=''):
        self.symbol = symbol
        self.name = name if name else symbol
        Ex = getattr(Exchange, exchange) if hasattr(Exchange, exchange) else None
        self.exchange = exchange
        self.market = market if market else (Market_from_Exchange[Ex].value if Ex else market)
        self.source = source
        self.pricetick = None
        self.size = 1
        self.fee = 0
        self.symbol_ex = f"{self.symbol}.{self.exchange}"
        self.search_key = f"{self.symbol}{self.name}{self.exchange}"

def get_contract_from_db():
    df = FO.load(refresh=True)
    for i in range(len(df)):
        ContractCache().add(Contract(
            symbol=df[i, 'symbol'],
            exchange=df[i, 'exchange'],
            # name=df[i, 'name'],
            source= 'database'
        ))
def get_contract_from_tdx():
    from quant.provider import get_provider
    provider = get_provider('', 'future_cn')
    items = provider.symbols()
    for item in items:
        symbol, exchange = item['symbol_ex'].split('.')
        ContractCache().add(Contract(
            symbol=symbol,
            exchange=exchange,
            name=item['name'],
            source=provider.SOURCE,
        ))
def load_contracts():
    get_contract_from_db()
    get_contract_from_tdx()
