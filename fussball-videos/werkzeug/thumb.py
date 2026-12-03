import math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1920
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F=lambda s: ImageFont.truetype(FB,s)
im=Image.new("RGB",(W,H),(18,95,45)); d=ImageDraw.Draw(im)
for i in range(0,H,160):
    if (i//160)%2: d.rectangle([0,i,W,i+160],fill=(24,112,54))
# diagonal dark band
ov=Image.new("L",(W,H),0); do=ImageDraw.Draw(ov)
do.polygon([(0,0),(W,0),(W,700),(0,900)],fill=150)
im.paste((0,0,0),(0,0,W,H),ov.filter(ImageFilter.GaussianBlur(30)))
d=ImageDraw.Draw(im)
def t(x,y,s,sz,fill,st=12,anchor="mm"): d.text((x,y),s,font=F(sz),fill=fill,anchor=anchor,stroke_width=st,stroke_fill=(0,0,0))
# badge
d.rounded_rectangle([60,90,420,190],50,fill=(254,44,85)); t(240,140,"REGEL 11",54,(255,255,255),0)
t(W-120,140,"#1",70,(255,214,0),8)
t(540,380,"ABSEITS",190,(255,214,0),16)
t(540,560,"in 2 Minuten",92,(255,255,255),10)
t(540,680,"endlich verstanden",80,(255,255,255),10)
# board
top=930
d.rectangle([90,top,W-90,1650],outline=(255,255,255),width=8)
d.rectangle([270,top,W-270,top+250],outline=(255,255,255),width=6)
d.rectangle([430,top-45,W-430,top],outline=(255,255,255),width=7)
ly=top+330
for xx in range(90,W-90,44): d.line([xx,ly,xx+26,ly],fill=(255,214,0),width=10)
def pl(x,y,c,l,g=False):
    if g:
        for r in range(90,40,-6): d.ellipse([x-r,y-r,x+r,y+r],fill=(255,int(60+r),int(60+r)) if False else None,outline=(255,80,80),width=3)
    d.ellipse([x-48,y-48,x+48,y+48],fill=c,outline=(255,255,255),width=6); d.text((x,y),l,font=F(40),fill=(255,255,255),anchor="mm")
pl(540,top+60,(240,160,0),"TW"); pl(330,ly,(40,110,240),"4"); pl(770,ly+40,(40,110,240),"5")
pl(640,top+200,(230,50,50),"9",g=True); pl(300,1530,(230,50,50),"8")
d.line([330,1490,600,top+250],fill=(255,255,255),width=6)
for k in range(5): d.line([330+(600-330)*k/5,1490+(top+250-1490)*k/5,330+(600-330)*(k+.5)/5,1490+(top+250-1490)*(k+.5)/5],fill=(30,30,30),width=6)
# flag
fx,fy=800,1600
d.line([fx,fy,fx+40,fy-330],fill=(70,45,20),width=18)
d.polygon([(fx+40,fy-330),(fx+220,fy-300),(fx+200,fy-180),(fx+35,fy-210)],fill=(255,214,0),outline=(0,0,0))
d.polygon([(fx+40,fy-330),(fx+130,fy-315),(fx+120,fy-255),(fx+38,fy-270)],fill=(230,50,50))
t(640,top+330+70,"?",110,(255,214,0),10)
t(540,1760,"Fußball erklärt – jeden Tag eine Regel",44,(255,255,255),7)
im.save(sys.argv[1])
