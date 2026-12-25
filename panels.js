import {
  House,
  Monitor,
  Wifi,
  Bluetooth,
  BatteryCharging,
  PanelsTopLeft,
  LayoutGrid,
  Keyboard,
  ShieldCheck,
  RefreshCw,
  Search,
  Moon,
  PanelTop,
  ChevronRight,
  Sun,
  UserRound,
  Palette,
  Volume2,
  CloudMoon,
  HardDrive,
  Globe,
  CalendarDays,
  Eye,
  EyeOff,
  Mail,
  Folder,
  Square,
  MousePointer2,
  ArrowDownUp,
  Timer,
  Clock,
  AudioLines,
  Maximize,
  Printer,
  Download,
  Check,
  Bell,
  Image,
  Power,
  FileText,
  Headphones,
  BookOpen,
  Trash2,
  Upload,
  Settings,
  Play,
} from "lucide";
import {
  version,
  focused,
  zoneName,
  choices,
  locales,
  zones,
  engines,
} from "./system.js";
export const moreTabs = [
  ["Home", House, "overview quick settings personal account"],
  [
    "Displays",
    Monitor,
    "screen light night shift warmth brightness color filter resolution scale full screen",
  ],
  [
    "Wi-Fi & Network",
    Wifi,
    "wifi internet offline connection proxy vpn dns ethernet status",
  ],
  [
    "Bluetooth & Devices",
    Bluetooth,
    "pair headphones audio printer print scanners peripherals microphone camera usb",
  ],
  [
    "Power & Battery",
    BatteryCharging,
    "energy saver idle dim sleep pause charging",
  ],
  [
    "Windows",
    PanelsTopLeft,
    "snap multitasking maximize minimize title bar controls layout",
  ],
  [
    "Apps",
    LayoutGrid,
    "applications startup login pin dock programs default launch music photos notes installed",
  ],
  [
    "Keyboard & Mouse",
    Keyboard,
    "trackpad touchpad shortcuts pointer highlight typing spellcheck",
  ],
  [
    "Privacy & Security",
    ShieldCheck,
    "permissions camera location microphone mail external lock previews antivirus firewall pin",
  ],
  [
    "Updates & About",
    RefreshCw,
    "version software update aether about system info host operating system device name",
  ],
  [
    "Search",
    Search,
    "default browser web engine google bing duckduckgo files folders sort spotlight",
  ],
  ["Focus", Moon, "do not disturb schedule automatic quiet hours start end"],
  [
    "Menu Bar",
    PanelTop,
    "taskbar icons system tray date status notifications search",
  ],
];
export const sections = [
  ["", [8, 5]],
  ["System", [9, 2, 3, 19, 12, 7]],
  ["Connections", [10, 11]],
  ["Personalization", [0, 1, 20, 13]],
  ["Preferences", [14, 18, 15, 4, 6]],
  ["Security", [16, 17]],
];
export const hues = [
  "#8362df",
  "#347eea",
  "#ed5366",
  "#f15148",
  "#ed8a2c",
  "#626dcf",
  "#2784d3",
  "#72829f",
  "#5a65eb",
  "#238cff",
  "#1b9af4",
  "#386be4",
  "#22a369",
  "#7764db",
  "#ed7750",
  "#677383",
  "#19987d",
  "#3479df",
  "#8862d8",
  "#6553d5",
  "#058ba1",
];
export function panels({
  state: s,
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
  lockForm,
}) {
  const link = (n) => go("pref:tab:" + n, tabs[n][1], tabs[n][0]);
  const routes = (win, mac) =>
    '<details class="routes"><summary>On your device</summary><p><b>Windows</b> · Settings › ' +
    win +
    "</p><p><b>macOS</b> · System Settings › " +
    mac +
    "</p></details>";
  const hero = (i, t, detail) =>
    '<div class="summaryBox">' +
    icon(i, 29) +
    "<div><b>" +
    t +
    "</b><small>" +
    detail +
    "</small></div></div>";
  const stat = (n, sub) =>
    btn(
      "pref:tab:" + n,
      '<i style="background:' +
        hues[n] +
        '">' +
        icon(tabs[n][1], 19) +
        "</i><span><b>" +
        tabs[n][0] +
        "</b><small>" +
        sub +
        "</small></span>" +
        icon(ChevronRight, 15),
      "",
      "jump",
    );
  const temperature = () => (s.nightLight ? range("warm", Sun, "Warmth") : "");
  const dataGroups = [
    ["Notes", s.notes],
    ["Calendar", s.events],
    ["Folders", [s.dirs, s.trash]],
    ["Wallpaper", s.customWall],
    [
      "Preferences",
      Object.fromEntries(
        Object.entries(s).filter(
          ([k]) =>
            !["notes", "events", "dirs", "trash", "customWall"].includes(k),
        ),
      ),
    ],
  ].map(([n, v]) => [n, new Blob([JSON.stringify(v)]).size]);
  const bytes = (n) => (n > 1023 ? (n / 1024).toFixed(1) + " KB" : n + " B");
  const size = bytes(new Blob([JSON.stringify(s)]).size);
  const net = () => (navigator.onLine ? "Online" : "Offline");
  const idleTime = (name, title) =>
    line(
      Clock,
      title,
      '<input type="time" aria-label="' +
        title +
        '" data-select="' +
        name +
        '" required value="' +
        s[name] +
        '">',
    );
  const picker = (id, title, types) =>
    '<label tabindex="0" role="button" class="prefLine">' +
    icon(Upload) +
    "<span>" +
    title +
    "</span>" +
    icon(ChevronRight) +
    '<input type="file" id="' +
    id +
    '" accept="' +
    types +
    '" hidden></label>';
  const text = (key, title) =>
    line(
      UserRound,
      title,
      '<input aria-label="' +
        title +
        '" data-name="' +
        key +
        '" maxlength="30" value="' +
        esc(s[key]) +
        '">',
    );
  const backUp = () =>
    group(
      "Backup & recovery",
      go("pref:export", Download, "Download my data") +
        picker("backup", "Restore from a backup", ".json,application/json") +
        (info.imported
          ? '<div class="review">Replace local notes, events, folders and preferences with the selected backup? Your screen PIN will stay the same.<div>' +
            btn("pref:cancel", "Cancel") +
            btn("pref:restore", "Restore data") +
            "</div></div>"
          : "") +
        (info.confirm === "reset"
          ? '<div class="review">Restore default settings? Your notes, events, folders and screen PIN will stay the same.<div>' +
            btn("pref:cancel", "Cancel") +
            btn("pref:reset", "Confirm reset") +
            "</div></div>"
          : go("pref:confirm", RefreshCw, "Reset settings")),
    );
  const names = () =>
    '<div class="portraits">' +
    hues
      .slice(0, 6)
      .map(
        (h, n) =>
          `<button aria-label="Profile color ${n + 1}" aria-pressed="${n === s.portrait}" style="background:${h}" data-act="pref:portrait:${n}">${n === s.portrait ? icon(Check) : icon(UserRound)}</button>`,
      )
      .join("") +
    "</div>";
  return {
    routes,
    link,
    temperature,
    names,
    picker,
    backUp,
    render(tab) {
      switch (tab) {
        case 8:
          return (
            '<div class="welcome"><div class="wall w' +
            s.wall +
            '"></div><div><small>Aether OS ' +
            version +
            "</small><strong data-device>" +
            esc(s.deviceName) +
            "</strong>" +
            btn("pref:tab:17", "System information " + icon(ChevronRight, 13)) +
            "</div></div>" +
            '<h4>Quick settings</h4><div class="prefsCard">' +
            range("display", Sun, "Screen brightness", 35) +
            range("volume", Volume2, "Music volume") +
            sw("nightLight", CloudMoon, "Night light") +
            sw("quiet", Moon, "Do Not Disturb") +
            "</div>" +
            '<h4>Overview</h4><div class="jumps">' +
            stat(10, "<span data-net>" + net() + "</span>") +
            stat(0, s.theme[0].toUpperCase() + s.theme.slice(1) + " mode") +
            stat(7, size + " stored") +
            stat(16, "Permissions & protection") +
            stat(14, apps.length - 1 + " built-in apps") +
            stat(17, "Version " + version) +
            "</div>"
          );
        case 9:
          return (
            hero(
              Monitor,
              "Aether display",
              '<span id="resolution">' +
                innerWidth +
                " × " +
                innerHeight +
                " viewport · " +
                Math.round(devicePixelRatio * 100) +
                "% pixel ratio</span>",
            ) +
            group(
              "Screen",
              range("display", Sun, "Screen brightness", 35) +
                sw("nightLight", CloudMoon, "Night light") +
                temperature() +
                select(
                  "colorFilter",
                  Palette,
                  "Color filter",
                  choices.colorFilter,
                ) +
                (document.fullscreenEnabled
                  ? go(
                      "Full screen",
                      Maximize,
                      document.fullscreenElement
                        ? "Exit full screen"
                        : "Enter full screen",
                    )
                  : ""),
            ) +
            note(
              "Brightness and color adjustments cover the Aether window only.",
            ) +
            group("Related settings", link(0) + link(6)) +
            routes("System › Display › Scale & layout", "Displays › Resolution")
          );
        case 10:
          return (
            hero(
              Wifi,
              "<span data-net>" + net() + "</span>",
              "Browser connection status",
            ) +
            group(
              "Connection",
              line(
                Globe,
                "Network access",
                navigator.onLine ? "Available to browser" : "Offline",
              ) +
                (navigator.connection?.effectiveType
                  ? line(
                      AudioLines,
                      "Estimated speed class",
                      esc(navigator.connection.effectiveType).toUpperCase(),
                    )
                  : "") +
                sw("offline", EyeOff, "Work offline in Aether"),
            ) +
            note(
              "Work offline blocks web browsing, email handoffs and update checks inside Aether. Your device connection stays on.",
            ) +
            group("Web preferences", link(18) + link(16)) +
            note(
              "To join Wi-Fi or set up Ethernet, VPN, DNS or a proxy, use your device settings.",
            ) +
            routes(
              "Network & internet › Wi-Fi, Ethernet, VPN or Proxy",
              "Wi-Fi or Network › Select a service › Details",
            )
          );
        case 11:
          return (
            group(
              "Audio & video",
              go("pref:devices", Headphones, "List visible media devices") +
                (info.devices || "") +
                link(2),
            ) +
            note(
              "Only devices already visible to this browser are shown. Listing them does not start recording.",
            ) +
            group(
              "Printers & scanners",
              go("pref:print", Printer, "Print current note"),
            ) +
            note(
              "Opens the system print dialog. Choose a printer or save as PDF.",
            ) +
            group(
              "Bluetooth & USB",
              line(Bluetooth, "Pairing & connections", "Managed by device"),
            ) +
            routes(
              "Bluetooth & devices › Add device or Printers & scanners",
              "Bluetooth or Printers & Scanners",
            )
          );
        case 12:
          return (
            hero(
              BatteryCharging,
              '<span id="battery">' + info.power() + "</span>",
              "Power status reported by your browser",
            ) +
            group(
              "Energy",
              sw("energy", Power, "Energy saver") +
                select("dim", Timer, "Dim after inactivity", choices.dim) +
                sw("pauseHidden", AudioLines, "Pause music when tab is hidden"),
            ) +
            note(
              "Energy saver reduces animation and pauses music in background tabs. Move the pointer or press a key to restore a dimmed desktop.",
            ) +
            group("Screen timeout", link(5)) +
            routes("System › Power & battery", "Battery or Energy")
          );
        case 13:
          return (
            group(
              "Window behavior",
              sw("snap", PanelsTopLeft, "Snap windows at screen edges") +
                sw("openMax", Maximize, "Open new windows maximized") +
                sw("dockClick", PanelTop, "Minimize active app on dock click"),
            ) +
            group(
              "Title bar",
              select(
                "double",
                MousePointer2,
                "Double-click action",
                choices.double,
              ) + sw("controlsLeft", Square, "Window buttons on the left"),
            ) +
            note(
              "Drag a title bar to the left or right edge to split the desktop. Drag to the top to maximize. Side-by-side windows require at least 620 pixels.",
            )
          );
        case 14:
          return (
            group(
              "Launch",
              select(
                "startup",
                Play,
                "Open at startup",
                Object.fromEntries(
                  ["None", ...apps.slice(1)].map((a) => [a, a]),
                ),
              ) + link(18),
            ) +
            note(
              "Choose a built-in app to open when you load Aether. Use the switches below to pin or unpin dock apps. The dock fits fewer icons on narrow screens.",
            ) +
            group(
              "Built-in apps",
              apps
                .slice(1)
                .map(
                  (a, i) =>
                    '<div class="prefLine appPin">' +
                    btn("app:" + a, tile(a) + a, "Open " + a) +
                    (i < 8
                      ? `<button aria-label="Pin ${a}" role="switch" aria-checked="${!s.unpinned.includes(a)}" data-act="pref:pin:${a}"><i class="switch ${!s.unpinned.includes(a) ? "on" : ""}"></i></button>`
                      : "") +
                    "</div>",
                )
                .join(""),
            ) +
            routes(
              "Apps › Installed apps or Default apps",
              "General › Login Items & Extensions or Applications in Finder",
            )
          );
        case 15:
          return (
            group(
              "Keyboard",
              sw("shortcuts", Keyboard, "Enable Aether shortcuts") +
                sw("spell", BookOpen, "Spell check notes and mail") +
                line(Settings, "Open Settings", "Ctrl / ⌘ + ,") +
                line(Search, "Search apps", "Ctrl / ⌘ + K") +
                line(House, "Show desktop", "Alt + D"),
            ) +
            group(
              "Pointer",
              sw("highlight", MousePointer2, "Highlight pointer") + link(13),
            ) +
            routes(
              "Time & language › Typing or Bluetooth & devices › Mouse",
              "Keyboard, Mouse or Trackpad",
            )
          );
        case 16:
          return (
            group(
              "App privacy",
              sw("previews", Eye, "Show notification text") +
                sw("searchFolders", Folder, "Include folders in search") +
                sw("blockMail", Mail, "Block email handoff") +
                link(5),
            ) +
            group(
              "Site permissions",
              go("pref:permissions", ShieldCheck, "Check browser permissions") +
                (info.permissions || ""),
            ) +
            note(
              "Checking status does not request access. Manage permissions from the site controls beside the browser address bar.",
            ) +
            group("Data management", link(7)) +
            routes(
              "Privacy & security › Windows Security or App permissions",
              "Privacy & Security › Firewall is under Network",
            )
          );
        case 17:
          return (
            hero(
              RefreshCw,
              "Aether OS " + version,
              "Browser desktop · Local profile",
            ) +
            group(
              "Software update",
              go("pref:update", RefreshCw, "Check for updates") +
                (info.update
                  ? '<div class="review" role="status">' +
                    info.update +
                    "</div>"
                  : ""),
            ) +
            note(
              "Compares this build with the version published on this Aether server.",
            ) +
            group(
              "About",
              text("deviceName", "Desktop name") +
                line(UserRound, "Profile", esc(s.profile)) +
                line(Monitor, "Screen", screen.width + " × " + screen.height) +
                line(HardDrive, "Aether data", size) +
                go("app:Help", BookOpen, "Desktop help"),
            ) +
            routes("Windows Update", "General › Software Update")
          );
        case 18:
          return (
            group(
              "Web",
              select(
                "engine",
                Globe,
                "Search engine",
                Object.fromEntries(Object.keys(engines).map((n) => [n, n])),
              ) + go("app:Browser", Globe, "Open browser"),
            ) +
            group(
              "Launcher & Files",
              sw("searchFolders", Folder, "Include folders in search") +
                sw("sortFolders", ArrowDownUp, "Sort folders by name") +
                go("search", Search, "Open launcher"),
            ) +
            note("Folder sorting applies to Files, the desktop and launcher.")
          );
        case 19:
          return (
            hero(
              Moon,
              '<span id="focusNow">' +
                (focused(s)
                  ? "Do Not Disturb is on"
                  : "Notifications allowed") +
                "</span>",
              esc(zoneName(s)),
            ) +
            group(
              "Do Not Disturb",
              sw("quiet", Moon, "Keep on until turned off") +
                sw("schedule", Timer, "Use daily schedule") +
                (s.schedule
                  ? idleTime("focusStart", "Start") +
                    idleTime("focusEnd", "End")
                  : ""),
            ) +
            note(
              "The schedule uses your Aether time zone. Matching start and end times disable the scheduled interval.",
            ) +
            group("Related settings", link(3) + link(4))
          );
        case 20:
          return (
            group(
              "Menu bar items",
              sw("showSearch", Search, "Search") +
                sw("showStatus", Wifi, "Connection & sound") +
                sw("showBell", Bell, "Notifications") +
                sw("showDate", CalendarDays, "Date & time") +
                sw("seconds", Clock, "Show seconds"),
            ) +
            note(
              "Date and time hide automatically on phones. Quick settings always remain available.",
            ) +
            group("Related settings", link(1) + link(4))
          );
        case 7:
          return (
            hero(
              HardDrive,
              size + " in this browser",
              "Aether data on this site",
            ) +
            group(
              "Storage usage",
              dataGroups
                .map(([n, v]) =>
                  line(
                    n === "Notes"
                      ? FileText
                      : n === "Wallpaper"
                        ? Image
                        : HardDrive,
                    n,
                    bytes(v),
                  ),
                )
                .join("") +
                go("app:Trash", Trash2, "View Trash (" + s.trash.length + ")"),
            ) +
            backUp() +
            note(
              "Backups include your preferences, notes, events and virtual folders. Store your download somewhere private.",
            )
          );
      }
    },
  };
}
