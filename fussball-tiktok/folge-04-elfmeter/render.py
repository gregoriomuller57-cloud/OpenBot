"""Rendert das TikTok-Video (1080x1920) für Folge 04 – Der Elfmeter.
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


# ---------- Elfmeter-Helfer ----------
CX = (PX0 + PX1) / 2
SPOT = (CX, PY0 + 150)      # Elfmeterpunkt im Feldausschnitt

def box_pitch(d, hi_arc=False, hi_box=False):
    pitch(d)
    d.ellipse([SPOT[0] - 9, SPOT[1] - 9, SPOT[0] + 9, SPOT[1] + 9], fill=WHITE)
    if hi_box: d.rectangle([CX - 260, PY0, CX + 260, PY0 + 210], outline=YEL, width=9)
    if hi_arc: d.arc([CX - 90, PY0 + 140, CX + 90, PY0 + 280], 20, 160, fill=YEL, width=10)

def keeper(d, x, y=PY0 + 6, lab="TW"): player(d, x, y, YEL, lab, r=28)

def sc_hook(d, p, t):
    box_pitch(d)
    keeper(d, CX + 60 * math.sin(t * 3))
    player(d, CX, SPOT[1] + 110 - 60 * ease(min(1, p / 0.3)), RED, "Schütze")
    if p < 0.35: ball(d, *SPOT)
    else:
        bp = ease((p - 0.35) / 0.15); ball(d, lerp(SPOT[0], CX - 60, bp), lerp(SPOT[1], PY0 - 12, bp))
    if p > 0.25: text_c(d, (CX + 230, SPOT[1] + 60), "rutscht weg!", 42, fill=YEL, stroke=5)
    if 0.5 < p < 0.7: badge(d, 540, 1100, "TOOOR!", (20, 140, 60), 100)
    if p >= 0.7:
        badge(d, 540, 1100, "KEIN TOR?!", RED, 100)
        text_c(d, (540, 1290), "VAR prüft …", 58, fill=WHITE)

def sc_intro(d, p, t):
    s = 1 + 0.05 * math.sin(t * 5)
    ball(d, 540, 720, r=int(120 * s))
    text_c(d, (540, 960), "DER ELFMETER", int(120 * s), fill=YEL, stroke=12)
    text_c(d, (540, 1080), "wer darf was?", 64)
    badge(d, 540, 1250, "Regel 14 · einfach erklärt", (20, 90, 50), 50)

def sc_spot(d, p, t):
    box_pitch(d)
    keeper(d, CX)
    y = lerp(PY0, SPOT[1], ease(p / 0.4)) if p > 0.05 else PY0
    d.line([CX + 320, PY0, CX + 320, y], fill=YEL, width=8)
    if p > 0.4: text_c(d, (CX + 320, (PY0 + SPOT[1]) / 2 + 20), "11 m", 56, fill=YEL, stroke=6)
    ball(d, *SPOT)
    if p > 0.55:
        player(d, CX - 80, SPOT[1] + 150, RED, "Schütze")
        d.polygon([(CX - 80, SPOT[1] + 60), (CX - 100, SPOT[1] + 25), (CX - 60, SPOT[1] + 25)], fill=YEL)
        text_c(d, (540, 1430), "Schütze muss klar erkennbar sein", 48, fill=WHITE)

def sc_keeper(d, p, t):
    # Nahaufnahme Torlinie mit Füßen
    d.rectangle([90, 1050, 990, 1120], fill=GREEN2)
    d.rectangle([90, 760, 990, 1060], fill=GREEN1)
    d.rectangle([150, 560, 930, 1060], outline=WHITE, width=12)
    for x in range(170, 930, 40): d.line([x, 570, x, 1050], fill=(150, 150, 150), width=2)
    d.line([90, 1060, 990, 1060], fill=WHITE, width=16)
    text_c(d, (200, 1100), "Torlinie", 36, stroke=0)
    ok = p < 0.55
    lx = 540 + (80 * math.sin(t * 4) if p < 0.3 else 0)
    big_human(d, lx, 640, 0.65, arms="wide")
    fy = 1060 if ok else 1170
    if not ok:  # einen Schritt nach vorn
        d.rectangle([lx - 60, fy - 40, lx + 60, fy], fill=(20, 20, 20))
        badge(d, 540, 1400, "zu früh vor der Linie", RED, 52); check(d, 870, 900, False)
    else:
        d.rectangle([lx - 60, 1050, lx + 60, 1080], fill=(20, 20, 20))
        badge(d, 540, 1400, "1 Fuß auf / über der Linie", (20, 120, 60), 52); check(d, 870, 900, True)

def sc_others(d, p, t):
    box_pitch(d, hi_arc=p > 0.55, hi_box=p > 0.15)
    keeper(d, CX)
    ball(d, *SPOT)
    player(d, CX, SPOT[1] + 95, RED)
    pos = [(200, 420), (300, 470), (420, 520), (660, 520), (780, 470), (880, 420)]
    for k, (x, yo) in enumerate(pos):
        y = PY0 + lerp(150, yo, ease(p / 0.4))
        player(d, x, y, RED if k % 2 else BLUE, r=26)
    if p > 0.3: text_c(d, (540, 1180), "außerhalb + hinter dem Punkt", 50, fill=WHITE)
    if p > 0.55: badge(d, 540, 1300, "Halbkreis = 9,15 m", (150, 110, 0), 58)

def sc_feint(d, p, t):
    half = p < 0.5
    box_pitch(d)
    keeper(d, CX + (0 if half else 70 * math.sin(t * 8)))
    ball(d, *SPOT)
    if half:
        y = lerp(SPOT[1] + 420, SPOT[1] + 120, ease(p / 0.5)); stop = int(t * 3) % 2
        player(d, CX - 40, y + (20 if stop else 0), RED, "Anlauf")
        badge(d, 540, 1200, "Stocken im Anlauf", (20, 120, 60), 56); check(d, 880, 1200, True)
    else:
        player(d, CX - 40, SPOT[1] + 70, RED, "steht am Ball")
        text_c(d, (CX - 230, SPOT[1] + 40), "Täuschung!", 44, fill=YEL, stroke=5)
        badge(d, 540, 1200, "Antäuschen am Ball", RED, 56); check(d, 880, 1200, False)
        if p > 0.7: pcard(d, 300, 1420, YEL, h=170); text_c(d, (640, 1420), "+ indirekter Freistoß", 44, fill=WHITE)

def sc_double(d, p, t):
    # Zwei Füße am Ball (Zeitlupe)
    ball(d, 540, 900, r=90)
    a = ease(min(1, p / 0.3)); b = ease(max(0, (p - 0.3) / 0.3))
    d.rounded_rectangle([lerp(120, 330, a), 950, lerp(360, 470, a), 1030], 30, fill=(20, 20, 20))
    x2 = lerp(960, 610, b); d.rounded_rectangle([x2, 940, x2 + 230, 1020], 30, fill=(60, 60, 60))
    text_c(d, (540, 650), "ZEITLUPE", 60, fill=RED)
    if p > 0.3: text_c(d, (330, 1110), "Schussfuß", 40, stroke=4)
    if p > 0.6: text_c(d, (760, 1110), "Standbein", 40, fill=YEL, stroke=4)
    if p > 0.65: badge(d, 540, 1300, "2 Berührungen = KEIN TOR", RED, 56)

def sc_newrule(d, p, t):
    text_c(d, (540, 600), "SEIT SOMMER 2025", 72, fill=YEL)
    card(d, (110, 700, 970, 1000), "aus Versehen 2× berührt", "Ball geht rein → Elfmeter wird WIEDERHOLT", OKG)
    if p > 0.4: card(d, (110, 1060, 970, 1360), "absichtlich 2× gespielt", "weiterhin Freistoß für den Gegner", RED)

def sc_encroach(d, p, t):
    rows = [("Angreifer zu früh", "Tor → Wiederholung", "kein Tor → Freistoß Abwehr", RED),
            ("Verteidiger zu früh", "Tor → zählt", "kein Tor → Wiederholung", BLUE)]
    n = 1 + int(p * 2.5)
    for i, (a, b, c, col) in enumerate(rows[:min(2, n)]):
        y = 560 + i * 430
        d.rounded_rectangle([90, y, 990, y + 380], 30, fill=(18, 40, 28), outline=col, width=6)
        player(d, 170, y + 70, col, r=28)
        d.text((230, y + 70), a, font=font(54), fill=WHITE, anchor="lm")
        text_c(d, (540, y + 190), b, 50, fill=OKG, stroke=0)
        text_c(d, (540, y + 290), c, 50, fill=YEL, stroke=0)

def sc_rebound(d, p, t):
    first = p < 0.5
    box_pitch(d)
    keeper(d, CX - 70 if first else CX)
    q = (p if first else p - 0.5) / 0.5
    if first:
        bx = lerp(SPOT[0], CX - 80, ease(min(1, q / 0.4))); by = lerp(SPOT[1], PY0 + 10, ease(min(1, q / 0.4)))
        if q > 0.4: k = ease((q - 0.4) / 0.4); bx, by = lerp(CX - 80, CX + 40, k), lerp(PY0 + 10, SPOT[1] + 40, k)
        ball(d, bx, by); player(d, CX + 70, SPOT[1] + 100 - 40 * ease(q), RED, "Nachschuss")
        badge(d, 540, 1200, "vom Torwart: frei!", (20, 120, 60), 60); check(d, 900, 1200, True)
    else:
        bx = lerp(SPOT[0], CX + 85, ease(min(1, q / 0.4))); by = lerp(SPOT[1], PY0 - 10, ease(min(1, q / 0.4)))
        if q > 0.4: k = ease((q - 0.4) / 0.4); bx, by = lerp(CX + 85, CX + 20, k), lerp(PY0 - 10, SPOT[1] + 50, k)
        ball(d, bx, by); player(d, CX, SPOT[1] + 100, RED, "Schütze")
        text_c(d, (CX + 230, PY0 + 40), "Pfosten!", 46, fill=YEL, stroke=5)
        badge(d, 540, 1200, "vom Pfosten zum Schützen", RED, 54); check(d, 540, 1340, False)

def sc_offpitch(d, p, t):
    text_c(d, (540, 560), "~ 3 von 4 Elfern sitzen", 60, fill=WHITE)
    for i in range(4):
        ball(d, 270 + i * 180, 690, r=50)
        if i == 3: check(d, 270 + i * 180, 690, False, 40)
    if p > 0.35:
        # Lupfer-Kurve in die Mitte
        d.rectangle([290, 900, 790, 1140], outline=WHITE, width=10)
        keeper(d, 420 if p > 0.5 else 540, 1110)
        k = ease(min(1, (p - 0.35) / 0.35)); bx = 540; by = lerp(1420, 1000, k) - 180 * math.sin(math.pi * k)
        ball(d, bx, by, r=36)
        text_c(d, (540, 1480), "PANENKA · EM-Finale 1976", 52, fill=YEL)

def sc_recap(d, p, t):
    text_c(d, (540, 500), "MERKE DIR", 80, fill=YEL)
    items = [("11 Meter, Schütze bekannt", WHITE), ("TW: 1 Fuß auf der Linie", YEL), ("Rest: raus + 9,15 m", BLUE),
             ("1 Berührung, kein Stopp-Trick", RED), ("Abpraller vom TW ist frei", OKG)]
    n = 1 + int(p * 6)
    for i, (s, c) in enumerate(items[:min(5, n)]):
        y = 600 + i * 150
        d.rounded_rectangle([110, y, 970, y + 120], 26, fill=(18, 40, 28), outline=c, width=4)
        text_c(d, (180, y + 60), str(i + 1), 60, fill=c, stroke=0)
        d.text((250, y + 60), s, font=font(42), fill=WHITE, anchor="lm")

def sc_outro(d, p, t):
    text_c(d, (540, 620), "MORGEN:", 80)
    s = 1 + 0.06 * math.sin(t * 5)
    text_c(d, (540, 790), "DER VORTEIL", int(120 * s), fill=YEL, stroke=12)
    badge(d, 540, 1040, "+ Folgen", RED, 80)
    text_c(d, (540, 1250), "Links, rechts oder Panenka?", 54)
    text_c(d, (540, 1330), "→ Kommentare", 56, fill=YEL)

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
    sc, cap, txt = SEGMENTS[i_seg]
    im = BG.copy(); d = ImageDraw.Draw(im)
    # Kopfzeile
    d.rounded_rectangle([60, 70, 1020, 150], 40, fill=(0, 0, 0))
    text_c(d, (540, 110), "FUSSBALL ERKLÄRT · Folge 4", 40, fill=WHITE, stroke=0)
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
        d.polygon([(540, 980), (540 + 1400 * math.cos(a), 980 + 1400 * math.sin(a)),
                   (540 + 1400 * math.cos(a + 0.17), 980 + 1400 * math.sin(a + 0.17))], fill=(16, 70, 42))
    text_c(d, (540, 220), "TOR", 170, fill=YEL, stroke=14)
    text_c(d, (540, 390), "ZÄHLT NICHT?!", 120, fill=RED, stroke=14)
    # großes Tor mit Torwart und Ball
    d.rectangle([140, 640, 940, 1120], outline=WHITE, width=16)
    for x in range(160, 940, 44): d.line([x, 650, x, 1110], fill=(120, 140, 125), width=3)
    for y in range(660, 1110, 44): d.line([150, y, 930, y], fill=(120, 140, 125), width=3)
    d.line([60, 1120, 1020, 1120], fill=WHITE, width=14)
    big_human(d, 380, 760, 0.55, arms="wide")
    ball(d, 760, 900, r=70)
    for k in range(3): d.arc([520 - k * 40, 1050 - k * 30, 980 + k * 40, 1450 + k * 30], 220, 300, fill=YEL, width=8)
    badge(d, 540, 1290, "2× berührt = kein Tor?", (20, 20, 20), 60)
    d.rounded_rectangle([90, 1420, 990, 1640], 40, fill=RED, outline=WHITE, width=8)
    text_c(d, (540, 1490), "Alle Elfmeter-Regeln", 66, stroke=0); text_c(d, (540, 1580), "in 3 Minuten erklärt", 66, stroke=0)
    text_c(d, (540, 1760), "FUSSBALL ERKLÄRT · Folge 4", 46, fill=WHITE, stroke=6)
    im.save(path)

if __name__ == "__main__":
    S, out = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3: thumbnail(sys.argv[3])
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
