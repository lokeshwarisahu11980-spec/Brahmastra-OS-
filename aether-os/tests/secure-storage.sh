#!/bin/bash
# Run from the new build directory. No host device or network is exposed.
set -eu
bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --setenv PATH /usr/bin:/bin:/usr/sbin:/sbin --setenv HOME /home/aether --setenv LANG C.UTF-8 --ro-bind "$PWD/root" / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --chdir /tmp /bin/bash -ec '
umask 077
openssl rand -hex 24 |tr -d "\n" >password
openssl rand -hex 24 |tr -d "\n" >recovery
truncate -s 80M sample
opts=(--pbkdf argon2id --pbkdf-memory 262144 --pbkdf-parallel 2 --pbkdf-force-iterations 4)
cryptsetup luksFormat --batch-mode --type luks2 --label AETHER_SYS "${opts[@]}" --key-file password sample
cryptsetup luksAddKey "${opts[@]}" --key-file password sample recovery
cryptsetup open --test-passphrase --key-file recovery sample
cryptsetup open --test-passphrase --key-file password sample
if echo invalid | cryptsetup open --test-passphrase --key-file - sample; then exit 1; fi
cryptsetup luksDump sample|grep -E "Version:|PBKDF:|Label:"
echo PASS-LUKS
export RESTIC_REPOSITORY=/tmp/backup RESTIC_CACHE_DIR=/tmp/cache RESTIC_PASSWORD_FILE=/tmp/password
mkdir source; echo test >source/sample
restic init
restic backup --quiet source
restic check --read-data
restic restore --verify latest --target output
cmp source/sample output/source/sample
echo PASS-RESTORE
'
