"""Compare restored clean and candidate RGB with supplied anchors."""
from pathlib import Path
from PIL import Image
import hashlib
from optics import ANCHORS
root=Path(__file__).resolve().parent.parent
for f in ANCHORS:
    for channel in ('Control','Effect'):
        name='%s_%04d.png'%(channel,f)
        a,b=[Image.open(root/folder/name) for folder in ('frames','restore')]
        assert a.mode==b.mode=='RGB' and a.size==b.size==(1920,1080)
        assert a.tobytes()==b.tobytes()
        print(name,hashlib.sha256(a.tobytes()).hexdigest(),'RGB PASS',sorted(k for k in set(a.info)|set(b.info) if a.info.get(k)!=b.info.get(k)))
