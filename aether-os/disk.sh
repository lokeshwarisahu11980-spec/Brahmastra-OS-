#!/bin/bash
set -euo pipefail
# Create a new virtual disk, never use a physical block device.
lib=${OS_LIB:-/usr/lib}
[ ! -e vm.raw ] || { echo "vm.raw already exists"; exit 1; }
truncate -s 12G vm.raw
sgdisk -n 1:2048:+64M -t 1:ef00 -n 2:0:0 -t 2:8300 vm.raw
cat > disk-grub.cfg <<'BOOT'
search --no-floppy --label --set=root AETHER_ROOT
linux /boot/vmlinuz-lts aether=disk quiet loglevel=3 console=tty0
initrd /boot/aether-initrd
boot
BOOT
grub-mkimage -d "$lib/grub/x86_64-efi" -O x86_64-efi -o disk.EFI -p /boot/grub -c disk-grub.cfg linux normal search search_label iso9660 fat part_gpt part_msdos reboot boot ext2 echo test
truncate -s 64M fat.raw
mkfs.vfat -F32 -n AETHER_EFI fat.raw
export MTOOLS_SKIP_CHECK=1
mmd -i fat.raw ::/EFI ::/EFI/BOOT
mcopy -i fat.raw disk.EFI ::/EFI/BOOT/BOOTX64.EFI
dd if=fat.raw of=vm.raw bs=1M seek=1 conv=notrunc status=none
install -m644 stage/boot/initrd root/boot/aether-initrd
# Read privileged files in an isolated build context or as the owner.
mke2fs -q -t ext4 -F -d root -L AETHER_ROOT -E offset=68157440,lazy_itable_init=1,lazy_journal_init=1 -b 4096 vm.raw 3128832
