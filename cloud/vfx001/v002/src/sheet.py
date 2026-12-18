from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent/'out'
M=json.loads((p/'metrics.json').read_text())
W=1500;H=1170
im=Image.new('RGB',(W,H),'#111923');d=ImageDraw.Draw(im)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F=lambda n,heavy=False:ImageFont.truetype(bold if heavy else font,n)
d.text((40,26),'WHERE AM I?   /   VFX-001 v002',font=F(24,True),fill='#91c5dc')
d.text((40,60),'Uji transisi distorsi optik',font=F(39,True),fill='white')
d.text((40,114),'Plate Cycles 1920 × 1080 identik · potongan 780 × 580 px · tiga frame uji',font=F(21),fill='#b8c6d2')
cols=['Kontrol tanpa distorsi','Kontrol tepi tajam','Varian halus']
for i,c in enumerate(cols):d.text((144+i*444,164),c,font=F(21,True),fill='#d4e5ef')
for j,row in enumerate(M['rows']):
    y=199+j*297
    d.text((28,y+15),f"F{row['frame']:03}",font=F(23,True),fill='white')
    for i,name in enumerate(['control',f"hard_{row['frame']:03}",f"smooth_{row['frame']:03}"]):
        a=Image.open(p/(name+'.png')).convert('RGB').crop((570,250,1350,830)).resize((420,312),Image.Resampling.LANCZOS)
        a=a.crop((0,22,420,289))
        im.paste(a,(144+i*444,y))
    d.text((144,y+269),f"Amplitudo {row['amplitude']:.2f}  •  Pergeseran halus maksimum {row['smooth']['max_displacement_px']:.1f} px",font=F(16),fill='#99afbe')
d.text((40,1102),'Lulus batas numerik. Latar diagnostik statis; bukan shot film atau simulasi gravitasi.',font=F(19),fill='#f4cf83')
im.save(p/'WAI_VFX-001_Comparison_v002.jpg',quality=95)
