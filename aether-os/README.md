# Aether Secure Preview 0.5

The default build now produces a signed x86-64 UEFI live image. Read
[the secure build instructions](security/BUILD.md) and [the local security and
recovery guide](security/SECURITY.md) first. Use a disposable VM. This preview
has no production signing identity or physical hardware qualification.

## Historical 0.4 developer images

The following instructions only apply to the old developer images, available
by explicitly setting `AETHER_EDITION=legacy-vm`. They are insecure for real data.

# Aether 0.4 · Solstice

A bootable x86-64 Linux desktop preview with a native GTK App Store, Settings app, dock, launcher and task switcher. Alpine Linux 3.22 provides the base system, Linux 6.12 LTS the kernel, OpenRC the services, LightDM the login screen and Xfce 4.20 the window manager and desktop utilities.

## Try the live ISO first

Create a new virtual machine with 2–4 CPU cores, 4 GiB of RAM, standard VGA graphics, and a SATA or IDE optical drive. Attach Aether.iso as the optical disc. No virtual hard drive is required. Use legacy BIOS for the simplest setup. Network access is optional. Software emulation can take several minutes on first startup.

On a computer with QEMU installed, launch from the folder containing the ISO.

```sh
qemu-system-x86_64 -machine pc -cpu max -m 4096 -smp 3 -vga std -nic user,model=e1000 -boot d -cdrom Aether.iso
```

The live desktop signs in automatically. Its writable layer is in RAM. All changes are temporary. This disc has no installer and will not automatically repartition any drives.

## Use a persistent virtual machine

Create a new **x86-64** VM in a QEMU-based app such as UTM or virt-manager. Use UEFI firmware without Secure Boot in this VM, 4 GiB of RAM, standard VGA and a VirtIO drive. Import Aether.qcow2 as the boot disk instead of creating a blank disk. Detach the ISO. The 12 GiB virtual disk expands as you save data.

Use the US keyboard layout to set your own password when prompted. Password input is invisible. Type it again, then sign in as **aether**. The first boot has no default password. The local account has administrative access through doas. Keep a backup of the VM and use its Shut Down command before closing the emulator.

The included run-vm.sh launches the disk on Linux hosts with QEMU and Debian-style OVMF firmware paths. Place it beside Aether.qcow2. On other hosts set OVMF_CODE and OVMF_VARS to matching non-Secure-Boot firmware files before using the script. No physical disks are passed through.

## App Store

Use the blue shopping bag in the dock, Super + B, or Settings → Apps → App Store. Browse categories or search by name and choose Install. Wait for Open to appear. Installed lists applications managed by the store. Save your work and close an app before removing it. Home → All apps also includes the new launchers.

The 23 applications come from Alpine Linux 3.22. The package manager checks signatures, downloads dependencies and registers desktop launchers. The browser preview can reach only a private package mirror. Local VMs need internet access for downloads. The disk edition asks for administrative authentication and retains apps after shutdown. In the live edition changes are temporary. Large downloads such as LibreOffice can take several minutes on emulated hardware.

## Find your way around

- Use Window in the top menu bar to switch, minimize, maximize or tile windows. The bar provides shared desktop commands. Individual applications keep their own menus.
- Open Control Center with the sliders beside the clock to change transparency, animations and Do Not Disturb. Settings → Accessibility → Reduce motion also turns off desktop transitions. The browser viewer follows your device’s motion preference.

- Open Calculator from Home, the dock, or Super + C. Use Enter to evaluate and Escape to clear. Calculator uses the Cairo renderer on basic VM displays. Currency conversions depend on exchange-rate data and can be unavailable offline.
- Open Settings from the gear on the dock or with Super + I. Search with Ctrl + F. The display name in Account applies to the Settings profile. It leaves the Linux login name unchanged.
- Choose Appearance for desktop wallpapers, color mode, the Aether accent, window shadows and interface animations. Some applications use their own themes.
- Open Home from the mint icon or Super + Space. Use All apps to browse installed programs. Press Super + E for Files or Ctrl + Alt + T for Terminal.
- Use Task view beside Home or press Super + Z. Snap, maximize or minimize individual windows, or choose Tile windows for up to four apps. App minimum sizes can limit tiling on small screens. Choose a desktop in a window’s menu to move it.
- Switch apps with Alt + Tab, snap with Super + Left or Right, switch desktops with Ctrl + Alt + Left or Right and show the desktop with Super + D. Super is usually the Windows key or Command key mapped by the VM.
- On a phone in portrait orientation, tap Menus or Controls to zoom into either end of the menu bar. Tap Desktop to return. Use Home, Store, Settings and Tasks in the browser toolbar. Rotate for a wider view. Pinch to zoom and pan with two fingers. Choose Fit for two-finger scrolling in applications.
- The browser desktop uses an isolated Linux session or a QEMU guest, with a private package mirror and no audio stream. A VM detects only devices exposed to it. In a local VM with networking, a Wi-Fi connection on the host usually appears as Ethernet in the guest.
- This edition has an English interface. Use Time & language to set the menu bar clock and select additional keyboard layouts. Updates require a new image.

## Files in the live ISO and browser build

- Open Files from the dock. Start with Quick Access or choose My files for the full home directory. Drive capacity reflects the mounted file system. The three totals below it cover visible personal files, excluding hidden items, symbolic links and nested mounts.
- Use Ctrl+T, Ctrl+Tab and Ctrl+W for tabs. Alt+Left, Alt+Right and Alt+Up navigate the current tab. Ctrl+L edits the path. Ctrl+F narrows the current list by name. On Home it searches immediate home entries and recent files.
- Ctrl+1 through Ctrl+5 select Grid, List, Details, Columns and Gallery. Ctrl+plus and Ctrl+minus adjust the icon size. F4 toggles information and F9 toggles the sidebar. Space previews supported files. PDF and video previews show one page or frame. Open launches the associated application.
- Drag folders to Favorites or use the context menu. Drag onto a pin to insert before it. Drop files into a directory to copy them. Use Ctrl+X and Ctrl+V in the same Files window to move them. F2 renames, Delete moves to Trash and Ctrl+Shift+N creates a folder.
- Share copies paths or local file links. These links do not grant access from another computer. Thunar handles Trash, transfer progress, conflicts and properties. For advanced actions such as permissions or remote locations use More → Open in Thunar.

## Scope and safety

This is an experimental Linux distribution for VM testing. It has no physical-disk installer, signed Secure Boot chain, full-disk encryption, or tested recovery or kernel upgrade mechanism. Do not replace your existing operating system with this build or entrust it with sensitive data. Refresh the kernel and matching early boot archive together when rebuilding. Applications and firmware are specific to Linux and supported hardware. Windows and macOS applications do not run directly. Apple Silicon can emulate x86-64 with compatible software but cannot boot this image natively.

## Rebuild

Use a clean Debian 13 x86-64 build machine with unprivileged user namespaces and at least 12 GiB of free workspace. Required tools are bash, curl, tar, python3, coreutils, util-linux, cpio, pigz, squashfs-tools, isolinux, syslinux-common, grub-common, grub-efi-amd64-bin, mtools, dosfstools, e2fsprogs, gdisk, xorriso and qemu-utils. For testing add qemu-system-x86 and ovmf.

Run `bash build.sh` from this directory. The script creates a new out directory. It downloads the Alpine minirootfs and apk tools, checks the bootstrap hashes and uses Alpine's signed package indexes. The appliance uses current packages from the 3.22 branch. Upstream updates can change or retire individual package filenames. The supplied installed.tsv lists the exact shipped package versions, licenses, upstream URLs and Alpine packaging commits. Package sources and build recipes are available through https://pkgs.alpinelinux.org/ and https://gitlab.alpinelinux.org/alpine/aports. Each dependency retains its own license.

The build runs root-only package and filesystem operations inside a user namespace. Package owners outside the build UID map are restored on first boot from apk metadata. The source includes the Aether GTK shell, configuration, wallpaper, early boot scripts and VM image builder. It does not bundle upstream package sources.
