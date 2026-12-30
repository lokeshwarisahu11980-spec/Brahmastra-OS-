# Aether Motion • 0.5 evaluation image

Use only an isolated disposable x86-64 VM. Read BUILD.md and SECURITY.md before use. The preview uses a new evaluation certificate, different from the original 0.5 preview. Verify its SHA-256 fingerprint independently. Never replace physical firmware keys. The Linux build additionally requires GCC and static libc/libm development files (Debian gcc and libc6-dev).

## What drives the display

- The signed EFI images set fbcon=nodefer so the Linux console takes over from firmware. The firmware and its own boot screens remain outside Aether control.
- A small static fbdev program starts alongside the signed driver loader. It uses the official shell/aether.svg geometry, black background, mint edge lighting and a short eased reveal. No X server, web client or network service is required.
- The thin bar is specifically for reading and checking the system image. Its first half follows the bytes copied to RAM. Its second half uses the SHA-256 process read counter, capped at the image size. Only a successful checksum allows startup. Neither time nor the bar determines success. Other operations get an indeterminate ring.
- The renderer stops before cryptsetup or passwd handles input. Both remain native text prompts. No keyboard events or secrets pass through the renderer.
- The OpenRC stage starts after account setup. LightDM start_pre requests the fade. The renderer stops if VT1 loses focus or graphics mode begins. Display-manager startup is not a first-frame guarantee. A driver handoff or modeset may cause a blank interval.
- If startup used the splash, OpenRC output goes to VT6. Use Alt+F6 at the text console or Ctrl+Alt+F6 in the graphical session. Return with Alt+F1 for setup. Early boot errors and failed integrity checks remain on the primary console. Use trusted live media and SECURITY.md for offline recovery.
- The renderer needs a linear 32-bit BGRX framebuffer on VT1. Other formats or inactive VT1 fall back to the console. The loop targets 60 Hz, or 30 Hz for three or fewer online CPUs. Rendering load, display refresh and emulation can reduce throughput. No minimum splash duration is enforced.
- For reduced motion across the whole boot, build with AETHER_REDUCED_MOTION=1 bash build.sh in a fresh build directory and sign with your own test key. This removes timed effects while retaining measured progress. Creating /etc/aether/reduced-motion on an installed volume affects only the later stage. A new signed image is required to change early boot behavior.
- Shutdown and restart request the same renderer through OpenRC if the text VT is available. Installation, update and recovery tools retain their native terminal controls with coordinated headings. There is no graphical rescue environment or hibernation path in this no-swap edition.

## Tests

Run the following from the source tree to check centering, edge sizes, long-running motion, reduced motion, progress rendering and clearing.

```sh
gcc -O2 -fsanitize=address,undefined tests/splash.c -lm -o check-splash
./check-splash
```

In the verification kit directory, place the ISO alongside SHA256SUMS, set AETHER_CERT_SHA256 to the authenticated fingerprint, and run bash verify-iso.sh. The script checks both boot image signatures and hashes and compares both embedded renderers to the installed binary. Use a temporary directory with 1 GiB of free space.
