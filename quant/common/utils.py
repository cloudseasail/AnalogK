import re

import json
from pathlib import Path

def get_file_path(filename: str) -> Path:
    """
    Get path for temp file with filename.
    """
    return Path('.vntrader').joinpath(filename)

def load_json(filename: str, filepath: str = '') -> dict:
    """
    Load data from json file in temp path.
    """
    if filepath:
        filepath: Path = Path(filepath).joinpath(filename)
    else:
        filepath: Path = get_file_path(filename)

    if filepath.exists():
        with open(filepath, mode="r", encoding="UTF-8") as f:
            data: dict = json.load(f)
        return data
    else:
        save_json(filename, {})
        return {}


def save_json(filename: str, data: dict) -> None:
    """
    Save data into json file in temp path.
    """
    filepath: Path = get_file_path(filename)
    with open(filepath, mode="w+", encoding="UTF-8") as f:
        json.dump(
            data,
            f,
            indent=4,
            ensure_ascii=False
        )

# Utils to play symbol name
def vt_symbol_split(vt_symbol):
    symbol = vt_symbol.split('.')[0]
    exchange = vt_symbol.split('.')[1]
    (code, num) = symbol_split_re(symbol)
    return (code, num, exchange)

def symbol_split_re(s):
    pattern = re.compile(r'^([A-Za-z]*)([0-9]*)')
    r = re.match(pattern, s).groups()
    return (r[0], int(r[1]))





