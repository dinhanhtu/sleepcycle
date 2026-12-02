import {
  DEFAULT_LATENCY, VALID_STEPS, bedtimes, bedtimesForWake, dayDiff, fmtDuration, fmtHM, fmtMinutes, inWindow,
  nextClock, parseClock, range, wakeTimes,
} from "./core.js";

const KEY = "sleepcycle:v1";
const DEFAULTS = {
  latency: DEFAULT_LATENCY, lo: 1, hi: 6, step: 15, horizon: 12,
  hlOn: true, hlCycle: 5, hlStart: "21:00", hlEnd: "23:00", wake: "07:00", tab: "bed",
};

const clampInt = (v, lo, hi, fallback) => {
  const n = Number.parseInt(v, 10);
  return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : fallback;
};
const validClock = (v, fallback) => {
  try { parseClock(v); return v; } catch { return fallback; }
};

/** Settings come from localStorage and form fields, so every field is clamped to a safe value. */
function sanitize(raw) {
  const s = { ...DEFAULTS, ...raw };
  const lo = clampInt(s.lo, 1, 12, DEFAULTS.lo);
  return {
    latency: clampInt(s.latency, 0, 120, DEFAULTS.latency),
    lo,
    hi: clampInt(s.hi, lo, 12, Math.max(lo, DEFAULTS.hi)),
    step: VALID_STEPS.includes(Number(s.step)) ? Number(s.step) : DEFAULTS.step,
    horizon: clampInt(s.horizon, 1, 24, DEFAULTS.horizon),
    hlOn: Boolean(s.hlOn),
    hlCycle: clampInt(s.hlCycle, 1, 12, DEFAULTS.hlCycle),
    hlStart: validClock(s.hlStart, DEFAULTS.hlStart),
    hlEnd: validClock(s.hlEnd, DEFAULTS.hlEnd),
    wake: validClock(s.wake, DEFAULTS.wake),
    tab: s.tab === "wake" ? "wake" : "bed",
  };
}

function load() {
  try { return sanitize(JSON.parse(localStorage.getItem(KEY))); } catch { return sanitize({}); }
}
/** Only exists inside the Android app: its home-screen widget cannot read localStorage. */
function syncNative() { window.SleepWheelNative?.setLatency(state.latency); }

/** The Android app also exposes setAlarm; in a normal browser there is no way to set an alarm, so the UI stays hidden. */
const nativeAlarm = typeof window.SleepWheelNative?.setAlarm === "function";
function setAlarm(hhmm) {
  const [hour, minute] = hhmm.split(":").map(Number);
  window.SleepWheelNative.setAlarm(hour, minute);
}

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* private mode: settings just won't persist */ }
  syncNative();
}

let state = load();
const $ = (id) => document.getElementById(id);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

/** HH:MM plus a small +N for later calendar days; text nodes only, never innerHTML. */
function timeNode(t, today) {
  const frag = document.createDocumentFragment();
  frag.append(fmtHM(t));
  const days = dayDiff(t, today);
  if (days > 0) frag.append(el("span", "day", `+${days}`));
  return frag;
}

const cell = (tag, className, ...children) => {
  const node = el(tag, className);
  node.append(...children);
  return node;
};

function renderBed(now) {
  const cycles = range(state.lo, state.hi);
  const [winStart, winEnd] = [parseClock(state.hlStart), parseClock(state.hlEnd)];
  const isCol = (n) => state.hlOn && n === state.hlCycle;

  const header = el("tr");
  const corner = cell("th", "", "Bed at");
  corner.scope = "col";
  header.append(corner);
  for (const n of cycles) {
    const th = cell("th", isCol(n) ? "col" : "", `x${n}`, el("small", "", fmtDuration(n)));
    th.scope = "col";
    header.append(th);
  }
  $("bed-head").replaceChildren(header);

  const rows = bedtimes(now, state.step, state.horizon).map((bed, i) => {
    const inWin = state.hlOn && inWindow(bed, winStart, winEnd);
    const tr = el("tr", inWin ? "win" : "");
    const head = i === 0 ? cell("th", "now", "now") : cell("th", "", timeNode(bed, now));
    head.scope = "row";
    tr.append(head);
    wakeTimes(bed, cycles, state.latency).forEach((wake, k) => {
      const col = isCol(cycles[k]);
      const cls = [col && "col", col && inWin && "cross", dayDiff(wake, now) > 0 && "later"].filter(Boolean).join(" ");
      const td = cell("td", cls, timeNode(wake, now));
      if (nativeAlarm) {
        td.dataset.wake = fmtHM(wake);
        td.dataset.info = `${i === 0 ? "Bed now" : `Bed at ${fmtHM(bed)}`} · x${cycles[k]} · ${fmtDuration(cycles[k])}`;
      }
      tr.append(td);
    });
    return tr;
  });
  $("bed-body").replaceChildren(...rows);
}

function renderWake(now) {
  const wake = nextClock(now, state.wake);
  const when = dayDiff(wake, now) > 0 ? "tomorrow" : "today";
  $("wake-summary").textContent = `Wake-up ${fmtHM(wake)} ${when}. xN = N cycles of 90 min; falling asleep takes ${state.latency} min.`;
  if (nativeAlarm) {
    $("set-alarm").dataset.wake = fmtHM(wake);
    $("set-alarm").textContent = `Set alarm for ${fmtHM(wake)}`;
  }

  const items = bedtimesForWake(wake, now, range(state.lo, state.hi), state.latency).map(({ n, bed }) => {
    const li = el("li", state.hlOn && n === state.hlCycle ? "hl" : "");
    const bedEl = el("time", "bed");
    bedEl.append(timeNode(bed, now));
    li.append(
      bedEl,
      el("span", "meta", `x${n} · ${fmtDuration(n)}`),
      el("span", "in", `in ${fmtMinutes(Math.floor((bed - now) / 60_000))}`),
    );
    return li;
  });
  $("wake-list").replaceChildren(...(items.length ? items : [el("li", "empty", "Too late for these cycles.")]));
}

function render(now = new Date()) {
  $("clock").textContent = `${now.toLocaleDateString(undefined, { weekday: "short" })} ${fmtHM(now)}`;
  if (state.tab === "bed") renderBed(now);
  else renderWake(now);
}

function applyTab(focus = false) {
  for (const name of ["bed", "wake"]) {
    const selected = state.tab === name;
    const tab = $(`tab-${name}`);
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    $(`panel-${name}`).hidden = !selected;
    if (selected && focus) tab.focus();
  }
  render();
}

function selectTab(name, focus = false) {
  state.tab = name;
  save();
  applyTab(focus);
}

function bindTabs() {
  $("tab-bed").addEventListener("click", () => selectTab("bed"));
  $("tab-wake").addEventListener("click", () => selectTab("wake"));
  document.querySelector(".tabs").addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") selectTab(state.tab === "bed" ? "wake" : "bed", true);
  });
}

function fillSettings() {
  const form = $("settings");
  for (const [name, value] of Object.entries(state)) {
    const field = form.elements[name];
    if (!field) continue;
    if (field.type === "checkbox") field.checked = value;
    else field.value = value;
  }
  $("wake-time").value = state.wake;
}

function bindSettings() {
  const form = $("settings");
  form.addEventListener("input", () => {
    const data = Object.fromEntries(new FormData(form));
    state = sanitize({ ...state, ...data, hlOn: form.elements.hlOn.checked });
    save();
    render();
  });
  $("wake-time").addEventListener("input", (e) => {
    state = sanitize({ ...state, wake: e.target.value });
    save();
    render();
  });
}

function bindAlarm() {
  if (!nativeAlarm) return;
  const dialog = $("alarm-dialog");
  $("set-alarm").hidden = false;
  $("alarm-hint").hidden = false;
  $("set-alarm").addEventListener("click", (e) => setAlarm(e.currentTarget.dataset.wake));
  // Delegated: the table body is rebuilt every minute.
  $("bed-body").addEventListener("click", (e) => {
    const td = e.target.closest("td[data-wake]");
    if (!td) return;
    dialog.dataset.wake = td.dataset.wake;
    $("alarm-title").textContent = `Set alarm for ${td.dataset.wake}?`;
    $("alarm-info").textContent = td.dataset.info;
    dialog.showModal();
  });
  dialog.addEventListener("close", () => {
    const chosen = dialog.returnValue; // Esc and the back gesture leave it empty
    dialog.returnValue = "";
    if (chosen === "set") setAlarm(dialog.dataset.wake);
  });
}

let timer;
function tick() {
  render();
  clearTimeout(timer);
  timer = setTimeout(tick, 60_000 - (Date.now() % 60_000) + 100); // wake up just after the minute changes
}

function showApkOnDesktop() {
  const isMobile = Boolean(window.SleepWheelNative)
    || matchMedia("(display-mode: standalone)").matches
    || matchMedia("(pointer: coarse)").matches
    || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  if (!isMobile) $("apk-link").hidden = false;
}

syncNative();
bindTabs();
bindSettings();
bindAlarm();
showApkOnDesktop();
fillSettings();
applyTab();
tick();
document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
