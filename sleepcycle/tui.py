"""Curses front end plus a plain-text fallback for pipes and `--once`."""
import argparse
import curses
import re
import sys
from datetime import datetime

from .core import (DEFAULT_LATENCY, VALID_STEPS, bedtimes, bedtimes_for_wake, fmt_duration,
                   fmt_minutes, fmt_time, next_clock, wake_times)

COL = 8  # "07:30+1" plus one space
DEFAULT_WAKE = "07:00"


def parse_cycles(text: str) -> range:
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", text)
    if not m:
        raise argparse.ArgumentTypeError("use N or A-B, e.g. 1-6")
    lo = int(m.group(1))
    hi = int(m.group(2) or lo)
    if not 1 <= lo <= hi <= 12:
        raise argparse.ArgumentTypeError("cycles must satisfy 1 <= A <= B <= 12")
    return range(lo, hi + 1)


def parse_clock(text: str) -> str:
    try:
        next_clock(datetime.now(), text)
    except ValueError:
        raise argparse.ArgumentTypeError("use HH:MM, e.g. 07:00") from None
    return text.strip()


def build_bed(now: datetime, args, width: int) -> tuple[list[str], list[str]]:
    """Header + rows listing bedtimes with wake columns. Columns that do not fit the width are dropped."""
    cycles = args.cycles
    fit = max(1, (width - 1 - COL) // COL)
    shown = range(cycles.start, min(cycles.stop, cycles.start + fit))
    today = now.date()
    head = [
        f"Now {now:%a %H:%M}  Tab mode  q quit",
        "".join([f"{'Bed at':<{COL}}", *(f"x{n:<{COL - 1}}" for n in shown)]),
        "".join([f"{'':<{COL}}", *(f"{fmt_duration(n):<{COL}}" for n in shown)]),
    ]
    rows = []
    for i, bed in enumerate(bedtimes(now, args.step, args.horizon)):
        label = "now" if i == 0 else fmt_time(bed, today)
        wakes = wake_times(bed, shown, args.latency)
        rows.append("".join([f"{label:<{COL}}", *(f"{fmt_time(w, today):<{COL}}" for w in wakes)]))
    return head, rows


def build_wake(now: datetime, hhmm: str, args) -> tuple[list[str], list[str]]:
    """Header + rows listing the bedtime for each cycle count that still lies in the future."""
    wake = next_clock(now, hhmm)
    today = now.date()
    head = [
        f"Now {now:%a %H:%M}  Tab mode  q quit",
        f"Wake {fmt_time(wake, today)}  t change  asleep in {args.latency}m",
        f"{'Cycles':<{COL}}{'Sleep':<{COL}}{'Bed at':<{COL}}{'In':<{COL}}",
    ]
    rows = [
        f"{'x' + str(n):<{COL}}{fmt_duration(n):<{COL}}{fmt_time(bed, today):<{COL}}"
        f"{fmt_minutes(int((bed - now).total_seconds() // 60)):<{COL}}"
        for n, bed in bedtimes_for_wake(wake, now, args.cycles, args.latency)
    ]
    return head, rows or ["Too late: no listed cycle count fits before that wake time."]


def prompt_wake(stdscr, current: str) -> tuple[str, str]:
    """Ask for HH:MM on the bottom line. Returns (new wake time, status message)."""
    h, w = stdscr.getmaxyx()
    stdscr.move(h - 1, 0)
    stdscr.clrtoeol()
    stdscr.addnstr(h - 1, 0, "Wake time HH:MM: ", w - 1)
    stdscr.timeout(-1)
    curses.echo()
    curses.curs_set(1)
    try:
        text = stdscr.getstr(h - 1, 17, 5).decode(errors="ignore").strip()
    finally:
        curses.noecho()
        curses.curs_set(0)
        stdscr.timeout(1000)
    if not text:
        return current, ""
    try:
        next_clock(datetime.now(), text)
    except ValueError:
        return current, f"Invalid time '{text}', use HH:MM"
    return text, ""


def run(stdscr, args) -> None:
    curses.curs_set(0)
    stdscr.timeout(1000)  # redraw each second so "now" and the future-only filter stay current
    mode, wake, status, top = ("wake" if args.wake else "bed"), args.wake or DEFAULT_WAKE, "", 0
    while True:
        h, w = stdscr.getmaxyx()
        now = datetime.now()
        head, rows = build_bed(now, args, w) if mode == "bed" else build_wake(now, wake, args)
        room = max(1, h - len(head) - 1)  # last line is reserved for prompt/status
        top = max(0, min(top, len(rows) - room))
        stdscr.erase()
        for y, line in enumerate(head + rows[top:top + room]):
            stdscr.addnstr(y, 0, line, w - 1, curses.A_BOLD if y < len(head) else curses.A_NORMAL)
        if status:
            stdscr.addnstr(h - 1, 0, status, w - 1)
        stdscr.refresh()
        key = stdscr.getch()
        if key != -1:
            status = ""
        if key in (ord("q"), 27):
            return
        if key == 9:  # Tab
            mode, top = ("wake" if mode == "bed" else "bed"), 0
        elif key == ord("t"):
            mode, top = "wake", 0
            wake, status = prompt_wake(stdscr, wake)
        elif key in (curses.KEY_DOWN, ord("j")):
            top += 1
        elif key in (curses.KEY_UP, ord("k")):
            top -= 1
        elif key == curses.KEY_NPAGE:
            top += room
        elif key == curses.KEY_PPAGE:
            top -= room


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Sleep-cycle bedtime/wake-time planner (90-minute cycles).")
    p.add_argument("-c", "--cycles", type=parse_cycles, default=parse_cycles("1-6"),
                   help="cycle counts to consider (default 1-6)")
    p.add_argument("-s", "--step", type=int, choices=VALID_STEPS, default=15,
                   help="minutes between listed bedtimes in bedtime mode (default 15)")
    p.add_argument("-H", "--horizon", type=float, default=12,
                   help="hours ahead to list in bedtime mode (default 12)")
    p.add_argument("-l", "--latency", type=int, default=DEFAULT_LATENCY,
                   help=f"minutes to fall asleep (default {DEFAULT_LATENCY})")
    p.add_argument("-w", "--wake", type=parse_clock, metavar="HH:MM",
                   help="start in wake-time mode: bedtimes for this next wake-up time")
    p.add_argument("--once", action="store_true", help="print the table and exit (no TUI)")
    args = p.parse_args(argv)

    if args.once or not sys.stdout.isatty():
        now = datetime.now()
        head, rows = build_wake(now, args.wake, args) if args.wake else build_bed(now, args, 200)
        print("\n".join(line.rstrip() for line in head + rows))
        return
    curses.wrapper(run, args)
