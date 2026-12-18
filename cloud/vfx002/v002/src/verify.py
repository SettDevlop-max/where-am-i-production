"""Verify v001 files before cache use. No extraction over an original Drive folder."""
import json,hashlib,zipfile,sys
from pathlib import Path
from PIL import Image
p=Path('base')
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
m=p/'WAI_VFX-002_Manifest_v001.json'
assert digest(m)=='f56816ee382ea9b17d237f3f09d1b3d569d41d007043f7e017fa8b8ae57c614d'
def check(f,sha,n):
    assert f.stat().st_size==n and digest(f)==sha,f
files=[]
for d in json.loads(m.read_text())['files']:
    if not any(x in d['name'] for x in ['CacheB','CyclesEXR','SourceQC','LosslessRGB','Probe_v001.blend']):continue
    f=p/d['name'];files.append(f);check(f,d['sha256'],d['bytes'])
    if f.suffix=='.zip':
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None
            for x in z.namelist():
                assert '..' not in Path(x).parts and not Path(x).is_absolute()
                if not x.endswith('/') and '--extract' in sys.argv:
                    if (p/x).exists():assert (p/x).read_bytes()==z.read(x),x
                    else:z.extract(x,p)
    print('PASS',f.name)
assert len(files)==7
count=0
for line in (p/'qa/cache_restore.txt').read_text().splitlines():
    h,name=line.split('  ',1)
    if name.startswith(('plates/','B/','WAI_VFX-002_Probe_v001.blend')):
        assert digest(p/name)==h,name
        count+=1
assert len(list((p/'B/cache/data').glob('*.vdb')))==192
assert len(list((p/'plates').glob('*.exr')))==88
print('Verified v001 restore hashes',count)
if '--rgb' in sys.argv:
    refhash=(p/'qa/rgb_sha256.txt').read_text().splitlines()
    for f in (78,89,132):
        im=Image.open('cmp/v001_%03d.png'%f).convert('RGB')
        assert im.size==(1920,1080) and hashlib.sha256(im.tobytes()).hexdigest()==refhash[f-1].split()[0]
    print('Verified v001 RGB controls')
if '--grid' in sys.argv:
    assert (p/'B/grid.csv').read_bytes()==Path('io/B/grid.csv').read_bytes()
    assert len(list(Path('io/B/grid').glob('*.bin')))==192
    print('Verified 192 evaluated density states against source CSV')
