#!/usr/bin/env python3
"""Anzeigebild (Cover) 1080x1920 für das Video. Aufruf: make_thumbnail.py <ausgabe.png> <THEMA> <Zeile2> <Teaser>"""
import sys, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import make_video as mv

out, topic, line2, teaser = sys.argv[1:5]
img = mv.background()
ov = Image.new("RGBA", (mv.W, mv.H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
# Mini-Spielfeld mit Abseitslinie im Hintergrund
mv.pitch(d, (140, 820, mv.W - 140, 1560))
mv.dashed(d, 1150, 146, mv.W - 146, mv.YELLOW)
mv.player(d, 400, 1150, mv.BLUE, "V")
mv.player(d, 700, 1060, mv.RED, "9")
mv.player(d, mv.W / 2, 880, mv.BLUE, "TW")
mv.ball(d, 650, 1350)
d.line((650, 1350, 700, 1090), fill=mv.WHITE, width=4)
# Großes Fragezeichen
d.text((760, 960), "?", font=mv.font(260), fill=mv.YELLOW, stroke_width=10, stroke_fill=(0, 0, 0))
# Titel
d.rounded_rectangle((70, 150, mv.W - 70, 260), 30, fill=mv.RED)
mv.text_c(d, 172, "REGEL DES TAGES #1", 62, mv.WHITE)
mv.text_c(d, 320, line2, 74, mv.YELLOW, stroke=5)
mv.text_c(d, 430, topic, 210, mv.WHITE, stroke=10)
mv.text_c(d, 690, "in 2 Minuten erklärt", 64, mv.WHITE, stroke=4)
d.rounded_rectangle((90, 1640, mv.W - 90, 1790), 36, fill=(0, 0, 0, 190), outline=mv.YELLOW, width=6)
mv.text_c(d, 1684, teaser, 52, mv.WHITE)
img.paste(ov, (0, 0), ov)
img.save(out)
