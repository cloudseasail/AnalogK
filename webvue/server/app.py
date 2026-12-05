import sys
sys.path.append('../../')

import os
os.environ["POLARS_MAX_THREADS"] = "1"

from quant.common.util_date import datetime_now, DatetimeF

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from quant.server import query_kline_data, query_indicator_data, query_similar_klines
import logging
logging.getLogger('werkzeug').setLevel(logging.ERROR)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='templates')

CORS(app)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/similar')
def similar():
    return render_template('similar.html')

@app.route('/API/GetKlines', methods=['POST'])
def get_kline_data():
    data = request.json
    symbol = data.get('symbol', '')
    period = str(data.get('period', '1m'))
    klineDrawType = data.get('klineDrawType', 0)
    realtime = data.get('realtime', False)
    count = int(data.get('count', 0))
    vp=0 if klineDrawType < 5 else (1 if klineDrawType in [5,6,7] else 2)

    end = datetime_now()
    start = None
    rdata = query_kline_data(symbol, period, start, end, vp=vp, online=realtime, count=count)

    result = {
        'code': 0,
        'count': len(rdata),
        'data': rdata,
        'name': symbol,
        'symbol': symbol,
    }
    return jsonify(result)

@app.route('/API/GetKlinesUpdate', methods=['POST'])
def get_kline_data_update():
    data = request.json
    symbol = data.get('symbol', '')
    period = str(data.get('period', '1m'))
    klineDrawType = data.get('klineDrawType', 0)
    realtime = True
    vp=0 if klineDrawType < 5 else (1 if klineDrawType in [5,6,7] else 2)
    dateRange = data.get('dateRange', {})
    end = None
    endDate = dateRange['End']
    start = DatetimeF(endDate['Date']*DatetimeF.DATE_MULTIPLIER + endDate['Time']).to_datetime()

    rdata = query_kline_data(symbol, period, start, end, vp=vp, online=realtime, count=None)

    result = {
        'code': 0,
        'ver': 2,
        'count': len(rdata),
        'data': rdata,
        'name': symbol,
        'symbol': symbol,
    }
    return jsonify(result)


@app.route('/API/GetIndicators', methods=['POST'])
def get_indicator_data():
    data = request.json
    symbol = data.get('symbol', '')
    period = str(data.get('period', '1m'))
    indicator = data.get('indicator', '')
    realtime = data.get('realtime', False)
    datetimef = data.get('datetime', 0)
    result = query_indicator_data(symbol, period, realtime, indicator, datetimef)
    return jsonify(result)

@app.route('/API/SimilarKlines', methods=['POST'])
def similar_klines():
    data = request.json
    database = data.get('database', 'default')
    symbol = data.get('symbol', '')
    period = str(data.get('period', '1m'))
    start = data.get('start_datetime', 0)
    end = data.get('end_datetime', 0)
    mode = data.get('mode', '')

    rdata = query_similar_klines(symbol, period, start, end, mode, database)

    result = rdata
    result['mode'] = mode
    result['symbol'] = symbol
    result['database'] = database

    return jsonify(result)

from quant.server.cache import ContractCache
@app.route('/API/SearchSymbol', methods=['POST'])
def search_symbol_list():
    data = request.json
    result = ContractCache().search(data['Keyword'], n=int(data.get('Count', 10)), online=data.get('Realtime', False))
    return jsonify([{'symbol': r.symbol_ex, 'name': r.name, 'market': r.market} for r in result])


from quant.server import vectordb_create, vectordb_delete, vectordb_update_data, vectordb_delete_data, vectordb_download, vectordb_list
@app.route('/API/VectorDB/Create', methods=['POST'])
def vector_db_create_router():
    data = request.json
    dbname = data.get('dbname', '')
    config = data.get('config', '')
    result = vectordb_create(dbname, config)
    return jsonify(result)


@app.route('/API/VectorDB/Delete', methods=['POST'])
def vector_db_delete_router():  
    data = request.json
    dbname = data.get('dbname', '')
    result = vectordb_delete(dbname)
    return jsonify(result)

@app.route('/API/VectorDB/List', methods=['POST', 'GET'])
def vector_db_list_router():
    result = vectordb_list()
    return jsonify(result)

@app.route('/API/VectorDB/UpdateData', methods=['POST'])
def vector_db_update_data_router():
    data = request.json
    dbname = data.get('dbname', '')
    dataset = data.get('dataset', [])
    result = vectordb_update_data(dbname, dataset)
    return jsonify(result)

@app.route('/API/VectorDB/DeleteData', methods=['POST'])
def vector_db_delete_data_router():
    data = request.json
    dbname = data.get('dbname', '')
    dataset = data.get('dataset', [])
    result = vectordb_delete_data(dbname, dataset)
    return jsonify(result)

@app.route('/API/VectorDB/DownloadData', methods=['POST'])
def vector_db_download_router():
    data = request.json
    dbname = data.get('dbname', '')
    dataset = data.get('dataset', [])
    result = vectordb_download(dbname, dataset)
    return jsonify(result)

from quant.server.contract import load_contracts
def server_init():
    load_contracts()

if __name__ == '__main__':
    server_init()
    app.run(debug=False, threaded=True, host='0.0.0.0', port=5000)