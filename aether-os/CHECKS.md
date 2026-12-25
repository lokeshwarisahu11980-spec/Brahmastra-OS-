# Image checks

The release target is a virtual x86-64 computer. QEMU runs the boot checks with a file-backed disk or CD-ROM, a standard VGA adapter, emulated input, NAT Ethernet and 3 GiB of memory. No host block devices are connected.

1. Check the supplied SHA256SUMS against the files you downloaded. On Windows use Get-FileHash. On macOS use shasum -a 256. On Linux use sha256sum.
2. For the live image, attach the disc to an empty VM and wait for the App Store. Install Drawing. Open it, draw a line, close it, then remove it from Installed. Open Home. Type Displays in the search field, select the result and verify that the native display utility opens. Close the utility, then press Super + Space.
3. For the disk, boot with UEFI and a VirtIO controller. Set an initial password in the VM console. Sign in using aether and that password.
4. Save a test file in Documents. Restart the virtual computer, sign back in and verify the file is still there.
5. Keep test credentials out of the distribution by using a disposable copy or a separate QEMU overlay. Never connect your real system drive to the test VM.


## Settings and multitasking checks

- Open each Settings page, search for wallpaper and change the image, accent and mode. Check that the selected options remain when reopening the app. Return to Appearance with the history arrows.
- Change the dock size and the number of desktops from Dock & windows. Check that the dock moves with the display edge and Task view shows the same number of desktops.
- Launch the editor and Settings. Use Task view to tile both and confirm the sidebar folds in narrow mode. Use the sidebar button, then choose a page to return to the content.
- Move the editor to another desktop. Switch to that desktop and check that the editor still has its document. Minimize it and click its dock icon to restore it.
- Verify the live image marks the session temporary and the disk edition offers password and lock controls.
