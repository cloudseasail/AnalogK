

import re
def future_symbol_split(s):
    pattern = re.compile(r'^([A-Za-z]*)([0-9]*)')
    r = re.match(pattern, s).groups()
    return (r[0], int(r[1]))
def future_code_from_symbol(symbol):
    return str(future_symbol_split(symbol)[0])

def future_full_symbol(symbol):
    code,num = future_symbol_split(symbol)
    if num<2000:
        num+=2000
    return f"{code}{num}"

from .future_facts import FUTURES_EXCHANGE_CODE_MAP
def get_exchange_from_symbol(symbol):
    code = future_code_from_symbol(symbol)
    for ex in FUTURES_EXCHANGE_CODE_MAP:
        if code in FUTURES_EXCHANGE_CODE_MAP[ex]:
            return ex
    return ''