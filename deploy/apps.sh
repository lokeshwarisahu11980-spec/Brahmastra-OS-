#!/bin/sh
set -eu
check_window() {
    target=$1
    shift
    "$@" &
    pid=$!
    for i in $(seq 1 80); do
        if xwininfo -root -tree | grep -iF "$target" >/dev/null; then
            echo "Window ready: $target"
            return
        fi
        sleep 0.25
    done
    xwininfo -root -tree
    echo "Window missing: $target" >&2
    exit 1
}
check_window 'Power options' aether-power
check_window 'Settings"' aether-settings
check_window 'App Store"' aether-store
check_window 'Files"' aether-files
check_window 'Thunar' thunar "$HOME/Documents"
check_window 'Mousepad' mousepad
check_window 'Ristretto' ristretto
check_window 'Terminal' xfce4-terminal --disable-server
check_window "Task Manager" aether-activity
check_window 'Calculator' aether-calculator
python3 /opt/aether/aether-os/tests/files.py
touch /run/aether/apps-tested
