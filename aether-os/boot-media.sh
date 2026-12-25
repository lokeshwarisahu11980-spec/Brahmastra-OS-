#!/bin/bash
set -eu -o pipefail
src=$(dirname "$(realpath "$0")")
lib=${OS_LIB:-/usr/lib}
mkdir -p stage/boot/{isolinux,grub}
python3 "$src/ramdisk.py"
(cd early; find . -print0 |cpio --null --quiet -o -H newc -R 0:0) |pigz -2 > stage/boot/initrd
cp "$lib/ISOLINUX/isolinux.bin" "$lib/syslinux/modules/bios/ldlinux.c32" stage/boot/isolinux/
cat > stage/boot/isolinux/isolinux.cfg <<'BOOT'
DEFAULT live
PROMPT 0
TIMEOUT 5
LABEL live
 KERNEL /boot/vmlinuz
 INITRD /boot/initrd
 APPEND aether=live quiet loglevel=3 console=ttyS0,115200 console=tty0
BOOT
cat > grub.cfg <<'BOOT'
search --no-floppy --label --set=root AETHER
linux /boot/vmlinuz aether=live quiet loglevel=3 console=ttyS0,115200 console=tty0
initrd /boot/initrd
boot
BOOT
grub-mkimage -d "$lib/grub/x86_64-efi" -O x86_64-efi -o BOOTX64.EFI -p /boot/grub -c grub.cfg linux normal search search_label iso9660 fat part_gpt part_msdos reboot boot ext2 echo test
truncate -s 8M stage/boot/efi.img
mkfs.vfat stage/boot/efi.img >/dev/null
export MTOOLS_SKIP_CHECK=1
mmd -i stage/boot/efi.img ::/EFI ::/EFI/BOOT
mcopy -i stage/boot/efi.img BOOTX64.EFI ::/EFI/BOOT/
