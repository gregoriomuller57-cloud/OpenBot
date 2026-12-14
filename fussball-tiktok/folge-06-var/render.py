"""Rendert das TikTok-Video (1080x1920) für Folge 06 – Der VAR.
Aufruf: python3 render.py <arbeitsordner mit seg*.wav + durs.json> <ausgabe.mp4> [thumbnail.png]
"""
import json, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, ".")
from segments import SEGMENTS

W, H, FPS = 1080, 1920, 30
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F = {}
def font(sz, bold=True):
    k = (sz, bold)
    if k not in F: F[k] = ImageFont.truetype(B if bold else R, sz)
    return F[k]

GREEN1, GREEN2 = (22, 110, 52), (30, 128, 62)
WHITE, YEL, RED, BLUE, BLACK = (255, 255, 255), (255, 214, 10), (230, 57, 70), (40, 110, 230), (12, 16, 14)
OKG = (60, 220, 110)

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t

def text_c(d, xy, s, sz, fill=WHITE, stroke=6, sfill=BLACK, bold=True):
    d.text(xy, s, font=font(sz, bold), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sfill)

def wrap(s, sz, maxw):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font(sz).getlength(t) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

# ---------- Spielfeld (Ausschnitt, Angriff nach oben) ----------
PX0, PY0, PX1, PY1 = 90, 470, 990, 1330   # Feldbereich auf dem Bildschirm
def pitch(d, half_line=None):
    for i in range(8):
        y0 = PY0 + i * (PY1 - PY0) / 8
        d.rectangle([PX0, y0, PX1, y0 + (PY1 - PY0) / 8], fill=GREEN1 if i % 2 else GREEN2)
    d.rectangle([PX0, PY0, PX1, PY1], outline=WHITE, width=5)
    cx = (PX0 + PX1) / 2
    d.rectangle([cx - 260, PY0, cx + 260, PY0 + 210], outline=WHITE, width=5)   # Strafraum
    d.rectangle([cx - 110, PY0, cx + 110, PY0 + 75], outline=WHITE, width=5)    # Torraum
    d.rectangle([cx - 85, PY0 - 34, cx + 85, PY0], outline=WHITE, width=5, fill=(235, 235, 235))  # Tor
    for x in range(int(cx - 80), int(cx + 80), 16): d.line([x, PY0 - 32, x, PY0 - 2], fill=(180, 180, 180), width=2)
    d.arc([cx - 90, PY0 + 140, cx + 90, PY0 + 280], 20, 160, fill=WHITE, width=5)
    hl = PY1 - 60 if half_line is None else half_line
    d.line([PX0, hl, PX1, hl], fill=WHITE, width=5)                            # Mittellinie
    d.arc([cx - 150, hl - 150, cx + 150, hl + 150], 180, 360, fill=WHITE, width=5)

def player(d, x, y, col, label=None, r=30):
    d.ellipse([x - r + 4, y - r + 8, x + r + 4, y + r + 8], fill=(0, 0, 0, 90))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=WHITE, width=4)
    if label: text_c(d, (x, y + r + 26), label, 30, stroke=4)

def ball(d, x, y, r=16):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=BLACK, width=3)
    d.regular_polygon((x, y, r * 0.45), 5, fill=BLACK)

def dashed(d, y, col=YEL, x0=PX0, x1=PX1, w=6):
    x = x0
    while x < x1:
        d.line([x, y, min(x + 30, x1), y], fill=col, width=w); x += 50

def arrow(d, a, b, col=WHITE, w=7, dash=False):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    if dash:
        s = 0
        while s < L - 30:
            e = min(s + 26, L - 30)
            d.line([x0 + ux * s, y0 + uy * s, x0 + ux * e, y0 + uy * e], fill=col, width=w); s += 44
    else: d.line([x0, y0, x1 - ux * 20, y1 - uy * 20], fill=col, width=w)
    px, py = -uy, ux
    d.polygon([(x1, y1), (x1 - ux * 36 + px * 18, y1 - uy * 36 + py * 18), (x1 - ux * 36 - px * 18, y1 - uy * 36 - py * 18)], fill=col)

def badge(d, cx, cy, s, col, sz=64):
    w = font(sz).getlength(s) + 70
    d.rounded_rectangle([cx - w / 2, cy - sz * 0.85, cx + w / 2, cy + sz * 0.85], 26, fill=col, outline=WHITE, width=5)
    text_c(d, (cx, cy), s, sz, stroke=3)

def check(d, x, y, ok, s=34):
    if ok: d.line([x - s, y, x - s / 3, y + s * 0.7, x + s, y - s * 0.7], fill=OKG, width=11)
    else:
        d.line([x - s, y - s, x + s, y + s], fill=RED, width=11); d.line([x - s, y + s, x + s, y - s], fill=RED, width=11)

def flag(d, x, y, up=1.0, sz=1.0):
    d.line([x, y, x, y - 170 * sz * up], fill=(60, 60, 60), width=int(9 * sz))
    if up > 0.5:
        t = y - 170 * sz * up
        for i in range(4):
            for j in range(3):
                c = RED if (i + j) % 2 == 0 else YEL
                d.rectangle([x + i * 25 * sz, t + j * 25 * sz, x + (i + 1) * 25 * sz, t + (j + 1) * 25 * sz], fill=c)

def card(d, box, title, sub, col):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 30, fill=(18, 40, 28), outline=col, width=6)
    text_c(d, ((x0 + x1) / 2, y0 + 70), title, 54, fill=col, stroke=0)
    for i, l in enumerate(wrap(sub, 38, x1 - x0 - 60)):
        text_c(d, ((x0 + x1) / 2, y0 + 140 + i * 50), l, 38, stroke=0, bold=False)

def human(d, cx, top, sc, hi):
    """Strichmännchen: hi = Teile, die zählen (grün), Arme rot."""
    g, r = OKG, RED
    d.ellipse([cx - 55 * sc, top, cx + 55 * sc, top + 110 * sc], fill=g if hi else WHITE, outline=BLACK, width=4)
    d.rounded_rectangle([cx - 70 * sc, top + 125 * sc, cx + 70 * sc, top + 380 * sc], 30, fill=g if hi else WHITE, outline=BLACK, width=4)
    for s in (-1, 1):
        d.line([cx + s * 72 * sc, top + 150 * sc, cx + s * 170 * sc, top + 330 * sc], fill=r if hi else WHITE, width=int(34 * sc))
        d.line([cx + s * 35 * sc, top + 380 * sc, cx + s * 70 * sc, top + 640 * sc], fill=g if hi else WHITE, width=int(40 * sc))


# ---------- Szenen: p = Fortschritt 0..1, t = Sekunden in der Szene ----------
def arm_player(d, x, y, col, spread=0.0, r=30, label=None):
    """Spieler von oben mit Armen; spread 0 = Arme am Körper, 1 = weit ausgestreckt."""
    for s in (-1, 1):
        ex, ey = x + s * lerp(r + 6, r + 70, spread), y + lerp(r + 10, -6, spread)
        d.line([x + s * (r - 6), y, ex, ey], fill=col, width=16)
        d.ellipse([ex - 10, ey - 10, ex + 10, ey + 10], fill=(240, 200, 160))
    player(d, x, y, col, label, r)

def big_human(d, cx, top, sc, arms="down", hi=None):
    skin, shirt = (240, 200, 160), BLUE
    d.ellipse([cx - 55 * sc, top, cx + 55 * sc, top + 110 * sc], fill=skin, outline=BLACK, width=4)
    d.rounded_rectangle([cx - 70 * sc, top + 125 * sc, cx + 70 * sc, top + 380 * sc], 30, fill=shirt, outline=BLACK, width=4)
    for s in (-1, 1):
        sx, sy = cx + s * 72 * sc, top + 150 * sc
        if arms == "down": ex, ey = cx + s * 120 * sc, top + 370 * sc
        elif arms == "wide": ex, ey = cx + s * 300 * sc, top + 120 * sc
        else: ex, ey = cx + s * 230 * sc, top + 300 * sc
        col = hi if hi else skin
        d.line([sx, sy, ex, ey], fill=col, width=int(34 * sc))
        d.ellipse([ex - 22 * sc, ey - 22 * sc, ex + 22 * sc, ey + 22 * sc], fill=col, outline=BLACK, width=3)
    for s in (-1, 1): d.line([cx + s * 35 * sc, top + 380 * sc, cx + s * 70 * sc, top + 640 * sc], fill=(20, 20, 20), width=int(40 * sc))

def whistle_badge(d, s, col, y=1250, sz=70): badge(d, 540, y, s, col, sz)

ORANGE = (245, 140, 30)

def pcard(d, cx, cy, col, h=260, tilt=0.0, label=None):
    """Spielkarte (Hochformat) mit leichtem Schatten; tilt in Pixeln schräg."""
    w = h * 0.68
    d.rounded_rectangle([cx - w / 2 + 10, cy - h / 2 + 14, cx + w / 2 + 10, cy + h / 2 + 14], 18, fill=(0, 0, 0))
    d.rounded_rectangle([cx - w / 2 + tilt, cy - h / 2, cx + w / 2 + tilt, cy + h / 2], 18, fill=col, outline=WHITE, width=6)
    if label: text_c(d, (cx + tilt, cy), label, int(h * 0.22), stroke=5)

def ref(d, x, y, arm=0.0, col=BLACK, r=34, card_col=None):
    """Schiedsrichter von vorne, arm = 0..1 hebt den rechten Arm (mit Karte)."""
    d.ellipse([x - r, y - 2.2 * r, x + r, y - 0.2 * r], fill=(240, 200, 160), outline=BLACK, width=3)
    d.rounded_rectangle([x - 1.3 * r, y, x + 1.3 * r, y + 3.2 * r], 24, fill=col, outline=WHITE, width=3)
    d.line([x - 1.2 * r, y + 0.4 * r, x - 1.9 * r, y + 2.6 * r], fill=col, width=int(0.6 * r))
    ex, ey = x + lerp(2.0 * r, 1.6 * r, arm), y + lerp(2.6 * r, -2.6 * r, arm)
    d.line([x + 1.2 * r, y + 0.4 * r, ex, ey], fill=col, width=int(0.6 * r))
    if card_col and arm > 0.6: pcard(d, ex, ey - 0.9 * r, card_col, h=2.4 * r)
    for s in (-1, 1): d.line([x + s * 0.6 * r, y + 3.2 * r, x + s * 0.8 * r, y + 5.6 * r], fill=BLACK, width=int(0.6 * r))

def listbox(d, items, p, col, y0=620, step=150, icon=None):
    n = 1 + int(p * (len(items) + 1))
    for i, s in enumerate(items[:min(len(items), n)]):
        y = y0 + i * step
        d.rounded_rectangle([110, y, 970, y + step - 28], 26, fill=(18, 40, 28), outline=col, width=5)
        pcard(d, 180, y + (step - 28) / 2, col, h=80)
        d.text((240, y + (step - 28) / 2), s, font=font(44), fill=WHITE, anchor="lm")


# ---------- VAR-Helfer ----------
CX = (PX0 + PX1) / 2
DGREEN = (20, 120, 60)
SCREEN = (16, 24, 34)

def ref_ear(d, x, y, sc=1.0):
    """Schiri von vorn, rechte Hand am Ohr (Funkkontakt zum VAR)."""
    r = 34 * sc
    d.ellipse([x - r, y - 2.2 * r, x + r, y - 0.2 * r], fill=(240, 200, 160), outline=BLACK, width=3)
    d.rounded_rectangle([x - 1.3 * r, y, x + 1.3 * r, y + 3.2 * r], int(24 * sc), fill=BLACK, outline=WHITE, width=3)
    d.line([x - 1.2 * r, y + 0.4 * r, x - 1.9 * r, y + 2.6 * r], fill=BLACK, width=int(0.6 * r))
    d.line([x + 1.2 * r, y + 0.4 * r, x + 1.9 * r, y - 0.6 * r], fill=BLACK, width=int(0.6 * r))
    d.line([x + 1.9 * r, y - 0.6 * r, x + 1.05 * r, y - 1.2 * r], fill=BLACK, width=int(0.6 * r))
    d.ellipse([x + 0.75 * r, y - 1.5 * r, x + 1.35 * r, y - 0.9 * r], fill=(240, 200, 160))
    for s in (-1, 1): d.line([x + s * 0.6 * r, y + 3.2 * r, x + s * 0.8 * r, y + 5.6 * r], fill=BLACK, width=int(0.6 * r))

def ref_tv(d, x, y, sc=1.0, k=1.0):
    """Schiri zeichnet das Rechteck (TV-Zeichen); k = 0..1 wie weit das Rechteck gezeichnet ist."""
    r = 34 * sc
    d.ellipse([x - r, y - 2.2 * r, x + r, y - 0.2 * r], fill=(240, 200, 160), outline=BLACK, width=3)
    d.rounded_rectangle([x - 1.3 * r, y, x + 1.3 * r, y + 3.2 * r], int(24 * sc), fill=BLACK, outline=WHITE, width=3)
    bx0, by0, bx1, by1 = x - 3.6 * r, y - 4.6 * r, x + 3.6 * r, y - 2.6 * r
    pts = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)]
    L = k * 4
    for i in range(4):
        if L <= 0: break
        a, b = pts[i], pts[i + 1]; f = min(1, L)
        d.line([a, (lerp(a[0], b[0], f), lerp(a[1], b[1], f))], fill=YEL, width=int(0.35 * r)); L -= 1
    for s in (-1, 1):
        ex, ey = x + s * 2.4 * r, y - 2.6 * r
        d.line([x + s * 1.2 * r, y + 0.4 * r, ex, ey], fill=BLACK, width=int(0.6 * r))
        d.ellipse([ex - 0.32 * r, ey - 0.32 * r, ex + 0.32 * r, ey + 0.32 * r], fill=(240, 200, 160))
    for s in (-1, 1): d.line([x + s * 0.6 * r, y + 3.2 * r, x + s * 0.8 * r, y + 5.6 * r], fill=BLACK, width=int(0.6 * r))

def monitor(d, box, t, label=None, content="pitch"):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], 18, fill=(40, 44, 52), outline=WHITE, width=4)
    d.rectangle(box, fill=(30, 110, 55) if content == "pitch" else SCREEN)
    if content == "pitch":
        for i in range(4): d.rectangle([x0, y0 + i * (y1 - y0) / 4, x1, y0 + (i + 0.5) * (y1 - y0) / 4], fill=(36, 124, 62))
        d.line([x0, (y0 + y1) / 2, x1, (y0 + y1) / 2], fill=WHITE, width=2)
        px = x0 + (x1 - x0) * (0.5 + 0.35 * math.sin(t * 1.3 + x0))
        d.ellipse([px - 9, (y0 + y1) / 2 - 20, px + 9, (y0 + y1) / 2 - 2], fill=RED)
        d.ellipse([px + 14, (y0 + y1) / 2 - 22, px + 32, (y0 + y1) / 2 - 4], fill=BLUE)
    if label: text_c(d, ((x0 + x1) / 2, y1 + 40), label, 30, stroke=4)
    if int(t * 2) % 2 == 0: d.ellipse([x0 + 10, y0 + 10, x0 + 26, y0 + 26], fill=RED)

def var_logo(d, cx, cy, s=1.0):
    w, h = 260 * s, 150 * s
    d.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], int(30 * s), fill=SCREEN, outline=YEL, width=int(10 * s))
    text_c(d, (cx, cy), "VAR", int(170 * s), fill=YEL, stroke=int(8 * s))
    d.rectangle([cx - 60 * s, cy + h, cx + 60 * s, cy + h + 50 * s], fill=(40, 44, 52))
    d.rounded_rectangle([cx - 150 * s, cy + h + 40 * s, cx + 150 * s, cy + h + 70 * s], 10, fill=(40, 44, 52))

def sc_hook(d, p, t):
    pitch(d)
    player(d, CX + 50, PY0 + 6, YEL, "TW", r=28)
    q = ease(min(1, p / 0.22))
    ball(d, lerp(CX - 120, CX - 40, q), lerp(PY0 + 260, PY0 - 14, q))
    player(d, CX - 140, PY0 + 300, RED, "Stürmer")
    if 0.2 < p < 0.42: badge(d, 540, 1450, "TOOOR!", DGREEN, 100)
    if 0.42 < p <= 0.72:
        ref_ear(d, PX1 - 170, PY1 - 300, 1.1)
        for k in range(3):
            rr = 30 + 26 * ((t * 1.5 + k / 3) % 1) * 3
            d.arc([PX1 - 130 - rr, PY1 - 360 - rr, PX1 - 130 + rr, PY1 - 360 + rr], -60, 60, fill=YEL, width=6)
        text_c(d, (540, 1450), "… alle warten …", 64, fill=WHITE)
    if p > 0.72:
        d.rectangle([0, 1380, W, 1530], fill=(0, 0, 0))
        ref_tv(d, 540, 1000, 1.4, ease((p - 0.72) / 0.2))
        text_c(d, (540, 1450), "ÜBERPRÜFUNG", 84, fill=YEL, stroke=8)

def sc_intro(d, p, t):
    s = 1 + 0.05 * math.sin(t * 5)
    var_logo(d, 540, 760, 1.25 * s)
    text_c(d, (540, 1120), "Video-Assistant-Referee", 54)
    badge(d, 540, 1300, "wann darf er eingreifen?", (20, 90, 50), 50)

def sc_who(d, p, t):
    n = 1 + int(p * 7)
    for i in range(min(6, n)):
        c, r = i % 3, i // 3
        x0, y0 = 120 + c * 290, 560 + r * 240
        monitor(d, (x0, y0, x0 + 250, y0 + 160), t + i, ["Kamera 1", "Kamera 2", "Zeitlupe", "Tor-Cam", "Hinter Tor", "Seitlich"][i])
    if p > 0.5:
        for k, x in enumerate((360, 720)):
            d.ellipse([x - 50, 1120, x + 50, 1220], fill=(240, 200, 160), outline=BLACK, width=4)
            d.rounded_rectangle([x - 80, 1230, x + 80, 1380], 30, fill=BLACK, outline=WHITE, width=4)
            d.arc([x - 60, 1100, x + 60, 1200], 180, 360, fill=(60, 60, 60), width=10)
        badge(d, 540, 1470, "echte Schiris – kein Computer", (20, 20, 20), 46)

def sc_four(d, p, t):
    items = [("Tor / kein Tor", OKG), ("Elfmeter / kein Elfmeter", WHITE), ("Direkte Rote Karte", RED), ("Spieler verwechselt", BLUE)]
    n = int(p * 5.2)
    for i, (s, c) in enumerate(items[:min(4, n)]):
        y = 560 + i * 170
        d.rounded_rectangle([110, y, 970, y + 140], 26, fill=(18, 40, 28), outline=c, width=5)
        text_c(d, (190, y + 70), str(i + 1), 72, fill=c, stroke=0)
        d.text((270, y + 70), s, font=font(50), fill=WHITE, anchor="lm")
    if p > 0.85: badge(d, 540, 1330, "Das war's. Mehr nicht.", RED, 56)

def sc_clear(d, p, t):
    text_c(d, (540, 560), "Fehler?", 70)
    # Waage/Skala: links knapp, rechts klar
    d.rounded_rectangle([130, 660, 950, 720], 30, fill=(40, 60, 50))
    k = ease(min(1, p / 0.7))
    x = lerp(220, 860, k)
    d.rounded_rectangle([130, 660, x, 720], 30, fill=YEL if k < 0.6 else RED)
    d.ellipse([x - 40, 650, x + 40, 730], fill=WHITE, outline=BLACK, width=4)
    text_c(d, (230, 780), "knapp", 40, stroke=0); text_c(d, (850, 780), "klar", 40, stroke=0)
    card(d, (90, 880, 525, 1240), "Diskutabel", "→ Schiri-Entscheidung bleibt", YEL)
    if p > 0.4: card(d, (555, 880, 990, 1240), "Klar falsch", "→ VAR meldet sich", RED)
    if p > 0.75: badge(d, 540, 1360, "klar & offensichtlich", (20, 20, 20), 56)

def sc_silent(d, p, t):
    monitor(d, (190, 560, 890, 960), t, None)
    text_c(d, (540, 1030), "CHECK …", 60, fill=YEL)
    if p > 0.3:
        check(d, 540, 1150, True, 50)
        text_c(d, (540, 1250), "alles okay → weiter", 52)
    if p > 0.6:
        ref_ear(d, 170, 1360, 0.8)
        badge(d, 640, 1420, "Hand am Ohr = Funk", (20, 20, 20), 44)

def sc_review(d, p, t):
    if p < 0.45:
        ref_tv(d, 540, 1000, 1.8, ease(p / 0.3))
        text_c(d, (540, 1320), "Das Rechteck = Bildschirm", 54, fill=WHITE)
    else:
        monitor(d, (520, 620, 960, 900), t, "Monitor am Spielfeldrand")
        ref(d, 300, 900, 0.0, r=40)
        text_c(d, (300, 1180), "Schiri schaut selbst", 42)
        if p > 0.7: badge(d, 540, 1340, "Entscheidung: Schiri auf dem Platz", DGREEN, 42)

def sc_facts(d, p, t):
    items = ["Abseits?", "Ball im Aus?", "Foul im Strafraum oder davor?"]
    n = 1 + int(p * 4.5)
    for i, s in enumerate(items[:min(3, n)]):
        y = 560 + i * 170
        d.rounded_rectangle([110, y, 970, y + 140], 26, fill=(18, 40, 28), outline=BLUE, width=5)
        d.text((150, y + 70), s, font=font(48), fill=WHITE, anchor="lm")
    if p > 0.55:
        badge(d, 540, 1150, "= Fakten", BLUE, 64)
        text_c(d, (540, 1300), "kein Monitor nötig", 56, fill=YEL)

def sc_not(d, p, t):
    items = ["Normale Gelbe Karte", "Ecke", "Einwurf"]
    n = 1 + int(p * 4.5)
    for i, s in enumerate(items[:min(3, n)]):
        y = 560 + i * 190
        d.rounded_rectangle([110, y, 970, y + 160], 26, fill=(18, 40, 28), outline=RED, width=5)
        check(d, 200, y + 80, False, 30)
        d.text((280, y + 80), s, font=font(52), fill=WHITE, anchor="lm")
    if p > 0.6: badge(d, 540, 1230, "keine VAR-Sache", RED, 64)

def sc_offpitch(d, p, t):
    # Kölner Keller: Raum mit vielen Monitoren + Deutschlandkarte mit Köln
    d.rounded_rectangle([110, 560, 970, 1000], 30, fill=(14, 18, 26), outline=WHITE, width=4)
    for r in range(2):
        for c in range(4):
            x0, y0 = 150 + c * 205, 600 + r * 190
            monitor(d, (x0, y0, x0 + 170, y0 + 110), t + r * 4 + c)
    text_c(d, (540, 1060), "Video-Center in KÖLN", 54, fill=YEL)
    if p > 0.45:
        for k, (yr, txt) in enumerate([("2017", "Bundesliga"), ("2018", "WM")]):
            x = 320 + k * 440
            d.rounded_rectangle([x - 190, 1140, x + 190, 1340], 30, fill=(18, 40, 28), outline=YEL, width=5)
            text_c(d, (x, 1205), yr, 76, fill=YEL, stroke=0)
            text_c(d, (x, 1290), txt, 44, stroke=0)

def sc_recap(d, p, t):
    text_c(d, (540, 500), "MERKE DIR", 80, fill=YEL)
    items = [("Echte Schiris vor Bildschirmen", WHITE), ("Nur 4 Situationen", OKG), ("Nur bei klaren Fehlern", YEL),
             ("Rechteck = Schiri schaut selbst", BLUE), ("Letztes Wort hat der Schiri", RED)]
    n = 1 + int(p * 6)
    for i, (s, c) in enumerate(items[:min(5, n)]):
        y = 600 + i * 150
        d.rounded_rectangle([110, y, 970, y + 120], 26, fill=(18, 40, 28), outline=c, width=4)
        text_c(d, (180, y + 60), str(i + 1), 60, fill=c, stroke=0)
        d.text((240, y + 60), s, font=font(40), fill=WHITE, anchor="lm")

def sc_outro(d, p, t):
    text_c(d, (540, 620), "NÄCHSTES MAL:", 76)
    s = 1 + 0.06 * math.sin(t * 5)
    text_c(d, (540, 770), "FREISTOSS", int(120 * s), fill=YEL, stroke=12)
    text_c(d, (540, 880), "direkt vs. indirekt", 60)
    badge(d, 540, 1060, "+ Folgen", RED, 80)
    text_c(d, (540, 1250), "VAR: Fluch oder Segen?", 58)
    text_c(d, (540, 1330), "→ Kommentare", 58, fill=YEL)

SCENES = {k[3:]: v for k, v in globals().items() if k.startswith("sc_")}

# ---------- Hintergrund + Overlay ----------
BG = Image.new("RGB", (W, H))
bd = ImageDraw.Draw(BG)
for y in range(H):
    k = y / H
    bd.line([0, y, W, y], fill=(int(lerp(8, 4, k)), int(lerp(46, 20, k)), int(lerp(30, 14, k))))
for x in range(-H, W, 90): bd.line([x, 0, x + H, H], fill=(14, 56, 36), width=22)

def chunks(text, dur):
    words, out, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 5 or w.endswith((".", "?", "!", ":")):
            out.append(" ".join(cur)); cur = []
    if cur: out.append(" ".join(cur))
    tot = sum(len(c) + 4 for c in out); t, res = 0, []
    for c in out:
        dd = dur * (len(c) + 4) / tot; res.append((t, t + dd, c)); t += dd
    return res

def frame(i_seg, t, dur, total_t, total):
    sc, cap, txt = SEGMENTS[i_seg]; txt = txt.replace("*", "")
    im = BG.copy(); d = ImageDraw.Draw(im)
    # Kopfzeile
    d.rounded_rectangle([60, 70, 1020, 150], 40, fill=(0, 0, 0))
    text_c(d, (540, 110), "FUSSBALL ERKLÄRT · Folge 6", 40, fill=WHITE, stroke=0)
    # Titel der Szene (Pop-in)
    pop = ease(t / 0.35)
    for j, l in enumerate(wrap(cap, 70, 960)):
        text_c(d, (540, 250 + j * 85), l, int(70 * (0.7 + 0.3 * pop)), fill=YEL, stroke=8)
    SCENES[sc](d, min(1, t / max(dur - 0.3, 0.1)), t)
    # Untertitel
    for a, b, c in chunks(txt, dur - 0.3):
        if a <= t < b or (t >= b and c == chunks(txt, dur - 0.3)[-1][2] and t >= dur - 0.3):
            lines = wrap(c, 62, 940)
            y0 = 1730 - (len(lines) - 1) * 40
            for j, l in enumerate(lines):
                tw = font(62).getlength(l)
                d.rounded_rectangle([540 - tw / 2 - 24, y0 + j * 80 - 44, 540 + tw / 2 + 24, y0 + j * 80 + 40], 18, fill=(0, 0, 0))
                text_c(d, (540, y0 + j * 80), l, 62, fill=WHITE, stroke=0)
            break
    # Fortschrittsbalken
    d.rectangle([0, H - 14, W, H], fill=(0, 0, 0)); d.rectangle([0, H - 14, W * total_t / total, H], fill=YEL)
    return im


def thumbnail(path):
    im = BG.copy(); d = ImageDraw.Draw(im)
    for k in range(18):
        a = k * math.pi / 9
        d.polygon([(540, 1000), (540 + 1400 * math.cos(a), 1000 + 1400 * math.sin(a)),
                   (540 + 1400 * math.cos(a + 0.17), 1000 + 1400 * math.sin(a + 0.17))], fill=(16, 70, 42))
    text_c(d, (540, 200), "TOR? …", 150, fill=WHITE, stroke=14)
    text_c(d, (540, 370), "ODER DOCH NICHT?!", 80, fill=RED, stroke=12)
    ref_tv(d, 540, 1000, 2.4, 1.0)
    text_c(d, (540, 690), "VAR", 130, fill=YEL, stroke=10)
    d.rounded_rectangle([90, 1420, 990, 1640], 40, fill=RED, outline=WHITE, width=8)
    text_c(d, (540, 1490), "Wann darf der VAR", 70, stroke=0); text_c(d, (540, 1580), "eingreifen?", 70, stroke=0)
    text_c(d, (540, 1760), "FUSSBALL ERKLÄRT · Folge 6", 46, fill=WHITE, stroke=6)
    im.save(path)

if __name__ == "__main__":
    S, out = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3: thumbnail(sys.argv[3])
    if len(sys.argv) > 4:   # Vorschau: ein Bild pro Szene
        durs = json.load(open(f"{S}/durs.json"))
        for i, dur in enumerate(durs): frame(i, dur * 0.8, dur, 0, 1).save(f"{sys.argv[4]}/scene{i:02d}.png")
        sys.exit()
    durs = json.load(open(f"{S}/durs.json")); total = sum(durs)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", f"{S}/voice_mix.wav", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    start = 0.0
    for i, dur in enumerate(durs):
        for f in range(int(round(dur * FPS))):
            t = f / FPS
            p.stdin.write(frame(i, t, dur, start + t, total).tobytes())
        start += dur
    p.stdin.close(); p.wait()
