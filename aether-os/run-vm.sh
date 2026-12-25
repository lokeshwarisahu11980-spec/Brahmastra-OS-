#!/bin/sh
set -eu
cd "$(dirname "$0")"
code=${OVMF_CODE:-/usr/share/OVMF/OVMF_CODE_4M.fd}
template=${OVMF_VARS:-/usr/share/OVMF/OVMF_VARS_4M.fd}
test -r Aether.qcow2 || { echo "Put Aether.qcow2 beside this script."; exit 1; }
test -f "$code" && test -f "$template" || { echo "Install OVMF or set OVMF_CODE and OVMF_VARS."; exit 1; }
test -f Aether-vars.fd || cp "$template" Aether-vars.fd
exec qemu-system-x86_64 -machine pc -cpu max -m 4096 -smp 3 -vga std -nic user,model=e1000 \
 -drive "if=pflash,format=raw,readonly=on,file=$code" \
 -drive if=pflash,format=raw,file=Aether-vars.fd \
 -drive file=Aether.qcow2,if=virtio,format=qcow2
