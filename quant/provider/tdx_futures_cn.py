import dataclasses

from quant.common.util_date import DatetimeF
from easy_tdx import ExTdxClient, TdxConnectionError, TdxError

import polars as pl
from datetime import datetime
from tenacity import retry, retry_if_result, stop_after_attempt, wait_random

from .tdx import ProviderTdx, tdx_to_symbolex
class ProviderTdxFuturesCn(ProviderTdx):
    SOURCE = 'tdx_futures_cn'
    BATCH_SIZE = 500
    CATEGORY = 3
    # 前端周期别名 → 扩展行情 category 键（扩展市场无 4h K 线，'4h' 在线不可用）
    PERIOD_ALIAS = {'1d': 'd'}

    def __init__(self):
        super().__init__()
        self.connect()
        self.all_symbols = []

    def connect(self):
        """
        连接扩展行情服务器（7727）：首次全量测速选优并持久化，
        之后断线复用持久化最优主机（ExTdxClient() host=None）。
        """
        self._consecutive_errors = 0
        self.market_maps = {}
        try:
            self._client = ExTdxClient.from_best_host(ping_timeout=2.0)
        except Exception:
            # 全量测速失败时退回持久化/默认主机
            self._client = ExTdxClient()
        try:
            self._client.connect()
            self._build_market_maps()
        except Exception:
            import traceback
            print(traceback.format_exc())
            print("[ProviderTdxFuturesCn] 通达信 期货行情接口初始化失败，期货行情不可用")
            self._client = None

    def _reconnect(self):
        """断线恢复：复用最优主机；连续多次失败再全量测速。"""
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
        self._client = ExTdxClient.from_best_host(ping_timeout=2.0) if self._consecutive_errors >= 3 else ExTdxClient()
        self._client.connect()
        self._consecutive_errors = 0
        self._build_market_maps()

    def _build_market_maps(self):
        self.market_maps = {}
        for _m in self._client.get_markets():
            if _m.category == self.CATEGORY:
                self.market_maps[_m.short_name] = {
                    "market": _m.market,
                    "category": _m.category,
                    "name": _m.name,
                }

    @staticmethod
    def _bars_to_polars(bars):
        """list[ExInstrumentBar] -> polars.DataFrame（字段与 pytdx dict 对齐，datetime 拼回字符串）。"""
        rows = []
        for b in bars:
            d = dataclasses.asdict(b)
            d.pop('_raw', None)
            d['datetime'] = (f"{d['year']:04d}-{d['month']:02d}-{d['day']:02d} "
                             f"{d['hour']:02d}:{d['minute']:02d}:00")
            rows.append(d)
        return pl.DataFrame(rows)

    def _freq_code(self, frequency: str):
        """前端周期 → 扩展行情 category；支持别名（'1d'→'d'）。无对应在线 K 线（如 '4h'）返回 None。"""
        key = self.PERIOD_ALIAS.get(frequency, frequency)
        return self.FrequencyMap.get(key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_random(min=1, max=5),
        retry=retry_if_result(lambda _r: _r is None),
    )
    def klines(
        self,
        code: str,
        frequency: str,
        start_date= None,
        end_date=None,
        count: int =None,
    ) :
        if start_date is not None:
            if type(start_date) is datetime:
                start_date = DatetimeF(start_date).to_float()
        if end_date is not None:
            if type(end_date) is datetime:
                end_date = DatetimeF(end_date).to_float()

        if count is None:
            if start_date is not None:
                pages = 10000
                count = pages * self.BATCH_SIZE
            elif end_date is not None:
                pages = 10
                count = pages * self.BATCH_SIZE
            else:
                pages = 1
                count = pages * self.BATCH_SIZE
        else:
            pages = int(count / self.BATCH_SIZE) + 1

        market, tdx_code = self.to_tdx_code(code)
        category = self._freq_code(frequency)
        if category is None:
            # 该周期无对应在线 K 线（如扩展市场不支持 4h），直接返回空，避免上游 len(None) 崩溃
            if self.verbose:
                print(f"[ProviderTdxFuturesCn] 周期 {frequency} 无在线 K 线，返回空")
            return pl.DataFrame()
        if self.verbose:
            print(f"[ProviderTdxFuturesCn] 获取期货行情 {market} {tdx_code} {frequency} {start_date} {end_date} {pages} {count}")

        try:
            if self._client is None:
                self.connect()
            klines: pl.DataFrame = pl.DataFrame()
            columns = ['datetimef', 'high', 'open', 'low', 'close', 'volume', 'turnover', 'position']
            for i in range(1, pages + 1):
                bars = self._client.get_instrument_bars(
                                category,
                                market,
                                tdx_code,
                                (i - 1) * self.BATCH_SIZE,
                                self.BATCH_SIZE,
                            )
                bars = self._bars_to_polars(bars)
                if len(bars) == 0:
                    break
                bars = bars.with_columns(pl.col("datetime").map_elements(self.fix_tdx_date, return_dtype=pl.Float64).alias("datetimef"))
                klines = klines.vstack(bars)

                if start_date is not None:
                    if klines["datetimef"].min() <= start_date:
                        break
                elif end_date is not None:
                    if klines["datetimef"].min() < end_date:
                        if len(klines.filter(pl.col('datetimef') < end_date)) >= count:
                            break
                else:
                    if len(klines) >= count:
                        break

            # 删除重复数据
            if len(klines) == 0:
                return klines
            klines = klines.unique(subset=["datetimef"], keep="last").sort(by="datetimef")
            exps = []
            if start_date is not None:
                exps.append(pl.col('datetimef') >= start_date)
            if end_date is not None:
                exps.append(pl.col('datetimef') <= end_date)
            if len(exps) > 0:
                klines = klines.filter(exps)

            if len(klines) > count:
                klines = klines.tail(count)
            if len(klines) > 0:
                klines = klines.rename({"trade": "volume"})
                klines = klines.with_columns([
                    pl.col('position').cast(pl.Float64) ,
                    pl.col('volume').cast(pl.Float64),
                    pl.lit(float(0)).alias('turnover'),
                ])
                klines = klines[columns]
            return klines
        except TdxConnectionError:
            self._consecutive_errors += 1
            self._reconnect()
        except TdxError:
            import traceback
            print(f"[ProviderTdxFuturesCn] 获取行情异常 {code} TdxError：")
            traceback.print_exc()
        finally:
            pass
        return None

    def symbols(self):
        """
        使用 通达信的方式获取所有股票代码
        """
        if len(self.all_symbols) > 0:
            return self.all_symbols

        __all_symbols = []
        if self._client is None:
            self.connect()
        try:
            start_i = 0
            market_map_short_names = {
                _m_i["market"]: _m_s for _m_s, _m_i in self.market_maps.items()
            }
            while True:
                instruments = self._client.get_instrument_info(start_i, self.BATCH_SIZE)
                for _i in instruments:
                    if (
                        _i.category != self.CATEGORY
                        or _i.market not in market_map_short_names.keys()
                    ):
                        continue

                    symbol_ex = tdx_to_symbolex(f"{market_map_short_names[_i.market]}.{_i.code}")
                    if symbol_ex:
                        __all_symbols.append(
                            {
                                "symbol_ex": symbol_ex,
                                "name": _i.name,
                            }
                    )
                start_i += self.BATCH_SIZE
                if len(instruments) < self.BATCH_SIZE:
                    break
        except TdxConnectionError:
            self._consecutive_errors += 1
            self._reconnect()
            return []

        self.all_symbols = __all_symbols
        # print(f"期货获取数量：{len(self.all_symbols)}")

        return self.all_symbols
