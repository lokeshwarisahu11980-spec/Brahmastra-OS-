import RFB from "@novnc/novnc";
import { request, HTTPChannel } from "./transport.js";

const by = (id) => document.getElementById(id);
const stage = by("stage"),
  target = by("target"),
  entry = by("entry");
const portrait = matchMedia("(orientation:portrait) and (max-width: 900px)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
let remote,
  connected = false,
  polling = typeof window.WebSocket !== "function";
let nextAttempt,
  attempts = 0,
  generation = 0,
  watch,
  timeout;
let canvas,
  zoom = 1,
  cx = 0.5,
  cy = 0.5,
  w = 1,
  h = 1,
  x = 0,
  y = 0,
  gestures,
  toast;
let desktopReady = false,
  typing = false;
function note(text) {
  by("notice").hidden = false;
  by("notice").textContent = text;
  clearTimeout(toast);
  toast = setTimeout(() => (by("notice").hidden = true), 3500);
}
function status(msg, subtitle = "", failed = false) {
  by("message").textContent = msg;
  by("detail").textContent = subtitle;
  by("shade").hidden = false;
  by("loader").hidden = failed;
  by("retry").hidden = !failed;
  by("state").classList.remove("up");
  by("state").textContent = failed
    ? "Offline"
    : connected
      ? "Starting"
      : "Connecting";
}
function ready() {
  if (desktopReady) return;
  desktopReady = true;
  clearInterval(watch);
  by("shade").hidden = true;
  if (!motionOff.matches)
    stage.animate([{ opacity: 0 }, { opacity: 1 }], {
      duration: 290,
      easing: "ease-out",
    });
  by("state").textContent = "Live";
  by("state").classList.add("up");
  if (!by("help").open && !typing) remote.focus({ preventScroll: true });
  defaultView();
}

function placement() {
  // Resize the actual VNC container so touch coordinates map to guest pixels.
  // CSS transforms would leave the client using the old mouse scale.
  if (!canvas?.width || !canvas.height) return;
  const W = stage.clientWidth,
    H = stage.clientHeight;
  if (!W || !H) return;
  const fit = Math.min(W / canvas.width, H / canvas.height);
  w = Math.round(canvas.width * fit * zoom);
  h = Math.round(canvas.height * fit * zoom);
  x = w <= W ? (W - w) / 2 : clamp(W / 2 - cx * w, W - w, 0);
  y = h <= H ? (H - h) / 2 : clamp(H / 2 - cy * h, H - h, 0);
  cx = (W / 2 - x) / w;
  cy = (H / 2 - y) / h;
  Object.assign(target.style, {
    width: w + "px",
    height: h + "px",
    left: Math.round(x) + "px",
    top: Math.round(y) + "px",
  });
  const fitBtn = zoom > 1.01;
  const title = fitBtn ? "Fit" : "Zoom in";
  if (by("zoom").title !== title) {
    by("zoom").innerHTML = by(fitBtn ? "fitIcon" : "zoomIcon").innerHTML;
    by("zoom").title = title;
    by("zoom").setAttribute("aria-label", title);
  }
  by("hint").textContent = fitBtn
    ? "Pinch to zoom · Pan with two fingers"
    : "Pinch to zoom · Swipe with two fingers to scroll";
}
const motionOff = matchMedia("(prefers-reduced-motion: reduce)");
let zoomMotion;
function easeTo(change) {
  const before = target.getBoundingClientRect();
  zoomMotion?.cancel();
  change();
  placement();
  const after = target.getBoundingClientRect();
  if (!after.width || !before.width || motionOff.matches || !desktopReady)
    return;
  const dx = before.left - after.left,
    dy = before.top - after.top,
    ratio = before.width / after.width;
  if (!dx && !dy && ratio === 1) return;
  // Keep noVNC’s measuring container untransformed during the resize.
  zoomMotion = canvas.animate(
    [
      {
        transform: "translate(" + dx + "px," + dy + "px) scale(" + ratio + ")",
      },
      { transform: "none" },
    ],
    { duration: 270, easing: "cubic-bezier(.2,.85,.24,1)" },
  );
}
function focusBar(side) {
  easeTo(() => {
    zoom = side ? clamp(canvas.width / 492, 1, 4) : 1;
    cx = (side + 1) / 2;
    cy = side ? 0 : 0.5;
  });
  refocus();
}
by("menus").onclick = () => focusBar(-1);
by("controls").onclick = () => focusBar(1);
by("overview").onclick = () => focusBar(0);
by("focusWindow").onclick = () => {
  if (!desktopReady) return;
  // Keep the keypad and its title bar in reach on narrow portrait displays.
  const fit = Math.min(
    stage.clientWidth / canvas.width,
    stage.clientHeight / canvas.height,
  );
  easeTo(() => {
    zoom = clamp(Math.min(stage.clientWidth / 508, stage.clientHeight / 708) / fit, 1, 4);
    cx = 0.5;
    cy = 0.47;
  });
  refocus();
};
function defaultView(framing = 996) {
  zoom = 1;
  cx = cy = 0.5;
  // Frame the active window at a readable size on a narrow upright phone.
  if (
    portrait.matches &&
    desktopReady &&
    canvas?.width >= 950 &&
    stage.clientWidth < 620
  ) {
    zoom = clamp(
      canvas.width / (typeof framing === "number" ? framing : 996),
      1,
      3.5,
    );
    cx = 0.5;
  }
  placement();
}
new ResizeObserver(placement).observe(stage);
const resizeCanvas = new MutationObserver(placement);
portrait.addEventListener("change", defaultView);
by("zoom").onclick = () => {
  easeTo(() => {
    if (zoom > 1.01) {
      zoom = 1;
      cx = cy = 0.5;
    } else {
      zoom = 2;
      cx = 0.5;
      cy = 0.5;
    }
  });
  refocus();
};
let panMode = false;
function gesture(e) {
  zoomMotion?.cancel();
  if (!e.detail || !["pinch", "twodrag"].includes(e.detail.type)) return;
  const g = e.detail;
  if (e.type === "gesturestart") {
    panMode = g.type === "twodrag" && zoom <= 1.01;
    const box = stage.getBoundingClientRect(),
      left = g.clientX - box.left,
      top = g.clientY - box.top;
    gestures = {
      cx,
      cy,
      w,
      h,
      zoom,
      left,
      top,
      ax: (left - x) / w,
      ay: (top - y) / h,
      distance: Math.max(1, Math.hypot(g.magnitudeX, g.magnitudeY)),
    };
  }
  if (panMode || !gestures) return;
  e.stopPropagation();
  if (e.type === "gesturemove") {
    const p = gestures;
    if (g.type === "pinch") {
      zoom = clamp(
        (p.zoom * Math.hypot(g.magnitudeX, g.magnitudeY)) / p.distance,
        1,
        4.5,
      );
      cx = p.ax + ((stage.clientWidth / 2 - p.left) * p.zoom) / (p.w * zoom);
      cy = p.ay + ((stage.clientHeight / 2 - p.top) * p.zoom) / (p.h * zoom);
    } else {
      cx = p.cx - g.magnitudeX / p.w;
      cy = p.cy - g.magnitudeY / p.h;
    }
    placement();
  }
}
for (const name of ["gesturestart", "gesturemove", "gestureend"])
  stage.addEventListener(name, gesture, true);
// A mouse or a trackpad can pan a zoomed view with the wheel.
stage.addEventListener(
  "wheel",
  (e) => {
    if (zoom <= 1.01) return;
    e.stopPropagation();
    e.preventDefault();
    cx += (e.shiftKey ? e.deltaY : e.deltaX) / w;
    cy += e.shiftKey ? 0 : e.deltaY / h;
    placement();
  },
  { capture: true, passive: false },
);

function clearConnection() {
  clearTimeout(timeout);
  clearInterval(watch);
  clearTimeout(nextAttempt);
  resizeCanvas.disconnect();
  connected = false;
  desktopReady = false;
  if (remote) {
    remote.disconnect();
    remote = null;
  }
  target.replaceChildren();
  canvas = null;
}
function retry(run) {
  if (run !== generation) return;
  generation++;
  if (!connected) polling = true;
  clearConnection();
  if (++attempts > 5) {
    status("Connection paused", "Check your connection and try again.", true);
    return;
  }
  status("Reconnecting", "Returning to your desktop…");
  nextAttempt = setTimeout(
    () => connect(),
    attempts === 1 ? 150 : Math.min(6500, attempts * 1200),
  );
}
async function connect(restart = false) {
  const run = ++generation;
  clearConnection();
  try {
    if (restart) status("Restarting desktop", "Booting Aether OS…");
    const { uptime, native, hosted } = await request(restart ? "restart" : "boot");
    by("signout").hidden = !hosted;
    if (run !== generation) return;
    if (hosted) watchPower();
    const socket = new URL("console/socket", location.href);
    socket.protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const r = new RFB(target, polling ? new HTTPChannel() : socket.href, {
      shared: true,
    });
    remote = r;
    r.scaleViewport = true;
    r.qualityLevel = native ? 6 : 8;
    if (native) r.compressionLevel = 2;
    r.background = "transparent";
    r.showDotCursor = true;
    canvas = target.querySelector("canvas");
    canvas.setAttribute("aria-label", "Live Aether desktop");
    resizeCanvas.observe(canvas, {
      attributes: true,
      attributeFilter: ["width", "height"],
    });
    canvas.addEventListener("gesturestart", (e) => {
      if (e.detail?.type === "onetap" && typing)
        entry.focus({ preventScroll: true });
    });
    timeout = setTimeout(() => retry(run), polling ? 24000 : 5000);
    r.addEventListener("connect", () => {
      if (run !== generation) return;
      clearTimeout(timeout);
      connected = true;
      attempts = 0;
      const since = performance.now();
      status(
        native || uptime >= 60 ? "Opening desktop" : "Starting Aether OS",
        !native && uptime < 60
          ? "A fresh boot can take a minute or two."
          : "Connecting to your session…",
      );
      // Wake a display that has gone to sleep without typing into an app.
      if (!native && uptime > 120) r.sendKey(0xffe1, "ShiftLeft");
      watch = setInterval(() => {
        if (run !== generation) return;
        const seconds = (performance.now() - since) / 1000;
        if (
          (native && seconds > 30) ||
          (seconds > 5 && uptime > 95) ||
          uptime + seconds > 115 ||
          seconds > 95
        )
          return ready();
        if (!canvas?.width) return;
        // Wait for the live desktop, not the black firmware/boot console.
        const ctx = canvas.getContext("2d");
        if (ctx && canvas.width >= 800) {
          const [a, b, c] = ctx.getImageData(
            Math.floor(canvas.width * 0.7),
            Math.floor(canvas.height * 0.46),
            1,
            1,
          ).data;
          if (a + b + c > 45 && (uptime + seconds > 18 || a + b + c > 310))
            ready();
        }
      }, 300);
    });
    r.addEventListener("disconnect", () => retry(run));
  } catch (error) {
    console.warn(error.message);
    retry(run);
  }
}
by("retry").onclick = () => {
  attempts = 0;
  status("Connecting to Aether");
  connect();
};
window.addEventListener("pageshow", (e) => {
  if (e.persisted) connect();
});
window.addEventListener("pagehide", () => {
  generation++;
  clearConnection();
});
window.addEventListener("online", () => {
  if (!connected) connect();
});

function refocus() {
  if (typing) entry.focus({ preventScroll: true });
  else if (connected) remote.focus({ preventScroll: true });
}
function shortcut(sym, code, width) {
  if (!connected) return;
  toggleKeys(false);
  remote.sendKey(0xffeb, "MetaLeft", true);
  remote.sendKey(sym, code);
  remote.sendKey(0xffeb, "MetaLeft", false);
  easeTo(() => defaultView(width));
  refocus();
}
by("home").onclick = () => shortcut(32, "Space", 730);
by("store").onclick = () => shortcut(98, "KeyB", 996);
by("settings").onclick = () => shortcut(105, "KeyI", 996);
by("tasks").onclick = () => shortcut(122, "KeyZ", 825);
const keys = {
  Escape: 0xff1b,
  Tab: 0xff09,
  ControlLeft: 0xffe3,
  AltLeft: 0xffe9,
  Backspace: 0xff08,
  Enter: 0xff0d,
  ArrowLeft: 0xff51,
  ArrowUp: 0xff52,
  ArrowRight: 0xff53,
  ArrowDown: 0xff54,
  Delete: 0xffff,
};
const mods = new Set();
function release() {
  for (const k of mods) {
    remote?.sendKey(keys[k], k, false);
    document
      .querySelector('[data-key="' + k + '"]')
      .setAttribute("aria-pressed", "false");
  }
  mods.clear();
}
function key(code) {
  if (!connected) return;
  if (code === "ControlLeft" || code === "AltLeft") {
    const down = !mods.has(code);
    remote.sendKey(keys[code], code, down);
    if (down) mods.add(code);
    else mods.delete(code);
    document
      .querySelector('[data-key="' + code + '"]')
      .setAttribute("aria-pressed", String(down));
  } else {
    remote.sendKey(keys[code], code);
    release();
  }
}
const symbols = [
  "Backquote",
  "Digit1",
  "Digit2",
  "Digit3",
  "Digit4",
  "Digit5",
  "Digit6",
  "Digit7",
  "Digit8",
  "Digit9",
  "Digit0",
  "Minus",
  "Equal",
  "BracketLeft",
  "BracketRight",
  "Backslash",
  "Semicolon",
  "Quote",
  "Comma",
  "Period",
  "Slash",
  "Space",
];
const plain = "\x601234567890-=[]\\;',./ ";
const shifted = '~!@#$%^&*()_+{}|:"<>?';
function writeChar(c) {
  if (!connected) return;
  if (c === "\n" || c === "\r") return key("Enter");
  if (c === "\t") return key("Tab");
  const letter = /^[a-z]$/i.test(c),
    shift = letter ? c === c.toUpperCase() : shifted.includes(c);
  const code = letter
    ? "Key" + c.toUpperCase()
    : symbols[(shift ? shifted : plain).indexOf(c)];
  if (!code) {
    note("Use an English (US) keyboard for this desktop.");
    return;
  }
  if (shift) remote.sendKey(0xffe1, "ShiftLeft", true);
  remote.sendKey(c.codePointAt(0), code);
  if (shift) remote.sendKey(0xffe1, "ShiftLeft", false);
  release();
}
// A real text field gets input events from iOS/Android keyboards even when
// they don't produce hardware key codes. A leading space enables Backspace.
function resetEntry() {
  entry.value = " ";
  entry.setSelectionRange(1, 1);
}
function toggleKeys(open) {
  if (open && !connected) return;
  typing = open;
  by("shell").classList.toggle("typing", open);
  by("keyboard").setAttribute("aria-pressed", String(open));
  by("keys").hidden = !open;
  if (remote) remote.focusOnClick = !open;
  if (open) resetEntry();
  else {
    release();
    entry.blur();
  }
  refocus();
}
by("keyboard").onclick = () => toggleKeys(!typing);
by("done").onclick = () => toggleKeys(false);
by("keys").addEventListener("mousedown", (e) => {
  if (e.target.closest("button")) e.preventDefault();
});
by("keys").addEventListener("click", (e) => {
  const button = e.target.closest("[data-key]");
  if (button) {
    key(button.dataset.key);
    refocus();
  }
});
entry.addEventListener("keydown", (e) => {
  if (e.isComposing || e.key === "Process") return;
  if (keys[e.code] && !["ControlLeft", "AltLeft"].includes(e.code)) {
    e.preventDefault();
    key(e.code);
  }
});
entry.addEventListener("input", (e) => {
  if (e.isComposing) return;
  if (e.inputType?.startsWith("delete") || entry.value === "") key("Backspace");
  else {
    const chars = entry.value.replace(/^ /, "");
    for (const c of Array.from(chars).slice(0, 160)) writeChar(c);
    if (chars.length > 160) note("Only 160 characters can be sent at once.");
  }
  resetEntry();
});
entry.addEventListener("compositionend", () => {
  setTimeout(() => {
    if (entry.value !== " ") {
      for (const c of entry.value.replace(/^ /, "")) writeChar(c);
      resetEntry();
    }
  }, 0);
});
function viewport() {
  const v = window.visualViewport;
  if (!v || v.scale > 1.05) return;
  by("shell").style.height = v.height + "px";
  by("shell").style.top = v.offsetTop + "px";
}
window.visualViewport?.addEventListener("resize", viewport);
window.visualViewport?.addEventListener("scroll", viewport);
viewport();
by("expand").hidden = !document.fullscreenEnabled;
by("expand").onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
    refocus();
  } catch {
    note("Full screen is unavailable in this browser.");
  }
};
document.addEventListener("fullscreenchange", () => {
  const full = !!document.fullscreenElement,
    button = by("expand");
  button.innerHTML = by(full ? "exitIcon" : "enterIcon").innerHTML;
  button.title = full ? "Exit full screen" : "Full screen";
  button.setAttribute("aria-label", button.title);
});
function confirmRestart(show) {
  by("guide").hidden = show;
  by("confirm").hidden = !show;
}
by("info").onclick = () => {
  toggleKeys(false);
  confirmRestart(false);
  by("help").showModal();
};
by("close").onclick = by("return").onclick = () => by("help").close();
const powerLabels = { reboot: "Restart", halt: "Shut down", logout: "Sign out", switch: "Switch user" };
let chosen, listening, hostedViewer = false;
function confirmPower(action) {
  if (!Object.hasOwn(powerLabels, action)) return;
  chosen = action;
  toggleKeys(false);
  by("confirm").querySelector("h2").textContent = powerLabels[action] + "?";
  by("confirm").querySelector("p").textContent =
    action === "switch" ? "This ends your browser session. Only the configured owner can sign in to this private desktop." :
    action === "logout" ? "This browser will sign out. Your apps stay open on the private desktop." :
    "Save your work first. Open apps will close across devices and unsaved changes may be lost.";
  by("reset").textContent = powerLabels[action];
  confirmRestart(true);
  if (!by("help").open) by("help").showModal();
  by("cancel").focus();
}
async function watchPower() {
  hostedViewer = true;
  if (listening || document.hidden) return;
  const controller = listening = new AbortController();
  try {
    while (!controller.signal.aborted) {
      const { action } = await request("actions", null, null, controller);
      if (action && !document.hidden) confirmPower(action);
    }
  } catch {
    if (listening === controller) {
      listening = null;
      setTimeout(watchPower, 1800);
    }
  }
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    listening?.abort();
    listening = null;
  } else if (hostedViewer) watchPower();
});
for (const action of Object.keys(powerLabels))
  by(action === "reboot" ? "restart" : action).onclick = () => confirmPower(action);
by("cancel").onclick = () => confirmRestart(false);
by("reset").onclick = async () => {
  by("help").close();
  attempts = 0;
  if (chosen === "reboot") return connect(true);
  generation++;
  clearConnection();
  listening?.abort();
  listening = null;
  hostedViewer = false;
  if (chosen === "halt") {
    status("Shutting down", "Closing desktop applications…");
    try {
      await request("shutdown");
      location.replace("/login");
    } catch {
      status("Shutdown unconfirmed", "Reconnect to check your desktop.", true);
    }
  } else {
    status("Signing out", "Returning to sign-in…");
    by("signout").action = chosen === "switch" ? "/logout?switch=1" : "/logout";
    by("signout").requestSubmit();
  }
};
by("help").onclose = () => refocus();
connect();
