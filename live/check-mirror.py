"""Verify the preview's pinned x86-64 Alpine package set against the image root.
Run from scratch/os after sourcing ./env and populating mirror/{main,community}/x86_64.
"""
from pathlib import Path
import re
import subprocess

root = Path('root').resolve()
mirror = Path('mirror').resolve()
apk = ['unshare', '-Ur', 'apk.static', '--root', str(root), '--no-network',
       '--repositories-file', '/dev/null', '-X', str(mirror/'main'), '-X', str(mirror/'community')]
files = set()
catalog = (root/'usr/local/share/aether/catalog').read_text().splitlines()
for row in catalog:
    package, title, group, launcher, description = row.split('|')
    plan = subprocess.check_output(apk+['add','--simulate',package],text=True)
    packages = re.findall(r'Installing (\S+) \(([^)]*)\)',plan)
    if package not in dict(packages):
        raise RuntimeError(f'No install action for {title}')
    total = 0
    for name, version in packages:
        path, = mirror.glob(f'*/x86_64/{name}-{version}.apk')
        files.add(path)
        total += path.stat().st_size
        if name == package:
            listing = subprocess.check_output(['tar','tf',path],stderr=subprocess.DEVNULL,text=True)
            if f'usr/share/applications/{launcher}.desktop' not in listing.splitlines():
                raise RuntimeError(f'No launcher for {title}')
    print(f'{title}: {total/1048576:.1f} MiB')
subprocess.run(apk+['verify',*map(str,files)],check=True)
print(f'Checked {len(catalog)} apps and {len(files)} signed packages')
