# Image checks

The release target is a virtual x86-64 computer. QEMU runs the boot checks with a file-backed disk or CD-ROM, a standard VGA adapter, emulated input, NAT Ethernet and 3 GiB of memory. No host block devices are connected.

1. Check the supplied SHA256SUMS against the files you downloaded. On Windows use Get-FileHash. On macOS use shasum -a 256. On Linux use sha256sum.
2. For the live image, attach the disc to an empty VM and wait for the desktop and open the App Store. Install Drawing. Open it, draw a line, close it, then remove it from Installed. Open Home. Type Displays in the search field, select the result and verify that the native display utility opens. Close the utility, then press Super + Space.
3. For the disk, boot with UEFI and a VirtIO controller. Set an initial password in the VM console. Sign in using aether and that password.
4. Save a test file in Documents. Restart the virtual computer, sign back in and verify the file is still there.
5. Keep test credentials out of the distribution by using a disposable copy or a separate QEMU overlay. Never connect your real system drive to the test VM.


## Settings and multitasking checks

- Open each Settings page, search for wallpaper and change the image, accent and mode. Check that the selected options remain when reopening the app. Return to Appearance with the history arrows.
- Change the dock size and the number of desktops from Dock & windows. Check that the dock moves with the display edge and Task view shows the same number of desktops.
- Launch the editor and Settings. Use Task view to tile both and confirm the sidebar folds in narrow mode. Use the sidebar button, then choose a page to return to the content.
- Move the editor to another desktop. Switch to that desktop and check that the editor still has its document. Minimize it and click its dock icon to restore it.
- Verify the live image marks the session temporary and the disk edition offers password and lock controls.

## Calculator and app layout checks

- Start with an empty desktop. Launch Calculator from its dock icon, enter 23 + 4 and press Enter. Verify 27, then close the window and reopen it from Home search.
- Try decimal arithmetic, multiplication, division by zero, Escape to clear, and a new calculation. Check both keyboard input and pointer clicks. Test the Basic and Advanced mode switch.
- Open All apps and use its Calculator entry. Check Super + C and the terminal command `gnome-calculator`. On a software display the application should open without a GLES loader abort.
- Tile Settings, Task Manager and App Store at half width. Use the sidebar button and Ctrl + F. Confirm the selected page is reachable with a keyboard, window controls remain visible and process values sort numerically.
- Check light and dark modes, large text and reduced motion. Test at 1280 × 800 and at a compact window width below 760 pixels.

## Files regression checks

Run `python3 tests/files.py` inside an isolated Aether graphical session with the current UI installed. The test creates disposable local data, exercises all five views, hidden files, multi-selection, tabs, search, favorites, real copy and move operations, navigation, thumbnail decoding, 2,000 files and a compact layout. It temporarily changes Files preferences and the clipboard.

For manual checks, open Files from the dock. Create and rename a folder, confirm a duplicate name is rejected, then move it to Trash and restore it. Check the preview and information panel in both themes. Verify keyboard focus, the collapsible sidebar and the compact view selector when tiled. Try a long transfer and a name conflict with disposable files.
