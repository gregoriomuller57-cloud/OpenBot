import sys
sys.argv=[sys.argv[0], sys.argv[1], "/dev/null", sys.argv[2]]
import importlib.util
spec=importlib.util.spec_from_file_location("r", sys.argv[1]+"/renderlib.py"); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
from PIL import Image, ImageDraw
im=r.overlay(r.BG,0.25); dr=ImageDraw.Draw(im)
dr.rectangle([0,0,1080,420],fill=r.DARK)
dr.text((540,110),"FUSSBALL EINFACH ERKLÄRT",font=r.F(46),fill=r.WHITE,anchor="mm")
dr.text((540,270),"ABSEITS",font=r.F(210),fill=r.YEL,anchor="mm",stroke_width=10,stroke_fill=(0,0,0))
r.dashed(dr,900,r.RED,w=10)
r.player(dr,540,540,r.BLUE,1,r=40); r.player(dr,360,900,r.BLUE,4,r=40); r.player(dr,720,900,r.BLUE,5,r=40)
r.player(dr,600,720,r.RED,9,r=48,glow=r.YEL)
dr.text((780,690),"?!",font=r.F(130),fill=r.WHITE,anchor="mm",stroke_width=7,stroke_fill=(0,0,0))
r.ball(dr,330,1170,24)
dr.line([(350,1150),(560,770)],fill=r.YEL,width=6)
dr.rectangle([0,1330,1080,1920],fill=r.DARK)
r.pill(dr,540,1470,"Endlich verstanden",74,r.DARK,r.YEL)
dr.text((540,1620),"in 2 Minuten",font=r.F(90),fill=r.WHITE,anchor="mm")
r.pill(dr,540,1770,"Tag 1 · Regel 11",44,r.WHITE,r.RED)
im.save(sys.argv[3].rsplit('/',1)[0]+"/thumbnail.png")
