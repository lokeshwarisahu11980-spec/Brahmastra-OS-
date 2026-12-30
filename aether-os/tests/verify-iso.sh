#!/bin/bash
# Read-only release test. Run in the directory containing the release.
set -euo pipefail
: "${AETHER_CERT_SHA256:?Supply the SHA-256 certificate fingerprint from a separate trusted source}"
[[ $(sha256sum Aether.cer | cut -d' ' -f1) == "$AETHER_CERT_SHA256" ]]
tmp=$(mktemp -d)
trap 'chmod u+w "$tmp/media" 2>/dev/null || true; find "$tmp" -depth -delete' EXIT
openssl x509 -inform DER -in Aether.cer -out "$tmp/cert.pem"
openssl x509 -in "$tmp/cert.pem" -pubkey -noout >"$tmp/cert.pub"
openssl dgst -sha256 -verify "$tmp/cert.pub" -signature Aether-Secure.iso.sig Aether-Secure.iso
sha256sum -c SHA256SUMS
xorriso -osirrox on -indev Aether-Secure.iso -extract /boot "$tmp/media"
cd "$tmp"
mcopy -i media/efi.img ::/EFI/BOOT/BOOTX64.EFI live.efi
for image in live.efi media/disk.efi; do
 sbverify --cert cert.pem "$image"
 objcopy --dump-section .cmdline=params --dump-section .initrd=archive "$image" test.efi
 grep -aF 'module.sig_enforce=1' params
 grep -aF 'lockdown=integrity' params
 gzip -dc archive |cpio -id --quiet -u --no-absolute-filenames edition root.sha256 disk.sha256 bin/aether-splash
 test -x bin/aether-splash
 unsquashfs -cat media/aether.sfs sbin/aether-splash | cmp - bin/aether-splash
 unlink bin/aether-splash
 if [ "$image" = live.efi ]; then
  grep -x live edition
  (cd media; sha256sum -c ../disk.sha256)
 else
  grep -x disk edition
 fi
 (cd media; sha256sum -c ../root.sha256)
done
unsquashfs -cat media/aether.sfs etc/shadow |awk -F: '
 $1=="root" && $2=="*" {root=1}
 $1=="aether" && $2=="!" {localuser=1}
 END {exit !(root && localuser)}'
unsquashfs -cat media/aether.sfs etc/nftables.nft | grep 'policy drop'
unsquashfs -cat media/aether.sfs usr/local/bin/aether-isolate | grep -- '--unshare-user'
unsquashfs -cat media/aether.sfs usr/local/bin/aether-install | grep 'wipefs --noheadings -O TYPE'
echo 'PASS signed UKIs, embedded manifests, account defaults and policies'
