"""Rendert das TikTok-Video (1080x1920) für Folge 09 – Einwurf.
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

def sc_hook(d, p, t):
    pitch(d)
    tx, ty = SL + 10, PY0 + 460
    k = ease(min(1, p / 0.25))
    for s in (-1, 1): d.line([tx + s * 22, ty - 10, tx + s * 12, ty - lerp(30, 64, k)], fill=BLUE, width=14)
    player(d, tx, ty, BLUE, None)
    q = ease(min(1, max(0, (p - 0.18) / 0.2)))
    if p < 0.4: ball(d, *curve((tx + 10, ty - 70), (CX - 120, ty - 200), (CX + 60, ty - 40), q))
    player(d, CX + 100, ty - 30, BLUE); player(d, CX - 40, ty + 120, RED); player(d, CX + 220, ty + 160, RED)
    if 0.38 < p < 0.62: badge(d, 540, 1450, "PFIFF!", (20, 20, 20), 100)
    if p >= 0.42: ref_up(d, PX1 - 160, PY1 - 300, 1.1, 1.0, side=True)
    if p >= 0.62:
        arrow(d, (CX + 120, PY1 - 200), (CX - 260, PY1 - 200), RED, 10)
        badge(d, 540, 1450, "EINWURF GEGNER?!", RED, 84)

def sc_intro(d, p, t):
    s = 1 + 0.05 * math.sin(t * 5)
    text_c(d, (540, 620), "EINWURF", int(140 * s), fill=WHITE, stroke=12)
    thrower(d, 320, 860, 0.5 + 0.5 * math.sin(t * 2.5), sc=1.5)
    if p > 0.35: card(d, (520, 780, 990, 1100), "Sieht leicht aus", "… hat aber Regeln", YEL)
    if p > 0.65: badge(d, 540, 1330, "die meisten Fehler: Füße & Hände", (20, 20, 20), 46)

def sc_when(d, p, t):
    pitch(d)
    a = int(140 + 100 * math.sin(t * 6))
    d.line([SL, PY0, SL, PY1], fill=(255, a, 60), width=12)
    q = ease(min(1, p / 0.35))
    by = PY0 + 520
    ball(d, lerp(SL + 140, SL - 50, q), by, 20)
    if p > 0.3:
        text_c(d, (SL + 260, by - 90), "KOMPLETT drüber", 46, fill=YEL)
        check(d, SL + 260, by + 10, True, 36)
    if p > 0.5:
        player(d, SL + 200, by + 200, RED, "zuletzt dran")
        arrow(d, (SL + 180, by + 170), (SL + 30, by + 40), RED, 5, dash=True)
    if p > 0.65: badge(d, 540, 1450, "→ Einwurf für BLAU", BLUE, 64)

def sc_feet(d, p, t):
    sideline_view(d)
    stages = [("auf der Linie", False, 330, True), ("dahinter", False, 230, True), ("Fuß in der Luft", True, 330, False)]
    i = min(2, int(p * 3.2))
    txt, lift, x, ok = stages[i]
    thrower(d, x - 10, 1180 - 6 * 30 * 1.4 + 2, 0.4 + 0.3 * math.sin(t * 3), lift=lift, sc=1.4)
    check(d, 760, 900, ok, 60)
    badge(d, 700, 1050, txt, OKG if ok else RED, 52)
    text_c(d, (540, 1400), "Blick zum Feld", 52, fill=WHITE)
    text_c(d, (540, 1480), "beide Füße am BODEN", 60, fill=YEL)

def sc_hands(d, p, t):
    stages = [("2 Hände, über den Kopf", False, True), ("nur 1 Hand", True, False), ("vor der Brust geschubst", False, False)]
    i = min(2, int(p * 3.2))
    s, one, ok = stages[i]
    sideline_view(d)
    x, y = 310, 1180 - 6 * 30 * 1.4 + 2
    if i == 2:   # Ball vor der Brust
        r = 42
        d.ellipse([x - r, y - 2 * r, x + r, y], fill=SKIN, outline=BLACK, width=3)
        d.rounded_rectangle([x - 0.9 * r, y + 0.1 * r, x + 0.9 * r, y + 3.2 * r], 24, fill=BLUE, outline=WHITE, width=3)
        for k in (-1, 1): d.line([x - 0.4 * r * k, y + 3.2 * r, x - 0.9 * r * k, y + 6 * r], fill=BLACK, width=23)
        bx = x + 1.6 * r + 40 * abs(math.sin(t * 3))
        d.line([x, y + 1.2 * r, bx - 20, y + 1.2 * r], fill=BLUE, width=19)
        ball(d, bx, y + 1.2 * r, 26)
    else: thrower(d, x, y, 0.5 + 0.5 * math.sin(t * 3), onehand=one, sc=1.4)
    check(d, 760, 900, ok, 60)
    badge(d, 660, 1050, s, OKG if ok else RED, 46)
    text_c(d, (540, 1450), "geworfen wird, wo er raus ist", 50, fill=YEL)

def sc_foul(d, p, t):
    sideline_view(d)
    thrower(d, 320, 1180 - 6 * 30 * 1.4 + 2, 0.7, lift=True, sc=1.4)
    if p > 0.25: badge(d, 700, 860, "falsch!", RED, 70)
    if p > 0.45:
        arrow(d, (820, 1020), (560, 1020), RED, 10)
        text_c(d, (690, 1100), "Ball wechselt", 44, fill=WHITE)
    if p > 0.6:
        d.rounded_rectangle([110, 1380, 970, 1560], 30, fill=(18, 40, 28), outline=YEL, width=5)
        text_c(d, (540, 1430), "Einwurf für den GEGNER", 54, fill=YEL, stroke=0)
        text_c(d, (540, 1505), "kein Freistoß · keine Karte", 44, stroke=0, bold=False)

def sc_distance(d, p, t):
    pitch(d)
    tx, ty = SL + 10, PY0 + 450
    for s in (-1, 1): d.line([tx + s * 22, ty - 10, tx + s * 12, ty - 64], fill=BLUE, width=14)
    player(d, tx, ty, BLUE); ball(d, tx, ty - 74)
    R2 = 200
    d.arc([tx - R2, ty - R2, tx + R2, ty + R2], -90, 90, fill=YEL, width=6)
    arrow(d, (tx + 40, ty + 30), (tx + R2 - 6, ty + 30), YEL, 5)
    text_c(d, (tx + 120, ty + 80), "2 m", 50, fill=YEL)
    if p < 0.5: player(d, tx + 250, ty - 20, RED, "Gegner")
    else:
        w = 14 * math.sin(t * 12)
        player(d, tx + 120 + w, ty - 40, RED, None)
        for s in (-1, 1): d.line([tx + 120 + w, ty - 40, tx + 120 + w + s * 60, ty - 110], fill=RED, width=12)
        pcard(d, 820, 1000, YEL, h=230, tilt=8)
        badge(d, 540, 1450, "zu nah / stören = GELB", (20, 20, 20), 58)

def sc_nogoal(d, p, t):
    pitch(d)
    tx, ty = SL + 10, PY0 + 140
    for s in (-1, 1): d.line([tx + s * 22, ty - 10, tx + s * 12, ty - 64], fill=BLUE, width=14)
    player(d, tx, ty, BLUE)
    q = ease(min(1, p / 0.3))
    ball(d, *curve((tx + 10, ty - 74), (CX - 200, PY0 - 120), (CX, PY0 - 16), q))
    if p > 0.3:
        check(d, CX, PY0 + 140, False, 50)
        text_c(d, (CX, PY0 + 260), "kein Tor!", 64, fill=RED)
    if p > 0.45:
        card(d, (90, 900, 525, 1200), "Gegner-Tor", "→ Abstoß", YEL)
    if p > 0.7:
        card(d, (555, 900, 990, 1200), "Eigenes Tor", "→ Ecke für den Gegner", RED)

def sc_offside(d, p, t):
    pitch(d)
    tx, ty = SL + 10, PY0 + 620
    for s in (-1, 1): d.line([tx + s * 22, ty - 10, tx + s * 12, ty - 64], fill=BLUE, width=14)
    player(d, tx, ty, BLUE)
    dl = PY0 + 330
    for x in (CX - 220, CX - 60, CX + 100, CX + 260): player(d, x, dl, RED)
    dashed(d, dl, RED)
    st = (CX + 20, PY0 + 190)
    player(d, st[0], st[1], BLUE, "Stürmer")
    q = ease(min(1, max(0, (p - 0.2) / 0.3)))
    ball(d, *curve((tx + 10, ty - 74), (CX - 220, PY0 + 60), (st[0] - 20, st[1] + 30), q))
    if p > 0.5:
        flag(d, PX1 - 60, PY1 - 90, 0.3)
        badge(d, 540, 1450, "KEIN Abseits beim Einwurf", DGREEN, 56)

def sc_twice(d, p, t):
    pitch(d)
    tx, ty = SL + 10, PY0 + 460
    player(d, tx + 60 * ease(min(1, p / 0.4)), ty, BLUE, "Werfer")
    q = ease(min(1, p / 0.35))
    bx, by = lerp(tx + 10, tx + 80, q), ty - 70 + 70 * q
    ball(d, bx, by)
    if p > 0.3:
        text_c(d, (tx + 260, ty - 110), "selbst nochmal?", 44, fill=YEL)
        check(d, tx + 260, ty - 30, False, 40)
    if p > 0.5:
        ref_up(d, PX1 - 150, PY1 - 300, 1.0, 1.0)
        badge(d, 540, 1450, "INDIREKTER Freistoß", YEL, 64)

def sc_offpitch(d, p, t):
    text_c(d, (540, 560), "DER EINWURF-TRAINER", 74, fill=WHITE, stroke=10)
    if p < 0.5:
        thrower(d, 280, 830, 0.5 + 0.5 * math.sin(t * 2.5), sc=1.5)
        card(d, (480, 740, 990, 1080), "FC Liverpool · 2018", "Thomas Grønnemark: nur Einwürfe", YEL)
        badge(d, 540, 1300, "ein echter Job!", (20, 20, 20), 60)
    else:
        q = (t * 0.6) % 1
        d.rounded_rectangle([90, 700, 990, 1180], 30, fill=GREEN2, outline=WHITE, width=5)
        ball(d, *curve((150, 1100), (500, 600), (860, 980), q), 22)
        text_c(d, (540, 1250), "langer Einwurf = wie eine Flanke", 50, fill=YEL)
        if p > 0.75: badge(d, 540, 1400, "Standards entscheiden Spiele", RED, 54)

def sc_recap(d, p, t):
    items = [("Beide Füße am Boden, Blick zum Feld", OKG), ("2 Hände, von hinten über den Kopf", OKG),
             ("Gegner: 2 Meter Abstand", YEL), ("Kein direktes Tor, kein Abseits", WHITE), ("Falsch geworfen = Ball Gegner", RED)]
    n = 1 + int(p * 6)
    for i, (s, c) in enumerate(items[:min(5, n)]):
        y = 600 + i * 150
        d.rounded_rectangle([90, y, 990, y + 120], 26, fill=(18, 40, 28), outline=c, width=4)
        text_c(d, (150, y + 60), str(i + 1), 60, fill=c, stroke=0)
        d.text((200, y + 60), s, font=font(37), fill=WHITE, anchor="lm")

def sc_outro(d, p, t):
    text_c(d, (540, 620), "NÄCHSTES MAL:", 76)
    s = 1 + 0.06 * math.sin(t * 5)
    text_c(d, (540, 770), "ABSTOSS & ECKE", int(104 * s), fill=YEL, stroke=12)
    badge(d, 540, 1000, "+ Folgen", RED, 80)
    text_c(d, (540, 1200), "Salto-Einwurf schon", 54)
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
    text_c(d, (540, 110), "FUSSBALL ERKLÄRT · Folge 9", 40, fill=WHITE, stroke=0)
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
    text_c(d, (540, 190), "DAS MACHEN", 104, fill=WHITE, stroke=14)
    text_c(d, (540, 330), "VIELE FALSCH!", 104, fill=RED, stroke=14)
    sideline_view(d, y=1390, line_x=420)
    thrower(d, 430, 1390 - 6 * 30 * 2.6 + 4, 0.15, lift=True, sc=2.6)
    # Kreis um den Fuß in der Luft
    d.ellipse([440, 1170, 680, 1400], outline=YEL, width=12)
    text_c(d, (830, 1120), "Fuß in", 64, fill=YEL); text_c(d, (830, 1195), "der Luft?", 64, fill=YEL)
    check(d, 830, 1290, False, 50)
    d.rounded_rectangle([90, 1580, 990, 1740], 40, fill=RED, outline=WHITE, width=8)
    text_c(d, (540, 1660), "Der EINWURF erklärt", 72, stroke=0)
    text_c(d, (540, 1820), "FUSSBALL ERKLÄRT · Folge 9", 46, fill=WHITE, stroke=6)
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
