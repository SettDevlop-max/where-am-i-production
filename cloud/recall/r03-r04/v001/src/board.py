"""Inspection board and measured path diagram. Uses three existing PNGs only."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1])
track=json.loads((out/'WAI_ENV-R03-R04_Track_v001.json').read_text())['path']
paper='#10191D'
panel='#1A282F'
soft='#9BAFB8'
white='#F2F1E9'
gold='#F6B874'
teal='#71D8D0'
im=Image.new('RGB',(1660,2220),paper)
d=ImageDraw.Draw(im)
def txt(x,y,s,pt=24,c=white,weight=''):
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+weight+'.ttf',pt)
    d.text((x,y),s,fill=c,font=font,anchor='lt')
def rule(y,x=48,x2=1612):d.line((x,y,x2,y),fill='#475A61',width=2)
txt(48,45,'WHERE AM I?      /      PHASE 06      /      RECALL',24,gold,'-Bold')
txt(48,98,'Koridor riset ke laboratorium Leon',56,white,'-Bold')
txt(49,182,'Z02    •    RD02       /       Cycles CPU       /       30 mm pada sensor 36 mm       /       24 fps       /       180°',25,soft)
rule(235)
for i,(f,title,note) in enumerate([(1,'Koridor riset','Pintu terbuka dan jalur staf'),(96,'Ambang laboratorium','Kamera masih di koridor'),(192,'Laboratorium Leon','Posisi akhir untuk uji identitas')]):
    y=273+610*i
    txt(49,y,'F%03d'%f,25,gold,'-Bold')
    txt(165,y,title,25,white,'-Bold')
    txt(550,y+2,note,21,soft)
    pic=Image.open(out/f'WAI_ENV-R03-R04_F{f:03}_v001.png')
    im.paste(pic.resize((960,540),Image.Resampling.LANCZOS),(49,y+45))
x0=1050
d.rectangle((x0,273,1612,2078),fill=panel)
txt(1082,313,'Lintasan 8 detik',32,white,'-Bold')
txt(1082,372,'Tampak atas   /   jarak dalam meter',22,soft)
cx,cy,u=1327,827,35
def pt(x,y):return (round(cx+x*u),round(cy-y*u))
def rect(x,y,w,h,c):
    d.rectangle([pt(x-w/2,y+h/2),pt(x+w/2,y-h/2)],fill=c)
def dot(p,r,c):d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=c)
for i in range(-7,8):d.line([pt(i,-9),pt(i,10)],fill='#293A40')
for i in range(-9,11):d.line([pt(-7,i),pt(7,i)],fill='#293A40')
for sign in [-1,1]:
    rect(sign*2.55,-4.5,.145,9,soft)
    rect(sign*7.15,5,.145,10,soft)
    rect(sign*4.19,0,5.88,.235,white)
rect(0,10,14.4,.13,soft)
for x,y in [(-2.45,5.41),(2.53,4.69),(-5.47,5.41),(5.44,4.69),(-2.74,8.4)]:
    rect(x,y,2.77,1.11,'#536971')
    rect(x-.43,y-.927,.51,.49,'#536971')
for x,y in [(-2.92,2.54),(3.21,2.24)]:rect(x,y,1.62,.895,'#536971')
dot(pt(2.06,7.065),36,'#536971')
dot(pt(2.06,7.065),25,panel)
for k,color in [('cam',teal),('root',gold)]:
    d.line([pt(*x[k][:2]) for x in track],fill=color,width=5)
    for f in [1,96,192]:
        a=pt(*track[f-1][k][:2])
        dot(a,8,color)
        txt(a[0]+(20 if k=='root' else -63),a[1]-6,f'{f:03}',17,color,'-Bold')
txt(1082,435,'R04   /   LAB',21,soft,'-Bold')
txt(1081,863,'R03',21,soft,'-Bold')
txt(1081,894,'Koridor',18,soft)
txt(1442,773,'2,50 m',22,white)
d.line([pt(-6,-8),pt(-4,-8)],fill=white,width=5)
txt(1122,1125,'2 m',18)
for x,c,t in [(1091,teal,'Kamera'),(1324,gold,'Proksi Leon')]:
    dot((x,1200),7,c);txt(x+22,1190,t,22,c,'-Bold')
rule(1250,1082,1580)
for j,(time,title,desc) in enumerate([('F070','Leon melewati ambang','Pusat tubuh melintasi Y = 0.'),('F145','Kamera masuk ke lab','Satu lintasan tanpa potongan.'),('F169–192','Leon berhenti dan berputar','Empat pijakan untuk berbalik.')]):
    y=1290+j*166
    txt(1082,y,time,21,gold,'-Bold')
    txt(1082,y+38,title,25,white,'-Bold')
    txt(1082,y+83,desc,21,soft)
rule(1786,1082,1580)
txt(1082,1830,'Batas pemeriksaan',25,white,'-Bold')
for i,t in enumerate(['Proksi setinggi 1,71 m hanya','tampil di viewport. Ketiga gambar','memperlihatkan set kosong.','G1, G2 dan G3 belum diuji.']):txt(1082,1885+i*37,t,22,soft)
rule(2111)
txt(49,2151,'ENV-R03   /   ENV-R04      •      v001      •      Studi teknis untuk persiapan HYB-001',23,soft)
txt(1304,2150,'TINJAUAN VISUAL',24,gold,'-Bold')
im.save(out/'WAI_ENV-R03-R04_Review_v001.jpg',quality=94,subsampling=0)
