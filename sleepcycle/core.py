"""Sleep-cycle arithmetic, free of I/O so the TUI and --once share one source of truth."""
from datetime import date, datetime, timedelta

CYCLE = timedelta(minutes=90)
VALID_STEPS = (5, 10, 15, 20, 30, 60)
DEFAULT_LATENCY = 15  # typical minutes to fall asleep


def bedtimes(now: datetime, step_min: int, horizon_h: float) -> list[datetime]:
    """`now` first, then each step boundary strictly after it; nothing in the past is ever listed."""
    if step_min not in VALID_STEPS:
        raise ValueError(f"step must be one of {VALID_STEPS}")
    slot = now.replace(minute=now.minute - now.minute % step_min, second=0, microsecond=0)
    while slot <= now:
        slot += timedelta(minutes=step_min)
    end = now + timedelta(hours=horizon_h)
    out = [now]
    while slot <= end:
        out.append(slot)
        slot += timedelta(minutes=step_min)
    return out


def wake_times(bed: datetime, cycles: range, latency_min: int = 0) -> list[datetime]:
    """Wake time after n full cycles; latency_min models the time taken to fall asleep."""
    return [bed + timedelta(minutes=latency_min) + n * CYCLE for n in cycles]


def next_clock(now: datetime, hhmm: str) -> datetime:
    """Next occurrence of HH:MM strictly after now. Raises ValueError on bad input."""
    t = datetime.strptime(hhmm.strip(), "%H:%M")
    cand = now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    return cand if cand > now else cand + timedelta(days=1)


def bedtimes_for_wake(wake: datetime, now: datetime, cycles: range,
                      latency_min: int = 0) -> list[tuple[int, datetime]]:
    """(cycle count, bedtime) pairs, soonest bedtime first; bedtimes already past are dropped."""
    out = [(n, wake - timedelta(minutes=latency_min) - n * CYCLE) for n in cycles]
    return sorted((x for x in out if x[1] >= now), key=lambda x: x[1])


def fmt_time(t: datetime, today: date) -> str:
    """HH:MM, with +N when it falls on a later calendar day than today."""
    days = (t.date() - today).days
    return t.strftime("%H:%M") + (f"+{days}" if days > 0 else "")


def fmt_minutes(minutes: int) -> str:
    return f"{minutes // 60}h{minutes % 60:02d}"


def fmt_duration(n: int) -> str:
    return fmt_minutes(n * 90)


def in_window(t: datetime, start_min: int, end_min: int) -> bool:
    """True if t's time of day lies in [start, end] (minutes after midnight); a window may wrap midnight."""
    m = t.hour * 60 + t.minute
    return start_min <= m <= end_min if start_min <= end_min else m >= start_min or m <= end_min
