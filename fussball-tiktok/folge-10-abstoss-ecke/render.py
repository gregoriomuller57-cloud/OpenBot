"""Rendert das TikTok-Video (1080x1920) für Folge 10 – Abstoß und Eckstoß.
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


# ---------- Freistoß-Helfer ----------
CX = (PX0 + PX1) / 2
DGREEN = (20, 120, 60)

def ref_up(d, x, y, sc=1.0, k=1.0, side=False):
    """Schiri von vorn. side=False: rechter Arm senkrecht hoch (indirekt, k = wie weit oben).
    side=True: rechter Arm waagerecht zur Seite gestreckt (direkt, zeigt die Richtung)."""
    r = 34 * sc
    skin = (240, 200, 160)
    d.ellipse([x - r, y - 2.2 * r, x + r, y - 0.2 * r], fill=skin, outline=BLACK, width=3)
    d.rounded_rectangle([x - 1.3 * r, y, x + 1.3 * r, y + 3.2 * r], int(24 * sc), fill=BLACK, outline=WHITE, width=3)
    d.line([x - 1.2 * r, y + 0.4 * r, x - 1.9 * r, y + 2.6 * r], fill=BLACK, width=int(0.6 * r))
    if side: ex, ey = x + lerp(1.9 * r, 4.2 * r, k), y + lerp(2.6 * r, 0.2 * r, k)
    else: ex, ey = x + lerp(1.9 * r, 1.4 * r, k), y + lerp(2.6 * r, -3.6 * r, k)
    d.line([x + 1.2 * r, y + 0.4 * r, ex, ey], fill=BLACK, width=int(0.6 * r))
    d.ellipse([ex - 0.32 * r, ey - 0.32 * r, ex + 0.32 * r, ey + 0.32 * r], fill=skin)
    for s in (-1, 1): d.line([x + s * 0.6 * r, y + 3.2 * r, x + s * 0.8 * r, y + 5.6 * r], fill=BLACK, width=int(0.6 * r))

def wall(d, n, y, x0, col=BLUE, step=62, r=26):
    for i in range(n): player(d, x0 + i * step, y, col, r=r)

def spray_line(d, x0, x1, y, k=1.0, alpha=1.0):
    c = tuple(int(lerp(c0, 255, alpha)) for c0 in GREEN2)
    x = x0
    while x < lerp(x0, x1, k):
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c); x += 12

def curve(a, b, c, q):
    """Quadratische Bézierkurve (Flugbahn mit Schnitt)."""
    return ((1 - q) ** 2 * a[0] + 2 * (1 - q) * q * b[0] + q * q * c[0], (1 - q) ** 2 * a[1] + 2 * (1 - q) * q * b[1] + q * q * c[1])

def foul_icon(d, cx, cy, kind, t):
    """Kleine Symbolszene: zwei Spieler, Gelb foult Rot."""
    w = 6 * math.sin(t * 6)
    player(d, cx - 40, cy, YEL, r=26); player(d, cx + 40 + w, cy, RED, r=26)
    if kind == "hand":
        d.ellipse([cx - 10, cy - 70, cx + 26, cy - 34], fill=(240, 200, 160), outline=BLACK, width=3)
    else:
        d.line([cx - 14, cy, cx + 14 + w, cy], fill=WHITE, width=8)


# ---------- Rückpass-Helfer ----------
SKIN = (240, 200, 160)
KEEPER = (CX, PY0 + 70)

def keeper(d, x, y, hands=0.0, r=30, label="TW"):
    """Torwart (gelb) von oben; hands 0..1 streckt die Handschuhe nach vorn zum Ball."""
    for s in (-1, 1):
        ex, ey = x + s * lerp(r + 4, 18, hands), y + lerp(r * 0.2, r + 22, hands)
        d.line([x + s * (r - 8), y + 6, ex, ey], fill=YEL, width=14)
        d.ellipse([ex - 13, ey - 13, ex + 13, ey + 13], fill=(255, 120, 40), outline=BLACK, width=2)
    player(d, x, y, YEL, None, r)
    if label: text_c(d, (x - r - 40, y), label, 30, stroke=4)

def glove_x(d, x, y, s=70):
    """Handschuh mit rotem X darüber = keine Hand."""
    d.rounded_rectangle([x - s * 0.5, y - s * 0.6, x + s * 0.5, y + s * 0.6], 18, fill=(255, 120, 40), outline=BLACK, width=4)
    for i in range(4): d.rounded_rectangle([x - s * 0.5 + i * s * 0.25 + 3, y - s * 1.0, x - s * 0.5 + (i + 1) * s * 0.25 - 3, y - s * 0.5], 6, fill=(255, 120, 40), outline=BLACK, width=3)
    check(d, x, y - s * 0.2, False, s * 0.75)

def travel(a, b, q): return lerp(a[0], b[0], q), lerp(a[1], b[1], q)


# ---------- Einwurf-Helfer ----------
SL = PX0   # linke Seitenlinie

def thrower(d, x, y, k=1.0, col=BLUE, onehand=False, lift=False, label=None, sc=1.0):
    """Einwerfer von der Seite gesehen (Blick nach rechts ins Feld). k: 0 = Ball hinter dem Kopf, 1 = Wurf vorn.
    lift: ein Fuß in der Luft. onehand: nur ein Arm."""
    r = 30 * sc
    d.ellipse([x - r, y - 2 * r, x + r, y], fill=SKIN, outline=BLACK, width=3)               # Kopf
    d.rounded_rectangle([x - 0.9 * r, y + 0.1 * r, x + 0.9 * r, y + 3.2 * r], int(18 * sc), fill=col, outline=WHITE, width=3)
    # Beine
    d.line([x - 0.4 * r, y + 3.2 * r, x - 0.9 * r, y + 6 * r], fill=BLACK, width=int(0.55 * r))
    if lift: d.line([x + 0.4 * r, y + 3.2 * r, x + 1.6 * r, y + 4.9 * r], fill=BLACK, width=int(0.55 * r))
    else: d.line([x + 0.4 * r, y + 3.2 * r, x + 0.9 * r, y + 6 * r], fill=BLACK, width=int(0.55 * r))
    # Arme + Ball: Bogen von hinter dem Kopf nach vorne oben
    a = lerp(-2.4, -0.6, k)
    hx, hy = x + 2.3 * r * math.cos(a), y - 0.3 * r + 2.3 * r * math.sin(a)
    for s in ((0,) if onehand else (-0.38 * r, 0.38 * r)):
        d.line([x + s, y + 0.6 * r, hx + s, hy], fill=col, width=int(0.45 * r))
    ball(d, hx, hy - 0.5 * r, int(0.62 * r))
    return hx, hy - 0.5 * r

def sideline_view(d, y=1180, x0=90, x1=990, line_x=330):
    """Seitenansicht: Rasen rechts der Linie, Laufbahn links."""
    d.rectangle([x0, y, x1, y + 70], fill=GREEN2)
    d.rectangle([x0, y, line_x, y + 70], fill=(150, 110, 80))
    d.rectangle([line_x - 6, y, line_x + 6, y + 70], fill=WHITE)
    text_c(d, (line_x, y + 115), "Seitenlinie", 36, fill=WHITE, stroke=4)

# ---------- Abstoß/Ecke-Helfer (Tor oben, Torlinie = PY0, Blau greift nach oben an, Rot verteidigt) ----------
GL = PY0
GA = (CX - 110, PY0, CX + 110, PY0 + 75)       # Torraum
PA = (CX - 260, PY0, CX + 260, PY0 + 210)      # Strafraum
M = 12.9                                        # Pixel pro Meter (Strafraum 40,3 m = 520 px)

def corner_spot(d, right=True, glow=False):
    x = PX1 if right else PX0
    r = 26
    box = [x - r, GL - r, x + r, GL + r]
    d.arc(box, 90 if right else 0, 180 if right else 90, fill=YEL if glow else WHITE, width=8 if glow else 5)
    d.line([x, GL, x, GL - 90], fill=(60, 60, 60), width=7)
    d.polygon([(x, GL - 90), (x + (-50 if right else 50), GL - 72), (x, GL - 54)], fill=RED if right else YEL)

def countdown_hand(d, x, y, n):
    """Erhobene Hand des Schiris mit n ausgestreckten Fingern."""
    d.rounded_rectangle([x - 60, y - 20, x + 60, y + 110], 30, fill=SKIN, outline=BLACK, width=4)
    for i in range(5):
        fx = x - 48 + i * 24
        h = 90 if i < n else 22
        d.rounded_rectangle([fx - 10, y - 20 - h, fx + 10, y], 10, fill=SKIN, outline=BLACK, width=3)

def sc_hook(d, p, t):
    pitch(d); corner_spot(d, True); corner_spot(d, False)
    player(d, CX + 90, PY0 + 230, BLUE); player(d, CX + 160, PY0 + 140, RED)
    keeper(d, CX, PY0 + 50, 0.2)
    q = ease(min(1, p / 0.35))
    ball(d, lerp(CX + 120, CX + 230, q), lerp(PY0 + 200, PY0 - 30, q))
    if p > 0.35:
        if int(t * 2.2) % 2 == 0: badge(d, 330, 1450, "ECKE!", BLUE, 80)
        else: badge(d, 750, 1450, "ABSTOSS!", RED, 80)
    if p > 0.75: text_c(d, (540, 1580), "Wer hat recht?", 64, fill=YEL)

def sc_intro(d, p, t):
    s = 1 + 0.05 * math.sin(t * 5)
    text_c(d, (540, 620), "ABSTOSS", int(130 * s), fill=WHITE, stroke=12)
    text_c(d, (540, 760), "&", 90, fill=YEL, stroke=10)
    text_c(d, (540, 900), "ECKSTOSS", int(130 * s), fill=WHITE, stroke=12)
    if p > 0.4: badge(d, 540, 1150, "Regel 16 + 17", (20, 20, 20), 60)
    if p > 0.6: badge(d, 540, 1330, "~20x pro Spiel", RED, 60)

def sc_who(d, p, t):
    pitch(d); corner_spot(d, True)
    two = p > 0.5
    col = RED if two else BLUE
    sx, sy = CX + 200, PY0 + 260
    player(d, sx, sy, col, "Verteidiger" if two else "Angreifer")
    q = ease(min(1, ((p - (0.5 if two else 0)) / 0.25)))
    ball(d, lerp(sx, CX + 310, q), lerp(sy - 40, GL - 30, q))
    d.line([PX0, GL, PX1, GL], fill=(255, int(150 + 90 * math.sin(t * 6)), 60), width=10)
    text_c(d, (540, 1420), "zuletzt dran:", 52, fill=WHITE)
    badge(d, 540, 1520, "Verteidiger → ECKE" if two else "Angreifer → ABSTOSS", col, 60)

def sc_goalkick(d, p, t):
    pitch(d)
    a = int(120 + 100 * math.sin(t * 5))
    d.rectangle(GA, outline=(255, a, 60), width=9)
    d.rectangle(PA, outline=YEL if p > 0.3 else WHITE, width=7)
    bx = CX + 70 * math.sin(t * 1.3)
    ball(d, bx, PY0 + 50)
    keeper(d, bx - 10, PY0 + 100, 0.0)
    text_c(d, (CX + 300, PY0 - 50), "überall im Torraum", 32, fill=YEL, stroke=4)
    # Gegner raus aus dem Strafraum
    for i, x in enumerate((CX - 220, CX - 40, CX + 200)):
        y = lerp(PY0 + 180, PY0 + 290, ease(min(1, p / 0.3)))
        player(d, x, y, BLUE, r=26)
    if p > 0.3: text_c(d, (CX, PY0 + 360), "Gegner: RAUS aus dem Strafraum", 40, fill=WHITE, stroke=5)
    if p > 0.5:
        player(d, CX - 180, PY0 + 140, RED, r=26)
        q = ease(min(1, (p - 0.5) / 0.2))
        arrow(d, (bx, PY0 + 50), (lerp(bx, CX - 160, q), lerp(PY0 + 50, PY0 + 130, q)), WHITE, 6)
        badge(d, 540, 1450, "seit 2019: Annahme IM Strafraum ok", DGREEN, 46)

def sc_gkgoal(d, p, t):
    d.rounded_rectangle([90, 520, 990, 1380], 30, fill=GREEN2, outline=WHITE, width=5)
    d.rectangle([140, 560, 300, 1340], outline=WHITE, width=4); d.rectangle([780, 560, 940, 1340], outline=WHITE, width=4)
    d.line([540, 520, 540, 1380], fill=WHITE, width=4)
    d.rectangle([100, 880, 130, 1020], fill=(235, 235, 235)); d.rectangle([950, 880, 980, 1020], fill=(235, 235, 235))
    q = (t * 0.45) % 1
    bx, by = curve((180, 950), (540, 520), (960, 950), q)
    ball(d, bx, by, 20)
    text_c(d, (540, 1460), "Abstoß direkt ins GEGNER-Tor", 52, fill=YEL)
    if p > 0.4: badge(d, 540, 1580, "TOR zählt!", OKG, 70)

def sc_corner(d, p, t):
    pitch(d)
    corner_spot(d, True, glow=True)
    ball(d, PX1 - 14, GL + 14, 15)
    if p > 0.3:
        check(d, CX - 230, PY0 + 560, False, 30)
        text_c(d, (CX + 40, PY0 + 560), "Fahne bleibt drin!", 44, fill=YEL, stroke=5)
    if p > 0.55:
        R2 = 9.15 * M * 1.6
        d.arc([PX1 - R2, GL - R2, PX1 + R2, GL + R2], 90, 180, fill=YEL, width=6)
        player(d, PX1 - R2 - 40, GL + 130, BLUE, r=26)
        text_c(d, (PX1 - 130, GL + 260), "9,15 m", 54, fill=YEL)
    badge(d, 540, 1450, "Ball im Viertelkreis – Linie zählt", (20, 20, 20), 48)

def sc_olympic(d, p, t):
    pitch(d); corner_spot(d, True)
    keeper(d, CX - 30, PY0 + 50, 0.3)
    for x, y in ((CX - 80, PY0 + 140), (CX + 40, PY0 + 110), (CX + 140, PY0 + 160)): player(d, x, y, RED, r=24)
    q = ease(min(1, (t * 0.5) % 1.4))
    bx, by = curve((PX1 - 14, GL + 14), (CX + 120, PY0 + 260), (CX - 60, PY0 - 14), min(1, q))
    ball(d, bx, by)
    if q >= 1: text_c(d, (CX, PY0 + 330), "TOR!", 110, fill=YEL, stroke=12)
    if p > 0.5: badge(d, 540, 1450, "= OLYMPISCHES TOR", RED, 70)

def sc_offside(d, p, t):
    pitch(d); corner_spot(d, True)
    for x in (CX - 220, CX - 60, CX + 100): player(d, x, PY0 + 260, RED, r=26)
    dashed(d, PY0 + 260, RED)
    player(d, CX - 120, PY0 + 120, BLUE, "Stürmer", r=26)
    flag(d, PX0 + 50, PY1 - 90, 0.3)
    text_c(d, (CX, 1420), "Abstoß · Ecke · Einwurf", 56, fill=WHITE)
    if p > 0.3: badge(d, 540, 1540, "KEIN Abseits", DGREEN, 70)

def sc_twice(d, p, t):
    pitch(d); corner_spot(d, True)
    q = ease(min(1, p / 0.3))
    ball(d, lerp(PX1 - 14, PX1 - 90, q), lerp(GL + 14, GL + 60, q))
    player(d, lerp(PX1 + 20, PX1 - 60, ease(min(1, p / 0.5))), GL + 40, BLUE, "Schütze", r=26)
    if p > 0.15: text_c(d, (PX1 - 300, GL + 150), "getreten + bewegt = im Spiel", 36, fill=YEL, stroke=5)
    if p > 0.45:
        text_c(d, (PX1 - 300, GL + 230), "selbst nochmal?", 44, fill=WHITE)
        check(d, PX1 - 300, GL + 310, False, 40)
    if p > 0.65:
        ref_up(d, PX0 + 180, PY1 - 300, 1.0, 1.0)
        badge(d, 540, 1450, "INDIREKTER Freistoß", YEL, 64)

def sc_keeper(d, p, t):
    text_c(d, (540, 520), "seit Saison 2025/26", 50, fill=WHITE)
    keeper(d, 300, 850, 1.0, r=70, label=None)
    ball(d, 300, 950, 32)
    sec = min(8, int(p * 11))
    d.ellipse([560, 690, 860, 990], fill=(0, 0, 0), outline=YEL if sec < 8 else RED, width=10)
    text_c(d, (710, 840), str(sec), 150, fill=YEL if sec < 8 else RED, stroke=0)
    if 3 <= sec < 8: countdown_hand(d, 710, 1150, 8 - sec)
    if sec >= 8: badge(d, 540, 1450, "> 8 Sek. = ECKE für Gegner", RED, 58)
    else: text_c(d, (540, 1450), "Schiri zählt 5 Sek. mit der Hand", 46, fill=YEL)

def sc_offpitch(d, p, t):
    text_c(d, (540, 540), "GOL OLÍMPICO", 92, fill=YEL, stroke=10)
    if p < 0.45:
        card(d, (110, 680, 970, 960), "1924 · Olympia", "Uruguay wird Olympiasieger", YEL)
        if p > 0.2: card(d, (110, 1000, 970, 1280), "Argentinien – Uruguay", "Onzari trifft direkt per Ecke", WHITE)
    else:
        d.rounded_rectangle([90, 680, 990, 1250], 30, fill=GREEN2, outline=WHITE, width=5)
        d.rectangle([440, 680, 640, 720], fill=(235, 235, 235))
        q = (t * 0.5) % 1
        ball(d, *curve((960, 700), (700, 1100), (560, 705), q), 22)
        text_c(d, (540, 1340), "„Tor gegen die Olympiasieger“", 50, fill=WHITE)
        if p > 0.75: badge(d, 540, 1480, "Name bis heute!", RED, 60)

def sc_recap(d, p, t):
    items = [("Angreifer zuletzt dran = Abstoß", RED), ("Verteidiger zuletzt dran = Ecke", BLUE),
             ("Beide dürfen direkt ins Tor", OKG), ("Kein Abseits", WHITE), ("Torwart > 8 Sek. = Ecke", YEL)]
    n = 1 + int(p * 6)
    for i, (s, c) in enumerate(items[:min(5, n)]):
        y = 600 + i * 150
        d.rounded_rectangle([90, y, 990, y + 120], 26, fill=(18, 40, 28), outline=c, width=4)
        text_c(d, (150, y + 60), str(i + 1), 60, fill=c, stroke=0)
        d.text((200, y + 60), s, font=font(40), fill=WHITE, anchor="lm")

def sc_outro(d, p, t):
    text_c(d, (540, 620), "NÄCHSTES MAL:", 76)
    s = 1 + 0.06 * math.sin(t * 5)
    text_c(d, (540, 770), "NACHSPIELZEIT", int(100 * s), fill=YEL, stroke=12)
    badge(d, 540, 1000, "+ Folgen", RED, 80)
    text_c(d, (540, 1200), "Olympisches Tor schon", 54)
    text_c(d, (540, 1270), "mal live gesehen?", 54)
    text_c(d, (540, 1350), "→ Kommentare", 58, fill=YEL)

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
    text_c(d, (540, 110), "FUSSBALL ERKLÄRT · Folge 10", 40, fill=WHITE, stroke=0)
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
    text_c(d, (500, 180), "DIREKT AUS", 108, fill=WHITE, stroke=14)
    text_c(d, (480, 320), "DER ECKE?!", 112, fill=YEL, stroke=14)
    # großer Eckbereich mit Fahne und Flugkurve ins Tor
    d.rounded_rectangle([60, 470, 1020, 1500], 40, fill=GREEN2, outline=WHITE, width=8)
    d.arc([880, 400, 1080, 600], 90, 180, fill=WHITE, width=10)
    d.line([980, 500, 980, 300], fill=(60, 60, 60), width=14)
    d.polygon([(980, 300), (880, 340), (980, 380)], fill=RED)
    d.rectangle([260, 440, 620, 500], fill=(235, 235, 235), outline=WHITE, width=6)
    pts = [curve((960, 540), (760, 1000), (440, 560), q / 40) for q in range(41)]
    for i in range(0, 40, 2): d.line([pts[i], pts[i + 1]], fill=YEL, width=12)
    keeper(d, 200, 640, 0.9, r=60, label=None)
    ball(d, 430, 530, 46)
    text_c(d, (540, 1050), "ZÄHLT", 130, fill=WHITE, stroke=14)
    text_c(d, (540, 1200), "DAS?", 130, fill=RED, stroke=14)
    d.rounded_rectangle([90, 1580, 990, 1740], 40, fill=RED, outline=WHITE, width=8)
    text_c(d, (540, 1660), "ABSTOSS & ECKE erklärt", 56, stroke=0)
    text_c(d, (540, 1820), "FUSSBALL ERKLÄRT · Folge 10", 46, fill=WHITE, stroke=6)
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
