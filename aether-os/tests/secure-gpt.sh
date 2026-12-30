#!/bin/bash
set -eu
bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --setenv PATH /usr/bin:/bin:/usr/sbin:/sbin --setenv HOME /home/aether --ro-bind "$PWD/root" / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --chdir /tmp /bin/bash -ec '
truncate -s 10G file
wipefs --noheadings -O TYPE file
printf "label: gpt\nsize=256M,type=U\ntype=CA7D7CCB-63ED-4C53-861C-1742536059CC\n" | sfdisk --lock file
wipefs --noheadings -O TYPE file
lsblk --list-columns |grep -E "MOUNTPOINTS|MAJ:MIN"
'
