#!/usr/bin/env python3
"""Rendert ein Hochformat-Erklärvideo (1080x1920) aus skript.json + Audio je Szene.

Aufruf: python3 render.py <video-ordner> <audio-ordner>
"""
import json, math, subprocess, sys, wave, os, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 25
GAP = 0.35  # Pause zwischen Szenen (s)
VDIR, ADIR = sys.argv[1], sys.argv[2]
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_fc = {}


def F(size, bold=True):
    k = (size, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FB if bold else FR, size)
    return _fc[k]


GREEN1, GREEN2 = (14, 92, 46), (8, 60, 30)
WHITE, YEL, RED, BLUE, GOLD = (255, 255, 255), (255, 214, 0), (235, 45, 55), (40, 120, 255), (255, 190, 0)
BLACK = (0, 0, 0)

# ---------- Hintergrund ----------
def make_bg():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for i in range(0, H, 160):
        d.rectangle([0, i, W, i + 80], fill=GREEN1)
        d.rectangle([0, i + 80, W, i + 160], fill=(12, 84, 42))
    # Vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    for r in range(38):
        vd.rectangle([r * 14, r * 22, W - r * 14, H - r * 22], fill=min(255, 90 + r * 5))
    vig = vig.filter(ImageFilter.GaussianBlur(60))
    dark = Image.new("RGB", (W, H), (0, 20, 8))
    return Image.composite(bg, dark, vig)

BG = make_bg()


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ctext(d, xy, s, font, fill=WHITE, stroke=6, sfill=BLACK, anchor="mm"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)


def card(d, box, fill=(0, 0, 0, 150), r=36):
    d.rounded_rectangle(box, r, fill=fill)


def player(d, x, y, col, label=None, r=34):
    d.ellipse([x - r - 4, y - r - 4, x + r + 4, y + r + 4], fill=WHITE)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    if label:
        ctext(d, (x, y), label, F(30), stroke=0, fill=WHITE)


def ball(d, x, y, r=16):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=BLACK, width=3)
    d.regular_polygon((x, y, r * 0.45), 5, fill=BLACK)


def dashed_h(d, y, x0, x1, col, w=6, dash=30):
    x = x0
    while x < x1:
        d.line([x, y, min(x + dash, x1), y], fill=col, width=w)
        x += dash * 2


def pitch(d, top=380, bot=1260):
    # Halbes Spielfeld von oben, Tor oben
    L, R = 80, W - 80
    d.rounded_rectangle([L - 20, top - 20, R + 20, bot + 20], 30, fill=(0, 0, 0, 90))
    d.rectangle([L, top, R, bot], outline=WHITE, width=5)
    cx = W // 2
    d.rectangle([cx - 230, top, cx + 230, top + 230], outline=WHITE, width=5)
    d.rectangle([cx - 100, top, cx + 100, top + 80], outline=WHITE, width=5)
    d.rectangle([cx - 70, top - 18, cx + 70, top], fill=WHITE)
    d.arc([cx - 150, bot - 150, cx + 150, bot + 150], 180, 360, fill=WHITE, width=5)
    return L, R, top, bot


def check(d, x, y, ok, s=34):
    if ok:
        d.ellipse([x - s, y - s, x + s, y + s], fill=(30, 190, 90))
        d.line([x - s * .5, y, x - s * .1, y + s * .4, x + s * .55, y - s * .45], fill=WHITE, width=9, joint="curve")
    else:
        d.ellipse([x - s, y - s, x + s, y + s], fill=RED)
        k = s * .45
        d.line([x - k, y - k, x + k, y + k], fill=WHITE, width=9)
        d.line([x - k, y + k, x + k, y - k], fill=WHITE, width=9)


def flag(d, x, y, sc=1.0, wave_t=0.0):
    d.line([x, y, x, y + 260 * sc], fill=(220, 220, 220), width=int(12 * sc))
    w, h = 190 * sc, 130 * sc
    n = 4
    for i in range(n):
        for j in range(3):
            col = YEL if (i + j) % 2 == 0 else RED
            off = math.sin(wave_t * 6 + i) * 8 * sc
            x0 = x + i * w / n
            y0 = y + j * h / 3 + off
            d.rectangle([x0, y0, x0 + w / n, y0 + h / 3], fill=col)


# ---------- Szenen-Grafiken ----------
def g_hook(d, t, T):
    p = ease(t / 0.6)
    s = 0.6 + 0.4 * p + 0.04 * math.sin(t * 7)
    flag(d, 330, 470, 1.6 * p + 0.01, t)
    ctext(d, (W // 2, 1000), "ABSEITS?!", F(int(170 * s)), fill=YEL, stroke=10)
    if t > 2.5:
        a = ease((t - 2.5) / 0.5)
        ctext(d, (W // 2, 1160), "Die Regel, über die", F(int(58 * a) + 1))
        ctext(d, (W // 2, 1235), "ALLE streiten", F(int(70 * a) + 1), fill=YEL)


def g_idee(d, t, T):
    L, R, top, bot = pitch(d)
    cx = W // 2
    # Stürmer lungert am Tor
    bob = math.sin(t * 3) * 10
    player(d, cx + 60, top + 150 + bob, BLUE, "9")
    player(d, cx, top + 40, GOLD, "TW")
    ctext(d, (cx + 210, top + 150), "zzz…", F(46), fill=WHITE)
    if t > 2.0:
        a = ease((t - 2.0) / 0.4)
        card(d, [120, 820, W - 120, 1080])
        ctext(d, (W // 2, 900), "Grundidee:", F(int(50 * a) + 1), fill=YEL)
        ctext(d, (W // 2, 990), "Kein Rumlungern vorm Tor", F(int(56 * a) + 1))
    if t > 5.5:
        check(d, cx + 60, top + 150 + bob - 70, False, 30)


def g_wann(d, t, T):
    L, R, top, bot = pitch(d)
    cx = W // 2
    line_y = top + 330
    player(d, cx, top + 45, GOLD, "TW")
    player(d, cx - 250, line_y, RED, "4")
    player(d, cx + 230, line_y + 90, RED, "5")
    dashed_h(d, line_y, L, R, YEL)
    ctext(d, (L + 15, line_y + 62), "vorletzter Gegenspieler", F(30), anchor="lm", stroke=4)
    # Passgeber
    px, py = cx - 120, bot - 150
    player(d, px, py, BLUE, "8")
    # Stürmer bewegt sich
    ph = t / T
    ay = line_y + 130 - 230 * ease((ph - 0.3) / 0.25)
    ax = cx + 90
    player(d, ax, ay, BLUE, "9")
    off = ay < line_y - 10
    # Pass
    if ph < 0.68:
        ball(d, px + 40, py - 30)
    else:
        q = ease((ph - 0.68) / 0.12)
        ball(d, px + 40 + (ax - px - 40) * q, py - 30 + (ay + 40 - py + 30) * q)
    if ph > 0.68:
        a = min(1, (ph - 0.68) * 8)
        ctext(d, (W // 2, bot - 40), "Moment der Ballabgabe zählt!", F(int(44 * a) + 1), fill=YEL)
    lbl = ("ABSEITS", RED) if off else ("KEIN ABSEITS", (30, 190, 90))
    d.rounded_rectangle([ax + 50, ay - 30, ax + 50 + (24 * len(lbl[0])) + 20, ay + 30], 14, fill=lbl[1])
    ctext(d, (ax + 60, ay), lbl[0], F(34), anchor="lm", stroke=0)


def stick(d, x, y, sc=1.0, hl=True):
    g = (30, 190, 90)
    col = lambda part: g if hl else WHITE
    d.ellipse([x - 55 * sc, y - 260 * sc, x + 55 * sc, y - 150 * sc], fill=g)  # Kopf
    d.rounded_rectangle([x - 70 * sc, y - 140 * sc, x + 70 * sc, y + 60 * sc], 30, fill=g)  # Rumpf
    # Arme (zählen nicht)
    d.line([x - 70 * sc, y - 110 * sc, x - 170 * sc, y + 30 * sc], fill=RED, width=int(34 * sc))
    d.line([x + 70 * sc, y - 110 * sc, x + 170 * sc, y + 30 * sc], fill=RED, width=int(34 * sc))
    # Beine
    d.line([x - 35 * sc, y + 60 * sc, x - 70 * sc, y + 300 * sc], fill=g, width=int(40 * sc))
    d.line([x + 35 * sc, y + 60 * sc, x + 70 * sc, y + 300 * sc], fill=g, width=int(40 * sc))


def g_koerper(d, t, T):
    card(d, [90, 380, W - 90, 1260])
    stick(d, W // 2, 760, 1.25)
    ctext(d, (W // 2, 440), "Was zählt beim Abseits?", F(50), fill=YEL)
    if t > 2.5:
        check(d, 200, 600, True)
        ctext(d, (245, 600), "Kopf", F(40), anchor="lm")
        check(d, 200, 830, True)
        ctext(d, (245, 830), "Körper", F(40), anchor="lm")
        check(d, 200, 1100, True)
        ctext(d, (245, 1100), "Füße", F(40), anchor="lm")
    if t > 5.8:
        check(d, W - 300, 760, False)
        ctext(d, (W - 255, 760), "Arme", F(40), anchor="lm")
    if t > 8.5:
        a = ease((t - 8.5) / 0.4)
        ctext(d, (W // 2, 1210), "Abseits um eine Schuhspitze!", F(int(46 * a) + 1), fill=YEL)


def g_kein(d, t, T):
    card(d, [90, 380, W - 90, 1260])
    ctext(d, (W // 2, 460), "KEIN Abseits bei …", F(64), fill=YEL)
    items = [("Einwurf", 3.0), ("Abstoß", 3.7), ("Eckstoß", 4.4), ("eigener Hälfte", 6.2), ("gleicher Höhe", 8.8)]
    for i, (s, ts) in enumerate(items):
        if t > ts:
            a = ease((t - ts) / 0.35)
            y = 590 + i * 120
            x = 200 - (1 - a) * 300
            check(d, x, y, True)
            ctext(d, (x + 60, y), s, F(56), anchor="lm")
    if t > 11.5:
        d.rounded_rectangle([150, 1170, W - 150, 1240], 20, fill=(30, 190, 90))
        ctext(d, (W // 2, 1205), "Gleiche Höhe = weiterspielen!", F(42), stroke=0)


def g_passiv(d, t, T):
    for i, (title, ok, sub) in enumerate([("PASSIV", True, "kein Pfiff"), ("AKTIV", False, "Pfiff!")]):
        x0 = 90 + i * 470
        if t < 1.5 + i * 6:
            continue
        card(d, [x0, 400, x0 + 430, 1250])
        ctext(d, (x0 + 215, 470), title, F(64), fill=YEL)
        # Mini-Tor
        d.rectangle([x0 + 125, 560, x0 + 305, 600], outline=WHITE, width=5)
        player(d, x0 + 215, 640, GOLD, "TW", r=30)
        if ok:
            player(d, x0 + 320, 820, BLUE, "9", r=30)  # steht abseits, aber weit weg
            ctext(d, (x0 + 300, 880), "steht nur", F(30), stroke=3)
        else:
            player(d, x0 + 215, 740, BLUE, "9", r=30)  # direkt vor dem Torwart
            ctext(d, (x0 + 215, 800), "nimmt die Sicht", F(30), stroke=3)
        ball(d, x0 + 120, 1000 - 250 * ease((t - 3 - i * 6) / 1.0) if t > 3 + i * 6 else 1000)
        check(d, x0 + 215, 1110, ok, 44)
        ctext(d, (x0 + 215, 1195), sub, F(44))


def g_strafe(d, t, T):
    card(d, [90, 400, W - 90, 1250])
    # Schiri-Arm hoch (indirekter Freistoß)
    x, y = W // 2, 950
    a = ease(t / 0.8)
    d.ellipse([x - 60, y - 300, x + 60, y - 180], fill=(250, 220, 180))
    d.rounded_rectangle([x - 90, y - 170, x + 90, y + 120], 40, fill=(20, 20, 20))
    d.line([x + 70, y - 150, x + 70 + 40 * a, y - 150 - 260 * a], fill=(20, 20, 20), width=46)
    d.line([x - 70, y - 150, x - 140, y + 40], fill=(20, 20, 20), width=46)
    ctext(d, (W // 2, 480), "Strafe:", F(56), fill=YEL)
    if t > 1.5:
        ctext(d, (W // 2, 1110), "INDIREKTER", F(76))
        ctext(d, (W // 2, 1195), "FREISTOSS", F(76), fill=YEL)


def g_var(d, t, T):
    # Monitor
    d.rounded_rectangle([80, 420, W - 80, 1120], 30, fill=(25, 25, 30))
    d.rounded_rectangle([110, 450, W - 110, 1090], 18, fill=(10, 90, 45))
    for i in range(6):
        d.rectangle([110 + i * 143, 450, 110 + i * 143 + 71, 1090], fill=(12, 100, 50))
    # Spieler-Skelette (Körperpunkte)
    def skel(x, y, col):
        pts = [(x, y - 120), (x, y - 70), (x - 40, y - 30), (x + 40, y - 30), (x, y + 10), (x - 30, y + 90), (x + 30, y + 90)]
        for a_, b_ in [(0, 1), (1, 2), (1, 3), (1, 4), (4, 5), (4, 6)]:
            d.line([pts[a_], pts[b_]], fill=col, width=6)
        for p in pts:
            d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=WHITE)
    sweep = ease((t - 4) / 3)
    lx = 330 + 200 * sweep
    skel(530, 800, RED)
    skel(560, 860, (90, 160, 255))
    if t > 4:
        d.line([lx, 450, lx, 1090], fill=(255, 70, 70), width=6)
        d.line([lx + 26, 450, lx + 26, 1090], fill=(80, 160, 255), width=6)
    d.rounded_rectangle([110, 450, 330, 510], 14, fill=BLACK)
    ctext(d, (220, 480), "VAR CHECK", F(32), fill=YEL, stroke=0)
    if t > 1 and t < 7:
        flag(d, 840, 560, 0.6, t)
        ctext(d, (900, 900), "Fahne erst\nspäter", F(32), stroke=4)
    ctext(d, (W // 2, 1190), "Halbautomatische", F(60), fill=YEL)
    ctext(d, (W // 2, 1265), "Abseitserkennung", F(60))


def g_fakt(d, t, T):
    card(d, [90, 400, W - 90, 1250])
    ctext(d, (W // 2, 480), "FUN FACT", F(60), fill=YEL)
    ctext(d, (W // 2, 640), "bis 1925", F(110))
    n = 3 if t < 5.2 else 2
    ctext(d, (W // 2, 820), f"{n} Gegenspieler", F(84), fill=RED if n == 3 else (60, 220, 110))
    for i in range(n):
        player(d, W // 2 - (n - 1) * 70 + i * 140, 960, RED, r=40)
    if t > 7:
        ctext(d, (W // 2, 1130), "→ viel mehr Tore!", F(70), fill=YEL)


def g_outro(d, t, T):
    ctext(d, (W // 2, 520), "Jetzt kannst du", F(70))
    ctext(d, (W // 2, 610), "mitreden ✓", F(80), fill=YEL)
    if t > 2.5:
        a = ease((t - 2.5) / 0.4)
        card(d, [110, 740, W - 110, 1000])
        ctext(d, (W // 2, 810), "MORGEN:", F(int(56 * a) + 1), fill=YEL)
        ctext(d, (W // 2, 910), "HANDSPIEL", F(int(110 * a) + 1))
    if t > 5:
        pulse = 1 + 0.05 * math.sin(t * 8)
        w2, h2 = 330 * pulse, 60 * pulse
        d.rounded_rectangle([W // 2 - w2, 1110 - h2, W // 2 + w2, 1110 + h2], 60, fill=RED)
        ctext(d, (W // 2, 1110), "+ FOLGEN", F(int(62 * pulse)), stroke=0)


GFX = dict(hook=g_hook, idee=g_idee, wann=g_wann, koerper=g_koerper, kein=g_kein,
           passiv=g_passiv, strafe=g_strafe, var=g_var, fakt=g_fakt, outro=g_outro)


# ---------- Untertitel ----------
def chunks(text):
    words = text.split()
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) > 16 or re.search(r"[.,!?:]$", w) or len(cur) == 3:
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    weights = [len(c) + (8 if re.search(r"[.!?]$", c) else 4 if c.endswith(",") else 0) + 3 for c in out]
    return out, weights


def main():
    script = json.load(open(os.path.join(VDIR, "skript.json")))
    meta = json.load(open(os.path.join(VDIR, "meta.json")))
    scenes, t0 = [], 0.4
    for s in script:
        w = wave.open(os.path.join(ADIR, s["id"] + ".wav"))
        dur = w.getnframes() / w.getframerate()
        cs, ws = chunks(s["text"])
        tot = sum(ws); acc = 0; caps = []
        for c, wt in zip(cs, ws):
            caps.append((t0 + dur * acc / tot, t0 + dur * (acc + wt) / tot, c)); acc += wt
        scenes.append(dict(id=s["id"], start=t0, dur=dur, caps=caps))
        t0 += dur + GAP
    total = t0 + 0.6
    json.dump([dict(id=s["id"], start=s["start"], dur=s["dur"]) for s in scenes], open(os.path.join(ADIR, "timing.json"), "w"))

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", os.path.join(ADIR, "video_noaudio.mp4")], stdin=subprocess.PIPE)
    nf = int(total * FPS)
    for fi in range(nf):
        t = fi / FPS
        img = BG.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        sc = scenes[0]
        for s in scenes:
            if t >= s["start"] - GAP:
                sc = s
        lt = max(0.0, t - sc["start"])
        GFX[sc["id"]](d, min(lt, sc["dur"]), sc["dur"])
        # Kopfzeile
        d.rounded_rectangle([60, 110, 520, 180], 35, fill=RED)
        ctext(d, (290, 145), meta["badge"], F(36), stroke=0)
        ctext(d, (560, 145), meta["titel"], F(46), anchor="lm", stroke=5)
        # Untertitel
        for (a, b, c) in sc["caps"]:
            if a <= t < b:
                pop = 1 + 0.12 * max(0, 1 - (t - a) / 0.12)
                ctext(d, (W // 2, 1460), c.upper(), F(int(78 * pop)), fill=YEL, stroke=9)
                break
        # Fortschritt
        d.rectangle([0, H - 14, W * t / total, H], fill=YEL)
        img.paste(ov, (0, 0), ov)
        ff.stdin.write(img.tobytes())
        if fi % 500 == 0:
            print(f"frame {fi}/{nf}", flush=True)
    ff.stdin.close(); ff.wait()
    print("total", total)


if __name__ == "__main__":
    main()
