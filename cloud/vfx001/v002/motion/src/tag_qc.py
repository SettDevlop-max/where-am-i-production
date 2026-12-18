"""Verify all tags and RGB frame hashes independently of Python decoding."""
from pathlib import Path
import hashlib,json,sys,subprocess as sp
from fractions import Fraction
root=Path(__file__).resolve().parent.parent
folder=sys.argv[1]
for k in ('Control','Effect','AB'):
    name='WAI_VFX-001_'+k+'_v002.mp4'
    video=root/folder/name
    old=json.loads((root/'audit'/('media_'+k+'.json')).read_text())
    blob=video.read_bytes()
    assert blob.index(b'moov')<blob.index(b'mdat')
    if folder!='tagged':assert (root/'tagged'/name).read_bytes()==blob
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_frames','-show_entries','frame=best_effort_timestamp','-of','json',str(video)]))
    s,=probe['streams']
    assert [s[field] for field in ['color_range','color_space','color_primaries','color_transfer']]==['tv','bt709','bt709','iec61966-2-1']
    assert (s['width'],s['height'],s['pix_fmt'],s['codec_name'],s['sample_aspect_ratio'])==(1920,1080,'yuv420p','h264','1:1')
    assert Fraction(s['avg_frame_rate'])==24 and Fraction(s['r_frame_rate'])==24 and float(s['duration'])==8 and int(s['nb_frames'])==len(probe['frames'])==192
    assert all(row['best_effort_timestamp']*Fraction(s['time_base'])==Fraction(i,24) for i,row in enumerate(probe['frames']))
    cmd=['ffmpeg','-v','error','-xerror','-threads','3','-i',str(video),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-f','framehash','-hash','sha256','pipe:1']
    lines=sp.check_output(cmd,text=True).splitlines()
    hashes=[line.split(',')[-1].strip() for line in lines if not line.startswith('#')]
    assert len(set(hashes))==192 and hashes==old['decoded_rgb_sha256']
    result=dict(file=name,bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest(),stream=s,pts_ok=True,faststart=True,decoded_rgb_sha256=hashes,same_rgb_all=True)
    (root/'audit'/(folder+'_'+k+'.json')).write_text(json.dumps(result,indent=2))
    print(folder,k,len(blob),len(hashes),'RGB unchanged, FFprobe and color PASS',flush=True)
