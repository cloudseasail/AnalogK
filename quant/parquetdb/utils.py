
from datetime import datetime, timedelta

from zoneinfo import ZoneInfo
DB_TZ = ZoneInfo("Asia/Shanghai")
class DatetimeF():
    DATE_MULTIPLIER = 1000000
    DATE_FORMAT = '%Y%m%d%H%M%S.%f'
    def __init__(self, d):
        self.float = None
        self.datetime = None
        if (type(d) is float) or (type(d) is int):
            self.float = d
            # self.datetime = self.float_to_datetime(d)
        elif type(d) is datetime:
            # self.float = self.datetime_to_float(d)
            self.datetime = d.replace(tzinfo= DB_TZ)

    def to_float(self):
        if self.float is None:
            self.float = self.datetime_to_float(self.datetime)
        return self.float
    
    def to_datetime(self):
        if self.datetime is None:
            self.datetime = self.float_to_datetime(self.float)
        return self.datetime
    
    def float_to_datetime(self, f):
        if f > 600000:
            d = datetime.strptime(str(float(f)), self.DATE_FORMAT)
        # bug: 10000 strftime -> 10:00:00
        elif f < 100000:
            d = datetime.strptime(f"0{str(float(f))}", '%H%M%S.%f')
        else:
            d = datetime.strptime(f"{str(float(f))}", '%H%M%S.%f')
        return d.replace(tzinfo= DB_TZ)
    def datetime_to_float(self, d):
        return float(d.strftime(self.DATE_FORMAT))

    def time(self):
        return int(self.to_float()%self.DATE_MULTIPLIER)
    def date(self):
        return int(self.to_float()/self.DATE_MULTIPLIER)
    def minute(self):
        return self.to_datetime().minute
    def hour(self):
        return self.to_datetime().hour
    def plus(self, delta: timedelta):
        self.datetime = self.to_datetime() + delta
        self.float = None
        return self
    def diff(self, another):
        return (self.to_datetime() - another.to_datetime())
    
def is_valid_unit(unit):
    if unit == 'tick':
        return True
    if unit[-1] in ['s', 'm', 'h', 'd', 'w']:
        return True
    return False


def interval_timedelta(interval: str) -> timedelta:
    if interval == 'tick':
        return timedelta(milliseconds=1)
    elif interval[-1] == 's':
        return timedelta(seconds= int(interval[:-1]))
    elif interval[-1] == 'm':
        return timedelta(minutes= int(interval[:-1]))
    elif interval[-1] == 'h':
        return timedelta(hours= int(interval[:-1]))
    elif interval[-1] == 'd':
        return timedelta(days= int(interval[:-1]))
    elif interval[-1] == 'w':
        return timedelta(weeks= int(interval[:-1]))
    else:
        raise ValueError(f"Invalid interval unit: {interval}")

def interval_deltaseconds(interval):
    return interval_timedelta(interval).total_seconds()


def code_from_symbol(symbol, market='future'):
    if market == 'future':
        from quant.futures.utils import future_code_from_symbol
        return future_code_from_symbol(symbol)
    else:
        return symbol