from datetime import timedelta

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
