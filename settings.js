import { panels, sections, hues, moreTabs } from "./panels.js";
import {
  extras,
  focused,
  localParts,
  zoneName,
  choices,
  locales,
  zones,
  readBackup,
  safePicture,
} from "./system.js";
import { hardware } from "./hardware.js";
import { Languages } from "lucide";
import {
  Palette,
  Monitor,
  Volume2,
  Bell,
  Clock,
  Accessibility,
  HardDrive,
  Lock,
  Search,
  Check,
  Sun,
  AudioLines,
  CloudSun,
  LayoutGrid,
  Folder,
  CalendarDays,
  EyeOff,
  Moon,
  Contrast,
  Type,
  MousePointer2,
  Timer,
  ChevronRight,
  Wifi,
  UserRound,
  Image,
  PanelBottom,
  VolumeX,
  MapPin,
} from "lucide";

export const defaults = {
  ...extras,
  accent: 0,
  theme: "light",
  dock: 100,
  magnify: true,
  weather: true,
  calendar: true,
  seconds: false,
  fahrenheit: false,
  muted: false,
  loop: false,
  quiet: false,
  reminders: true,
  tips: true,
  solid: false,
  contrast: false,
  reduced: false,
  text: 100,
  idle: 0,
  profile: "Guest",
  wallpaperFit: "cover",
  clock: true,
  widgets: true,
  folders: true,
  military: false,
  wall: 0,
  volume: 65,
  brightness: 100,
};
const colors = [
  "#6451de",
  "#1768da",
  "#087e85",
  "#218245",
  "#bc5612",
  "#cf3664",
  "#645f76",
];
const colorNames = [
  "Violet",
  "Blue",
  "Teal",
  "Green",
  "Orange",
  "Rose",
  "Graphite",
];
const system = matchMedia("(prefers-color-scheme: dark)");
export function preferences({
  state,
  icon,
  btn,
  esc,
  save,
  render,
  audio,
  apps,
  tile,
  guard,
  action,
}) {
  const $ = (s) => document.querySelector(s);
  let tab = 8,
    query = "",
    last = Date.now();
  const tabs = [
    [
      "Appearance",
      Palette,
      "theme light dark auto accent color wallpaper background brightness fit",
    ],
    [
      "Desktop & Dock",
      Monitor,
      "folders widgets weather calendar dock size magnification magnify hover clock icons",
    ],
    ["Sound", Volume2, "music audio volume mute playback repeat"],
    [
      "Notifications",
      Bell,
      "do not disturb calendar events reminders welcome tips",
    ],
    [
      "Language & Time",
      Clock,
      "hour format seconds date temperature fahrenheit celsius timezone time zone region first day week monday locale",
    ],
    [
      "Account & Lock",
      UserRound,
      "accounts local profile name user avatar picture idle timer automatic screen pin sign in password login lock",
    ],
    ["Accessibility", Accessibility, "text size contrast transparency motion"],
    [
      "Storage & Backup",
      HardDrive,
      "storage reset export backup restore import trash data",
    ],
    ...moreTabs,
  ];
  const group = (title, body) =>
    "<h4>" + title + '</h4><div class="prefsCard">' + body + "</div>";
  const line = (i, title, control) =>
    '<div class="prefLine">' +
    icon(i, 18) +
    "<span>" +
    title +
    "</span>" +
    control +
    "</div>";
  const sw = (k, i, t) =>
    `<button class="prefLine" data-act="toggle:${k}" role="switch" aria-checked="${state[k]}">${icon(i, 18)}<span>${t}</span><i class="switch ${state[k] ? "on" : ""}"></i></button>`;
  const range = (k, i, t, min = 0, max = 100, step = 1) =>
    line(
      i,
      t,
      `<input type="range" aria-label="${t}" data-range="${k}" min="${min}" max="${max}" step="${step}" value="${state[k]}"><output data-value="${k}">${state[k]}%</output>`,
    );
  const select = (k, i, t, opts) =>
    line(
      i,
      t,
      '<select aria-label="' +
        t +
        '" data-select="' +
        k +
        '">' +
        Object.entries(opts)
          .map(
            ([v, l]) =>
              '<option value="' +
              v +
              '" ' +
              (state[k] == v ? "selected" : "") +
              ">" +
              l +
              "</option>",
          )
          .join("") +
        "</select>",
    );
  const note = (t) => '<p class="hint">' + t + "</p>";
  const go = (a, i, t) =>
    btn(a, icon(i) + t + "<em></em>" + icon(ChevronRight), "", "prefLine");
  const hw = hardware({ state, esc, line, btn, draw }),
    info = hw.info;
  const extra = panels({
    state,
    icon,
    btn,
    esc,
    group,
    line,
    sw,
    range,
    select,
    note,
    go,
    apps,
    tile,
    tabs,
    info,
  });
  const order = sections.flatMap(([_, ids]) => ids);
  function page() {
    switch (tab) {
      case 0:
        return (
          `<div class="themes">${["light", "dark", "auto"].map((v, i) => `<button data-act="pref:theme:${v}" aria-pressed="${v === state.theme}"><div class="wall w${state.wall} sample ${v}"><i></i><b></b></div>${["Light", "Dark", "Auto"][i]}</button>`).join("")}</div>` +
          group(
            "Accent color",
            '<div class="swatches">' +
              colors
                .map(
                  (c, i) =>
                    `<button aria-label="${colorNames[i]}" aria-pressed="${state.accent == i}" style="background:${c}" data-act="pref:accent:${i}">${state.accent == i ? icon(Check, 15) : ""}</button>`,
                )
                .join("") +
              "</div>",
          ) +
          '<h4>Wallpaper</h4><div class="walls">' +
          ["Dusk", "Ember", "Lagoon", "Silver"]
            .map(
              (n, i) =>
                `<button aria-label="${n}" aria-pressed="${!state.customWall && state.wall == i}" data-act="pref:wall:${i}"><div class="wall w${i}"></div>${n}</button>`,
            )
            .join("") +
          "</div>" +
          '<div class="prefsCard">' +
          extra.picker(
            "picture",
            state.customWall
              ? "Replace custom wallpaper"
              : "Choose photo (up to 1.5 MB)",
            "image/jpeg,image/png,image/webp",
          ) +
          (state.customWall
            ? go("pref:clearWall", Image, "Remove custom photo")
            : "") +
          range("brightness", Sun, "Wallpaper brightness", 25) +
          select("wallpaperFit", Image, "Wallpaper fit", {
            cover: "Fill screen",
            contain: "Fit image",
            "100% 100%": "Stretch",
          }) +
          "</div>"
        );
      case 1:
        return (
          group(
            "Desktop",
            sw("clock", Clock, "Show clock") +
              sw("folders", Folder, "Show folders") +
              sw("widgets", LayoutGrid, "Show widgets") +
              (state.widgets
                ? sw("weather", CloudSun, "Weather widget") +
                  sw("calendar", CalendarDays, "Calendar widget")
                : ""),
          ) +
          note(
            "The calendar widget hides on small screens to keep your desktop clear.",
          ) +
          group(
            "Dock",
            range("dock", PanelBottom, "Icon size", 70, 115, 5) +
              sw("magnify", MousePointer2, "Magnify on hover") +
              go("pref:tab:14", LayoutGrid, "Choose pinned apps"),
          )
        );
      case 2:
        return (
          group(
            "Music playback",
            range("volume", Volume2, "Volume") +
              sw("muted", VolumeX, "Mute audio") +
              sw("loop", AudioLines, "Repeat track") +
              select("loopSpeed", Timer, "Playback speed", choices.loopSpeed) +
              (audio.setSinkId && navigator.mediaDevices?.selectAudioOutput
                ? go(
                    "pref:output",
                    Volume2,
                    "Choose audio output for this session",
                  )
                : "") +
              go("app:Music", Volume2, "Open Music"),
          ) +
          note(
            "These controls apply to audio played in Aether. Choose a local file in Music to listen.",
          )
        );
      case 3:
        return (
          group(
            "Notification Center",
            sw("quiet", Moon, "Do Not Disturb") +
              sw("reminders", CalendarDays, "Today’s calendar event") +
              sw("tips", Bell, "Welcome tips") +
              sw("previews", EyeOff, "Show notification text") +
              extra.link(19) +
              go("alerts", Bell, "View notifications"),
          ) +
          note(
            "Do Not Disturb hides notifications and their indicator until you turn it off.",
          )
        );
      case 4:
        return (
          group(
            "Time",
            sw("military", Clock, "24-hour time") +
              sw("seconds", Timer, "Show seconds in menu bar") +
              select("zone", MapPin, "Time zone", zones),
          ) +
          group(
            "Region",
            select("locale", Languages, "Date language & region", locales) +
              sw("monday", CalendarDays, "Start week on Monday") +
              sw("fahrenheit", CloudSun, "Use Fahrenheit") +
              go("app:Weather", CloudSun, "View sample forecast"),
          ) +
          note(
            "Date formats apply to the calendar, desktop and menu bar. The interface language is English.",
          )
        );
      case 5:
        return (
          group(
            "Local profile",
            extra.names() +
              line(
                UserRound,
                "Display name",
                '<input id="displayName" aria-label="Display name" maxlength="30" value="' +
                  esc(state.profile) +
                  '">',
              ) +
              sw("hideLockName", EyeOff, "Hide name on lock screen"),
          ) +
          group(
            "Screen lock",
            select("idle", Timer, "Lock after inactivity", choices.idle) +
              sw("lockHidden", Lock, "Lock when tab is hidden") +
              go("Lock screen", Lock, "Lock now"),
          ) +
          guard.form() +
          note(
            (guard.has() ? "PIN protection is on." : "No screen PIN is set.") +
              " A PIN only covers this desktop. Local data and backups are unencrypted. Use your device lock for security.",
          ) +
          extra.routes(
            "Accounts › Sign-in options",
            "Users & Groups or Touch ID & Password",
          )
        );
      case 6:
        return (
          group(
            "Display",
            range("text", Type, "App text size", 100, 130, 5) +
              sw("solid", EyeOff, "Reduce transparency") +
              sw("contrast", Contrast, "Increase contrast"),
          ) +
          group("Motion", sw("reduced", MousePointer2, "Reduce motion")) +
          note("Reduce motion also disables dock magnification.")
        );
      default:
        return extra.render(tab);
    }
  }
  function find(q) {
    const terms = q.trim().toLowerCase().replaceAll("‑", "-").split(/\s+/);
    return tabs.flatMap(([title, i, tags], n) =>
      terms.every((word) => (title + " " + tags).toLowerCase().includes(word))
        ? [{ title, i, n }]
        : [],
    );
  }
  function content() {
    if (!query.trim())
      return "<h2>" + (tab === 8 ? "Home" : tabs[tab][0]) + "</h2>" + page();
    const hits = find(query)
      .map(({ title, i, n }) => go("pref:tab:" + n, i, title))
      .join("");
    return (
      "<h2>Search results</h2>" +
      (hits
        ? '<div class="prefsCard">' + hits + "</div>"
        : note("No matching settings. Try “wallpaper” or “sound”."))
    );
  }
  function draw(reset = false) {
    const box = $("#Settings .body");
    if (!box) return;
    const scroll = reset ? 0 : box.querySelector(".pane")?.scrollTop || 0;
    const old = box.querySelector(".railNav")?.scrollTop || 0;
    const cur = box.contains(document.activeElement)
      ? document.activeElement
      : null;
    const attr =
      cur &&
      ["data-act", "data-select", "data-range"].find((k) =>
        cur.hasAttribute(k),
      );
    const railItem = (n) =>
      n === 5
        ? `<button data-act="pref:tab:5" aria-current="${!query && tab === 5}" class="profile"><i>${icon(UserRound, 20)}</i><span><b id="profileLabel">${esc(state.profile)}</b><small>Account & Lock</small></span></button>`
        : `<button data-act="pref:tab:${n}" aria-current="${!query && tab === n}"><i style="background:${hues[n]}">${icon(tabs[n][1], 16)}</i>${tabs[n][0]}</button>`;
    box.innerHTML = `<div class="rail"><div class="find">${icon(Search)}<input id="findPref" type="search" aria-label="Search settings" placeholder="Search settings" value="${esc(query)}"></div>
    <div class="railNav">${sections.map(([name, ids]) => (name ? "<h5>" + name + "</h5>" : "") + ids.map(railItem).join("")).join("")}</div>
    <select id="categories" aria-label="Settings category"><option value="" disabled ${query ? "selected" : ""}>Categories</option>${order.map((n) => '<option value="' + n + '" ' + (!query && tab === n ? "selected" : "") + ">" + tabs[n][0] + "</option>").join("")}</select></div>
    <div class="pane">${content()}</div>`;
    $(".pane").scrollTop = scroll;
    $(".railNav").scrollTop = old;
    if (reset || !old)
      $(".railNav [aria-current=true]")?.scrollIntoView({ block: "nearest" });
    if (attr && !reset)
      box
        .querySelector("[" + attr + '="' + cur.getAttribute(attr) + '"]')
        ?.focus({ preventScroll: true });
    if (tab === 12) hw.power();
    if (state.customWall)
      box.querySelectorAll(".sample,.welcome .wall").forEach((e) => {
        e.style.backgroundImage = "url(" + state.customWall + ")";
        e.style.filter = "none";
      });
  }
  function sync() {
    const body = document.body;
    body.classList.toggle(
      "dark",
      state.theme === "auto" ? system.matches : state.theme === "dark",
    );
    for (const k of ["solid", "contrast", "reduced"])
      body.classList.toggle(k, state[k]);
    body.classList.toggle(
      "still",
      !state.magnify || state.reduced || state.energy,
    );
    body.classList.toggle("reduced", state.reduced || state.energy);
    body.classList.toggle("leftControls", state.controlsLeft);
    body.style.setProperty("--portrait", hues[state.portrait]);
    body.classList.toggle("pointerOn", state.highlight);
    for (const [key, label] of Object.entries({
      showSearch: "Search",
      showStatus: "Control Center",
      showBell: "Notifications",
    }))
      $('header [aria-label="' + label + '"]').hidden = !state[key];
    $(".stamp").parentNode.hidden = !state.showDate;
    document
      .querySelectorAll("#Notes textarea,#Mail textarea,#Mail input")
      .forEach((el) => (el.spellcheck = state.spell));
    document
      .querySelectorAll("footer button")
      .forEach(
        (el) => (el.hidden = state.unpinned.includes(el.dataset.act.slice(5))),
      );
    $("#shade").style.background =
      "rgba(0,0,0," + (100 - state.display) / 100 + ")";
    $("#tint").style.background =
      "rgba(255,128,24," +
      (state.nightLight ? 0.05 + state.warm * 0.003 : 0) +
      ")";
    $("#tint").style.backdropFilter = state.colorFilter;
    $("#wall").style.backgroundImage = state.customWall
      ? "url(" + state.customWall + ")"
      : "";
    audio.playbackRate = state.loopSpeed;
    body.style.setProperty("--accent", colors[state.accent]);
    body.style.setProperty("--dock", state.dock / 100);
    body.style.setProperty("--text", state.text / 100);
    $("#wall").style.backgroundSize = state.wallpaperFit;
    audio.volume = state.volume / 100;
    audio.muted = state.muted;
    audio.loop = state.loop;
    $('[aria-label="Control Center"]').innerHTML =
      icon(navigator.onLine ? Wifi : EyeOff) +
      icon(state.muted || !state.volume ? VolumeX : Volume2);
    updateClock();
  }
  function updateClock() {
    const { time, day } = localParts(state);
    const quiet = focused(state, time);
    $('[aria-label="Notifications"]').classList.toggle(
      "badge",
      !!(!quiet && state.reminders && state.events[day.toDateString()]),
    );
    if ($("#focusNow"))
      $("#focusNow").textContent = quiet
        ? "Do Not Disturb is on"
        : "Notifications allowed";
    document
      .querySelectorAll("[data-net]")
      .forEach(
        (e) => (e.textContent = navigator.onLine ? "Online" : "Offline"),
      );
  }
  function message(t) {
    const dest = $("#feedback");
    dest.textContent = t;
    dest.hidden = false;
    clearTimeout(message.t);
    message.t = setTimeout(() => (dest.hidden = true), 4500);
  }
  function change(k, v) {
    if (k === "export") {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(
        new Blob([JSON.stringify(state, null, 2)], {
          type: "application/json",
        }),
      );
      link.download = "Aether-data.json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 2000);
      return;
    }
    if (k === "update" || k === "permissions" || k === "devices")
      return hw[k]();
    if (k === "reload") return location.reload();
    if (k === "output") {
      navigator.mediaDevices
        .selectAudioOutput()
        .then((d) => audio.setSinkId(d.deviceId))
        .then(() => message("Audio output changed."))
        .catch(() => message("Audio output unchanged."));
      return;
    }
    if (k === "print") {
      if (!state.notes.trim())
        return message("Write a note in Notes before printing.");
      $("#printout").textContent = state.notes;
      window.print();
      $("#printout").textContent = "";
      return;
    }
    if (k === "pin") {
      state.unpinned = state.unpinned.includes(v)
        ? state.unpinned.filter((a) => a !== v)
        : [...state.unpinned, v];
    }
    if (k === "tab") {
      query = "";
      tab = +v;
    }
    if (k === "wall" || k === "clearWall") state.customWall = "";
    if (k === "reset" && info.confirm === "reset") {
      Object.assign(state, defaults);
      message("Settings reset. Your files and notes were kept.");
    }
    if (k === "restore" && info.imported) {
      try {
        localStorage.aether = JSON.stringify(info.imported);
        location.reload();
      } catch {
        message("Not enough storage. Your data was not replaced.");
      }
      return;
    }
    info.confirm = k === "confirm" ? "reset" : "";
    info.imported = null;
    if (Object.hasOwn(defaults, k)) {
      if (["focusStart", "focusEnd"].includes(k) && !v) return draw();
      state[k] = typeof defaults[k] === "number" ? +v : v;
      if (k === "zone" || k === "locale" || k === "monday")
        action("refreshDate");
    }
    render();
    draw(k === "tab");
    if (info.confirm)
      $('[data-act="pref:reset"]')?.scrollIntoView({ block: "nearest" });
  }
  async function file(el) {
    const f = el.files[0];
    if (!f) return;
    el.value = "";
    try {
      if (el.id === "backup") {
        if (f.size > 10000000) throw Error();
        info.imported = readBackup(await f.text(), defaults, apps);
        info.confirm = "";
        draw();
        $('[data-act="pref:restore"]')?.scrollIntoView({ block: "nearest" });
      } else {
        if (f.size > 1570000) throw Error();
        const url = await new Promise((ok, no) => {
          const r = new FileReader();
          r.onload = () => ok(r.result);
          r.onerror = no;
          r.readAsDataURL(f);
        });
        if (!safePicture(url)) throw Error();
        const img = new window.Image();
        img.src = url;
        await img.decode();
        localStorage.aether = JSON.stringify({ ...state, customWall: url });
        state.customWall = url;
        render();
        draw();
      }
    } catch {
      message(
        el.id === "backup"
          ? "Invalid backup. Your data was not changed."
          : "Choose a JPG, PNG or WebP up to 1.5 MB. Check available storage.",
      );
    }
  }
  document.addEventListener("keydown", (e) => {
    if (
      e.target.matches("#Settings label[role=button]") &&
      ["Enter", " "].includes(e.key)
    ) {
      e.preventDefault();
      e.target.querySelector("input").click();
    }
  });
  document.addEventListener("input", (e) => {
    if (e.target.dataset.name) {
      state.deviceName = e.target.value.trim() || defaults.deviceName;
      save();
    }
  });
  document.addEventListener("input", (e) => {
    let el = e.target,
      k = el.dataset.range;
    if (el.id === "findPref") {
      query = el.value;
      $("#categories").value = query ? "" : tab;
      document
        .querySelectorAll(".rail button")
        .forEach((b, n) =>
          b.setAttribute("aria-current", !query && order[n] === tab),
        );
      $(".pane").innerHTML = content();
      $(".pane").scrollTop = 0;
      return;
    }
    if (el.id === "displayName") {
      state.profile = el.value.trim() || "Guest";
      $("#profileLabel").textContent = state.profile;
      save();
    }
    if (!k) return;
    state[k] = +el.value;
    document
      .querySelectorAll('[data-range="' + k + '"]')
      .forEach((i) => (i.value = el.value));
    document
      .querySelectorAll('[data-value="' + k + '"]')
      .forEach((i) => (i.textContent = el.value + "%"));
    render();
  });
  document.addEventListener("change", (e) => {
    if (e.target.id === "displayName") e.target.value = state.profile;
    if (e.target.dataset.name) e.target.value = state.deviceName;
    if (["picture", "backup"].includes(e.target.id)) return file(e.target);
    if (e.target.id === "categories") change("tab", e.target.value);
    if (e.target.dataset.select)
      change(e.target.dataset.select, e.target.value);
  });
  for (const n of ["pointermove", "pointerdown", "keydown", "wheel"])
    window.addEventListener(
      n,
      (e) => {
        last = Date.now();
        $("#shade").classList.remove("dimmed");
        if (state.highlight && e.type === "pointermove")
          $("#halo").style.transform =
            "translate(" + e.clientX + "px," + e.clientY + "px)";
      },
      { passive: true },
    );
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (state.pauseHidden || state.energy) {
        audio.pause();
        action("refreshMusic");
      }
      if (state.lockHidden && $("#lock").hidden) action("Lock screen");
    }
  });
  document.addEventListener("fullscreenchange", () => {
    if (tab === 9) draw();
  });
  window.addEventListener("resize", () => {
    if ($("#resolution"))
      $("#resolution").textContent =
        innerWidth +
        " × " +
        innerHeight +
        " viewport · " +
        Math.round(devicePixelRatio * 100) +
        "% pixel ratio";
  });
  setInterval(() => {
    $("#shade").classList.toggle(
      "dimmed",
      !!state.dim && Date.now() - last >= state.dim * 60000,
    );
    if (
      state.idle &&
      $("#lock").hidden &&
      Date.now() - last >= state.idle * 60000
    )
      action("Lock screen");
  }, 1000);
  system.addEventListener("change", sync);
  for (const n of ["online", "offline"])
    window.addEventListener(n, () => {
      sync();
      if (tab === 10) draw();
    });
  return { draw, sync, find, change, range, sw, updateClock, message };
}
