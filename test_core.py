import unittest
from datetime import datetime

from sleepcycle.core import (bedtimes, bedtimes_for_wake, fmt_duration, fmt_time, in_window, next_clock,
                             wake_times)


class BedtimesTest(unittest.TestCase):
    def test_future_only_and_now_first(self):
        now = datetime(2026, 11, 30, 23, 7)
        got = [t.strftime("%d %H:%M") for t in bedtimes(now, 15, 1)]
        self.assertEqual(got, ["30 23:07", "30 23:15", "30 23:30", "30 23:45", "01 00:00"])

    def test_now_on_boundary_is_not_duplicated(self):
        now = datetime(2026, 11, 30, 23, 15, 30)
        got = bedtimes(now, 15, 0.5)
        self.assertEqual([t.strftime("%H:%M:%S") for t in got], ["23:15:30", "23:30:00", "23:45:00"])

    def test_rejects_step_that_does_not_divide_hour(self):
        with self.assertRaises(ValueError):
            bedtimes(datetime(2026, 11, 30, 23, 0), 7, 1)


class WakeTimesTest(unittest.TestCase):
    def test_multiples_of_90_cross_midnight(self):
        bed = datetime(2026, 11, 30, 23, 0)
        got = [fmt_time(t, bed.date()) for t in wake_times(bed, range(1, 7))]
        self.assertEqual(got, ["00:30+1", "02:00+1", "03:30+1", "05:00+1", "06:30+1", "08:00+1"])

    def test_latency_shifts_every_wake_time(self):
        bed = datetime(2026, 11, 30, 10, 0)
        self.assertEqual(wake_times(bed, range(1, 2), 15)[0], datetime(2026, 11, 30, 11, 45))

    def test_same_day_has_no_suffix_and_duration_format(self):
        t = datetime(2026, 11, 30, 11, 30)
        self.assertEqual(fmt_time(t, t.date()), "11:30")
        self.assertEqual(fmt_duration(3), "4h30")


class WakeModeTest(unittest.TestCase):
    def test_next_clock_rolls_to_tomorrow_when_passed(self):
        now = datetime(2026, 11, 30, 8, 0)
        self.assertEqual(next_clock(now, "07:00"), datetime(2026, 12, 1, 7, 0))
        self.assertEqual(next_clock(now, "9:30"), datetime(2026, 11, 30, 9, 30))

    def test_next_clock_equal_to_now_means_tomorrow(self):
        now = datetime(2026, 11, 30, 7, 0)
        self.assertEqual(next_clock(now, "07:00"), datetime(2026, 12, 1, 7, 0))

    def test_next_clock_rejects_garbage(self):
        with self.assertRaises(ValueError):
            next_clock(datetime(2026, 11, 30, 8, 0), "25:99")

    def test_bedtimes_subtract_cycles_and_latency(self):
        now = datetime(2026, 11, 30, 21, 0)
        wake = datetime(2026, 12, 1, 7, 0)
        got = [(n, b.strftime("%d %H:%M")) for n, b in bedtimes_for_wake(wake, now, range(4, 7), 15)]
        self.assertEqual(got, [(6, "30 21:45"), (5, "30 23:15"), (4, "01 00:45")])

    def test_past_bedtimes_are_dropped_and_order_is_soonest_first(self):
        now = datetime(2026, 11, 30, 22, 0)
        wake = datetime(2026, 12, 1, 7, 0)
        got = [n for n, _ in bedtimes_for_wake(wake, now, range(1, 7), 15)]
        self.assertEqual(got, [5, 4, 3, 2, 1])


class InWindowTest(unittest.TestCase):
    def test_inclusive_bounds(self):
        w = (21 * 60, 23 * 60)
        at = lambda h, m: datetime(2026, 11, 30, h, m)  # noqa: E731
        self.assertEqual([in_window(at(*t), *w) for t in [(20, 59), (21, 0), (23, 0), (23, 1)]],
                         [False, True, True, False])

    def test_window_wrapping_midnight(self):
        w = (23 * 60, 1 * 60)
        at = lambda h, m: datetime(2026, 11, 30, h, m)  # noqa: E731
        self.assertEqual([in_window(at(*t), *w) for t in [(22, 59), (23, 30), (0, 30), (1, 1)]],
                         [False, True, True, False])


if __name__ == "__main__":
    unittest.main()
