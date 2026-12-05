
import numpy as np

import lancedb
from data import get_lance_path
from quant.common.utils import save_json
from quant.common.utils import load_json


class VectorEngine():
    @staticmethod
    def list_dbnames():
        dbpath = get_lance_path()
        return  [name.name for name in dbpath.iterdir() if name.is_dir()]
    @staticmethod
    def is_exist(name):
        dbpath = get_lance_path()
        return dbpath.joinpath(name).exists()
    
    def __init__(self, name, config=None, dbpath=None):
        self.name = name
        self.dbpath = get_lance_path(dbpath)
        dbpath = self.dbpath.joinpath(name)
        if not dbpath.exists():
            dbpath.mkdir(parents=True)

        if config is not None:
            self.save_config(config)
        else:
            config = load_json(str(dbpath.joinpath('meta.json')))

        self.config = config
        self.log = print

        self._db = self._connect(dbpath)

    def save_config(self, config=None):
        if config is not None:
            self.config = config
        save_json(str(self.dbpath.joinpath(self.name, 'meta.json')), self.config)

    def _connect(self, dbpath):
        return lancedb.connect(dbpath)

    def _open_tbl(self, name):
        return self._db.open_table(name)

    def create_tbl(self, name, schema=None):
        all_tables = self._db.table_names()
        if name in all_tables:
            return self._db.open_table(name)
        else:
            return self._db.create_table(name, mode='overwrite', schema=schema)
    
    def delete_tbl(self, name):
        self._db.drop_table(name)

        (symbol, exchange, unit) = name.split('_')
        symbol_ex = f"{symbol}.{exchange}"
        self.config['dataset'] = [ds for ds in self.config['dataset'] if (ds['symbol_ex'] != symbol_ex or ds['unit'] != unit)]

        self.save_config(self.config)
     
    
    def _remove(self):
        try:
            import shutil
            dbpath = self.dbpath.joinpath(self.name)
            if dbpath.exists():
                db=lancedb.connect(dbpath)
                db.drop_all_tables()
                shutil.rmtree(dbpath)
        except Exception as e:
            self.log(f"Error removing database: {e}")
            return f"[Error] removing database: {e}"
        
        return "Database removed successfully"

    def gen_table_name(self, symbol_ex, unit):
        return f"{symbol_ex.replace('.', '_')}_{unit}"

    def get_table_size(self, symbol_ex, unit):
        return self._open_tbl(self.gen_table_name(symbol_ex, unit)).count_rows()

    def _add_vector_tbl(self, data:tuple, symbol_ex, unit, tbl=None):
        if tbl is None:
            tbl = self._open_tbl(self.gen_table_name(symbol_ex, unit))
        (d3, meta) = data
        data = []
        for (d2, m) in zip(d3, meta):
            data.append({'start':np.float64(m['start']), 'end':np.float64(m['end']), 'unit':unit, 'symbol_ex':symbol_ex, 'vector':d2.flatten()})
        # 执行合并插入
        try:
            tbl.merge_insert(on=["start", "symbol_ex", 'unit']) \
                    .when_matched_update_all() \
                    .when_not_matched_insert_all() \
                    .execute(data)
            self._update_meta(symbol_ex, unit, meta)
        except Exception as e:
            self.log(f"Error adding vector: {e}")
        # data = None

    def _update_meta(self, symbol_ex, unit, metad3):
        if 'dataset' not in self.config:
            self.config['dataset'] = []
        entry = None
        for ds in self.config['dataset']:
            if ds['symbol_ex'] == symbol_ex and ds['unit'] == unit:
                entry = ds
                break
        if entry is None:
            entry = {'symbol_ex': symbol_ex, 'unit': unit, 'start': metad3[0]['start'], 'end': metad3[-1]['end']}
            self.config['dataset'].append(entry)
        else:
            entry.update({
                'start': min(entry['start'], metad3[0]['start']),
                'end': max(entry['end'], metad3[-1]['end'])
            })
        
        self.save_config(self.config)


    def search(self, vector, topN, table_names):
        results = []
        for table_name in table_names:
            results.extend(self._open_tbl(table_name).search(vector).distance_type(self.config['searching']['metric']).limit(topN).to_list())
        return results  

