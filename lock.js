// Local screen privacy only. Keep the verifier separate from exported data.
import { Lock, UserRound } from "lucide";
const key = "aether.screen";
const has = () => {
  try {
    return !!localStorage.getItem(key);
  } catch {
    return false;
  }
};
const input = (name, label) =>
  `<input type="password" name="${name}" autocomplete="off" inputmode="numeric" aria-label="${label}" placeholder="${label}" pattern="[0-9]{4,12}" maxlength="12" required>`;
async function verifier(pin, salt) {
  const source = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(pin),
    "PBKDF2",
    false,
    ["deriveBits"],
  );
  return btoa(
    String.fromCharCode(
      ...new Uint8Array(
        await crypto.subtle.deriveBits(
          {
            name: "PBKDF2",
            hash: "SHA-256",
            salt: new Uint8Array(salt),
            iterations: 600000,
          },
          source,
          256,
        ),
      ),
    ),
  );
}
async function check(pin) {
  const current = JSON.parse(localStorage.getItem(key));
  return current && (await verifier(pin, current.salt)) === current.value;
}
export function screenLock({ esc, btn, icon, state, action }) {
  const lock = document.getElementById("lock");
  function form() {
    if (!window.crypto?.subtle)
      return '<p class="hint">Screen PIN requires a secure browser context.</p>';
    return (
      '<details class="routes"><summary>' +
      (has() ? "Change or remove screen PIN" : "Set a screen PIN") +
      '</summary><p>Use 4–12 digits. You’ll need this PIN to unlock Aether, including after reloading. Keep a copy in a safe place.</p><form id="pinForm">' +
      (has() ? input("current", "Current PIN") : "") +
      input("next", "New PIN") +
      input("repeat", "Repeat new PIN") +
      "<button>Save PIN</button>" +
      (has()
        ? '<button formnovalidate value="remove">Remove PIN</button>'
        : "") +
      '<small role="status"></small></form></details>'
    );
  }
  function show() {
    document.querySelector("#pinForm")?.reset();
    lock.hidden = false;
    lock.innerHTML =
      "<time></time>" +
      (state.hideLockName
        ? ""
        : '<div class="accountIcon">' +
          icon(UserRound, 32) +
          "</div><h2>" +
          esc(state.profile) +
          "</h2>") +
      (has()
        ? '<form id="unlockForm">' +
          input("current", "Screen PIN") +
          '<button>Unlock</button><small role="status"></small></form>'
        : btn("unlock", icon(Lock) + " Unlock"));
    lock.querySelector("input,button").focus();
  }
  function unlock() {
    document
      .querySelectorAll("main,article,header,footer")
      .forEach((e) => (e.inert = false));
    lock.hidden = true;
    lock.replaceChildren();
  }
  document.addEventListener("submit", async (e) => {
    const f = e.target;
    if (!["pinForm", "unlockForm"].includes(f.id)) return;
    e.preventDefault();
    if (f.dataset.busy) return;
    const status = f.querySelector("small"),
      fields = new FormData(f);
    f.dataset.busy = "1";
    try {
      if (has() && !(await check(fields.get("current")))) {
        status.textContent = "Incorrect PIN.";
        return;
      }
      if (f.id === "unlockForm") {
        unlock();
        return;
      }
      if (!lock.hidden) return;
      if (e.submitter?.value === "remove") {
        localStorage.removeItem(key);
        action("pref:tab:5");
        return;
      }
      if (fields.get("next") !== fields.get("repeat")) {
        status.textContent = "New PINs do not match.";
        return;
      }
      const salt = [...crypto.getRandomValues(new Uint8Array(16))];
      const value = await verifier(fields.get("next"), salt);
      if (lock.hidden) {
        localStorage.setItem(key, JSON.stringify({ salt, value }));
        action("pref:tab:5");
      }
    } catch {
      status.textContent =
        "PIN unavailable. Check site storage and browser security.";
    } finally {
      delete f.dataset.busy;
    }
  });
  return { form, show, has, unlock };
}
