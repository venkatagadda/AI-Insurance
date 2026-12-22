from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
for name,weight in [('Reg','Regular'),('Bold','Bold')]:
 pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/noto/NotoSans-'+weight+'.ttf'))
def start(filename,product='P&C',pages=3):
 global c,tag,total
 c=Canvas(filename,pagesize=(612,792))
 tag,total=product,pages
 c.setTitle('04.D2 | Rating dislocation analysis | Evidence, controls and value')
 c.setAuthor('Meridian | Synthetic '+tag)
navy='#14364A'; teal='#006A62'; text='#243E4D'; muted='#49677A'; pale='#E8F4F1'; white='#FFFFFF'
def box(x,y,w,h,col):
 c.setFillColor(HexColor(col)); c.rect(x,792-y-h,w,h,stroke=0,fill=1)
def line(x,y,s,size=10,col=text,b=False,right=False):
 c.setFillColor(HexColor(col)); c.setFont('Bold' if b else 'Reg',size)
 (c.drawRightString if right else c.drawString)(x,792-y,s)
def para(y,s,x=43,w=526,size=10.3,lead=15,col=text):
 for l in simpleSplit(s,'Reg',size,w):
  line(x,y,l,size,col)
  y+=lead
 return y
def section(y,s):
 line(43,y,s,13,navy,True)
def page(n,category,title,subtitle):
 box(0,0,612,7,teal)
 line(43,38,'MERIDIAN     /     SYNTHETIC  '+tag,9,teal,True)
 line(569,38,'04.D2     /     '+category.upper(),9,muted,True,True)
 line(43,79,title,23,navy,True)
 para(103,subtitle,col=muted,size=10.8)
 box(43,746,526,1,'#CCDDE1')
 line(43,765,'Synthetic data    /    USD    /    Hypothetical alternatives for actuarial review',8.6,muted)
 line(569,765,str(n)+'   /   '+str(total),9,teal,True,True)
def table(y,h,heads,lines,widths,last=False):
 assert sum(widths)==526
 for j,r in enumerate([heads,*lines]):
  top=y+j*h
  bright=last and j==len(lines)
  box(43,top,526,h,navy if not j else pale if bright else '#F1F6F7' if j%2 else '#FAFCFC')
  x=43
  for i,(v,w) in enumerate(zip(r,widths)):
   bold=not j or bright or not i
   size=9.2 if j else 8.8
   assert pdfmetrics.stringWidth(str(v),'Bold' if bold else 'Reg',size)<w-10,(v,w)
   line(x+w-7 if i else x+7,top+h/2+3.3,str(v),size,white if not j else teal if bright else text,bold,bool(i))
   x+=w
 return y+h*(len(lines)+1)
def note(y,h,label,body):
 box(43,y,526,h,pale);box(43,y,3,h,teal)
 line(56,y+19,label,10.4,teal,True)
 end=para(y+37,body,56,497,10,14)
 assert end<=y+h+6,(label,end)
