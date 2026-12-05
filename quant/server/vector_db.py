from datetime import datetime, timedelta
from quant.similar.vector_engine import VectorEngine
from quant.common.util_date import DatetimeF, datetime_now

def vectordb_create(dbname, config):
    if not dbname or not config:
        return {
            "code": -1,
            "message": "Database name or config is empty"
        }
    if VectorEngine.is_exist(dbname):
        return {    
            "code": -1,
            "message": f"Database already exists:  {dbname}"
        }
    VectorEngine(dbname, config)
    return {
        "code": 0,
        "message": "Success"
    }
def vectordb_delete(dbname):
    if not dbname:
        return {
            "code": -1,
            "message": "Database name is empty"
        }
    if not VectorEngine.is_exist(dbname):
        return {
            "code": -1,
            "message": f"Database does not exist:  {dbname}"
        }
    vector_engine = VectorEngine(dbname)
    msg = vector_engine._remove()
    return {
        "code": -1 if 'Error' in msg else 0,
        "message": msg
    }

def vectordb_list():
    results = []
    names = VectorEngine.list_dbnames()

    for name in names:
        result = {"dbname": name}
        vector_engine = VectorEngine(name)
        meta = vector_engine.config
        dataset = meta.get("dataset", [])
        for d in dataset:
            d['size'] = vector_engine.get_table_size(d['symbol_ex'], d['unit'])
        meta.pop("dataset", None)
        config = meta
        
        result['config'] = meta
        result["dataset"] = dataset
        result["dimension"] = config["featuring"]["window_size"] * len(config["featuring"]["features"])
        results.append(result)
    return {
        "code": 0,
        "message": "Success",
        "data": results
    }

def vectordb_delete_data(dbname, dataset):
    if not dbname or not dataset:
        return {
            "code": -1,
            "message": "Database name or dataset is empty"
        }
    vector_engine = VectorEngine(dbname)
    d = dataset
    vector_engine.delete_tbl(vector_engine.gen_table_name(d['symbol_ex'], d['unit']))
    return {
        "code": 0,
        "message": "Success"
    }
    

def avoid_weekend(dt: datetime):
    if dt.weekday() == 5:
        return dt - timedelta(days=1)
    elif dt.weekday() == 6:
        return dt - timedelta(days=2)
    else:
        return dt

def revise_download_dates(start, end):
    start = DatetimeF(start).to_datetime().replace(hour=9, minute=0, second=0, microsecond=0)
    start = start - timedelta(days=1)
    start = avoid_weekend(start)

    end = DatetimeF(end).to_datetime().replace(hour=15, minute=0, second=0, microsecond=0)
    today = datetime_now().replace(hour=15, minute=0, second=0, microsecond=0)
    if end >= today:
        end = end - timedelta(days=1)
    end = avoid_weekend(end)

    return start, end

def vectordb_download(dbname, dataset: dict):
    if not dbname or not dataset:
        return {
            "code": -1,
            "message": "Database name or dataset is empty"
        }
    from quant.futures import FutureDb
    from data import get_storage_path
    database = FutureDb(get_storage_path())
    d = dataset
    try:
        symbol, exchange = d['symbol_ex'].split('.')
        start, end = revise_download_dates(d['start'], d['end'])
    except ValueError:
        return {
            "code": -1,
            "message": f"Invalid symbol_ex format: {d['symbol_ex']}"
        }

    bars = database.load_bar_data(symbol, exchange, d['unit'], start, end)
    if len(bars) > 0:
        database.save_bar_data(bars,symbol, exchange, d['unit'])

    if len(bars)> 0 and (bars[0, 'datetimef'] <= DatetimeF(start).to_float()) and (bars[-1, 'datetimef'] >= DatetimeF(end).to_float()):
        return {
            'code': 0,
            'message': 'Data already exist',
            'symbol_ex': d['symbol_ex'],
            'unit': d['unit'],
            'start': bars[0, 'datetimef'],
            'end': bars[-1, 'datetimef']
        }
        
    else:
        from quant.provider import get_provider
        provider = get_provider(d['symbol_ex'])
        bars = provider.klines(d['symbol_ex'], d['unit'], start, end)
        if len(bars) > 0:
            database.save_bar_data(bars, symbol, exchange, d['unit'])
        if len(bars) > 0 and (bars[0, 'datetimef'] <= DatetimeF(start).to_float()) and (bars[-1, 'datetimef'] >= DatetimeF(end).to_float()):
            return {
                'code': 0,
                'message': 'Success',
                'symbol_ex': d['symbol_ex'],
                'unit': d['unit'],
                'start': bars[0, 'datetimef'],
                'end': bars[-1, 'datetimef']
            }
        elif len(bars) > 0:
            return {
                'code': 1,
                'message': 'Partial Success',
                'symbol_ex': d['symbol_ex'],
                'unit': d['unit'],
                'start': bars[0, 'datetimef'],
                'end': bars[-1, 'datetimef']
            }
        else:
            return {
                'code': -1,
                'message': 'No Data Downloaded',
                'symbol_ex': d['symbol_ex'],
                'unit': d['unit'],
                'start': d['start'],
                'end': d['end']
            }

def vectordb_update_data(dbname, dataset):
    if not dbname or not dataset:
        return {
            "code": -1,
            "message": "Database name or dataset is empty"
        }
    from quant.similar.featuring import FEATURING_CLASS
    vector_engine = VectorEngine(dbname)
    feature_set = vector_engine.config['featuring']['feature_set']
    if feature_set not in FEATURING_CLASS:
        return {
            'code': -1,
            'message': f"Feature set {feature_set} not found"
        }
    featuring = FEATURING_CLASS[feature_set](vector_engine)
    d = dataset
    msg = featuring.add_vector(d['symbol_ex'], d['unit'], d['start'], d['end'])
    if 'Error' in msg:
        return{
            'code': -1,
            'message': msg
        }
    else:
        return {
            'code': 0,
            'message': 'Success'
        }


