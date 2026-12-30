#!/bin/bash
# Called before sealing the base filesystem. Also used to refresh an existing staging tree.
set -euo pipefail
src=$(dirname "$(realpath "$0")")
gcc -std=gnu11 -Os -Wall -Wextra -static -s -fstack-protector-strong -D_FORTIFY_SOURCE=2 "$src/splash.c" -lm -o root/sbin/aether-splash
chmod 755 root/sbin/aether-splash
install -m755 "$src/firstboot" root/sbin/aether-init
install -m755 "$src/runlevel" root/sbin/aether-runlevel
sed -i 's|:/sbin/openrc |:/sbin/aether-runlevel |' root/etc/inittab
if ! grep -q /dev/aether-ready root/etc/init.d/lightdm; then
 sed -i '/^start_pre() {/a\    touch /dev/aether-ready || :' root/etc/init.d/lightdm
fi
sed -i 's|^default-user-image=.*|default-user-image=/usr/share/pixmaps/aether.svg|' root/etc/lightdm/lightdm-gtk-greeter.conf
install -m755 "$src"/aether-{install,policy,backup} root/usr/local/bin/
if [[ ${AETHER_REDUCED_MOTION:-0} == 1 ]]; then touch root/etc/aether/reduced-motion; fi
