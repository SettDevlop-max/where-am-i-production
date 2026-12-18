"""Check an independent reanalysis against the frozen audit records."""
import json,csv,sys
from pathlib import Path
from PIL import Image
import numpy as np
out=Path(sys.argv[1]); saved=Path('audit/qc')
def get(p):return json.loads(p.read_text())
a,b=get(saved/'results.json'),get(out/'results.json')
for key in ('files','verified_frames','unique_rgb','duplicate_jpeg','count_center_ge_5','peak','nearest_upload_range'):
    assert a[key]==b[key],key
assert a['unique_rgb']==a['verified_frames']==192
assert get(saved/'spot.json')==get(out/'spot.json')
ta,tb=[list(csv.DictReader((p/'frames.csv').open())) for p in (saved,out)]
assert len(ta)==len(tb)==192
for f,(x,y) in enumerate(zip(ta,tb),1):
    assert int(x['frame'])==int(y['frame'])==f
    assert 1<=int(y['closest_upload_frame'])<=192
    assert x['rgb_sha256']==y['rgb_sha256']
    assert x.keys()==y.keys()
    for k in x:
        if k!='rgb_sha256':assert abs(float(x[k])-float(y[k]))<1e-5,(f,k)
for i in saved.glob('*.png'):
    assert np.array_equal(np.array(Image.open(i)),np.array(Image.open(out/i.name))),i.name
with Image.open(out/'inspection.jpg') as im:
    assert im.size==(1408,2200)
    im.verify()
print('PASS / 192 timestamps and hashes, measurement table, dark feature and inspection crops')
