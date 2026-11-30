"""Table construction with no curses dependency.

A line is a list of (text, style) segments so the TUI can colour cells while plain output just joins the text.
Styles: "" normal, head, dim, title, now, err, col (highlighted cycle column), row (bedtime inside the
highlight window), both (their crossing).
"""
from datetime import datetime

from .core import (bedtimes, bedtimes_for_wake, fmt_duration, fmt_minutes, fmt_time, in_window,
                   next_clock, wake_times)

COL = 8  # "07:30+1" plus one space
MIN_BAR = 26
Line = list[tuple[str, str]]


def style_of(col: bool, row: bool, later: bool = False, base: str = "") -> str:
    """Highlights win over the base style; times on a later calendar day are dimmed."""
    if col and row:
        return "both"
    if col:
        return "col"
    if row:
        return "row"
    return "dim" if later else base


def bar(left: str, right: str, width: int) -> Line:
    text = f" {left}".ljust(max(0, width - len(right) - 1)) + right + " "
    return [(text[:width], "title")]


def rule(width: int) -> Line:
    return [("─" * width, "dim")]


def build_bed(now: datetime, args, width: int) -> tuple[list[Line], list[Line]]:
    """Bedtimes with wake columns. Columns that do not fit the width are dropped."""
    cycles = args.cycles
    fit = max(1, (width - 1 - COL) // COL)
    shown = range(cycles.start, min(cycles.stop, cycles.start + fit))
    today = now.date()
    hl = None if args.no_highlight else args.hl_cycle
    bar_w = min(max(COL * (1 + len(shown)), MIN_BAR), width - 1)
    head: list[Line] = [
        bar("Bedtimes", f"{now:%a %H:%M}", bar_w),
        [(f"{'Bed at':<{COL}}", "head"),
         *((f"x{n:<{COL - 1}}", style_of(n == hl, False, base="head")) for n in shown)],
        [(f"{'':<{COL}}", ""),
         *((f"{fmt_duration(n):<{COL}}", style_of(n == hl, False, base="dim")) for n in shown)],
        rule(bar_w),
    ]
    rows: list[Line] = []
    for i, bed in enumerate(bedtimes(now, args.step, args.horizon)):
        row = not args.no_highlight and in_window(bed, *args.hl_window)
        label = "now" if i == 0 else fmt_time(bed, today)
        wakes = wake_times(bed, shown, args.latency)
        rows.append([
            (f"{label:<{COL}}", style_of(False, row, bed.date() > today, "now" if i == 0 else "")),
            *((f"{fmt_time(w, today):<{COL}}", style_of(n == hl, row, w.date() > today))
              for n, w in zip(shown, wakes)),
        ])
    return head, rows


def build_wake(now: datetime, hhmm: str, args) -> tuple[list[Line], list[Line]]:
    """The bedtime for each cycle count that still lies in the future."""
    wake = next_clock(now, hhmm)
    today = now.date()
    bar_w = 4 * COL
    head: list[Line] = [
        bar(f"Wake-up {fmt_time(wake, today)}", f"{now:%a %H:%M}", bar_w),
        [(f"Falling asleep takes {args.latency} min", "dim")],
        [(f"{'Cycles':<{COL}}{'Sleep':<{COL}}{'Bed at':<{COL}}{'In':<{COL}}", "head")],
        rule(bar_w),
    ]
    rows: list[Line] = [
        [(f"{'x' + str(n):<{COL}}{fmt_duration(n):<{COL}}", ""),
         (f"{fmt_time(bed, today):<{COL}}", style_of(False, False, bed.date() > today)),
         (f"{fmt_minutes(int((bed - now).total_seconds() // 60)):<{COL}}", "")]
        for n, bed in bedtimes_for_wake(wake, now, args.cycles, args.latency)
    ]
    return head, rows or [[("Too late for these cycles.", "err")]]
