#!/bin/bash
# Run inside the build directory with UID 0 in a private user namespace.
set -euo pipefail
src=$(dirname "$(realpath "$0")")
umask 022
cd root
printf 'Aether 0.3   /   Solstice\n' >etc/aether-release
echo aether >etc/hostname
printf '127.0.0.1 localhost aether\n::1 localhost aether\n' >etc/hosts
printf 'https://dl-cdn.alpinelinux.org/alpine/v3.22/%s\n' main community >etc/apk/repositories
rm -f etc/machine-id var/lib/dbus/machine-id dev/null
ln -sf /etc/machine-id var/lib/dbus/machine-id
mkdir -p etc/NetworkManager/conf.d mnt/{disc,base,cow} home/aether/{Desktop,Documents,Downloads,Pictures,Music,Videos} usr/local/{bin,share/aether} etc/doas.d
if ! grep -q '^aether:' etc/passwd; then
 echo 'aether:x:1000:1000:Aether:/home/aether:/bin/bash' >>etc/passwd
 echo 'aether:x:1000:' >>etc/group
 echo 'aether:!:::::::' >>etc/shadow
 for g in audio video netdev plugdev wheel; do chroot . /bin/busybox addgroup aether "$g"; done
fi
echo 'permit :wheel' >etc/doas.d/doas.conf
chmod 600 etc/doas.d/doas.conf
for spec in 'sysinit devfs procfs sysfs udev udev-trigger udev-settle' 'boot modules hwclock hostname bootmisc syslog sysctl localmount machine-id' 'default dbus elogind networkmanager bluetooth cupsd lightdm' 'shutdown killprocs savecache mount-ro'; do
 set -- $spec; level=$1;shift
 for svc; do test -f etc/init.d/$svc;ln -sf /etc/init.d/$svc etc/runlevels/$level/$svc; done
done
cat >etc/lightdm/lightdm.conf <<'CONF'
[LightDM]
logind-check-graphical=false
[Seat:*]
user-session=xfce
greeter-session=lightdm-gtk-greeter
greeter-hide-users=false
greeter-show-manual-login=true
CONF
cat >etc/lightdm/lightdm-gtk-greeter.conf <<'CONF'
[greeter]
background=/usr/local/share/aether/dunes.png
theme-name=Adwaita-dark
icon-theme-name=Papirus-Dark
font-name=Inter 11
default-user-image=#avatar-default
CONF
cat >etc/NetworkManager/conf.d/20-aether.conf <<'CONF'
[main]
plugins=keyfile
[device]
wifi.backend=wpa_supplicant
CONF
install -m755 "$src/config/aether-init" sbin/aether-init
install -m644 "$src/dunes.png" usr/local/share/aether/dunes.png
install -m644 "$src/dunes.png" usr/share/backgrounds/xfce/aether.png
ln -sf /usr/share/zoneinfo/UTC etc/localtime
printf 'tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0\n' >etc/fstab
# Recover directory owners and privileged mode bits from signed apk metadata.
awk '/^F:/{d=substr($0,3);f=d}/^R:/{f=d "/" substr($0,3)}/^[aM]:/{split($0,t,":");if(t[2]!=0||t[3]!=0||length(t[4])>3)printf "if [ -e \"/%s\" ]; then chown %s:%s \"/%s\" && chmod %s \"/%s\"; fi\n",f,t[2],t[3],f,t[4],f}' lib/apk/db/installed >etc/aether-modes
cd ..
bash "$src/customize.sh"
