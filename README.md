# Aether OS

[Solstice 0.4](aether-os/README.md) is an experimental, bootable x86-64 Linux distribution. It includes a GTK desktop shell, Settings, a native App Store with 23 Alpine Linux applications, and a multitasking dock. Build and test it in a VM. See [image checks](aether-os/CHECKS.md) before use.

The [live console](live/README.md) runs the ISO in QEMU and streams the desktop to a browser. Use it only behind authenticated access. The hosted machine uses a restricted package mirror. Ordinary VMs download directly from Alpine. ISO sessions are temporary and the virtual disk edition retains changes. Generated images, dependencies and the mirror are excluded from Git.

## Browser prototype 1.2.0

The original browser-only prototype is included separately at the repository root. Follow the development steps below to build it.

Open index.html in a modern browser. The standalone desktop includes its font, icons and default wallpaper. You can also serve it over HTTPS or localhost. Add `#settings` to the URL to launch Settings directly.

Use Ctrl+K or Command+K to find apps, folders and settings. The gear icon or Ctrl+, or Command+, opens Settings. On a narrow screen use the category menu beside the search box. The Window menu supports split views, and the Windows page controls snapping and title bar actions.

## Local preferences and privacy
Aether runs in a browser. The desktop applies its own preferences and uses browser-reported network, permission, battery and device information where available. Use your host system for hardware configuration and system updates. Aether's update check compares the running build with version.json on its server. Weather is sample data. The terminal and folders are virtual. Mail opens the default email app, web links open externally, and Music plays local files that you choose.

Settings, folder names, notes and calendar events are saved in local browser storage for the current site and profile. Browsers can restrict storage for standalone files and private windows. Use Storage & Backup to export a JSON file before changing browsers or clearing site data. Restore asks for confirmation before replacing this local data. Reset settings preserves notes, folders and events. Custom wallpaper accepts JPEG, PNG or WebP up to 1.5 MB.

A PIN covers the interface at launch and when locked. It requires a secure browser context. It does not encrypt browser data, protect other tabs, or secure the computer. Keep your PIN safe. Backups are unencrypted and exclude the PIN. Use your device lock to protect sensitive information.

## Development
Use Node.js 22 or later. Run `npm ci` and `npm run build`. The output is in dist. Serve it with `python3 -m http.server 3000 --directory dist`. Run `npm test` against this server with Chromium at /usr/bin/chromium. Tests create isolated browser contexts and include mobile layout, live settings, backup restore and screen lock flows.
