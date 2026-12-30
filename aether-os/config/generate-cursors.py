from PIL import Image, ImageDraw
from pathlib import Path
import struct

output=Path(__file__).resolve().parent/'cursors/cursors'
sizes=(24,32,48,64)
def make(size,kind):
    scale=4
    im=Image.new('RGBA',(size*scale,size*scale))
    d=ImageDraw.Draw(im)
    factor=size*scale/32
    def pts(points): return [(round(x*factor),round(y*factor)) for x,y in points]
    if kind=='default':
        shape=pts([(5,3),(5,27),(13,18),(25,18)])
        d.polygon(shape,fill='#080d16')
        d.line(shape+[shape[0]],fill='#f2fffc',width=max(1,round(2.0*factor)),joint='curve')
        d.line(shape+[shape[0]],fill='#080d16',width=max(1,round(1.0*factor)),joint='curve')
        hot=(round(3*size/32),round(2*size/32))
    elif kind=='text':
        for y in (5,26):
            d.line(pts([(11,y),(21,y)]),fill='#152c58',width=round(5*factor))
            d.line(pts([(11,y),(21,y)]),fill='#eaffff',width=round(2*factor))
        d.line(pts([(16,5),(16,26)]),fill='#152c58',width=round(5*factor))
        d.line(pts([(16,5),(16,26)]),fill='#9cf4e4',width=round(2*factor))
        hot=(size//2,size//2)
    else:
        shape=pts([(10,28),(6,20),(7,18),(10,19),(10,7),(11,5),(13,5),(14,7),(14,15),(16,13),(18,14),(20,13),(22,15),(24,15),(26,17),(26,23),(23,29),(12,29)])
        d.polygon(shape,fill='#fbffff')
        d.line(shape+[shape[0]],fill='#182d59',width=round(3*factor),joint='curve')
        d.line(pts([(11.8,8),(11.8,16)]),fill='#63dccd',width=round(1.4*factor))
        hot=(round(12*size/32),round(5*size/32))
    return im.resize((size,size),Image.Resampling.LANCZOS),hot

def write(name,kind):
    images=[(n,*make(n,kind)) for n in sizes]
    data=bytearray(struct.pack('<4sIII',b'Xcur',16,0x10000,len(images)))
    offset=16+12*len(images)
    chunks=[]
    for n,im,(hx,hy) in images:
        data.extend(struct.pack('<III',0xfffd0002,n,offset))
        pixels=bytearray()
        for r,g,b,a in im.getdata():
            pixels.extend((b*a//255,g*a//255,r*a//255,a))
        chunk=struct.pack('<IIIIIIIII',36,0xfffd0002,n,1,n,n,hx,hy,0)+pixels
        chunks.append(chunk)
        offset+=len(chunk)
    for chunk in chunks:data.extend(chunk)
    (output/name).write_bytes(data)
write('default','default')
# Use the same pointer for every standard cursor name.
fallback=Path(__file__).resolve().parent/'cursor-names.txt'
for alias in fallback.read_text().splitlines():
    if alias=='default':continue
    path=output/alias
    path.unlink(missing_ok=True)
    path.symlink_to('default')
