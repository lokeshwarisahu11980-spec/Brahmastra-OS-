import { Camera, Mic, Headphones, MapPin, Bell } from "lucide";
import { version } from "./system.js";
export function hardware({ state, esc, line, btn, draw }) {
  let battery;
  const info = {
    power: () =>
      battery
        ? Math.round(battery.level * 100) +
          "% · " +
          (battery.charging ? "Charging or plugged in" : "On battery")
        : "Battery data unavailable",
  };
  async function power() {
    if (!navigator.getBattery || battery) return;
    try {
      battery = await navigator.getBattery();
      const update = () => {
        const el = document.querySelector("#battery");
        if (el) el.textContent = info.power();
      };
      for (const k of ["chargingchange", "levelchange"])
        battery.addEventListener(k, update);
      update();
    } catch {}
  }
  async function devices() {
    try {
      const list = await navigator.mediaDevices.enumerateDevices();
      const kinds = {
        audioinput: [Mic, "Microphone"],
        videoinput: [Camera, "Camera"],
        audiooutput: [Headphones, "Speaker"],
      };
      info.devices =
        list
          .map((d) => {
            const [i, t] = kinds[d.kind];
            return line(i, t, esc(d.label || "Name hidden"));
          })
          .join("") ||
        '<p class="hint">No media devices are visible to this site.</p>';
    } catch {
      info.devices =
        '<p class="hint">Device listing unavailable in this browser.</p>';
    }
    draw();
  }
  async function permissions() {
    info.permissions = (
      await Promise.all(
        [
          ["camera", Camera, "Camera"],
          ["microphone", Mic, "Microphone"],
          ["geolocation", MapPin, "Location"],
          ["notifications", Bell, "Notifications"],
        ].map(async ([name, i, label]) => {
          try {
            const res = await navigator.permissions.query({ name });
            return line(
              i,
              label,
              { prompt: "Ask", granted: "Allowed", denied: "Blocked" }[
                res.state
              ],
            );
          } catch {
            return line(i, label, "Not reported");
          }
        }),
      )
    ).join("");
    draw();
  }
  async function update() {
    if (state.offline)
      info.update = "Turn off Work offline in Wi-Fi & Network to check.";
    else if (location.protocol === "file:")
      info.update =
        "This is a standalone copy. Get a new download from the hosted Aether desktop.";
    else {
      info.update = "Checking this server…";
      draw();
      try {
        const res = await fetch("./version.json", {
          cache: "no-store",
          signal: AbortSignal.timeout(8000),
        });
        if (!res.ok) throw Error();
        const data = await res.json();
        if (!/^\d+\.\d+\.\d+$/.test(data.version)) throw Error();
        info.update =
          data.version === version
            ? "You have the current version on this server."
            : "Server version " +
              data.version +
              " is available. Save any unsent drafts before reloading. " +
              btn("pref:reload", "Reload Aether");
      } catch {
        info.update =
          "Could not check this server. Check your connection and try again.";
      }
    }
    draw();
  }
  return { info, power, devices, permissions, update };
}
