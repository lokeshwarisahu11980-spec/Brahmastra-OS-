# Aether live console

Run `python3 live/server.py` on port 3000. The server serves the browser prototype at `/`, downloads at `/os/`, and the interactive desktop at `/live/`. The viewer uses noVNC on a WebSocket with an HTTPS fallback. All tabs share the same temporary desktop. Reconnecting reuses it. Ending the session, restarting, or stopping the runtime discards changes.

Keep the service behind an owner-only gateway. Authentication depends on the Cloud preview. Pass the preview hostname in `CODEX_PREVIEW_HOST`. The display server listens on a private Unix socket. Neither backend provides general internet access or audio streaming.

## Fast browser desktop

On Linux the default backend runs the staged Aether Alpine userspace on the host CPU. It uses the host kernel, so hardware, system services and boot behavior differ from an ISO boot. Bubblewrap isolates processes, networking and the filesystem. The session runs as an unprivileged user in a temporary overlay, with a read-only package mirror and a private writable socket directory. The store runs APK directly inside this overlay. Packages that require privileged setup may be limited.

Use a current `bwrap` with user namespaces, `--disable-userns` and `--tmp-overlay` support. Prepare the customized Alpine root under `scratch/os/root` using the OS build, including the current store and package helper. Extract `usr/bin/Xvnc` from the matching verified Alpine tigervnc package (tested with 1.15.0-r0) into `scratch/os/native/usr/bin/Xvnc`, preserving executable permissions. Keep the signed main and community indexes and the catalog's dependency packages under `scratch/os/mirror`. Do not modify the staged root during a running session.

## ISO desktop

Set `AETHER_BACKEND=vm` to boot `dist/os/Aether.iso` with QEMU. This is also the fallback when the native prerequisites are absent. Use QEMU x86-64 with SeaBIOS, a standard VGA ROM and VNC support. The server can use the local tool directory in scratch/os or a system QEMU install.

In VM mode the App Store uses QEMU restricted user networking. A guest-only HTTP endpoint at 10.0.2.100 serves signed indexes and packages through the executable `live/mirror.py`. No internet forwarding or host HTTP listener is required. Downloaded VMs use the distribution’s HTTPS repositories by default.

## Development

Use Node 22+ and Python 3.12 with aiohttp 3.14. Run `npm ci` followed by `node live/build.cjs` to rebuild the viewer. The server uses the generated dist assets directly. To audit the catalog from scratch/os, source ./env and run `python3 ../../live/check-mirror.py`. Refresh packages and test compatibility with the image whenever indexes change.

## Updating a running preview

After editing the app UI, run `bash live/stage-ui.sh` in the workspace. This stages an additional read-only filesystem layer for future desktops. The current session keeps its existing layer until the owner restarts. Preserve old layers while desktops are using them. The image build applies the same files via `aether-os/configure-ui.sh`. A preview restart discards temporary files, settings and installed apps.
