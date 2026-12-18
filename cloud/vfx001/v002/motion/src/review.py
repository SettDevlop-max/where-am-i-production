"""Labeled side-by-side crops. Original paired frames remain separate."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
from optics import *
base=Path(__file__).resolve().parent.parent
fontdir=Path('/usr/share/fonts/truetype/artifacts')
def inter(sz,bold=False):
    return ImageFont.truetype(str(fontdir/'inter'/('Inter_700Bold.ttf' if bold else 'Inter_400Regular.ttf')),sz)
def space(sz):return ImageFont.truetype(str(fontdir/'space-grotesk'/'SpaceGrotesk_700Bold.ttf'),sz)
def mono(sz):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',sz)
bg='#10181f';ice='#b4d3e4';paper='#f4f0e8';gold='#f7c79e';slate='#9aafbc';line='#41505c'
def label(d,at,msg,font,col=paper,anc='la'):d.text(at,msg,font=font,fill=col,anchor=anc)
def pic(k,f):return Image.open(base/'frames'/('%s_%04d.png'%(k,f))).convert('RGB')
if __name__=='__main__' and sys.argv[-1]!='video':
    metrics=json.loads((base/'audit'/'anchor_metrics.json').read_text())
    canvas=Image.new('RGB',(1836,2120),bg);d=ImageDraw.Draw(canvas)
    label(d,(60,41),'WHERE AM I?    /    VFX-001     +     v002',mono(27),ice)
    label(d,(1776,41),'UJI GERAK     /     1080p24',mono(26),slate,'ra')
    label(d,(57,90),'Distorsi di atas awan',space(68))
    label(d,(60,198),'Kontrol tanpa distorsi',inter(34,True),ice)
    label(d,(936,198),'Kandidat optik',inter(34,True),gold)
    for j,(row,phase) in enumerate(zip(metrics['field']['anchors'],['Transisi masuk','Puncak distorsi','Kembali ke kontrol'])):
        f=row['frame'];top=260+j*592
        for k,x in [('Control',60),('Effect',936)]:
            canvas.paste(pic(k,f).crop((626,216,1466,734)),(x,top))
        label(d,(60,top+536),'F%03d'%f,mono(29),gold)
        label(d,(184,top+534),phase,inter(26))
        label(d,(1776,top+534),('Pergeseran maksimum   %.2f px'%row['max_px']).replace('.',','),inter(26),slate,'ra')
    d.line((60,2044,1776,2044),line,2)
    label(d,(60,2064),'Potongan 840 × 518 piksel pada posisi yang sama.   Jarak diukur pada bidang referensi kamera.',inter(24),slate)
    canvas.save(base/'deliver'/'WAI_VFX-001_MotionComparison_v002.jpg',quality=95,subsampling=0)
if __name__=='__main__' and sys.argv[-1]=='video':
    canvas=Image.new('RGB',(1920,1080),bg);d=ImageDraw.Draw(canvas)
    label(d,(48,32),'WHERE AM I?   /   VFX-001   v002',space(35))
    label(d,(48,93),'Kontrol tanpa distorsi',inter(31,True),ice)
    label(d,(972,93),'Kandidat optik',inter(31,True),gold)
    label(d,(48,1007),'Detail 900 × 836 piksel     /     24 fps',inter(24),slate)
    label(d,(1870,1007),'UJI GERAK     •     1080p',mono(24),slate,'ra')
    t=mono(30);p=inter(25)
    for f in range(1,193):
        for k,x in [('Control',48),('Effect',972)]:
            canvas.paste(pic(k,f).crop((596,55,1496,891)),(x,147))
        d.rectangle((1310,10,1900,135),bg)
        label(d,(1872,34),'F%03d   /   192'%f,t,paper,'ra')
        label(d,(1872,97),('Pergeseran puncak   %.2f px'%(strength(f)*35.6820265454)).replace('.',','),p,gold,'ra')
        d.rectangle((48,1062,1871,1066),line)
        d.rectangle((48,1062,48+int(1823*f/192),1066),gold)
        sys.stdout.buffer.write(canvas.tobytes())
