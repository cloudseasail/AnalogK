from pathlib import Path
def get_storage_path(path= Path(__file__)):
    while(True):
        if path.name == '':
            return None
        if path.name == '..':
            path = path.parent
            continue
        if path.joinpath('storage').exists():
            return path.joinpath('storage')
        else:
            path = path.parent

def get_lance_path(path=None):
    if not path:
        path = Path(__file__)
    while(True):
        if path.name == '':
            return None
        if path.name == '..':
            path = path.parent
            continue
        if path.joinpath('lance').exists():
            return path.joinpath('lance')
        else:
            path = path.parent


import polars as pl
pl.Config.set_fmt_float('full')


