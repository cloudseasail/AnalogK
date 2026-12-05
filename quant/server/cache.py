from threading import Thread, Lock
from functools import wraps

def singleton(cls):
    """
    线程安全的单例装饰器（支持参数缓存）
    """
    instances = {}
    lock = Lock()  # 线程锁，保证线程安全
    @wraps(cls)  # 保留原类的元信息（如__name__、__doc__）
    def get_instance(*args, **kwargs):
        # 将参数转为可哈希的键（用于区分不同参数的实例）
        key = (cls, args, frozenset(kwargs.items()))
        if key not in instances:
            # 加锁，确保多线程下只有一个线程创建实例
            with lock:
                if key not in instances:
                    instances[key] = cls(*args, **kwargs)
        return instances[key]
    return get_instance

@singleton
class ContractCache:
    def __init__(self):
        self.contracts_offline = {}
        self.contracts_online = {}
    
    def add(self, contract):
        if contract.source == 'database':
            if contract.search_key not in self.contracts_offline:
                self.contracts_offline[contract.search_key] = contract
        else:
            if contract.search_key not in self.contracts_online:
                self.contracts_online[contract.search_key] = contract
    
    def search(self, key, n=10, online=False):
        count=0
        results = []
        contracts = self.contracts_online if online else self.contracts_offline
        for search_key in contracts:
            if key in search_key:
                count+=1
                results.append(contracts[search_key])
                if count>=n:
                    break
        return results

from queue import Empty, Queue
class ThreadEngine:
    def __init__(self, start=True):
        self.thread: Thread = Thread(target=self.run)
        self.queue: Queue = Queue()
        self._active: bool = False
        self._handlers: dict = {}
        self.queue_timeout = 30
        if start:
            self.start()
    def add_thread(self, thread):
        self.threads.append(thread)
    def start(self) -> None:
        self._active = True
        self.thread.start()

    def close(self) -> None:
        if not self._active:
            return
        self._active = False
        self.thread.join()
    def put(self, event) -> None:
        self.queue.put(event)
    
    def run(self) -> None:
        while self._active:
            try:
                msg = self.queue.get(block=True, timeout=self.queue_timeout)
                self._process(msg)
            except Exception as e:
                if isinstance(e, Empty):
                    pass
                else:
                    print(f"ThreadEngine error: {e}")
                    raise e
            finally:
                self.timer_process()
    def _process(self, event) -> None:
        if event.type in self._handlers:
            [handler(event) for handler in self._handlers[event.type]]
    def timer_process(self) -> None:
        pass
    
    def register(self, type: str, handler) -> None:
        if type not in self._handlers:
            self._handlers[type] = []
        handler_list: list = self._handlers[type]
        if handler not in handler_list:
            handler_list.append(handler)