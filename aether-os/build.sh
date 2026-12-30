#!/bin/bash
# Build in an unprivileged user namespace. Never mount a host disk.
set -eu -o pipefail
umask 022
src=$(dirname "$(realpath "$0")")
if (( EUID == 0 )); then echo "Use an unprivileged Linux account." >&2; exit 1;fi
# A secure build is the default. The historical developer VM is opt-in only.
case "${AETHER_EDITION:-secure}" in
 secure)
  : "${AETHER_SIGN_KEY:?Path to your offline build key}"
  : "${AETHER_SIGN_CERT:?Path to your public signing certificate}"
  export AETHER_SIGN_KEY=$(realpath "$AETHER_SIGN_KEY")
  export AETHER_SIGN_CERT=$(realpath "$AETHER_SIGN_CERT")
  test -f "$AETHER_SIGN_KEY" && test -f "$AETHER_SIGN_CERT" || exit 1
  extra=$(cat "$src/security.packages")
  ;;
 legacy-vm) extra='' ;;
 *) echo 'Unknown edition' >&2; exit 1 ;;
esac
work=${1:-"$src/out"}
mkdir "$work"
cd "$work"
mkdir root
alpine=https://dl-cdn.alpinelinux.org/alpine/v3.22
curl -fLsS "$alpine/releases/x86_64/alpine-minirootfs-3.22.8-x86_64.tar.gz" -o mini.tgz
curl -fLsS "$alpine/main/x86_64/apk-tools-static-2.14.15-r0.apk" -o apk.tgz
sha256sum -c <<'HASH'
2d7f46af9b7e86ad64ebeba3fe9b75b62dd5b259e708afb2ab21268f627696e5  mini.tgz
1e3f3ef9b817b148990ebd266c3560b200741773b91cc6bfdb484bd929dce854  apk.tgz
HASH
tar xzf mini.tgz --no-same-owner -C root
tar xzf apk.tgz sbin/apk.static
apk=(unshare -Ur "$PWD/sbin/apk.static" --root "$PWD/root" --cache-dir /var/cache/apk)
"${apk[@]}" update
# Alpine verifies packages against its repository indexes. apk cannot set a
# subset of non-root directory owners in a single-UID namespace. Defer these.
if ! "${apk[@]}" add --no-chown $(cat "$src/packages") $extra >install.log 2>&1;then
 if ! grep -q '^OK:' install.log || grep '^ERROR:' install.log |grep -v 'errors updating directory permissions'; then tail -50 install.log; exit 1; fi
fi
unshare -Ur bash "$src/configure.sh"
if [[ ${AETHER_EDITION:-secure} == secure ]]; then
 unshare -Ur bash "$src/security/setup.sh"
 bash "$src/security/media.sh"
 exit
fi
bash "$src/boot-media.sh"
bash "$src/iso.sh"
unshare -Ur bash "$src/disk.sh"
qemu-img convert -f raw -O qcow2 -o compression_type=zstd -c vm.raw Aether.qcow2
sha256sum Aether.iso Aether.qcow2 > SHA256SUMS
