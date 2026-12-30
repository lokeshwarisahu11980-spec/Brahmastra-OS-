"""Add only the Alpine binaries and runtime libraries needed to unlock LUKS."""
import re
import shutil
import subprocess
from pathlib import Path

for exe in ('/sbin/cryptsetup', '/sbin/blkid'):
    listing = subprocess.check_output(
        ['chroot', 'root', '/lib/ld-musl-x86_64.so.1', '--list', exe],
        text=True, stderr=subprocess.STDOUT)
    for name in [exe, *re.findall(r'=> (/[^ ]+)', listing)]:
        target = Path('early' + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile('root' + name, target)
        target.chmod(0o755)
