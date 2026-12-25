#!/bin/bash
set -eu
lib=${OS_LIB:-/usr/lib}
mksquashfs root stage/boot/aether.sfs -noappend -all-root -processors 4 -no-progress -comp zstd -Xcompression-level 5 -b 262144 -e boot var/cache/apk >squash.log
xorriso -as mkisofs -quiet -V AETHER -r -J -isohybrid-mbr "$lib/ISOLINUX/isohdpfx.bin" -c boot/isolinux/boot.cat -b boot/isolinux/isolinux.bin -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/efi.img -no-emul-boot -isohybrid-gpt-basdat -o Aether.iso stage
