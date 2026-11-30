// Sleep-cycle arithmetic, free of DOM access so Node tests and the UI share one source of truth.
// Mirrors sleepcycle/core.py in the terminal version.

export const CYCLE_MIN = 90;
export const DEFAULT_LATENCY = 15; // typical minutes to fall asleep
export const VALID_STEPS = [5, 10, 15, 20, 30, 60];

const MS = 60_000;
const DAY_MS = 86_400_000;

export const range = (lo, hi) => Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);

/** `now` first, then each step boundary strictly after it; nothing in the past is ever listed. */
export function bedtimes(now, stepMin, horizonH) {
  if (!VALID_STEPS.includes(stepMin)) throw new RangeError(`step must be one of ${VALID_STEPS}`);
  const first = new Date(now);
  first.setSeconds(0, 0);
  first.setMinutes(first.getMinutes() - (first.getMinutes() % stepMin));
  let slot = first.getTime();
  while (slot <= now.getTime()) slot += stepMin * MS;
  const end = now.getTime() + horizonH * 60 * MS;
  const out = [new Date(now)];
  for (; slot <= end; slot += stepMin * MS) out.push(new Date(slot));
  return out;
}

/** Wake time after n full cycles; latencyMin models the time taken to fall asleep. */
export function wakeTimes(bed, cycles, latencyMin = 0) {
  return cycles.map((n) => new Date(bed.getTime() + (latencyMin + n * CYCLE_MIN) * MS));
}

/** Parse "H:MM"/"HH:MM" into minutes after midnight, or throw. */
export function parseClock(text) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(text).trim());
  if (!m || +m[1] > 23 || +m[2] > 59) throw new RangeError(`bad time "${text}", use HH:MM`);
  return +m[1] * 60 + +m[2];
}

/** Next occurrence of HH:MM strictly after now. */
export function nextClock(now, text) {
  const mins = parseClock(text);
  const cand = new Date(now);
  cand.setHours(Math.floor(mins / 60), mins % 60, 0, 0);
  if (cand <= now) cand.setDate(cand.getDate() + 1);
  return cand;
}

/** [{n, bed}] soonest bedtime first; bedtimes already past are dropped. */
export function bedtimesForWake(wake, now, cycles, latencyMin = 0) {
  return cycles
    .map((n) => ({ n, bed: new Date(wake.getTime() - (latencyMin + n * CYCLE_MIN) * MS) }))
    .filter(({ bed }) => bed >= now)
    .sort((a, b) => a.bed - b.bed);
}

/** True if t's time of day lies in [start, end] (minutes after midnight); a window may wrap midnight. */
export function inWindow(t, startMin, endMin) {
  const m = t.getHours() * 60 + t.getMinutes();
  return startMin <= endMin ? m >= startMin && m <= endMin : m >= startMin || m <= endMin;
}

const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** Calendar days between today and t (0 = same day). Rounded so DST days do not skew it. */
export const dayDiff = (t, today) => Math.round((startOfDay(t) - startOfDay(today)) / DAY_MS);

const pad = (n) => String(n).padStart(2, "0");

export const fmtHM = (t) => `${pad(t.getHours())}:${pad(t.getMinutes())}`;

/** HH:MM, with +N when it falls on a later calendar day than today. */
export function fmtTime(t, today) {
  const days = dayDiff(t, today);
  return fmtHM(t) + (days > 0 ? `+${days}` : "");
}

export const fmtMinutes = (minutes) => `${Math.floor(minutes / 60)}h${pad(minutes % 60)}`;
export const fmtDuration = (n) => fmtMinutes(n * CYCLE_MIN);
