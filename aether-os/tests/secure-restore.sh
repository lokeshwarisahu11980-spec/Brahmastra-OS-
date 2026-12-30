#!/bin/bash
set -eu
bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --setenv PATH /usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin --setenv HOME /home/aether --ro-bind "$PWD/root" / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --tmpfs /home --tmpfs /media --chdir /tmp /bin/bash -ec '
mkdir -p /home/aether
openssl rand -hex 24 >/tmp/key
export RESTIC_PASSWORD_FILE=/tmp/key RESTIC_CACHE_DIR=/tmp/cache
echo test > /home/aether/original
for op in save verify restore; do echo /media | aether-backup "$op"; done
cmp /home/aether/original /home/aether/Restored.*/home/aether/original
echo PASS-UI-RESTORE
'
