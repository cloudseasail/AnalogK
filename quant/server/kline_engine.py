from quant.server.cache import ThreadEngine,singleton
from quant.server.kline_buff import KlineBuff
from threading import Lock

@singleton
class KlineEngine(ThreadEngine):
    UPDATE_INTERVAL = 15  # seconds
    def __init__(self):
        super().__init__(start=True)
        self.klines_buffs = {}
        self.last_key = ''
        self.lock = Lock()
        self.queue_timeout = 15

    def get_buff(self, symbol_ex, unit, online):
        with self.lock:
            key = f"{symbol_ex}.{unit}.{'ONLINE' if online else 'OFFLINE'}"
            self.last_key = key
            if key not in self.klines_buffs:
                self.klines_buffs[key] = KlineBuff(symbol_ex, unit, online)
        return self.klines_buffs[key]
    
    def clean_buff(self):
        # 1. 找出所有需要删除的键
        keys_to_delete = [
            key for key, buff in self.klines_buffs.items()
            if key != self.last_key and buff.try_expire()
        ]
        # 2. 批量删除
        for key in keys_to_delete:
            del self.klines_buffs[key]

    def timer_process(self) -> None:
        with self.lock:
            self.clean_buff()

        for buff in self.klines_buffs.values():
            buff.update()
