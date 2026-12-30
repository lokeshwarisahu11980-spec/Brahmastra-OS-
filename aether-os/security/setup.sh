#!/bin/bash
set -euo pipefail
src=$(dirname "$(realpath "$0")")
cd root
test -f etc/aether-modes
mkdir -p mnt/verified etc/{apparmor.d,sysctl.d,security,modprobe.d,aether,polkit-1/rules.d} usr/local/sbin
install -m755 "$src/firstboot" sbin/aether-init
install -m755 "$src"/aether-* usr/local/bin/
install -m644 "$src"/SECURITY.md usr/local/share/aether/Security.txt
rm -f etc/runlevels/default/{bluetooth,cupsd} etc/aether-mirror etc/shadow- etc/gshadow- etc/.pwd.lock
# Local passwords and single-use graphical elevation. Alpine doas uses shadow directly.
printf 'deny :wheel\n' >etc/doas.d/doas.conf
chmod 0755 usr/bin/doas
sed -i '/"\/usr\/bin\/doas"/d' etc/aether-modes
# Use PAM via pkexec for all privileged operations.
cat >etc/pam.d/base-auth <<'PAM'
auth required pam_faillock.so preauth silent
auth [success=1 default=bad] pam_unix.so
auth [default=die] pam_faillock.so authfail
auth required pam_faillock.so authsucc
auth required pam_nologin.so
auth required pam_env.so
-auth optional pam_gnome_keyring.so
PAM
printf 'deny = 5\nfail_interval = 900\nunlock_time = 300\nsilent\n' >etc/security/faillock.conf
sed -i 's/auth .*pam_unix.so/auth include base-auth/' etc/pam.d/polkit-1
cat >etc/pam.d/base-password <<'PAM'
password requisite pam_pwquality.so retry=3 minlen=14 dcredit=0 ucredit=0 lcredit=0 ocredit=0 enforce_for_root
password required pam_unix.so use_authtok sha512 rounds=200000 shadow
-password optional pam_gnome_keyring.so use_authtok
PAM
cat >etc/polkit-1/rules.d/00-aether.rules <<'JS'
polkit.addRule(function(action, subject) {
    if (action.id == "org.freedesktop.policykit.exec" ||
        action.id == "org.freedesktop.NetworkManager.settings.modify.system")
        return polkit.Result.AUTH_ADMIN;
});
JS
sed -i '/^allow-guest=/d; /^xserver-allow-tcp=/d' etc/lightdm/lightdm.conf
sed -i 's/greeter-hide-users=false/greeter-hide-users=true/' etc/lightdm/lightdm.conf
sed -i '/^\[Seat:\*\]/a allow-guest=false\nxserver-allow-tcp=false' etc/lightdm/lightdm.conf
cat >etc/sysctl.d/70-aether.conf <<'SYS'
kernel.randomize_va_space=2
kernel.kptr_restrict=2
kernel.dmesg_restrict=1
kernel.unprivileged_bpf_disabled=1
kernel.perf_event_paranoid=3
kernel.yama.ptrace_scope=1
kernel.kexec_load_disabled=1
fs.suid_dumpable=0
fs.protected_hardlinks=1
fs.protected_symlinks=1
fs.protected_fifos=2
fs.protected_regular=2
net.ipv4.ip_forward=0
net.ipv4.conf.all.accept_redirects=0
net.ipv4.conf.default.accept_redirects=0
net.ipv4.conf.all.send_redirects=0
net.ipv4.conf.all.accept_source_route=0
net.ipv6.conf.all.accept_redirects=0
net.ipv6.conf.default.accept_redirects=0
net.ipv4.tcp_syncookies=1
SYS
echo '* hard core 0' >>etc/security/limits.conf
echo 'umask 077' >etc/profile.d/aether-privacy.sh
sed -i "/pam_umask/d" etc/pam.d/lightdm
printf 'session required pam_umask.so umask=0077\n' >>etc/pam.d/lightdm
for mod in dccp rds tipc firewire_core thunderbolt_net; do echo "install $mod /bin/false"; done >etc/modprobe.d/aether.conf
sed -i '/^wifi.scan-rand-mac-address=/,$d' etc/NetworkManager/conf.d/20-aether.conf
cat >>etc/NetworkManager/conf.d/20-aether.conf <<'NM'
wifi.scan-rand-mac-address=yes
[connection]
wifi.cloned-mac-address=stable
[connectivity]
enabled=false
NM
printf 'rc_need="nftables"\n' >etc/conf.d/networkmanager
for service in nftables apparmor aether-status; do ln -sf /etc/init.d/$service etc/runlevels/boot/$service; done
install -m755 "$src/status.init" etc/init.d/aether-status
install -m644 "$src/firewall.nft" etc/nftables.nft
install -m644 "$src/clam.profile" etc/apparmor.d/usr.bin.clamscan
install -m644 "$src/policies.json" usr/lib/firefox-esr/distribution/policies.json
install -m644 "$src/dot.conf" etc/unbound/aether.conf
sed -i "s/^HidePII=false/HidePII=true/" etc/usbguard/usbguard-daemon.conf
xf=home/aether/.config/xfce4/xfconf/xfce-perchannel-xml
sed -i '/<channel name="thunar"/a <property name="misc-volume-management" type="bool" value="false"/>' "$xf/thunar.xml"
sed -i '/name="RecentFilesEnabled"/d' "$xf/xsettings.xml"
sed -i '/<property name="Gtk" type="empty">/a <property name="RecentFilesEnabled" type="bool" value="false"/>' "$xf/xsettings.xml"
cat >"$xf/xfce4-screensaver.xml" <<'XML'
<channel name="xfce4-screensaver" version="1.0">
 <property name="saver" type="empty"><property name="enabled" type="bool" value="true"/><property name="idle-activation" type="empty"><property name="enabled" type="bool" value="true"/><property name="delay" type="int" value="5"/></property></property>
 <property name="lock" type="empty"><property name="enabled" type="bool" value="true"/><property name="saver-activation" type="empty"><property name="enabled" type="bool" value="true"/><property name="delay" type="int" value="0"/></property><property name="sleep-activation" type="bool" value="true"/></property>
</channel>
XML
ln -sf /usr/local/share/aether/art/appSettings.svg usr/share/pixmaps/aether-security.svg
cat >usr/share/applications/aether-security.desktop <<'DESK'
[Desktop Entry]
Name=Aether Security & Privacy
Icon=aether-security
Exec=aether-settings --security
Type=Application
Categories=Settings;Security;
DESK
sed -i 's/settings.py$/settings.py "$@"/' usr/local/bin/aether-settings
sed -i 's/0\.4 /0.5 /g' etc/{issue,aether-release}
sed -i 's/Solstice 0.4/Secure Preview 0.5/;s/Storage is not encrypted./See Security.txt for encryption and recovery./' usr/local/share/aether/Guide.txt
touch etc/aether/hardened
(cd ..; python3 "$src/../inventory.py") >usr/local/share/aether/installed.tsv
# Avoid package hooks ever replacing the signed kernel on disk.
sed -i "s/^linux-lts$/linux-lts=$(awk '/^P:linux-lts$/{getline; print substr($0,3)}' lib/apk/db/installed)/" etc/apk/world
# Do not launch the Bluetooth applet while the service is disabled.
printf '[Desktop Entry]\nType=Application\nName=Bluetooth\nHidden=true\n' >home/aether/.config/autostart/blueman.desktop
chmod 700 home/aether
