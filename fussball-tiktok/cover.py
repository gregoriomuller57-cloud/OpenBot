import sys
sys.argv=["render.py", sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "1"]
exec(open("render.py").read().split("out = os.path.join")[0])
img = BG.copy(); d = ImageDraw.Draw(img, "RGBA")
pill(d, W/2, 170, f"FUSSBALL ERKLÄRT · TAG {day}", f(XB, 46), YELLOW, INK)
center_text(d, 300, "TORWART", f(D, 150), WHITE, 8)
center_text(d, 470, "HÄLT ZU LANGE", f(D, 112), WHITE, 8)
d.ellipse([W/2-300, 700, W/2+300, 1300], fill=YELLOW, outline=INK, width=14)
center_text(d, 760, "8", f(D, 420), INK)
pill(d, W/2, 1240, "SEKUNDEN", f(D, 70), INK, YELLOW)
flag(d, 830, 640, 300, 0.3)
d.rotate if False else None
center_text(d, 1380, "= ECKE?!", f(D, 190), YELLOW, 12)
center_text(d, 1610, "Die neue Regel erklärt", f(XB, 66), WHITE, 5)
img.save(f"{sys.argv[1]}/anzeigebild.png"); img.convert("RGB").save(f"{sys.argv[1]}/anzeigebild.jpg", quality=92)
