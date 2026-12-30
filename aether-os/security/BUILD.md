# Build and verify Aether Secure Preview

Use an unprivileged account on Debian 13 x86-64 with user namespaces enabled.
Install bash, Python 3, curl, tar, util-linux, coreutils, cpio, pigz,
squashfs-tools, dosfstools, mtools, xorriso, systemd-ukify, systemd-boot-efi,
sbsigntool, OpenSSL and bubblewrap. Use a new, private workspace. Keep signing
material outside the build tree. For repeat builds, preserve the authenticated
Alpine 3.22 repositories and bootstrap hashes, record the tool versions and set
SOURCE_DATE_EPOCH to your release timestamp. Upstream indexes, file times,
FAT metadata and signing timestamps can change, so byte identity is not guaranteed.

For local evaluation only, create a dedicated signing certificate. Never share
the key. Use an offline signing environment and managed release keys for a
distribution. An image signed with your certificate will require its own trust
enrollment. Do not sign an unreviewed tree with your platform keys.

```sh
mkdir -m 700 "$HOME/aether-signing"
export AETHER_SIGN_KEY="$HOME/aether-signing/preview.key"
export AETHER_SIGN_CERT="$HOME/aether-signing/preview.pem"
openssl req -x509 -newkey rsa:3072 -days 365 -sha256 -subj '/CN=Aether local preview/' \
  -keyout "$AETHER_SIGN_KEY" -out "$AETHER_SIGN_CERT"
bash build.sh
cd out
bash ../tests/secure-storage.sh
```

The bootstrap tarballs are SHA-256 pinned. APK checks Alpine repository
signatures before installing. ukify combines systemd-stub, kernel, boot policy
and initramfs. sbsign signs both the live and installed UKIs. The live
initramfs pins the installed UKI digest and both pin the SquashFS digest. The
installer verifies those artifacts before requesting a disk. The installed EFI
loader is at EFI/BOOT/BOOTX64.EFI. There is no BIOS boot option.

## Verify files before booting

Obtain the certificate fingerprint independently of the download. In the
release directory, compare the entire SHA-256 digest of Aether.cer to that
trusted value, then run the following commands. Do not rely on an unsigned
manifest or public key from an unknown source.

```sh
sha256sum Aether.cer
openssl x509 -inform DER -in Aether.cer -pubkey -noout > trusted.pub
openssl dgst -sha256 -verify trusted.pub -signature Aether-Secure.iso.sig Aether-Secure.iso
sha256sum -c SHA256SUMS
```

Use a disposable x86-64 UEFI VM with 4 GiB or more RAM, standard VGA,
a SATA optical drive and optionally a new blank 10 GiB VirtIO disk. Enroll the
certificate as an additional trusted certificate in the VM's Secure Boot db.
Do not change physical firmware keys. With OVMF and Debian virt-firmware,
create a separate variable store for testing. This command only initializes a
new VM file. The certificate used for the throwaway platform keys is generated
separately by virt-fw-vars.

```sh
openssl x509 -inform DER -in Aether.cer -out preview.pem
virt-fw-vars -i /usr/share/OVMF/OVMF_VARS_4M.fd --enroll-generate 'Disposable test platform' \
  --no-microsoft --add-db "$(cat /proc/sys/kernel/random/uuid)" preview.pem --secure-boot -o test-vars.fd
qemu-system-x86_64 -machine q35,smm=on -cpu max -m 4096 -smp 3 -vga std -nic none \
  -global driver=cfi.pflash01,property=secure,value=on \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd \
  -drive if=pflash,format=raw,file=test-vars.fd -cdrom Aether-Secure.iso -boot d
```

Choose a local password when prompted and sign in as **aether**. Software
emulation can take several minutes. The signed preview still works offline.
Never enroll the evaluation certificate on your primary PC. The private key
for the distributed preview is disposable and unavailable for future updates.
