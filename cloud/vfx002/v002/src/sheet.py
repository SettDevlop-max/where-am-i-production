"""Contact sheet of fixed crops. All columns share the same scale and transform."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
gate=json.loads(Path('log/gate.json').read_text())
frames=[78,89,132]
ink=(235,242,242);mute=(164,185,198);gold=(246,179,87)
def font(n,face=''):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+face+'.ttf',n)
def put(x,y,t,n=23,c=ink,b=False):draw.text((x,y),t,font=font(n,'-Bold' if b else ''),fill=c)
im=Image.new('RGB',(1784,2062),(14,24,33));draw=ImageDraw.Draw(im)
put(54,39,'WHERE AM I?     /     VFX-002     /     RECALL   ·   Z06',21,gold,True)
put(51,79,'Cahaya dan turbulensi kabut',50,ink,True)
put(54,151,'Kamera C01 tetap    •    40 mm    •    AgX −0,45 EV    •    Cache B yang sama    •    Potongan tengah 880 × 880 piksel',23,mute)
for col,l in enumerate(['v001   /   Baseline','v002   /   Animasi','Cycles   /   48 sampel']):
    put(150+col*530,219,l,29,ink if col!=1 else gold,True)
for row,f in enumerate(frames):
    top=275+row*525
    put(40,top+210,'F%03d'%f,29,ink,True)
    put(40,top+254,['Masuk','Sumbu','Sisa'][row],20,mute)
    for col,path in enumerate(['cmp/v001_%03d.png'%f,'final_frames/frame_%04d.png'%f,'deliver/WAI_VFX-002_CyclesF%03d_v002.png'%f]):
        tile=Image.open(path).convert('RGB').crop((520,65,1400,945)).resize((508,508),Image.Resampling.LANCZOS)
        im.paste(tile,(150+col*530,top))
draw.line((50,1870,1730,1870),fill=(62,81,96),width=2)
put(54,1905,'Penurunan galat rata-rata terhadap Cycles',25,ink,True)
for i,(k,l) in enumerate([('plume','Terang kabut'),('bench','Bayangan meja'),('band','Detail aliran')]):
    val=gate['mean'][k]['error_reduction_percent']
    put(55+535*i,1952,l+'   '+('%.1f'%val).replace('.',',')+'%',30,gold,True)
put(55,2010,'Kolom kanan memakai peredaman derau. Angka mengukur kesesuaian dengan render acuan pada tiga frame uji.',22,mute)
im.save('deliver/WAI_VFX-002_Comparison_v002.jpg',quality=96,subsampling=0)
