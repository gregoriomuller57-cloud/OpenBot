import json, math, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from script import SCENES, TITLE

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
def F(size, w="Black"): return ImageFont.truetype(FD + f"InterDisplay-{w}.otf", size)
YEL, RED, BLUE, GRN, WHITE = (255, 214, 0), (235, 52, 64), (40, 120, 255), (46, 204, 113), (255, 255, 255)

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x):  # overshoot pop 0..1
    x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2 if x < 1 else 1

# ---------- background ----------
def make_bg():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for i in range(0, H, 160):
        c = (18, 92, 48) if (i // 160) % 2 == 0 else (22, 104, 55)
        d.rectangle([0, i, W, i + 160], fill=c)
    vign = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vign)
    vd.ellipse([-300, -200, W + 300, H + 200], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(220))
    dark = Image.new("RGB", (W, H), (5, 30, 15))
    return Image.composite(bg, dark, vign)
BG = make_bg()

PX0, PY0, PX1, PY1 = 90, 330, 990, 1230  # pitch box (goal at top)
def pitch(d, alpha_lines=(255, 255, 255)):
    d.rounded_rectangle([PX0, PY0, PX1, PY1], 24, fill=(14, 70, 38), outline=alpha_lines, width=5)
    # penalty box, goal box, goal, arc
    d.rectangle([PX0 + 180, PY0, PX1 - 180, PY0 + 250], outline=WHITE, width=5)
    d.rectangle([PX0 + 330, PY0, PX1 - 330, PY0 + 90], outline=WHITE, width=5)
    d.rectangle([PX0 + 390, PY0 - 30, PX1 - 390, PY0], fill=WHITE)
    d.arc([PX0 + 350, PY0 + 170, PX1 - 350, PY0 + 330], 20, 160, fill=WHITE, width=5)
    d.line([PX0, PY1 - 60, PX1, PY1 - 60], fill=WHITE, width=5)  # halfway
    d.arc([W // 2 - 150, PY1 - 210, W // 2 + 150, PY1 + 90], 180, 360, fill=WHITE, width=5)

def player(d, x, y, col, num="", r=36, ring=None):
    if ring: d.ellipse([x - r - 14, y - r - 14, x + r + 14, y + r + 14], outline=ring, width=7)
    d.ellipse([x - r + 4, y - r + 8, x + r + 4, y + r + 8], fill=(0, 0, 0))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=WHITE, width=4)
    if num: d.text((x, y), num, font=F(34), fill=WHITE, anchor="mm")

def ball(d, x, y, r=16):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=(0, 0, 0), width=3)
    d.regular_polygon((x, y, r * 0.45), 5, fill=(0, 0, 0))

def dashed(d, y, col, prog=1.0, width=7):
    x = PX0; end = PX0 + (PX1 - PX0) * prog
    while x < end:
        d.line([x, y, min(x + 36, end), y], fill=col, width=width); x += 60

def label(d, xy, text, size=44, fill=WHITE, bg=(0, 0, 0), anchor="mm", pad=18, scale=1.0):
    if scale <= 0.02: return
    f = F(int(size * scale))
    bb = d.textbbox(xy, text, font=f, anchor=anchor)
    d.rounded_rectangle([bb[0] - pad, bb[1] - pad * 0.7, bb[2] + pad, bb[3] + pad * 0.7], 16, fill=bg)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)

def big(d, xy, text, size, fill=WHITE, stroke=10, scale=1.0, sc=(0, 0, 0)):
    if scale <= 0.02: return
    d.text(xy, text, font=F(int(size * scale)), fill=fill, anchor="mm", stroke_width=int(stroke * scale), stroke_fill=sc)

def check(d, x, y, s=40, col=GRN):
    d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    d.line([x - s * .45, y, x - s * .1, y + s * .35, x + s * .5, y - s * .35], fill=WHITE, width=int(s * .22), joint="curve")
def cross(d, x, y, s=40, col=RED):
    d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    k = s * .4
    d.line([x - k, y - k, x + k, y + k], fill=WHITE, width=int(s * .22)); d.line([x - k, y + k, x + k, y - k], fill=WHITE, width=int(s * .22))

def flag(d, x, y, s=1.0, wave=0.0):
    d.line([x, y, x, y + 260 * s], fill=(230, 230, 230), width=int(12 * s))
    w, h = 200 * s, 140 * s
    cells = 4
    for i in range(cells):
        for j in range(3):
            c = RED if (i + j) % 2 == 0 else YEL
            ox = x + i * w / cells; oy = y + j * h / 3 + math.sin(i * 1.2 + wave) * 10 * s
            d.polygon([(ox, oy), (ox + w / cells, oy + math.sin((i + 1) * 1.2 + wave) * 10 * s - math.sin(i * 1.2 + wave) * 10 * s),
                       (ox + w / cells, oy + h / 3 + math.sin((i + 1) * 1.2 + wave) * 10 * s - math.sin(i * 1.2 + wave) * 10 * s), (ox, oy + h / 3)], fill=c)

def lerp(a, b, x): return a + (b - a) * x

# ---------- scenes: (d, img, t seconds, T scene length) ----------
def sc_hook(d, img, t, T):
    if t < 5.2:
        s = pop(t / 0.5)
        shake = math.sin(t * 40) * 6 if t < 1.5 else 0
        big(d, (W // 2 + shake, 700), "TOOOR!", 210, YEL, 14, s)
        for i in range(40):  # confetti
            a = i * 2.39996; r = 60 + (t * 380 + i * 23) % 700
            x = W // 2 + math.cos(a) * r; y = 700 + math.sin(a) * r * 0.9 + t * 60
            c = [YEL, RED, BLUE, WHITE, GRN][i % 5]
            d.rectangle([x, y, x + 18, y + 10], fill=c)
        big(d, (W // 2, 930), "90+3'", 90, WHITE, 8, ease((t - .3) / .4))
    else:
        tt = t - 5.2
        flag(d, 330, 420, 1.3, t * 4)
        sh = math.sin(tt * 35) * 10 * max(0, 1 - tt)
        big(d, (W // 2 + sh, 900), "ABSEITS?!", 150, RED, 12, pop(tt / 0.5))
        if tt > 3.5: label(d, (W // 2, 1110), "In 2 Minuten erklärt", 56, YEL, (0, 0, 0), scale=pop((tt - 3.5) / .5))

GK = (540, 400); DEF1 = (380, 640); DEF2 = (720, 720); PASSER = (300, 1050)
def sc_basic(d, img, t, T):
    pitch(d)
    player(d, *GK, (30, 30, 30), "1", ring=YEL if t > 12 else None)
    player(d, *DEF1, BLUE, "4", ring=YEL if 7 < t < 12.5 or t > 13 else None)
    player(d, *DEF2, BLUE, "5")
    ax, ay = 640, 560
    dashed(d, DEF1[1], YEL, ease((t - 2) / 1.5))
    player(d, *PASSER, RED, "8"); ball(d, PASSER[0] + 40, PASSER[1] - 30)
    player(d, ax, ay, RED, "9", ring=RED if (t > 4 and int(t * 3) % 2 == 0) else None)
    if t > 1: label(d, (W // 2, 1300), "Näher am Tor als Ball + vorletzter Gegner", 40, WHITE, (0, 0, 0), scale=ease((t - 1) / .4))
    if t > 4: label(d, (ax, ay - 80), "ABSEITS-POSITION", 38, WHITE, RED, scale=pop((t - 4) / .4))
    if t > 7: label(d, (DEF1[0] - 50, DEF1[1] + 80), "vorletzter", 38, (0, 0, 0), YEL, scale=pop((t - 7) / .4))
    if t > 11.5: label(d, (GK[0] + 240, GK[1]), "letzter = Torwart", 38, (0, 0, 0), YEL, scale=pop((t - 11.5) / .4))
    label(d, (W // 2, 280), "Abseitslinie", 40, (0, 0, 0), YEL, scale=ease((t - 2) / .5))

def sc_moment(d, img, t, T):
    pitch(d)
    half = T * 0.42
    player(d, *GK, (30, 30, 30), "1"); player(d, *DEF1, BLUE, "4"); player(d, *DEF2, BLUE, "5")
    dashed(d, DEF1[1], YEL)
    label(d, (W // 2, 280), "Zählt: der Moment des PASSES", 42, (0, 0, 0), YEL)
    pass_t = 2.5
    if t >= half:  # case 1 (second): behind line at pass, runs after
        t = t - half + 0.5
        ay0 = 720
        k = ease((t - pass_t) / 2.0) if t > pass_t else 0
        ax, ay = 620, lerp(ay0, 480, k)
        bx, by = (lerp(PASSER[0] + 40, 640, ease((t - pass_t) / 2.2)), lerp(PASSER[1] - 30, 520, ease((t - pass_t) / 2.2))) if t > pass_t else (PASSER[0] + 40, PASSER[1] - 30)
        player(d, *PASSER, RED, "8"); player(d, ax, ay, RED, "9"); ball(d, bx, by)
        if pass_t < t < pass_t + 1: big(d, (W // 2, 900), "PASS!", 110, WHITE, 10, pop((t - pass_t) / .3))
        if t > 5.0:
            check(d, W // 2 - 250, 1310, 44); label(d, (W // 2 + 40, 1310), "KEIN ABSEITS", 52, WHITE, (20, 120, 60), scale=pop((t - 5.0) / .4))
    else:  # case 2 (first): ahead at pass -> offside
        tt = t
        player(d, *PASSER, RED, "8"); player(d, 620, 560, RED, "9", ring=RED if tt > 1.5 else None)
        ball(d, PASSER[0] + 40, PASSER[1] - 30)
        if tt > 1.2: big(d, (W // 2, 900), "PASS!", 110, WHITE, 10, pop((tt - 1.2) / .3))
        if tt > 2.0:
            cross(d, W // 2 - 190, 1310, 44); label(d, (W // 2 + 40, 1310), "ABSEITS", 52, WHITE, RED, scale=pop((tt - 2.0) / .4))

def figure(d, cx, cy, s, arm_col, body_col):
    # head, torso, legs in body_col; arms in arm_col
    d.ellipse([cx - 50 * s, cy - 230 * s, cx + 50 * s, cy - 130 * s], fill=body_col)
    d.rounded_rectangle([cx - 65 * s, cy - 120 * s, cx + 65 * s, cy + 90 * s], 30 * s, fill=body_col)
    d.line([cx - 75 * s, cy - 100 * s, cx - 140 * s, cy + 60 * s], fill=arm_col, width=int(38 * s))
    d.line([cx + 75 * s, cy - 100 * s, cx + 140 * s, cy + 60 * s], fill=arm_col, width=int(38 * s))
    d.line([cx - 35 * s, cy + 90 * s, cx - 55 * s, cy + 300 * s], fill=body_col, width=int(44 * s))
    d.line([cx + 35 * s, cy + 90 * s, cx + 55 * s, cy + 300 * s], fill=body_col, width=int(44 * s))

def sc_body(d, img, t, T):
    if t < 4.2:
        big(d, (W // 2, 420), "GLEICHE HÖHE", 96, WHITE, 8, pop(t / .4))
        player(d, 400, 750, BLUE, "4", r=70); player(d, 680, 750, RED, "9", r=70)
        d.line([140, 750, 940, 750], fill=YEL, width=8)
        if t > 1.5: check(d, W // 2 - 250, 1000, 50); label(d, (W // 2 + 40, 1000), "KEIN ABSEITS", 58, WHITE, (20, 120, 60), scale=pop((t - 1.5) / .4))
    else:
        tt = t - 4.2
        figure(d, W // 2, 760, 1.5, (235, 90, 90) if tt > 3 else (200, 200, 200), (90, 220, 140) if tt > .5 else (200, 200, 200))
        items = [("Kopf", 0.5, True, 470), ("Rumpf", 1.2, True, 700), ("Füße", 1.9, True, 1170), ("Arme/Hände", 3.0, False, 880)]
        for name, at, ok, y in items:
            if tt > at:
                x = 250 if ok else 830
                (check if ok else cross)(d, x - (110 if ok else -110) * 0, y, 34)
                label(d, (x + (0 if ok else 0), y + 62), name, 40, WHITE, (0, 0, 0), scale=pop((tt - at) / .35))
        if tt > 8: label(d, (W // 2, 1290), "Es geht um Zentimeter!", 52, (0, 0, 0), YEL, scale=pop((tt - 8) / .4))

def card(d, y, text, sub, at, t, col):
    s = ease((t - at) / .45)
    if s <= 0: return
    x0 = lerp(-900, 110, s)
    d.rounded_rectangle([x0, y, x0 + 860, y + 190], 30, fill=(0, 0, 0), outline=col, width=6)
    d.ellipse([x0 + 35, y + 45, x0 + 135, y + 145], fill=col)
    d.text((x0 + 85, y + 95), str(["1", "2", "3", "4"][int(at) % 4]) if False else "!", font=F(60), fill=WHITE, anchor="mm")
    d.text((x0 + 170, y + 70), text, font=F(58), fill=WHITE, anchor="lm")
    if sub: d.text((x0 + 170, y + 135), sub, font=F(34, "Medium"), fill=(210, 210, 210), anchor="lm")

def sc_active(d, img, t, T):
    big(d, (W // 2, 400), "Abseits ≠ verboten", 84, WHITE, 8, pop(t / .4))
    if t > 3: label(d, (W // 2, 530), "Strafbar nur, wenn AKTIV:", 48, (0, 0, 0), YEL, scale=pop((t - 3) / .4))
    card(d, 640, "Ball spielen", "berührt oder spielt den Ball", 7.0, t, RED)
    card(d, 870, "Sicht nehmen", "stört den Gegner", 9.2, t, RED)
    card(d, 1100, "Vorteil ziehen", "z. B. Abpraller vom Pfosten", 11.0, t, RED)

def sc_never(d, img, t, T):
    big(d, (W // 2, 420), "NIE ABSEITS", 120, GRN, 10, pop(t / .4))
    items = [("Einwurf", 2.6), ("Abstoß", 3.6), ("Eckstoß", 4.6), ("Eigene Hälfte", 6.6)]
    for i, (n, at) in enumerate(items):
        s = pop((t - at) / .4)
        if t > at:
            y = 620 + i * 170
            d.rounded_rectangle([190, y, 890, y + 130], 65, fill=(0, 0, 0))
            check(d, 265, y + 65, 45)
            d.text((340, y + 65), n, font=F(int(60 * s)), fill=WHITE, anchor="lm")

def sc_penalty(d, img, t, T):
    # referee with raised arm
    cx, cy = W // 2, 800
    d.ellipse([cx - 55, cy - 300, cx + 55, cy - 190], fill=(240, 200, 160))
    d.rounded_rectangle([cx - 80, cy - 180, cx + 80, cy + 60], 30, fill=(20, 20, 20))
    up = ease((t - 2.5) / .5)
    d.line([cx + 80, cy - 160, cx + 80 + lerp(80, 20, up), cy - 160 - lerp(-120, 220, up)], fill=(20, 20, 20), width=40)
    d.line([cx - 80, cy - 160, cx - 150, cy + 20], fill=(20, 20, 20), width=40)
    d.line([cx - 40, cy + 60, cx - 60, cy + 280], fill=(20, 20, 20), width=44); d.line([cx + 40, cy + 60, cx + 60, cy + 280], fill=(20, 20, 20), width=44)
    if t > 2.5: label(d, (W // 2, 420), "INDIREKTER FREISTOSS", 66, (0, 0, 0), YEL, scale=pop((t - 2.5) / .4))
    if t > 8.5:
        s = pop((t - 8.5) / .4)
        d.rounded_rectangle([W // 2 - 90 * s, 1150 - 130 * s, W // 2 + 90 * s, 1150 + 130 * s], 18, fill=YEL, outline=(0, 0, 0), width=5)
        cross(d, W // 2 + 90 * s, 1150 - 130 * s, 50 * s)
        label(d, (W // 2, 1330), "Keine Gelbe Karte", 50, WHITE, RED, scale=s)

def sc_tech(d, img, t, T):
    pitch(d)
    label(d, (W // 2, 280), "Halbautomatisches Abseits", 44, (0, 0, 0), YEL, scale=pop(t / .4))
    for (x, y) in [(PX0 + 20, PY0 + 20), (PX1 - 20, PY0 + 20), (PX0 + 20, PY1 - 20), (PX1 - 20, PY1 - 20)]:
        d.rounded_rectangle([x - 40, y - 28, x + 40, y + 28], 10, fill=(20, 20, 20), outline=WHITE, width=3)
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=RED if int(t * 2) % 2 else (120, 0, 0))
    # skeleton players
    def skel(x, y, col):
        pts = [(x, y - 70), (x, y - 20), (x - 30, y + 10), (x + 30, y + 10), (x, y + 30), (x - 22, y + 90), (x + 26, y + 90)]
        for a, b in [(0, 1), (1, 2), (1, 3), (1, 4), (4, 5), (4, 6)]: d.line([pts[a], pts[b]], fill=col, width=6)
        for p in pts: d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=WHITE, outline=col, width=3)
    dx = math.sin(t * 1.3) * 8
    skel(420 + dx, 680, BLUE); skel(650 - dx, 650, RED); skel(560, 430, (60, 60, 60))
    # scanning beam
    sy = PY0 + ((t * 300) % (PY1 - PY0))
    d.line([PX0, sy, PX1, sy], fill=(0, 255, 255), width=3)
    if t > 5: dashed(d, 680 + 90, YEL, ease((t - 5) / 1.0)); dashed(d, 650 + 90, RED, ease((t - 5.5) / 1.0))
    if t > 7.5: label(d, (W // 2, 1300), "Linie in Sekunden", 52, WHITE, (0, 0, 0), scale=pop((t - 7.5) / .4))

def sc_wenger(d, img, t, T):
    big(d, (W // 2, 330), "WENGER-IDEE", 100, YEL, 9, pop(t / .4))
    for i, (ttl, ok_now) in enumerate([("HEUTE", False), ("NEU?", True)]):
        if t < 3 + i * 1.5: continue
        s = ease((t - 3 - i * 1.5) / .5)
        x0 = 80 + i * 480; y0 = 450
        d.rounded_rectangle([x0, y0, x0 + 440, y0 + 620], 30, fill=(10, 50, 28), outline=WHITE, width=4)
        d.text((x0 + 220, y0 + 60), ttl, font=F(54), fill=WHITE, anchor="mm")
        # defender and attacker overlapping slightly (attacker partly ahead)
        d.line([x0 + 20, y0 + 340, x0 + 420, y0 + 340], fill=YEL, width=6)
        player(d, x0 + 170, y0 + 340, BLUE, "4", r=60)
        player(d, x0 + 280, y0 + 300, RED, "9", r=60)
        if s > .5:
            (check if ok_now else cross)(d, x0 + 220, y0 + 500, 50)
            d.text((x0 + 220, y0 + 580), "kein Abseits" if ok_now else "Abseits", font=F(42), fill=GRN if ok_now else RED, anchor="mm")
    if t > 6: label(d, (W // 2, 1150), "Nur Abseits, wenn KOMPLETT vorne", 40, (0, 0, 0), YEL, scale=pop((t - 6) / .4))
    if t > T - 4.5: big(d, (W // 2, 1290), "Gute Idee oder Quatsch?", 64, WHITE, 8, pop((t - (T - 4.5)) / .4))

def sc_outro(d, img, t, T):
    big(d, (W // 2, 520), "MORGEN:", 100, WHITE, 8, pop(t / .4))
    big(d, (W // 2, 660), "REGEL #2", 150, YEL, 12, pop((t - .3) / .4))
    if t > 0.5:
        p = 1 + 0.06 * math.sin(t * 6)
        w, h = 380 * p, 120 * p
        d.rounded_rectangle([W // 2 - w, 880 - h / 2, W // 2 + w, 880 + h / 2], 60, fill=RED)
        d.text((W // 2, 880), "FOLGEN  +", font=F(int(64 * p)), fill=WHITE, anchor="mm")
    if t > 1.5: label(d, (W // 2, 1060), "Kommentier: Wenger-Regel ja/nein?", 42, WHITE, (0, 0, 0), scale=pop((t - 1.5) / .4))
    flag(d, 800, 1120, 0.6, t * 4)

FN = dict(hook=sc_hook, basic=sc_basic, moment=sc_moment, body=sc_body, active=sc_active, never=sc_never,
          penalty=sc_penalty, tech=sc_tech, wenger=sc_wenger, outro=sc_outro)

# ---------- subtitles ----------
def chunks(text, n=5):
    words = text.split(); out = []; cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= n or re.search(r"[.!?:…]$", w): out.append(" ".join(cur)); cur = []
    if cur: out.append(" ".join(cur))
    return out

def draw_sub(d, txt, age):
    f = F(64)
    # wrap to width
    lines, cur = [], ""
    for w in txt.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) > 900 and cur: lines.append(cur); cur = w
        else: cur = test
    lines.append(cur)
    s = pop(age / .18)
    y = 1520 - (len(lines) - 1) * 40
    for i, l in enumerate(lines):
        d.text((W // 2, y + i * 80), l, font=F(int(64 * (0.85 + 0.15 * s))), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))

def main():
    durs = json.load(open("build/durs.json"))
    total = sum(durs)
    nframes = int(total * FPS) + 1
    only = int(sys.argv[2]) if len(sys.argv) > 2 else None
    ff = None
    if only is None:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", sys.argv[1]], stdin=subprocess.PIPE)
    starts = [sum(durs[:i]) for i in range(len(durs))]
    subs = []
    for i, s in enumerate(SCENES):
        cs = chunks(s["text"]); L = sum(len(c) for c in cs); spoken = durs[i] - 0.45; acc = starts[i]
        for c in cs:
            dt = spoken * len(c) / L; subs.append((acc, acc + dt, c)); acc += dt
    frames = range(nframes) if only is None else [only]
    for fi in frames:
        T = fi / FPS
        si = max(i for i in range(len(starts)) if starts[i] <= T)
        img = BG.copy(); d = ImageDraw.Draw(img)
        FN[SCENES[si]["kind"]](d, img, T - starts[si], durs[si])
        # header + progress
        d.rounded_rectangle([W // 2 - 330, 110, W // 2 + 330, 200], 45, fill=(0, 0, 0))
        d.text((W // 2, 155), TITLE, font=F(52), fill=YEL, anchor="mm")
        d.rectangle([0, 0, W, 14], fill=(0, 0, 0)); d.rectangle([0, 0, W * T / total, 14], fill=YEL)
        for a, b, c in subs:
            if a <= T < b: draw_sub(d, c, T - a); break
        if only is not None: img.save(sys.argv[1]); return
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    main()
