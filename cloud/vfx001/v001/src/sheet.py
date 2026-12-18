"""Exact visual inspection sheet from already decoded RGB and measured frame data."""
import csv,json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
Q=Path(sys.argv[1]);dest=Path(sys.argv[2])
rows=list(csv.DictReader((Q/'frames.csv').open()))
data=json.loads((Q/'results.json').read_text())
spot=json.loads((Q/'spot.json').read_text())['summary']
assert data['peak']==112 and spot['anchor']['frame']==112
background='#F4F2ED';black='#152E38';teal='#136779';faded='#495E64';rust='#A84624';line='#BCC6C4'
page=Image.new('RGB',(1408,2200),background);d=ImageDraw.Draw(page)
def font(size,face='Regular'):
    if face=='Mono':return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',size)
    return ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+face+'.ttf',size)
def text(x,y,st,sz,fg=black,face='Regular',right=False,limit=None):
    f=font(sz,face)
    if limit:assert d.textlength(st,font=f)<limit,(st,d.textlength(st,font=f),limit)
    d.text((x,y),st,font=f,fill=fg,anchor='rt' if right else 'lt')
def num(n):return ('%.2f'%float(n)).replace('.',',')
def frame(n):return Image.open(Q/('F%03d.png'%n)).convert('RGB')
def rule(y):d.line((64,y,1344,y),fill=line,width=2)
text(64,46,'WHERE AM I?    /    VFX-001',28,teal,'Bold')
text(1344,47,'ARSIP   01     •     18 DES 2026',25,faded,'Mono',True)
rule(103)
text(60,134,'Distorsi di atas awan',78,black,'Bold')
text(65,253,'Prototipe lensing    /    1280 × 720    /    24 fps    /    8 detik    /    Tanpa audio',32,faded,'Regular',limit=1270)
page.paste(frame(112),(64,326))
text(64,1071,'F112   /   4,63 detik',26,teal,'Bold')
text(1344,1071,'Perubahan terbesar di pusat gambar dibanding F001',26,black,'Regular',True)
for j,(n,label) in enumerate([(1,'Latar awal'),(48,'Cincin muncul'),(112,'Distorsi penuh'),(192,'Akhir klip')]):
    x=64+j*324
    tile=frame(n).crop((511,214,819,478))
    page.paste(tile,(x,1150))
    text(x,1439,'F%03d'%n,25,teal,'Mono')
    text(x,1481,label,28,black,'Semibold',limit=310)
rule(1542)
text(64,1580,'Jejak perubahan terang',38,black,'Bold')
text(1344,1589,'Pusat',26,teal,'Bold',True)
text(1195,1589,'Tepi',26,rust,'Bold',True)
left,right,top,bottom=121,1340,1662,1845
def xpos(i):return left+(right-left)*i/191
def ypos(v):return bottom-(bottom-top)*float(v)/24
for value in (0,12,24):
    y=ypos(value);d.line((left,y,right,y),fill=line,width=2)
    text(103,y-12,str(value),22,faded,'Mono',True)
for k,color in [('center',teal),('outer',rust)]:
    points=[(round(xpos(i)),round(ypos(r[k]))) for i,r in enumerate(rows)]
    d.line(points,fill=color,width=6,joint='curve')
    x,y=points[111];d.ellipse((x-8,y-8,x+8,y+8),fill=color)
text(121,1867,'F001',22,faded,'Mono')
text(1340,1867,'F192',22,faded,'Mono',True)
text(730,1867,'F096',22,faded,'Mono')
text(64,1920,'Selisih rata-rata pada skala 0–255 setelah pembesaran dan pergeseran latar dikoreksi.',26,faded,'Regular',limit=1280)
rule(1984)
# Nearest-neighbour enlargement of actual decoded pixels, with no markings over the detail.
page.paste(frame(112).crop((625,304,697,354)).resize((216,150),Image.Resampling.NEAREST),(64,2014))
text(315,2017,'Bercak gelap   /   F%03d–F%03d'%(spot['first'],spot['last']),33,black,'Bold')
text(315,2080,'Detail F112 diperbesar 3×. Bercak terdeteksi selama %d frame.'%spot['count'],27,black,'Regular',limit=1025)
text(315,2128,'Penyebabnya belum terverifikasi. Bentuk cincin masih terlihat di F192.',27,black,'Regular',limit=1025)
page.save(dest,quality=96,subsampling=0,optimize=True)
with Image.open(dest) as test:assert test.size==page.size;test.verify()
