import { version, zoneName, localParts, focused, engines } from "./system.js";
import { screenLock } from "./lock.js";
import { preferences, defaults } from "./settings.js";
import {
  createElement,
  Wifi,
  Volume2,
  BatteryFull,
  Search,
  SlidersHorizontal,
  Bell,
  ChevronRight,
  ChevronLeft,
  Navigation,
  Sun,
  Cloud,
  CloudSun,
  Folder,
  Image,
  FileText,
  Download,
  X,
  Minus,
  Square,
  Settings,
  Trash2,
  Calculator,
  Mail,
  Terminal,
  Clock,
  Moon,
  Lock,
  Maximize,
  House,
  Music,
  Play,
  Pause,
  LayoutGrid,
  CalendarDays,
  ArrowUpRight,
  FolderPlus,
  RotateCcw,
} from "lucide";
const $ = (s) => document.querySelector(s),
  icon = (i, n = 17) => {
    let e = createElement(i);
    e.setAttribute("width", n);
    e.setAttribute("height", n);
    return e.outerHTML;
  };
const btn = (a, t, label = "", cl = "") =>
  `<button class="${cl}" data-act="${a}" ${label ? 'aria-label="' + label + '" title="' + label + '"' : ""}>${t}</button>`;
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll('"', "&quot;");
const now = () => new Date();
const date = (d, o) => d.toLocaleDateString(state.locale, o);
let saved = {};
try {
  saved = JSON.parse(localStorage.aether || "{}");
} catch {}

let state = {
  ...defaults,
  theme: saved.dark ? "dark" : "light",
  notes: "",
  events: {},
  dirs: ["Projects", "Documents", "Downloads", "Pictures"],
  trash: [],
  ...saved,
};
delete state.dark;
delete state.wifi;
delete state.bluetooth;
let today = localParts(state).day,
  day = today.getDate();
function save() {
  try {
    localStorage.aether = JSON.stringify(state);
  } catch {
    prefs.message("Storage unavailable. Download a backup from Settings.");
  }
}
function folderList() {
  const list = state.dirs.map((n, i) => ({ n, i }));
  return state.sortFolders
    ? list.sort((a, b) => a.n.localeCompare(b.n, state.locale))
    : list;
}

const logo =
  '<svg width="26" height="24" viewBox="0 0 32 28" fill="white"><path d="M1 25 13 4Q16 -1 19 4L31 25H24L16 10 8 25Z"/><path d="M12 25 16 17 20 25Z"/></svg>';
const art = {
  Launcher: [
    "#a68aff,#5950ed",
    Array.from(
      { length: 9 },
      (_, i) => `<i style="opacity:${i % 3 == 1 ? 0.8 : 1}"></i>`,
    ).join(""),
  ],
  Files: ["#86edff,#0478f8", '<div class="folder"></div>'],
  Browser: ["white,#dfeaff", '<div class="compass">➤</div>'],
  Mail: ["#43d4ff,#1261f7", icon(Mail, 36)],
  Calendar: [
    "white,#eee",
    "<strong>" +
      date(today, { weekday: "short" }).toUpperCase() +
      "</strong>" +
      day,
  ],
  Photos: [
    "white,#eee",
    Array.from(
      { length: 8 },
      (_, i) =>
        `<b style="transform:rotate(${45 * i}deg);background:hsla(${i * 45},90%,55%,.77)"></b>`,
    ).join(""),
  ],
  Notes: ["#ffcc32 27%,white 28%,#fff", '<div class="lines"></div>'],
  Music: ["#ff748a,#ed124d", icon(Music, 33)],
  Terminal: ["#414450,#10111b", icon(Terminal, 34)],
  Settings: ["#e3e8f0,#8994a8", icon(Settings, 40)],
  Trash: ["#fff9,#eee7", icon(Trash2, 32)],
  Weather: ["#2086ec,#7fdfff", icon(CloudSun, 34)],
  Calculator: ["#56555f,#171726", icon(Calculator, 32)],
  Clock: ["#424358,#141523", icon(Clock, 35)],
  Help: ["#7099ff,#6454ea", "?"],
};
const apps = Object.keys(art);
const tile = (a) =>
  `<span class="tile ${a}" style="background:linear-gradient(${art[a][0]})">${art[a][1]}</span>`;
const shortcut = (a) => btn("app:" + a, tile(a) + a, "", "shortcut");
const menus = {
  Aether: ["About Aether", "Settings", "Lock screen", "Full screen"],
  File: ["New folder", "Notes", "Files", "Close window"],
  View: [
    "Show desktop",
    "Toggle widgets",
    "Toggle clock",
    "Toggle folders",
    "Full screen",
  ],
  Go: ["Files", "Projects", "Documents", "Downloads", "Pictures", "Trash"],
  Window: ["Minimize", "Maximize", "Snap left", "Snap right", "Close window"],
  Help: ["Help", "About Aether"],
};
document.body.innerHTML = `<div id="wall"></div><header>${Object.keys(menus)
  .map((m, i) => btn("menu:" + m, i ? m : logo + "<b>Aether</b>"))
  .join(
    "",
  )}<em></em>${btn("search", icon(Search), "Search")}${btn("controls", icon(Wifi) + icon(Volume2) + icon(BatteryFull, 22), "Control Center")}${btn("controls", icon(SlidersHorizontal), "Quick settings")}${btn("alerts", icon(Bell), "Notifications")}${btn("app:Calendar", '<span class="stamp"></span>')}</header>
<main><button id="hero" data-act="app:Clock"><time></time><span>${date(today, { weekday: "long", month: "long", day: "numeric" })}</span></button>
<aside></aside><section></section></main>
<footer>${apps
  .slice(0, 11)
  .map((a) => (a == "Trash" ? "<hr>" : "") + btn("dock:" + a, tile(a), a))
  .join(
    "",
  )}</footer><div id="popup" hidden></div><div id="lock" hidden></div><div id="feedback" role="status" hidden></div><div id="tint"></div><div id="shade"></div><div id="halo"></div><div id="printout"></div>`;
const temp = (n) => (state.fahrenheit ? Math.round(n * 1.8 + 32) : n);
const weather = () =>
  `<div class="row"><b>San Francisco</b>${icon(Navigation, 13)}</div><div class="row"><span class="temp">${temp(22)}°</span><em></em><div class="sky"></div></div><div class="row">Partly Cloudy<em></em><small>H:${temp(25)}° &nbsp; L:${temp(16)}°</small></div>`;
let month = new Date(today.getFullYear(), today.getMonth(), 1),
  selected = today.toDateString();
function calendar(full = false) {
  let d = full ? month : new Date(today.getFullYear(), today.getMonth(), 1),
    y = d.getFullYear(),
    m = d.getMonth(),
    start = (d.getDay() + (state.monday ? 6 : 0)) % 7;
  return `<div class="row"><b>${date(d, { month: "long" })} <span>${y}</span></b><em></em>${full ? btn("prev", icon(ChevronLeft)) + btn("today", "Today") + btn("next", icon(ChevronRight)) : icon(ChevronRight, 15)}</div><div class="grid">${Array.from({ length: 7 }, (_, i) => "<small>" + date(new Date(2024, 0, (state.monday ? 1 : 0) + i + 7), { weekday: "narrow" }) + "</small>").join("")}${Array.from(
    {
      length: Math.ceil((start + new Date(y, m + 1, 0).getDate()) / 7) * 7,
    },
    (_, i) => {
      let t = new Date(y, m, i - start + 1),
        k = t.toDateString();
      return `<span class="${m != t.getMonth() ? "muted" : ""} ${today.toDateString() == k ? "today" : ""} ${full && k == selected ? "selected" : ""}" ${full ? 'data-act="day:' + k + '"' : ""}>${t.getDate()}${state.events[k] ? "•" : ""}</span>`;
    },
  ).join("")}</div>`;
}
const folder = (name, i) =>
  btn(
    "folder:" + i,
    '<div class="folder">' +
      icon(
        [Terminal, FileText, Download, Image][
          ["Projects", "Documents", "Downloads", "Pictures"].indexOf(name)
        ] || Folder,
        21,
      ) +
      "</div>" +
      esc(name),
    "",
    "shortcut",
  );
const filters = [
  "none",
  "hue-rotate(55deg)",
  "hue-rotate(-48deg)",
  "grayscale(1)",
];
function render() {
  save();
  prefs.sync();
  tick();
  if ($("#Weather")) paint("Weather");
  if ($("#Files")) paint("Files");
  if ($("#Clock")) $("#Clock .zone").textContent = zoneName(state);
  if ($("#Calendar") && document.activeElement?.id !== "event")
    paint("Calendar");
  $("#hero span").textContent = date(today, {
    weekday: "long",
    month: "long",
    day: "numeric",
  });
  art.Calendar[1] =
    "<strong>" +
    date(today, { weekday: "short" }).toUpperCase() +
    "</strong>" +
    today.getDate();
  document
    .querySelectorAll(".tile.Calendar")
    .forEach((el) => (el.innerHTML = art.Calendar[1]));

  $("#wall").style.filter =
    (state.customWall || !state.wall ? "" : filters[state.wall]) +
    " brightness(" +
    state.brightness +
    "%)";
  $("aside").innerHTML = state.widgets
    ? (state.weather
        ? btn("app:Weather", weather(), "", "glass forecast")
        : "") +
      (state.calendar ? btn("app:Calendar", calendar(), "", "glass cal") : "")
    : "";
  $("#hero").hidden = !state.clock;
  $("section").innerHTML = state.folders
    ? folderList()
        .map(({ n, i }) => (i === 3 ? "" : folder(n, i)))
        .join("")
    : "";
}
function refreshDate() {
  const old = today;
  today = localParts(state).day;
  if (selected === old.toDateString()) {
    selected = today.toDateString();
    month = new Date(today.getFullYear(), today.getMonth(), 1);
  }
}
function tick() {
  const instant = now();
  const opts = {
    timeZone: zoneName(state),
    hour: "numeric",
    minute: "2-digit",
    hourCycle: state.military ? "h23" : "h12",
  };
  const t = instant.toLocaleTimeString("en-US", opts);
  document
    .querySelectorAll("time")
    .forEach((e) => (e.textContent = t.split(" ")[0]));
  $(".stamp").textContent =
    date(today, { weekday: "short", month: "short", day: "numeric" }) +
    "　" +
    (state.seconds
      ? instant.toLocaleTimeString("en-US", { ...opts, second: "2-digit" })
      : t);
}
const popup = $("#popup"),
  lock = $("#lock");
let z = 100,
  active,
  dir = "",
  calc = "",
  lhs,
  op,
  fresh = false,
  audio = new Audio(),
  track = "";
const guard = screenLock({ esc, btn, icon, state, action });
const prefs = preferences({
  apps,
  tile,
  guard,
  state,
  icon,
  btn,
  esc,
  save,
  render,
  audio,
  action,
});
render();
setInterval(() => {
  tick();
  if (
    now().getSeconds() === 0 ||
    (document.visibilityState === "visible" &&
      today.toDateString() !== localParts(state).day.toDateString())
  ) {
    prefs.updateClock();
    if (today.toDateString() !== localParts(state).day.toDateString()) {
      refreshDate();
      render();
    }
  }
}, 1000);
function focus(w) {
  active = w;
  w.hidden = false;
  w.style.zIndex = ++z;
  document
    .querySelectorAll("article")
    .forEach((x) => x.classList.toggle("focused", x == w));
}
function front() {
  active = [...document.querySelectorAll("article:not([hidden])")].sort(
    (a, b) => b.style.zIndex - a.style.zIndex,
  )[0];
  if (active) focus(active);
}
function openApp(a) {
  popup.hidden = true;
  if (a == "Launcher") {
    show("search");
    return;
  }
  let w = document.getElementById(a);
  if (!w) {
    w = document.createElement("article");
    w.id = a;
    let offset = (document.querySelectorAll("article").length % 5) * 20;
    w.style.left = Math.max(0, (innerWidth - 620) / 2 + offset) + "px";
    w.style.top = Math.max(42, (innerHeight - 430) / 2 + offset - 42) + "px";
    if (a === "Calculator") {
      w.style.left = Math.max(0, (innerWidth - 382) / 2) + "px";
      w.style.top = Math.max(40, (innerHeight - 522) / 2 - 26) + "px";
    }
    if (a === "Settings") {
      w.style.left = Math.max(0, (innerWidth - 944) / 2) + "px";
      w.style.top = Math.max(40, (innerHeight - 674) / 2 - 25) + "px";
    }
    w.innerHTML = `<nav>${tile(a)}${a}<em></em>${btn("Minimize", icon(Minus, 15), "Minimize") + btn("Maximize", icon(Square, 13), "Maximize") + btn("Close window", icon(X, 16), "Close")}</nav><div class="body"></div>`;
    if (state.openMax) w.classList.add("max");
    document.body.append(w);
    w.onpointerdown = (e) => {
      focus(w);
      if (
        !e.target.closest("nav") ||
        e.target.closest("button") ||
        w.classList.contains("max")
      )
        return;
      let x = e.clientX - w.offsetLeft,
        y = e.clientY - w.offsetTop;
      e.target.closest("nav").setPointerCapture(e.pointerId);
      w.onpointermove = (e) => {
        w.style.left =
          Math.max(0, Math.min(innerWidth - w.offsetWidth, e.clientX - x)) +
          "px";
        w.style.top =
          Math.max(40, Math.min(innerHeight - 145, e.clientY - y)) + "px";
      };
      w.onpointerup = (release) => {
        if (
          !state.snap ||
          !w.onpointermove ||
          Math.abs(release.clientX - e.clientX) +
            Math.abs(release.clientY - e.clientY) <
            6
        )
          return;
        if (release.clientY <= 40) action("Maximize");
        else if (innerWidth >= 620 && release.clientX <= 12)
          action("Snap left");
        else if (innerWidth >= 620 && release.clientX >= innerWidth - 12)
          action("Snap right");
      };
      w.onlostpointercapture = () => (w.onpointermove = w.onpointerup = null);
    };
    w.querySelector("nav").ondblclick = (e) => {
      if (!e.target.closest("button") && state.double !== "None")
        action(state.double);
    };
    $('[data-act="dock:' + a + '"]')?.classList.add("running");
  }
  focus(w);
  paint(a);
  if (["Notes", "Mail"].includes(a))
    w.querySelectorAll("textarea,input").forEach(
      (el) => (el.spellcheck = state.spell),
    );
}
const row = (a, i, t, r = "") =>
  btn(a, icon(i) + t + "<em></em>" + r, "", "row item");
const gallery = () =>
  filters
    .map((f, i) =>
      btn(
        "photo:" + i,
        '<div class="wall w' +
          i +
          '"></div>' +
          ["Dusk", "Ember", "Lagoon", "Silver"][i],
      ),
    )
    .join("");
function paint(a) {
  const box = $("#" + a + " .body");
  switch (a) {
    case "Files":
      box.innerHTML = `<div class="row">${btn("Files", icon(House), "Home")} ${icon(ChevronRight, 14)}<b>${esc(dir || "Home")}</b><em></em>${dir ? "" : btn("New folder", icon(FolderPlus) + " New folder")}</div><div class="gallery">${
        !dir
          ? folderList()
              .map(({ n, i }) => folder(n, i))
              .join("")
          : dir == "Pictures"
            ? gallery()
            : dir == "Documents"
              ? shortcut("Notes")
              : dir == "Projects"
                ? shortcut("Help")
                : "This folder is empty"
      }</div>`;
      break;
    case "Calendar":
      box.innerHTML =
        calendar(true) +
        "<h3>" +
        date(new Date(selected), { dateStyle: "full" }) +
        '</h3><input id="event" placeholder="Add an event or reminder" value="' +
        esc(state.events[selected] || "") +
        '">';
      break;
    case "Weather":
      box.innerHTML =
        '<div class="weather">' +
        weather() +
        '</div><h3>Five-day outlook · Sample forecast</h3><div class="outlook">' +
        [22, 23, 25, 21, 20]
          .map(
            (t, i) =>
              "<div>" +
              date(new Date(+today + i * 86400000), { weekday: "short" }) +
              icon([CloudSun, Sun, Sun, Cloud, CloudSun][i], 27) +
              temp(t) +
              "°</div>",
          )
          .join("") +
        "</div>";
      break;
    case "Clock":
      box.innerHTML =
        '<center><time></time><span class="zone">' +
        zoneName(state) +
        "</span><p>" +
        btn("toggle:military", "Switch time format") +
        "</p></center>";
      tick();
      break;
    case "Notes":
      box.innerHTML =
        '<textarea placeholder="Start writing…" aria-label="Notes">' +
        esc(state.notes) +
        "</textarea><small>Saved on this device</small>";
      break;
    case "Settings":
      prefs.draw();
      break;
    case "Photos":
      box.innerHTML =
        '<h2>Alpine collection</h2><div class="gallery">' +
        gallery() +
        "</div>";
      break;
    case "Browser":
      box.innerHTML =
        "<center>" +
        tile(a) +
        '<h2>Browse the web</h2><form id="web"><input required placeholder="Search or enter a website"><button>Go ' +
        icon(ArrowUpRight) +
        "</button></form><p>Opens in your default browser</p></center>";
      break;
    case "Mail":
      box.innerHTML =
        '<h2>New message</h2><form id="mail"><input type=email required placeholder="To"><input placeholder="Subject"><textarea placeholder="Write a message"></textarea><button>Continue in email app ' +
        icon(ArrowUpRight) +
        "</button></form>";
      break;
    case "Music":
      box.innerHTML =
        "<center>" +
        tile(a) +
        "<h2>" +
        esc(track || "Local music") +
        "</h2>" +
        (track
          ? btn("play", icon(audio.paused ? Play : Pause, 30), "Play or pause")
          : "") +
        '<p><label>Choose an audio file<input hidden id="audio" type="file" accept="audio/*"></label></p></center>';
      break;
    case "Terminal":
      box.innerHTML =
        '<pre>Aether Shell 1.0\nType help for commands.</pre><form id="shell">❯ <input autocomplete=off aria-label="Command"></form>';
      break;
    case "Trash":
      box.innerHTML =
        "<h2>Trash</h2>" +
        (state.trash
          .map((n, i) => row("restore:" + i, RotateCcw, esc(n), "Restore"))
          .join("") || "Trash is empty");
      break;
    case "Calculator":
      box.innerHTML =
        '<output aria-label="Result" aria-live="polite">' +
        esc(calc || "0") +
        '</output><div class="keys">' +
        [..."C±%÷789×456−123+0.⌫="].map((k) =>
          btn("key:" + k, k, {
            C: "Clear", "±": "Change sign", "%": "Percent", "÷": "Divide",
            "×": "Multiply", "−": "Subtract", "+": "Add", "⌫": "Backspace",
            "=": "Equals", ".": "Decimal point",
          }[k] || k),
        ).join("") +
        "</div>";
      break;
    case "Help":
      box.innerHTML =
        "<h2>Aether OS</h2><p>Desktop preview · Version " +
        version +
        "</p><p>Open the launcher with Ctrl or ⌘ + K. Double-click a title bar to maximize. Use Window to snap apps side by side.</p><p>Right-click the desktop to personalize it. Right-click a custom folder to move it to Trash.</p><p>Notes, events, folders and preferences stay in this browser. Folders are virtual. Weather uses sample data. Settings apply inside Aether. Screen PIN protects the interface only.</p>" +
        btn("Settings", "Open Settings");
      break;
  }
  if (a !== "Settings" && active?.id === a)
    box.querySelector("textarea, input:not([hidden])")?.focus();
}
function show(kind, anchor, x, y) {
  if (!popup.hidden && popup.dataset.kind == kind) {
    popup.hidden = true;
    return;
  }
  popup.hidden = false;
  popup.dataset.kind = kind;
  popup.style = "";
  popup.className = "";
  if (kind == "search") {
    popup.className = "launch";
    popup.innerHTML =
      '<input id="query" placeholder="Search apps, settings and folders…" autocomplete=off><h3>Applications</h3><div class="gallery"></div><div class="found"></div>';
    results("");
    $("#query").focus();
    return;
  }
  if (kind == "controls")
    popup.innerHTML =
      "<h3>Control Center</h3>" +
      row(
        "night",
        Moon,
        "Dark windows",
        '<i class="switch ' +
          (document.body.classList.contains("dark") ? "on" : "") +
          '"></i>',
      ) +
      prefs.sw("quiet", Bell, "Do Not Disturb") +
      prefs.sw("muted", Volume2, "Mute music") +
      prefs.sw("widgets", LayoutGrid, "Widgets") +
      prefs.sw("nightLight", Moon, "Night light") +
      prefs.range("display", Sun, "Display", 35) +
      prefs.range("volume", Volume2, "Volume") +
      row("Settings", Settings, "Settings", icon(ChevronRight));
  else if (kind == "alerts")
    popup.innerHTML =
      "<h3>Notifications</h3>" +
      (focused(state)
        ? "<p>Do Not Disturb is on</p>"
        : (state.reminders
            ? row(
                "app:Calendar",
                CalendarDays,
                esc(
                  state.events[today.toDateString()]
                    ? state.previews
                      ? state.events[today.toDateString()]
                      : "Calendar event today"
                    : "No events today",
                ),
              )
            : "") +
            (state.tips ? row("Help", Bell, "Welcome to Aether") : "") ||
          "<p>No notifications</p>");
  else if (kind == "new")
    popup.innerHTML =
      '<form id="new"><input required maxlength=32 placeholder="Folder name"><button>Create</button></form>';
  else popup.innerHTML = (menus[kind] || []).map((m) => btn(m, m)).join("");
  popup.style.left =
    Math.max(
      5,
      Math.min(
        x ?? anchor?.getBoundingClientRect().left ?? innerWidth,
        innerWidth - popup.offsetWidth - 10,
      ),
    ) + "px";
  popup.style.top =
    Math.max(5, Math.min(y ?? 42, innerHeight - popup.offsetHeight - 10)) +
    "px";
  $("#new input")?.focus();
}
function results(q) {
  let match = (s) => s.toLowerCase().includes(q.toLowerCase());
  const matches =
    apps.slice(1).filter(match).map(shortcut).join("") +
    (state.searchFolders
      ? folderList()
          .map(({ n, i }) => (match(n) ? folder(n, i) : ""))
          .join("")
      : "");
  const panels = q.trim()
    ? prefs
        .find(q)
        .map(({ title, n, i }) =>
          row("setting:" + n, i, title, icon(ChevronRight)),
        )
        .join("")
    : "";
  $("#popup .gallery").innerHTML = matches || (!panels ? "No results" : "");
  $("#popup h3").hidden = !matches;
  $("#popup .found").innerHTML = panels ? "<h3>Settings</h3>" + panels : "";
}
function calculate(k) {
  if (calc === "Error") {
    calc = "";
    op = null;
    fresh = false;
  }
  let n = Number(calc || 0);
  if (/^[0-9.]$/.test(k)) {
    if (fresh) calc = "";
    fresh = false;
    if (k === ".") {
      if (!calc.includes(".")) calc = (calc || "0") + ".";
    } else if (calc.length < 16) {
      calc = (calc === "0" ? "" : calc) + k;
    }
  } else if (k === "C") {
    calc = "";
    op = null;
    fresh = false;
  } else if (k === "⌫") {
    calc = fresh || /e/i.test(calc) ? "" : calc.slice(0, -1);
    if (calc === "-") calc = "";
    fresh = false;
  } else if (k === "±" || k === "%") {
    if (k === "±") calc = String(-n);
    else calc = String(+(n / 100).toPrecision(12));
    fresh = false;
  } else {
    if (op && !fresh) {
      n = { "+": lhs + n, "−": lhs - n, "×": lhs * n, "÷": lhs / n }[op];
      calc = Number.isFinite(n) ? String(+n.toPrecision(12)) : "Error";
    }
    lhs = n;
    op = k === "=" || !Number.isFinite(n) ? null : k;
    fresh = true;
  }
  const output = $("#Calculator output");
  if (output) {
    output.textContent = calc || "0";
    output.scrollLeft = output.scrollWidth;
  }
}
function action(a, b) {
  let [cmd, k] = a.split(":"),
    w = active;
  if (cmd === "setting") {
    openApp("Settings");
    return prefs.change("tab", k);
  }
  if (cmd == "menu") return show(k, b);
  if (["controls", "alerts", "search"].includes(a)) return show(a, b);
  popup.hidden = true;
  if (a === "refreshMusic") {
    if ($("#Music")) paint("Music");
    return;
  }
  if (a === "refreshDate") return refreshDate();
  if (state.dockClick && cmd == "dock" && w?.id == k) return action("Minimize");
  if (cmd == "app" || cmd == "dock") return openApp(k);
  if (cmd == "folder") {
    dir = state.dirs[k];
    return openApp("Files");
  }
  if (a === "night") {
    prefs.change(
      "theme",
      document.body.classList.contains("dark") ? "light" : "dark",
    );
    return show("controls");
  }
  if (cmd === "pref") return prefs.change(k, a.split(":")[2]);
  if (cmd === "toggle") {
    state[k] = !state[k];
    if (k === "monday") refreshDate();
    render();
    prefs.draw();
    if (b?.closest("#popup")) show("controls");
    return;
  }
  if (cmd == "photo") {
    $("#Photos .body").innerHTML =
      '<div class="wall large w' +
      k +
      '"></div>' +
      btn("app:Photos", "Back") +
      btn("apply:" + k, "Set wallpaper");
    return;
  }
  if (cmd == "apply") {
    return prefs.change("wall", k);
  }
  if (cmd == "key") return calculate(k);
  if (cmd == "remove" || cmd == "restore") {
    let [src, dst] =
      cmd == "remove" ? [state.dirs, state.trash] : [state.trash, state.dirs];
    dst.push(...src.splice(k, 1));
    dir = "";
    render();
    for (let id of ["Files", "Trash"]) if ($("#" + id)) paint(id);
    return;
  }
  if (["day", "prev", "next", "today"].includes(cmd)) {
    if (cmd == "day") selected = k;
    else if (cmd == "today") {
      month = new Date(today.getFullYear(), today.getMonth(), 1);
      selected = today.toDateString();
    } else month.setMonth(month.getMonth() + (cmd == "next" ? 1 : -1));
    paint("Calendar");
    return;
  }
  if (state.dirs.slice(0, 4).includes(a)) {
    dir = a;
    return openApp("Files");
  }
  if (a == "Files") dir = "";
  if (apps.includes(a)) return openApp(a);
  switch (a) {
    case "About Aether":
      openApp("Help");
      break;
    case "New folder":
      show("new");
      break;
    case "play":
      if (audio.paused)
        audio.play().catch(() => {
          track = "Unable to play this file";
          paint("Music");
        });
      else audio.pause();
      paint("Music");
      break;
    case "Full screen":
      if (document.fullscreenElement) document.exitFullscreen();
      else
        document.documentElement
          .requestFullscreen?.()
          .catch(() => openApp("Help"));
      break;
    case "Lock screen":
      document.querySelector("main").inert = true;
      document
        .querySelectorAll("article,header,footer")
        .forEach((e) => (e.inert = true));
      guard.show();
      tick();
      break;
    case "unlock":
      if (!guard.has()) guard.unlock();
      break;
    case "Show desktop":
      document.querySelectorAll("article").forEach((e) => (e.hidden = true));
      front();
      break;
    case "Toggle clock":
    case "Toggle widgets":
    case "Toggle folders":
      action("toggle:" + a.split(" ")[1]);
      break;
    case "Minimize":
      if (w) w.hidden = true;
      front();
      break;
    case "Maximize":
      w?.classList.toggle("max");
      break;
    case "Close window":
      if (w) {
        $('[data-act="dock:' + w.id + '"]')?.classList.remove("running");
        w.remove();
        front();
      }
      break;
    case "Snap left":
    case "Snap right":
      if (w) {
        w.classList.remove("max");
        Object.assign(w.style, {
          left: a == "Snap left" ? "0" : "50%",
          width: "50%",
          top: "40px",
          height: "calc(100% - 145px)",
        });
      }
      break;
  }
}
document.onclick = (e) => {
  if (!lock.hidden && !lock.contains(e.target)) return;
  let b = e.target.closest("[data-act]");
  if (b) action(b.dataset.act, b);
  else if (!popup.contains(e.target)) popup.hidden = true;
};
document.oncontextmenu = (e) => {
  if (!lock.hidden || e.target.closest("input,textarea,article")) return;
  e.preventDefault();
  let i = e.target.closest('[data-act^="folder:"]')?.dataset.act.split(":")[1];
  popup.hidden = true;
  menus.desktop = [
    "New folder",
    "Toggle widgets",
    "Settings",
    "Show desktop",
    "Lock screen",
  ];
  show("desktop", null, e.clientX, e.clientY);
  if (i >= 4) popup.innerHTML = btn("remove:" + i, "Move to Trash");
};
document.oninput = (e) => {
  let { id, value } = e.target;
  if (id == "query") results(value);
  if (id == "event") state.events[selected] = value;
  if (e.target.closest("#Notes")) state.notes = value;
  if (id === "event") render();
  else if (e.target.closest("#Notes")) save();
};
audio.onended = () => {
  if ($("#Music")) paint("Music");
};
document.onchange = (e) => {
  if (e.target.id == "audio" && e.target.files.length) {
    let f = e.target.files[0];
    URL.revokeObjectURL(audio.src);
    audio.src = URL.createObjectURL(f);
    audio.defaultPlaybackRate = state.loopSpeed;
    audio.playbackRate = state.loopSpeed;
    track = f.name;
    action("play");
  }
};
document.onsubmit = (e) => {
  e.preventDefault();
  let f = e.target,
    [v, s, m] = [...f.querySelectorAll("input,textarea")].map((i) =>
      i.value.trim(),
    );
  if (f.id == "new") {
    if (!v || [...state.dirs, ...state.trash].includes(v)) {
      f.querySelector("input").value = "";
      f.querySelector("input").placeholder = "Enter a unique name";
      return;
    }
    state.dirs.push(v);
    render();
    action("Files");
  }
  if (
    (f.id === "web" && state.offline) ||
    (f.id === "mail" && (state.offline || state.blockMail))
  ) {
    prefs.message(
      state.offline
        ? "Work offline is on in Wi-Fi & Network."
        : "Email handoff is blocked in Privacy & Security.",
    );
    return;
  }
  if (f.id == "web")
    window.open(
      /^(https?:\/\/)?[\w.-]+\.[a-z]+(\/.*)?$/i.test(v)
        ? /^https?:/i.test(v)
          ? v
          : "https://" + v
        : engines[state.engine] + encodeURIComponent(v),
      "_blank",
      "noopener",
    );
  if (f.id == "mail")
    location.href =
      "mailto:" +
      encodeURIComponent(v) +
      "?subject=" +
      encodeURIComponent(s) +
      "&body=" +
      encodeURIComponent(m);
  if (f.id == "shell") {
    let p = $("pre");
    p.textContent +=
      "\n❯ " +
      v +
      "\n" +
      ({
        help: "ls, date, clear, whoami",
        ls: state.dirs.join("  "),
        date: now().toString(),
        whoami: state.profile,
      }[v] || "Unknown command");
    if (v == "clear") p.textContent = "";
    f.reset();
    f.scrollIntoView();
  }
};
document.onkeydown = (e) => {
  if (!lock.hidden) {
    if (e.key == "Enter" && !guard.has()) action("unlock");
    return;
  }
  if (state.shortcuts && e.altKey && e.key.toLowerCase() === "d") {
    e.preventDefault();
    action("Show desktop");
    return;
  }
  if (state.shortcuts && e.key === "," && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    openApp("Settings");
    return;
  }
  if (e.key == "Escape") popup.hidden = true;
  if (e.key == "Enter" && e.target.id == "query")
    $("#popup .gallery button,#popup .found button")?.click();
  if (e.key === "Enter" && e.target.id === "findPref" && e.target.value.trim())
    $(".pane .prefsCard button")?.click();
  if (state.shortcuts && (e.metaKey || e.ctrlKey) && e.key == "k") {
    e.preventDefault();
    show("search");
  }
  if (
    active?.id == "Calculator" &&
    popup.hidden &&
    !e.ctrlKey && !e.metaKey && !e.altKey &&
    /^[0-9.=+*/%-]$|^(Enter|Backspace|Escape|Delete)$/.test(e.key)
  ) {
    e.preventDefault();
    calculate(
      { "*": "×", "/": "÷", "-": "−", Enter: "=", Backspace: "⌫", Escape: "C", Delete: "C" }[e.key] ||
        e.key,
    );
  }
};
window.onresize = () =>
  document.querySelectorAll("article").forEach((w) => {
    w.style.left =
      Math.max(0, Math.min(w.offsetLeft, innerWidth - w.offsetWidth)) + "px";
    w.style.top = Math.max(40, Math.min(w.offsetTop, innerHeight - 150)) + "px";
  });

if (location.hash === "#settings") {
  openApp("Settings");
  if (location.protocol !== "file:")
    history.replaceState(null, "", location.pathname + location.search);
} else if (state.startup !== "None" && apps.includes(state.startup))
  openApp(state.startup);
if (guard.has()) action("Lock screen");
