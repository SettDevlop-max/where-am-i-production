"""Extract a plate candidate and document a post-inspection observation in display pixels."""
import csv, json, subprocess as sp, sys
from pathlib import Path
from PIL import Image
import numpy as np
from verify_lensing import reader, sha, dump

def main(src,out):
    rows=list(csv.DictReader((out/'frames.csv').open()))
    video=src/'VFX001_Hybrid_Lensing.mp4'
    earlier=src/'1000642275.mp4'
    frame_one=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',earlier,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert len(frame_one)==1280*720*3
    Image.frombytes('RGB',(1280,720),frame_one).save(out/'candidate_F001.png')
    assert Image.open(out/'candidate_F001.png').tobytes()==frame_one
    for i,frame in enumerate(reader(video)):
        f=i+1
        assert rows[i]['rgb_sha256']==sha(frame.tobytes())
        if f in (1,38,48,72,89,112,123,144,168,192):
            Image.fromarray(frame).save(out/('F%03d.png'%f))
    y,x=np.mgrid[291:401,610:720];zone=(x-665)**2+(y-346)**2<48**2
    stats=[]
    for i,g in enumerate(reader(video,'gray')):
        Y=g[291:401,610:720]
        m=zone&(Y<36)
        b=[int(q) for q in (x[m].min(),y[m].min(),x[m].max(),y[m].max())] if m.any() else None
        stats.append(dict(frame=i+1,dark_count=int(m.sum()),minimum=int(Y[zone].min()),bbox_inclusive=b))
    active=[s['frame'] for s in stats if s['dark_count']>=10]
    assert active
    record={'criterion':'Exploratory only. Gray8 below 36, at least 10 pixels in disk (665,346), r < 48. No causal attribution.',
            'candidate_rgb24_sha256':sha(frame_one),'first':active[0],'last':active[-1],'count':len(active),
            'contiguous':len(active)==active[-1]-active[0]+1,'maximum':max(stats,key=lambda s:s['dark_count']),'anchor':stats[111]}
    print(record)
    dump(out/'spot.json',dict(summary=record,frames=stats))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
