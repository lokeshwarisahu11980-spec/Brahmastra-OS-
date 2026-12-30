#!/bin/sh
set -eu
mkdir -p "$XDG_RUNTIME_DIR" /tmp/.X11-unix /var/cache/apk
chmod 700 "$XDG_RUNTIME_DIR"
echo 'Aether live session' >/etc/aether-mode
touch /run/aether-native
# End only this disposable session. The viewer can start a fresh one.
cat >/usr/local/bin/xfce4-session-logout <<'EOF'
#!/bin/sh
kill -TERM "$(cat /run/aether-shell.pid)"
EOF
chmod 755 /usr/local/bin/xfce4-session-logout
dbus-uuidgen --ensure=/etc/machine-id
printf '/mirror/main\n/mirror/community\n' >/etc/apk/repositories
Xvnc :1 -geometry 1280x800 -depth 24 -SecurityTypes None -rfbport -1 \
    -rfbunixpath /display/vnc.sock -AlwaysShared -FrameRate 40 -nolisten tcp \
    -s 0 -dpms -AcceptCutText=0 -SendCutText=0 -SendPrimary=0 &
while ! xrandr --current >/dev/null 2>&1; do
    kill -0 "$!"
    sleep 0.04
done
# Xvnc has no GPU. Avoid probing EGL in all GTK 4 applications.
export GSK_RENDERER=cairo GDK_DISABLE=gl,vulkan
exec dbus-run-session -- sh -c '
    gsettings set org.gnome.calculator refresh-interval 0
    xfsettingsd --no-daemon &
    xfwm4 --compositor=on &
    xfdesktop &
    thunar --daemon &
    echo $$ >/run/aether-shell.pid
    exec aether-start
'
