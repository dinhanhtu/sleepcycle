"""Curses front end plus a plain-text fallback for pipes and `--once`."""
import argparse
import curses
import re
import sys
from datetime import datetime

from .core import DEFAULT_LATENCY, VALID_STEPS, next_clock
from .view import Line, build_bed, build_wake

DEFAULT_WAKE = "07:00"
FOOTERS = {"bed": " Tab:wake-up  t:set time  j/k:scroll  q:quit",
           "wake": " Tab:bedtimes  t:change  q:quit"}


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


def parse_window(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"([^-]+)-([^-]+)", text.strip())
    try:
        if not m:
            raise ValueError
        a, b = (datetime.strptime(g.strip(), "%H:%M") for g in m.groups())
    except ValueError:
        raise argparse.ArgumentTypeError("use HH:MM-HH:MM, e.g. 21:00-23:00") from None
    return a.hour * 60 + a.minute, b.hour * 60 + b.minute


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


def make_styles() -> dict[str, int]:
    """Colour when the terminal has it; bold/reverse/dim otherwise so the layout survives mono terminals."""
    styles = {"": curses.A_NORMAL, "head": curses.A_BOLD, "dim": curses.A_DIM,
              "title": curses.A_REVERSE | curses.A_BOLD, "foot": curses.A_REVERSE,
              "now": curses.A_BOLD, "err": curses.A_BOLD, "col": curses.A_BOLD,
              "row": curses.A_UNDERLINE, "both": curses.A_REVERSE | curses.A_BOLD}
    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        for pair, (fg, bg) in enumerate([
                (curses.COLOR_CYAN, -1), (curses.COLOR_GREEN, -1), (curses.COLOR_BLACK, curses.COLOR_YELLOW),
                (curses.COLOR_WHITE, curses.COLOR_BLUE), (curses.COLOR_YELLOW, -1),
                (curses.COLOR_RED, -1)], start=1):
            curses.init_pair(pair, fg, bg)
        pair = curses.color_pair
        styles.update(col=pair(1) | curses.A_BOLD, row=pair(2), both=pair(3) | curses.A_BOLD,
                      title=pair(4) | curses.A_BOLD, now=pair(5) | curses.A_BOLD,
                      err=pair(6) | curses.A_BOLD)
    return styles


def draw(stdscr, y: int, line: Line, width: int, styles: dict[str, int]) -> None:
    x = 0
    for text, style in line:
        if x >= width - 1:
            break
        stdscr.addnstr(y, x, text, width - 1 - x, styles[style])
        x += len(text)


def run(stdscr, args) -> None:
    curses.curs_set(0)
    stdscr.timeout(1000)  # redraw each second so "now" and the future-only filter stay current
    styles = make_styles()
    mode, wake, status, top = ("wake" if args.wake else "bed"), args.wake or DEFAULT_WAKE, "", 0
    while True:
        h, w = stdscr.getmaxyx()
        now = datetime.now()
        head, rows = build_bed(now, args, w) if mode == "bed" else build_wake(now, wake, args)
        room = max(1, h - len(head) - 1)  # last line is reserved for the footer/status
        top = max(0, min(top, len(rows) - room))
        stdscr.erase()
        for y, line in enumerate(head):
            draw(stdscr, y, line, w, styles)
        for y, line in enumerate(rows[top:top + room], start=len(head)):
            draw(stdscr, y, line, w, styles)
        text, style = (status, "err") if status else (FOOTERS[mode], "foot")
        stdscr.addnstr(h - 1, 0, text.ljust(w - 1), w - 1, styles[style])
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
    p.add_argument("--hl-cycle", type=int, default=5, metavar="N",
                   help="highlight the xN column in bedtime mode (default 5)")
    p.add_argument("--hl-window", type=parse_window, default=parse_window("21:00-23:00"),
                   metavar="HH:MM-HH:MM", help="highlight bedtimes in this window (default 21:00-23:00)")
    p.add_argument("--no-highlight", action="store_true", help="turn both highlights off")
    p.add_argument("--once", action="store_true",
                   help="print the table and exit (no TUI, no colour)")
    args = p.parse_args(argv)

    if args.once or not sys.stdout.isatty():
        now = datetime.now()
        head, rows = build_wake(now, args.wake, args) if args.wake else build_bed(now, args, 200)
        print("\n".join("".join(t for t, _ in line).rstrip() for line in head + rows))
        return
    curses.wrapper(run, args)
