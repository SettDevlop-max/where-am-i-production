"""Verify each source by decoding and matching ordered frames and timestamps."""
import numpy as np, subprocess as sp, json, wave, hashlib,sys,time
from pathlib import Path
from PIL import Image,ImageDraw
from scipy.io import wavfile
p=Path(__file__).resolve().parent.parent
seq=Path(sys.argv[1])
def reader(path):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)]))
    name=path.stem
    (p/'log'/(name+'.json')).write_text(json.dumps(meta,indent=2))
    v=next(i for i in meta['streams'] if i['codec_type']=='video')
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',192)
    assert abs(float(meta['format']['duration'])-8)<.002
    if path.suffix=='.mp4':
        assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
        raw=path.read_bytes();assert raw.find(b'moov')<raw.find(b'mdat')
        ts=np.array([float(x) for x in sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',str(path)]).decode().replace(',',' ').split()])
        assert len(ts)==192 and abs(ts-np.arange(192)/24).max()<.00001
    else:
        ts=np.array([float(x) for x in sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',str(path)]).decode().replace(',',' ').split()])
        assert len(ts)==192 and abs(ts-np.arange(192)/24).max()<=.00051
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    proc=sp.Popen(['ffmpeg','-v','error','-threads','3','-i',str(path),'-map','0:v','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
    return proc
def pixels(proc):
    d=proc.stdout.read(1920*1080*3)
    return np.frombuffer(d,'uint8').reshape(1080,1920,3)
def done(proc):assert not proc.stdout.read(1) and proc.wait()==0
def file(asset):
    return p/'deliver'/('WAI_VFX-002_Probe_v002.mp4' if asset=='Probe' else 'WAI_VFX-002_LosslessRGB_v002.mkv')
def inspect_main():
    a=reader(file('Lossless'));b=reader(file('Probe'))
    old=None;diffs=[];hashes=[];rgbhash=[];mean=[];scores=[];static=[];peaks=[]
    contact=Image.new('RGB',(384*4,216*4));frames=[1,18,36,47,62,76,82,86,89,94,100,109,131,137,157,192]
    for f in range(1,193):
        x=np.array(Image.open(seq/('frame_%04d.png'%f)).convert('RGB'))
        l=pixels(a);m=pixels(b)
        assert np.array_equal(x,l),('lossless mismatch',f)
        rgbhash.append(hashlib.sha256(l).hexdigest());hashes.append(hashlib.sha256(m).hexdigest())
        small=m[::4,::4].astype('f');mean.append(float(small.mean()))
        scores.append(float(10*np.log10(65025./np.mean((small-x[::4,::4])**2))))
        peaks.append(float((small>=254).mean()))
        if old is not None:diffs.append(float(abs(small-old).mean()))
        old=small
        if f in frames:
            i=frames.index(f);tile=Image.fromarray(m).resize((384,216),Image.Resampling.LANCZOS)
            draw=ImageDraw.Draw(tile);draw.rectangle([0,0,36,17],fill=(12,18,24));draw.text((6,1),str(f),fill=(255,255,255));contact.paste(tile,(i%4*384,i//4*216))
        static.append(hashlib.md5(x[350:550,18:110].copy()).hexdigest())
    done(a);done(b)
    for row in json.loads((p/'log/gate.json').read_text())['frames']:
        assert rgbhash[row['frame']-1]==row['v002']['sha256_rgb']
    assert len(set(hashes))==len(set(rgbhash))==192 and min(mean)>20 and max(mean)<231
    contact.save(p/'log/Decoded_contact.jpg',quality=94)
    (p/'log/rgb_sha256.txt').write_text(''.join(h+'  rgb24_%04d\n'%(i+1) for i,h in enumerate(rgbhash)))
    av=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(file('Probe')),'-map','0:a','-f','f32le','-']),'<f4').reshape(-1,2)
    sr,w=wavfile.read(p/'base'/'WAI_VFX-002_Foley_v001.wav')
    assert sr==48000 and w.shape==(384000,2) and 384000<=len(av)<=385024
    corr=np.corrcoef(w[:384000:7,0],av[:384000:7,0])[0,1]
    assert corr>.95 and abs(av).max()<1
    return dict(decoded_unique=len(set(hashes)),verified_lossless=len(set(rgbhash)),frame_mean=[min(mean),max(mean)],max_fraction_channels_254=max(peaks),static_roi_hashes=len(set(static)),min_delta=min(diffs),max_delta=max(diffs),max_delta_to_frame=2+int(np.argmax(diffs)),min_sampled_psnr_db=min(scores),audio_peak_dbfs=float(20*np.log10(abs(av).max())),audio_corr=float(corr))
if __name__=='__main__':
    report=inspect_main();dest='movie_qc'
    assert report['static_roi_hashes']==1 and report['min_sampled_psnr_db']>38
    print(json.dumps(report,indent=2));(p/'log'/(dest+'.json')).write_text(json.dumps(report,indent=2))
