"""Rendert das TikTok-Video (1080x1920) für Folge 07 – Freistoß direkt vs. indirekt.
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

def sc_hook(d, p, t):
    pitch(d)
    fk = (CX - 60, PY0 + 560)
    wall(d, 4, PY0 + 330, CX - 150, BLUE)
    player(d, CX + 30, PY0 + 6, YEL, "TW", r=28)
    q = ease(min(1, max(0, (p - 0.1) / 0.25)))
    player(d, fk[0] - 30, fk[1] + 70, RED, "Schütze")
    bx, by = curve(fk, (CX + 300, PY0 + 260), (CX + 70, PY0 - 14), q)
    ball(d, bx, by)
    if q > 0: spray_line(d, CX - 180, CX + 90, PY0 + 380, 1.0, 0.85)
    if 0.35 < p < 0.6: badge(d, 540, 1450, "TOOOR!", DGREEN, 100)
    if p >= 0.6:
        ref_up(d, PX1 - 150, PY1 - 280, 1.1, 1.0)
        badge(d, 540, 1450, "ABSTOSS?!", RED, 96)

def sc_intro(d, p, t):
    s = 1 + 0.05 * math.sin(t * 5)
    text_c(d, (540, 620), "FREISTOSS", int(130 * s), fill=WHITE, stroke=12)
    card(d, (90, 760, 525, 1110), "DIREKT", "sofort aufs Tor", OKG)
    if p > 0.45: card(d, (555, 760, 990, 1110), "INDIREKT", "zweiter Spieler muss ran", YEL)
    if p > 0.7: text_c(d, (540, 1180), "vs.", 70, fill=WHITE)
    if p > 0.8: badge(d, 540, 1350, "der feine Unterschied", (20, 20, 20), 54)

def sc_direct(d, p, t):
    pitch(d)
    fk = (CX + 40, PY0 + 520)
    wall(d, 4, PY0 + 320, CX - 130, BLUE)
    player(d, CX - 20, PY0 + 6, YEL, "TW", r=28)
    player(d, fk[0] + 40, fk[1] + 70, RED)
    q = ease(min(1, max(0, (p - 0.15) / 0.3)))
    bx, by = curve(fk, (CX - 330, PY0 + 240), (CX - 60, PY0 - 14), q)
    ball(d, bx, by)
    arrow(d, (fk[0], fk[1]), (CX - 60, PY0 + 10), OKG, 6, dash=True)
    if p > 0.5:
        badge(d, 540, 1450, "direkt rein = TOR", DGREEN, 72)

def sc_fouls(d, p, t):
    items = [("Treten / Beinstellen", "foot"), ("Rempeln / Stoßen", "foot"), ("Halten / Anspringen", "foot"),
             ("Strafbares Handspiel", "hand"), ("Anspucken / Beißen", "foot")]
    n = 1 + int(p * 6)
    for i, (s, k) in enumerate(items[:min(5, n)]):
        y = 540 + i * 160
        d.rounded_rectangle([90, y, 990, y + 130], 26, fill=(18, 40, 28), outline=OKG, width=5)
        foul_icon(d, 200, y + 75, k, t + i)
        d.text((310, y + 65), s, font=font(48), fill=WHITE, anchor="lm")
    if p > 0.85: badge(d, 540, 1380, "→ DIREKTER Freistoß", DGREEN, 56)

def sc_penalty(d, p, t):
    pitch(d)
    box = (CX - 260, PY0, CX + 260, PY0 + 210)
    if p > 0.3:
        a = int(110 + 80 * math.sin(t * 6))
        d.rectangle([box[0] + 6, box[1] + 6, box[2] - 6, box[3] - 6], outline=(255, a, a), width=10)
    player(d, CX + 80, PY0 + 150, BLUE, "Verteidiger")
    player(d, CX + 10, PY0 + 140, RED)
    d.line([CX + 50, PY0 + 150, CX + 25, PY0 + 145], fill=WHITE, width=8)
    if p > 0.5:
        d.ellipse([CX - 8, PY0 + 270, CX + 8, PY0 + 286], fill=WHITE)
        text_c(d, (CX, PY0 + 320), "11 m", 40)
        badge(d, 540, 1450, "ELFMETER!", RED, 100)

def sc_indirect(d, p, t):
    pitch(d)
    fk = (CX - 40, PY0 + 330)
    wall(d, 5, PY0 + 160, CX - 160, BLUE)
    player(d, CX, PY0 + 6, YEL, "TW", r=28)
    a, b = (fk[0] - 40, fk[1] + 60), (CX + 170, PY0 + 360)
    player(d, a[0], a[1], RED, "1"); player(d, b[0], b[1], RED, "2")
    q1 = ease(min(1, p / 0.3)); q2 = ease(min(1, max(0, (p - 0.35) / 0.3)))
    if q2 == 0: bx, by = lerp(fk[0], b[0] - 30, q1), lerp(fk[1], b[1], q1)
    else: bx, by = curve((b[0] - 30, b[1]), (CX + 260, PY0 + 120), (CX + 60, PY0 - 14), q2)
    ball(d, bx, by)
    if p > 0.2: text_c(d, (a[0] - 60, a[1] + 110), "Berührung 1", 34, fill=YEL, stroke=4)
    if p > 0.4: text_c(d, (b[0] + 40, b[1] + 110), "Berührung 2", 34, fill=YEL, stroke=4)
    if p > 0.7: badge(d, 540, 1450, "erst dann zählt's", DGREEN, 72)

def sc_arm(d, p, t):
    k = ease(min(1, p / 0.25))
    ref_up(d, 330, 980, 1.9, k)
    if p > 0.25: text_c(d, (330, 600), "INDIREKT", 60, fill=YEL)
    ref_up(d, 790, 980, 1.5, 1.0, side=True)
    text_c(d, (760, 770), "direkt", 50, fill=OKG)
    if p > 0.55:
        badge(d, 540, 1410, "Arm bleibt oben, bis", (20, 20, 20), 48)
        text_c(d, (540, 1520), "ein 2. Spieler dran war", 50, fill=YEL)

def sc_reasons(d, p, t):
    items = [("Abseits", YEL), ("Gefährliches Spiel", YEL), ("Blocken ohne Kontakt", YEL), ("Torwart nimmt Rückpass auf", YEL)]
    n = 1 + int(p * 5)
    for i, (s, c) in enumerate(items[:min(4, n)]):
        y = 560 + i * 170
        d.rounded_rectangle([90, y, 990, y + 140], 26, fill=(18, 40, 28), outline=c, width=5)
        ref_up(d, 170, y + 62, 0.5, 1.0)
        d.text((250, y + 70), s, font=font(44), fill=WHITE, anchor="lm")
    if p > 0.85: badge(d, 540, 1330, "die „leisen“ Vergehen", (20, 20, 20), 52)

def sc_wrong(d, p, t):
    pitch(d)
    fk = (CX - 60, PY0 + 560)
    wall(d, 4, PY0 + 330, CX - 150, BLUE)
    player(d, CX + 30, PY0 + 6, YEL, "TW", r=28)
    player(d, fk[0] - 30, fk[1] + 70, RED)
    q = ease(min(1, p / 0.3))
    bx, by = curve(fk, (CX + 300, PY0 + 260), (CX + 70, PY0 - 14), q)
    ball(d, bx, by)
    ref_up(d, PX0 + 120, PY1 - 250, 0.9, 1.0)
    if p > 0.35:
        check(d, CX + 70, PY0 + 120, False, 60)
        text_c(d, (CX + 230, PY0 + 120), "zählt NICHT", 50, fill=RED)
    if p > 0.55: badge(d, 540, 1450, "→ ABSTOSS für den Gegner", RED, 58)

def sc_box(d, p, t):
    pitch(d)
    n = int(min(9, 1 + p * 14))
    xs = [CX - 76 + i * 19 for i in range(9)]
    for i in range(n): player(d, xs[i], PY0 + 6, BLUE, r=17)
    player(d, CX - 30, PY0 + 110, RED); ball(d, CX + 5, PY0 + 110)
    player(d, CX + 70, PY0 + 150, RED)
    ref_up(d, PX1 - 140, PY0 + 300, 0.9, 1.0)
    if p > 0.3: text_c(d, (CX, PY0 + 380), "alle auf die Torlinie!", 54, fill=YEL)
    if p > 0.65: badge(d, 540, 1450, "sieht verrückt aus – erlaubt", (20, 20, 20), 50)

def sc_offpitch(d, p, t):
    pitch(d)
    fk = (CX + 10, PY0 + 600)
    ball(d, fk[0], fk[1])
    k = ease(min(1, p / 0.35))
    spray_line(d, CX - 220, CX + 220, PY0 + 330, k, 1.0)
    d.line([fk[0], fk[1] - 20, fk[0], PY0 + 345], fill=YEL, width=4)
    text_c(d, (fk[0] + 130, PY0 + 470), "9,15 m", 56, fill=YEL)
    # Spraydose
    sx = lerp(CX - 220, CX + 220, k)
    d.rounded_rectangle([sx - 22, PY0 + 210, sx + 22, PY0 + 310], 10, fill=WHITE, outline=BLACK, width=3)
    d.rectangle([sx - 10, PY0 + 195, sx + 10, PY0 + 210], fill=RED)
    if p > 0.45:
        wall(d, 4, PY0 + 300, CX - 95, BLUE, r=24)
    if p > 0.6:
        d.rounded_rectangle([140, 1370, 520, 1530], 26, fill=(18, 40, 28), outline=YEL, width=5)
        text_c(d, (330, 1420), "WM 2014", 52, fill=YEL, stroke=0); text_c(d, (330, 1490), "erstmals", 38, stroke=0, bold=False)
        d.rounded_rectangle([560, 1370, 940, 1530], 26, fill=(18, 40, 28), outline=WHITE, width=5)
        text_c(d, (750, 1420), "verschwindet", 44, stroke=0); text_c(d, (750, 1490), "nach Minuten", 38, stroke=0, bold=False)

def sc_recap(d, p, t):
    items = [("Direkt = sofort aufs Tor", OKG), ("Indirekt = 2. Spieler muss ran", YEL),
             ("Arm oben = indirekt", WHITE), ("Indirekt direkt rein = Abstoß", BLUE), ("Foul im eigenen 16er = Elfer", RED)]
    n = 1 + int(p * 6)
    for i, (s, c) in enumerate(items[:min(5, n)]):
        y = 600 + i * 150
        d.rounded_rectangle([90, y, 990, y + 120], 26, fill=(18, 40, 28), outline=c, width=4)
        text_c(d, (160, y + 60), str(i + 1), 60, fill=c, stroke=0)
        d.text((220, y + 60), s, font=font(40), fill=WHITE, anchor="lm")

def sc_outro(d, p, t):
    text_c(d, (540, 620), "NÄCHSTES MAL:", 76)
    s = 1 + 0.06 * math.sin(t * 5)
    text_c(d, (540, 770), "RÜCKPASS", int(120 * s), fill=YEL, stroke=12)
    text_c(d, (540, 880), "wann der Torwart nicht darf", 56)
    badge(d, 540, 1060, "+ Folgen", RED, 80)
    text_c(d, (540, 1250), "Bester Freistoß aller Zeiten?", 54)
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
    text_c(d, (540, 110), "FUSSBALL ERKLÄRT · Folge 7", 40, fill=WHITE, stroke=0)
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
        d.polygon([(540, 1050), (540 + 1400 * math.cos(a), 1050 + 1400 * math.sin(a)),
                   (540 + 1400 * math.cos(a + 0.17), 1050 + 1400 * math.sin(a + 0.17))], fill=(16, 70, 42))
    text_c(d, (540, 190), "TRAUMTOR …", 130, fill=WHITE, stroke=14)
    text_c(d, (540, 350), "UND ES ZÄHLT NICHT?!", 76, fill=RED, stroke=12)
    # Mini-Szene: Mauer, Flugkurve, Schiri mit Arm oben
    for i in range(4): player(d, 300 + i * 90, 820, BLUE, r=40)
    pts = [curve((330, 1250), (1000, 800), (560, 520), q / 30) for q in range(31)]
    for a, b in zip(pts[::2], pts[1::2]): d.line([a, b], fill=YEL, width=10)
    d.rectangle([400, 450, 720, 530], fill=(235, 235, 235), outline=WHITE, width=8)
    for x in range(410, 720, 22): d.line([x, 455, x, 525], fill=(170, 170, 170), width=3)
    for y in (475, 500): d.line([405, y, 715, y], fill=(170, 170, 170), width=3)
    ball(d, 560, 500, 30)
    ball(d, 330, 1260, 30)
    ref_up(d, 860, 1150, 2.0, 1.0)
    text_c(d, (860, 840), "!", 120, fill=YEL, stroke=10)
    d.rounded_rectangle([90, 1420, 990, 1640], 40, fill=RED, outline=WHITE, width=8)
    text_c(d, (540, 1490), "Freistoß: direkt", 70, stroke=0); text_c(d, (540, 1580), "oder indirekt?", 70, stroke=0)
    text_c(d, (540, 1760), "FUSSBALL ERKLÄRT · Folge 7", 46, fill=WHITE, stroke=6)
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
