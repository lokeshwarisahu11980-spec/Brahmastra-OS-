#!/bin/sh
# Start a disposable Alpine desktop on the host CPU. Only the display socket
# directory is shared writable. All changes to the system live in tmpfs.
set -eu
base=$(dirname "$(realpath "$0")")
os="$base/../scratch/os"
display=$1
set -- --overlay-src "$os/root"
if [ -d "$os/ui-current" ]; then
    set -- "$@" --overlay-src "$(realpath "$os/ui-current")"
fi
if [ -n "${AETHER_STATE_DIR:-}" ]; then
    set -- "$@" --overlay "$AETHER_STATE_DIR/upper" "$AETHER_STATE_DIR/work" / \
        --setenv AETHER_PERSISTENT 1
else
    set -- "$@" --tmp-overlay /
fi
exec bwrap --unshare-all --unshare-user --die-with-parent --new-session --disable-userns \
    --uid 1000 --gid 1000 --cap-drop ALL --hostname aether --clearenv \
    --setenv PATH /usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
    --setenv HOME /home/aether --setenv USER aether --setenv LOGNAME aether \
    --setenv LANG C.UTF-8 --setenv DISPLAY :1 --setenv XDG_RUNTIME_DIR /run/user/1000 \
    --setenv XDG_CURRENT_DESKTOP XFCE --setenv XDG_SESSION_TYPE x11 \
    "$@" --dev /dev --proc /proc \
    --tmpfs /tmp --tmpfs /run --tmpfs /dev/shm \
    --ro-bind "$os/mirror" /mirror --ro-bind "$os/native/usr/bin/Xvnc" /usr/bin/Xvnc \
    --ro-bind "$base/session.sh" /session.sh --bind "$display" /display \
    --chdir /home/aether /bin/sh /session.sh
