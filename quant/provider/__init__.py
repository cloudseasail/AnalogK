from .tdx_futures_cn import ProviderTdxFuturesCn, ProviderTdx

ProviderCache = {}

def get_provider(symbol_ex, market='future_cn'):
    if market == 'future_cn':
        if market not in ProviderCache:
            ProviderCache[market] = ProviderTdxFuturesCn()
        return ProviderCache[market]
    
