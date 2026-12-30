"""Assemble a small early userspace from the installed kernel's dependency index."""
from pathlib import Path
import gzip,shutil
root=Path('root')
tree=Path('early')
if tree.exists():shutil.rmtree(tree)
for d in 'bin dev sys proc newroot base disc cow lib drivers'.split():(tree/d).mkdir(parents=True)
shutil.copy(root/'bin/busybox',tree/'bin')
shutil.copy(root/'lib/ld-musl-x86_64.so.1',tree/'lib/ld-musl-x86_64.so.1')
shutil.copy(root/'boot/vmlinuz-lts','stage/boot/vmlinuz')
shutil.copy(Path(__file__).parent/'config/init',tree/'init')
(tree/'init').chmod(0o755)
modules=next((root/'lib/modules').glob('*-lts'))
depends={}
lookup={}
for line in (modules/'modules.dep').read_text().splitlines():
 path,_,dep=line.partition(':')
 depends[path]=dep.split()
 lookup[Path(path).name.partition('.')[0].replace('-','_')]=path
seen=set()
paths=[]
def add(path):
 if path in seen:return
 seen.add(path)
 for dep in depends[path]:add(dep)
 name=Path(path).name.partition('.')[0]+'.ko'
 data=(modules/path).read_bytes()
 (tree/'drivers'/name).write_bytes(gzip.decompress(data) if path.endswith('.gz') else data)
 paths.append('/drivers/'+name)
for mod in 'loop dm_mod dm_crypt aesni_intel algif_skcipher algif_hash tpm_crb tpm_tis i8042 atkbd isofs squashfs overlay crc32c_generic crc32c_intel ext4 sd_mod sr_mod ahci ata_piix virtio_pci virtio_blk virtio_scsi nvme xhci_pci ehci_pci uhci_hcd ohci_pci usb_storage uas usbhid hid_generic'.split():
 if mod in lookup:add(lookup[mod])
(tree/'modules').write_text('\n'.join(paths)+'\n')
