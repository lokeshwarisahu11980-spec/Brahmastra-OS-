Aether Secure Preview 0.5 • x86-64 UEFI

Use only a disposable VM for evaluation. The preview uses a build-specific signing
certificate. Verify its SHA-256 fingerprint separately before trusting it. The
firmware db must trust Aether.cer to enforce Secure Boot. Do not replace factory
platform keys. The signed kernel image includes the kernel, boot policy and
initramfs. Its internal SHA-256 manifest authenticates the RAM copy of the base
filesystem. Mutable installed changes are encrypted but not verified at boot.
Do not use this preview with sensitive data.

At startup choose a unique 14+ character passphrase for aether. Use a US keyboard.
Live changes disappear at shutdown. No SSH service, cloud account or telemetry
service is required. Sign in and open Settings → Security & Privacy. Authenticate
to run privileged checks, then refresh. Results show the time of the last probe.
The public network profile drops unsolicited inbound traffic with DHCP and
essential ICMP exceptions. Private allows limited local ping. Trusted allows
local multicast DNS. Switch back to public before changing networks. Quad9 is an
optional third-party DNS resolver. VPNs and captive portals may need network DNS.

An encrypted install requires a separate blank drive of at least 8 GiB. The
installer repartitions the entire selected disk. Read and verify the displayed
device name and size. Keep the recovery key offline. Anyone with it and the disk
can decrypt the files. Shut down, eject the ISO and boot the installed disk.
Use the disk passphrase or recovery key to unlock, then create a login password.
There is no swap by default. The EFI partition is intentionally readable.

For recovery boot verified live media. Open a terminal and identify the partition
using lsblk -f. Use pkexec cryptsetup open --readonly /dev/DEVICE rescue and
pkexec mount -t ext4 -o ro,noload,nosuid,nodev,noexec /dev/mapper/rescue /media/rescue
only after substituting the encrypted partition and creating /media/rescue
with pkexec mkdir -p /media/rescue. User changes are under upper/home.
Unmount before closing the mapping. If both unlock secrets are lost there is no
backdoor. Back up home to another mounted drive with Restic in Settings. Verify
the repository and test a restore to a separate directory before relying on it.
Full-machine rollback requires an offline VM snapshot before updating.

ClamAV needs definitions before it can scan. No definitions are bundled and no
online lookup runs automatically. Quarantine is a reversible owner-only local
folder, not a malware detonation environment. Use isolated preview for documents.
A normal desktop process can access files owned by your account. X11 does not
provide application-by-application clipboard isolation. Firefox blocks new
location, microphone and camera requests by default. Other applications use
normal Linux permissions. Use hardware switches for strong device isolation.
USBGuard is opt-in. Disconnect untrusted devices before enrolling. A keyboard
needed for recovery should stay connected. A FIDO key is optional for graphical
login and unlock. Keep the console password for recovery. No biometric database,
TPM key sealing, rollback counter or remote account recovery is included.

Packages use Alpine signature verification. Take a snapshot before updates.
Kernel and boot changes require a new signed image. Preserve the working image,
the corresponding release fingerprint and encrypted backups. The security log
is local, limited to completed policy changes, and is not tamper-proof.

To verify these files, compare the SHA-256 hash of Aether.cer with the value
obtained from the release author. Then use OpenSSL on a trusted system.

openssl x509 -inform DER -in Aether.cer -pubkey -noout > trusted.pub
openssl dgst -sha256 -verify trusted.pub -signature Aether-Secure.iso.sig Aether-Secure.iso

Use the certificate only in an isolated VM. Do not use the included certificate
to authorize other software. Diagnostics remain on the computer. No security
events are uploaded to Aether or Railway.
