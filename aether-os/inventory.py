"""Read local APK metadata for the shipped package inventory."""
import pathlib
data=pathlib.Path('root/lib/apk/db/installed').read_text()
for block in data.split('\n\n'):
    fields=dict(l.split(':',1) for l in block.splitlines() if ':' in l)
    if 'P' in fields:
        print('\t'.join(fields.get(f,'') for f in ('P','V','L','U','c')))
