import assert from "node:assert/strict";
import { test } from "node:test";
import {
  bedtimes, bedtimesForWake, fmtDuration, fmtTime, inWindow, nextClock, parseClock, range, wakeTimes,
} from "./core.js";

const at = (d, h, m, s = 0) => new Date(2026, 10, d, h, m, s); // Nov 2026, local time
const hhmm = (t) => `${t.getDate()} ${String(t.getHours()).padStart(2, "0")}:${String(t.getMinutes()).padStart(2, "0")}`;

test("bedtimes: future only, now first", () => {
  assert.deepEqual(bedtimes(at(30, 23, 7), 15, 1).map(hhmm), ["30 23:07", "30 23:15", "30 23:30", "30 23:45", "1 00:00"]);
});

test("bedtimes: now on a boundary is not duplicated", () => {
  const got = bedtimes(at(30, 23, 15, 30), 15, 0.5);
  assert.deepEqual(got.map((t) => `${hhmm(t)}:${t.getSeconds()}`), ["30 23:15:30", "30 23:30:0", "30 23:45:0"]);
});

test("bedtimes: rejects a step that does not divide the hour", () => {
  assert.throws(() => bedtimes(at(30, 23, 0), 7, 1), RangeError);
});

test("wakeTimes: multiples of 90 cross midnight", () => {
  const bed = at(30, 23, 0);
  assert.deepEqual(wakeTimes(bed, range(1, 6)).map((t) => fmtTime(t, bed)),
    ["00:30+1", "02:00+1", "03:30+1", "05:00+1", "06:30+1", "08:00+1"]);
});

test("wakeTimes: latency shifts every wake time", () => {
  assert.equal(hhmm(wakeTimes(at(30, 10, 0), [1], 15)[0]), "30 11:45");
});

test("fmtTime / fmtDuration", () => {
  assert.equal(fmtTime(at(30, 11, 30), at(30, 8, 0)), "11:30");
  assert.equal(fmtDuration(3), "4h30");
});

test("nextClock: rolls to tomorrow when passed or equal to now", () => {
  assert.equal(hhmm(nextClock(at(30, 8, 0), "07:00")), "1 07:00");
  assert.equal(hhmm(nextClock(at(30, 8, 0), "9:30")), "30 09:30");
  assert.equal(hhmm(nextClock(at(30, 7, 0), "07:00")), "1 07:00");
});

test("parseClock rejects garbage", () => {
  for (const bad of ["25:00", "7:5", "abc", "", "12:60"]) assert.throws(() => parseClock(bad), RangeError);
});

test("bedtimesForWake: subtracts cycles and latency, drops past, soonest first", () => {
  const wake = at(31, 7, 0);
  const got = bedtimesForWake(wake, at(30, 21, 0), range(4, 6), 15).map(({ n, bed }) => [n, hhmm(bed)]);
  assert.deepEqual(got, [[6, "30 21:45"], [5, "30 23:15"], [4, "1 00:45"]]);
  assert.deepEqual(bedtimesForWake(wake, at(30, 22, 0), range(1, 6), 15).map(({ n }) => n), [5, 4, 3, 2, 1]);
});

test("inWindow: inclusive bounds and midnight wrap", () => {
  const w = [21 * 60, 23 * 60];
  assert.deepEqual([[20, 59], [21, 0], [23, 0], [23, 1]].map(([h, m]) => inWindow(at(30, h, m), ...w)), [false, true, true, false]);
  const wrap = [23 * 60, 60];
  assert.deepEqual([[22, 59], [23, 30], [0, 30], [1, 1]].map(([h, m]) => inWindow(at(30, h, m), ...wrap)), [false, true, true, false]);
});
