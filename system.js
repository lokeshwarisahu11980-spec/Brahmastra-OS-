// Built-in choices are also used to validate local backup imports.
export const version = "1.2.0";
export const engines = {
  Google: "https://www.google.com/search?q=",
  Bing: "https://www.bing.com/search?q=",
  DuckDuckGo: "https://duckduckgo.com/?q=",
  Brave: "https://search.brave.com/search?q=",
};
export const locales = {
  "en-US": "English (US)",
  "en-GB": "English (UK)",
  "en-IN": "English (India)",
  "de-DE": "Deutsch",
  "es-ES": "Español",
  "fr-FR": "Français",
  "pt-BR": "Português",
  "ja-JP": "日本語",
  "zh-CN": "中文",
  "ko-KR": "한국어",
};
export const zones = {
  local: "Device time",
  UTC: "UTC",
  ...Object.fromEntries(
    (
      Intl.supportedValuesOf?.("timeZone") || [
        "America/New_York",
        "America/Los_Angeles",
        "Asia/Tokyo",
        "Europe/London",
        "Asia/Kolkata",
      ]
    ).map((s) => [s, s.replaceAll("_", " ")]),
  ),
};
export const zoneName = (s) =>
  s.zone === "local"
    ? Intl.DateTimeFormat().resolvedOptions().timeZone
    : s.zone;
// Use calendar dates independent of the device location for events.
export function localParts(s, now = new Date()) {
  const fields = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", {
      timeZone: zoneName(s),
      hourCycle: "h23",
      year: "numeric",
      month: "numeric",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
      .formatToParts(now)
      .map((p) => [p.type, p.value]),
  );
  return {
    day: new Date(+fields.year, fields.month - 1, +fields.day, 12),
    time: fields.hour + ":" + fields.minute,
  };
}
export function focused(s, at = localParts(s).time) {
  const a = s.focusStart,
    b = s.focusEnd;
  return (
    s.quiet || (s.schedule && (a <= b ? at >= a && at < b : at >= a || at < b))
  );
}
export const extras = {
  display: 100,
  warm: 0,
  nightLight: false,
  colorFilter: "none",
  energy: false,
  dim: 0,
  pauseHidden: false,
  offline: false,
  zone: "local",
  locale: "en-US",
  monday: false,
  showSearch: true,
  showDate: true,
  showBell: true,
  showStatus: true,
  previews: true,
  schedule: false,
  focusStart: "22:00",
  focusEnd: "07:00",
  startup: "None",
  engine: "Google",
  searchFolders: true,
  sortFolders: false,
  spell: true,
  shortcuts: true,
  highlight: false,
  double: "Maximize",
  snap: true,
  dockClick: true,
  openMax: false,
  controlsLeft: false,
  hideLockName: false,
  lockHidden: false,
  blockMail: false,
  loopSpeed: 1,
  deviceName: "Aether Desktop",
  portrait: 0,
  unpinned: [],
  customWall: "",
};
export const choices = {
  colorFilter: {
    none: "Standard",
    "grayscale(1)": "Grayscale",
    "sepia(1)": "Sepia",
    "invert(1)": "Invert colors",
  },
  double: { Maximize: "Maximize", Minimize: "Minimize", None: "Do nothing" },
  loopSpeed: {
    0.75: "0.75×",
    1: "Normal",
    1.25: "1.25×",
    1.5: "1.5×",
    2: "2×",
  },
  dim: {
    0: "Never",
    1: "1 minute",
    3: "3 minutes",
    5: "5 minutes",
    10: "10 minutes",
  },
  idle: {
    0: "Never",
    1: "1 minute",
    5: "5 minutes",
    15: "15 minutes",
    30: "30 minutes",
  },
  wallpaperFit: {
    cover: "Fill screen",
    contain: "Fit image",
    "100% 100%": "Stretch",
  },
};
export const baseFolders = ["Projects", "Documents", "Downloads", "Pictures"];
const limits = {
  brightness: [25, 100],
  text: [100, 130],
  wall: [0, 3],
  accent: [0, 6],
  dock: [70, 115],
  display: [35, 100],
  warm: [0, 100],
  volume: [0, 100],
  portrait: [0, 5],
};
export function readBackup(input, defaults, apps) {
  const bad = () => {
    throw Error("Choose a valid Aether data backup.");
  };
  const o = JSON.parse(input);
  if (
    !o ||
    typeof o.notes !== "string" ||
    !Array.isArray(o.dirs) ||
    !Array.isArray(o.trash) ||
    !o.events ||
    Array.isArray(o.events) ||
    typeof o.events !== "object"
  )
    bad();
  const names = [...o.dirs, ...o.trash];
  if (
    !baseFolders.every((n, i) => o.dirs[i] === n) ||
    names.some((n) => typeof n !== "string" || !n.trim() || n.length > 32) ||
    new Set(names).size !== names.length
  )
    bad();
  for (const [date, event] of Object.entries(o.events))
    if (
      new Date(date).toDateString() !== date ||
      date === "Invalid Date" ||
      typeof event !== "string"
    )
      bad();
  const copy = {
    ...defaults,
    notes: o.notes,
    events: o.events,
    dirs: o.dirs,
    trash: o.trash,
  };
  const options = { ...choices, locale: locales, zone: zones, engine: engines };
  for (const [k, d] of Object.entries(defaults)) {
    if (!Object.hasOwn(o, k)) continue;
    const v = o[k];
    if (typeof v !== typeof d) bad();
    if (options[k] && !Object.hasOwn(options[k], v)) bad();
    if (
      limits[k] &&
      (!Number.isInteger(v) || v < limits[k][0] || v > limits[k][1])
    )
      bad();
    if (k === "theme" && !["auto", "light", "dark"].includes(v)) bad();
    if (k === "startup" && v !== "None" && !apps.slice(1).includes(v)) bad();
    if (
      k === "unpinned" &&
      (!Array.isArray(v) || v.some((a) => !apps.slice(1, 9).includes(a)))
    )
      bad();
    if (
      ["focusStart", "focusEnd"].includes(k) &&
      !/^([01]\d|2[0-3]):[0-5]\d$/.test(v)
    )
      bad();
    if (["profile", "deviceName"].includes(k) && (!v.trim() || v.length > 30))
      bad();
    if (k === "customWall" && v && !safePicture(v)) bad();
    copy[k] = v;
  }
  return copy;
}
export const safePicture = (v) =>
  v.length <= 2100000 &&
  /^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/]+=*$/.test(v);
