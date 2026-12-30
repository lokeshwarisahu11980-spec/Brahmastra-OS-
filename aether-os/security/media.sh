#!/bin/bash
# Run in a new build directory after configure.sh. No host disk writes.
set -euo pipefail
src=$(dirname "$(realpath "$0")")
: "${AETHER_SIGN_KEY:?Supply a private build key outside root and stage}"
: "${AETHER_SIGN_CERT:?Supply the corresponding PEM certificate}"
: "${EFI_STUB:=/usr/lib/systemd/boot/efi/linuxx64.efi.stub}"
: "${SOURCE_DATE_EPOCH:=$(date +%s)}"
export SOURCE_DATE_EPOCH
for file in "$AETHER_SIGN_KEY" "$AETHER_SIGN_CERT"; do
 case "$(realpath "$file")" in "$PWD/root/"*|"$PWD/stage/"*) exit 1;; esac
done
mkdir -p stage/boot
bash "$src/motion.sh"
python3 "$src/../ramdisk.py"
cp root/sbin/aether-splash early/bin/
mkdir -p early/etc/aether
if [ -e root/etc/aether/reduced-motion ]; then touch early/etc/aether/reduced-motion; fi
unshare -Ur python3 "$src/early.py"
install -m755 "$src/init" early/init
rm stage/boot/vmlinuz
mksquashfs root stage/boot/aether.sfs -noappend -all-root -processors 4 -no-progress -comp zstd -Xcompression-level 12 -b 524288 -e boot var/cache/apk >squash.log
(cd stage/boot; sha256sum aether.sfs) > early/root.sha256
for mode in disk live; do
 echo "$mode" >early/edition
 (cd early; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet --reproducible -o -H newc -R 0:0) |pigz -n -4 > initrd
 cmdline="aether=$mode quiet loglevel=3 logo.nologo fbcon=nodefer console=tty0 module.sig_enforce=1 lockdown=integrity lsm=landlock,lockdown,yama,integrity,apparmor apparmor=1 init_on_alloc=1 randomize_kstack_offset=on page_alloc.shuffle=1 slab_nomerge pti=on vsyscall=none"
 ukify build --stub="$EFI_STUB" --linux=root/boot/vmlinuz-lts --initrd=initrd --cmdline="$cmdline" --os-release=@root/etc/os-release --uname="$(basename root/lib/modules/*-lts)" --output=unsigned.efi
 sbsign --key "$AETHER_SIGN_KEY" --cert "$AETHER_SIGN_CERT" --output "$mode.efi" unsigned.efi
 sbverify --cert "$AETHER_SIGN_CERT" "$mode.efi"
 if [ "$mode" = disk ]; then
  cp disk.efi stage/boot/
  (cd stage/boot; sha256sum disk.efi) >early/disk.sha256
 fi
done
truncate -s 48M stage/boot/efi.img
mkfs.vfat stage/boot/efi.img >/dev/null
export MTOOLS_SKIP_CHECK=1
mmd -i stage/boot/efi.img ::/EFI ::/EFI/BOOT
mcopy -i stage/boot/efi.img live.efi ::/EFI/BOOT/BOOTX64.EFI
# GPT + El Torito, one signed EFI entry, no legacy BIOS fallback.
xorriso -as mkisofs -quiet -V AETHER -r -J -c boot/boot.cat -e boot/efi.img -no-emul-boot -efi-boot-part --efi-boot-image -o Aether-Secure.iso stage
openssl x509 -in "$AETHER_SIGN_CERT" -outform DER -out Aether.cer
openssl x509 -in "$AETHER_SIGN_CERT" -pubkey -noout >Aether.pub
sha256sum Aether-Secure.iso Aether.cer Aether.pub >SHA256SUMS
openssl dgst -sha256 -sign "$AETHER_SIGN_KEY" -out Aether-Secure.iso.sig Aether-Secure.iso
openssl dgst -sha256 -verify Aether.pub -signature Aether-Secure.iso.sig Aether-Secure.iso
