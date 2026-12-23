import json, math, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = sys.argv[1]; OUT = sys.argv[2]; J = sys.argv[3]
W, H, FPS = 1080, 1920, 25
d = json.load(open(J))
clips = json.load(open(f"{S}/build/clips.json"))

# ---------- Zeitplan ----------
GAP, SCENE_GAP, LEAD = 0.42, 0.75, 0.5
t = LEAD; prev = None
for c in clips:
    if prev is not None:
        t += SCENE_GAP if c["scene"] != prev else GAP
    c["start"] = t; t += c["dur"]; prev = c["scene"]
TOTAL = t + 1.6
scenes = []
for si in range(len(d["szenen"])):
    cs = [c for c in clips if c["scene"] == si]
    scenes.append({"start": cs[0]["start"] - (LEAD if si == 0 else SCENE_GAP / 2), "clips": cs})
for i, s in enumerate(scenes):
    s["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else TOTAL

# ---------- Audio ----------
sr = 16000
import array
buf = array.array("h", [0] * int(TOTAL * sr))
for c in clips:
    w = wave.open(c["file"]); a = array.array("h", w.readframes(w.getnframes())); w.close()
    o = int(c["start"] * sr)
    for k, v in enumerate(a):
        if o + k < len(buf): buf[o + k] = v
wv = wave.open(f"{S}/build/voice.wav", "wb"); wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr)
wv.writeframes(buf.tobytes()); wv.close()
# Stimme wärmer/präsenter machen + leise Musik-Fläche drunter
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{S}/build/voice.wav",
    "-f", "lavfi", "-i", f"sine=f=220:d={TOTAL}", "-f", "lavfi", "-i", f"sine=f=261.6:d={TOTAL}",
    "-f", "lavfi", "-i", f"sine=f=329.6:d={TOTAL}", "-f", "lavfi", "-i", f"sine=f=110:d={TOTAL}",
    "-filter_complex",
    "[0]aresample=44100,highpass=f=70,lowpass=f=7600,equalizer=f=140:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.2:g=2.5,"
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=80,aecho=0.8:0.5:22:0.08,volume=1.0[v];"
    "[1][2][3][4]amix=inputs=4,aresample=44100,tremolo=f=0.25:d=0.6,lowpass=f=900,volume=0.05,"
    f"afade=t=in:d=2,afade=t=out:st={TOTAL-2.5}:d=2.5[m];"
    "[v][m]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]",
    "-map", "[out]", "-ac", "2", f"{S}/build/audio.wav"], check=True)

# ---------- Grafik ----------
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_fc = {}
def F(sz, b=True):
    k = (sz, b)
    if k not in _fc: _fc[k] = ImageFont.truetype(FB if b else FR, sz)
    return _fc[k]

YEL = (255, 214, 0); RED = (235, 50, 60); BLUE = (40, 120, 255); WHITE = (255, 255, 255)
GREEN_OK = (40, 210, 110); DARK = (8, 20, 14)

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)

# Spielfeld (Draufsicht, Tor oben). Bereich y 430..1330
PX0, PX1, PY0, PY1 = 70, 1010, 430, 1330
def pitch_bg():
    im = Image.new("RGB", (W, H), DARK)
    dr = ImageDraw.Draw(im)
    for y in range(H):  # Verlauf
        g = int(18 + 22 * y / H); dr.line([(0, y), (W, y)], fill=(6, g, 14))
    for i in range(8):
        y0 = PY0 + i * (PY1 - PY0) / 8
        dr.rectangle([PX0, y0, PX1, y0 + (PY1 - PY0) / 8], fill=(34, 130, 62) if i % 2 else (30, 118, 56))
    L = (235, 245, 235)
    dr.rectangle([PX0, PY0, PX1, PY1], outline=L, width=5)
    dr.rectangle([300, PY0, 780, PY0 + 210], outline=L, width=5)      # Strafraum
    dr.rectangle([420, PY0, 660, PY0 + 80], outline=L, width=5)       # Torraum
    dr.rectangle([470, PY0 - 28, 610, PY0], outline=L, width=5)       # Tor
    dr.line([(PX0, PY1 - 10), (PX1, PY1 - 10)], fill=L, width=5)      # Mittellinie
    dr.arc([400, PY1 - 150, 680, PY1 + 130], 180, 360, fill=L, width=5)
    dr.ellipse([533, PY0 + 145, 547, PY0 + 159], fill=L)
    return im

BG = pitch_bg()

def player(dr, x, y, col, num="", r=34, glow=None):
    if glow: dr.ellipse([x - r - 12, y - r - 12, x + r + 12, y + r + 12], outline=glow, width=6)
    dr.ellipse([x - r + 4, y - r + 8, x + r + 4, y + r + 8], fill=(0, 40, 10))
    dr.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=WHITE, width=4)
    if num: dr.text((x, y), str(num), font=F(30), fill=WHITE, anchor="mm")

def ball(dr, x, y, r=17):
    dr.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=(20, 20, 20), width=3)
    dr.regular_polygon((x, y, r * 0.45), 5, fill=(20, 20, 20))

def dashed(dr, y, col, x0=PX0, x1=PX1, w=7, seg=34):
    x = x0
    while x < x1:
        dr.line([(x, y), (min(x + seg, x1), y)], fill=col, width=w); x += seg * 1.7

def pill(dr, cx, cy, txt, sz=46, fg=DARK, bg=YEL, pad=26):
    f = F(sz); b = dr.textbbox((0, 0), txt, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    dr.rounded_rectangle([cx - tw / 2 - pad, cy - th / 2 - pad * 0.7, cx + tw / 2 + pad, cy + th / 2 + pad * 0.9], radius=22, fill=bg)
    dr.text((cx, cy), txt, font=f, fill=fg, anchor="mm")

def check(dr, x, y, s=40, col=GREEN_OK):
    dr.line([(x - s, y), (x - s / 3, y + s * 0.7), (x + s, y - s * 0.7)], fill=col, width=14, joint="curve")

def cross(dr, x, y, s=36, col=RED):
    dr.line([(x - s, y - s), (x + s, y + s)], fill=col, width=14); dr.line([(x - s, y + s), (x + s, y - s)], fill=col, width=14)

def lerp(a, b, k): return a + (b - a) * k

def overlay(im, alpha):
    o = Image.new("RGB", (W, H), DARK); return Image.blend(im, o, alpha)

# ---- Szenen-Grafiken: p = Fortschritt 0..1, lt = lokale Zeit, sc = Szene
def g_hook(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.45)); dr = ImageDraw.Draw(im)
    bob = math.sin(lt * 5) * 18
    dashed(dr, 860, RED)
    player(dr, 540, 640, BLUE, 1); player(dr, 380, 860, BLUE, 4); player(dr, 700, 860, BLUE, 5)
    player(dr, 560, 780, RED, 9, glow=YEL)
    s = 1 + 0.06 * math.sin(lt * 6)
    dr.text((540, 1120 + bob * 0.3), "ABSEITS?", font=F(int(150 * s)), fill=YEL, anchor="mm", stroke_width=8, stroke_fill=DARK)
    dr.text((560, 690), "?", font=F(90), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=DARK)

def g_grund(im, dr, p, lt, sc):
    k = ease((lt - 1.0) / 2.5)
    if lt > 3: dashed(dr, 815, RED)
    player(dr, 540, 520, BLUE, 1)                 # Torwart
    player(dr, 400, 800, BLUE, 4); player(dr, 690, 830, BLUE, 5)
    mx, my = 300, 1180
    player(dr, mx, my, RED, 8)
    ax, ay = 620, 680
    player(dr, ax, ay, RED, 9, glow=RED if k > 0.9 else None)
    if lt > 3: dr.text((PX1 - 10, 770), "2. letzter Gegner", font=F(30), fill=WHITE, anchor="rs", stroke_width=4, stroke_fill=DARK)
    bx, by = lerp(mx + 30, ax, k), lerp(my - 30, ay + 40, k)
    ball(dr, bx, by)
    if lt > 6: pill(dr, 540, 1260, "Hinter dem 2. letzten = ABSEITS", 40, WHITE, RED)

def g_moment(im, dr, p, lt, sc):
    c2 = sc["clips"][1]["start"] - sc["start"]
    c3 = sc["clips"][2]["start"] - sc["start"]
    dashed(dr, 820, RED)
    player(dr, 540, 520, BLUE, 1); player(dr, 420, 820, BLUE, 4); player(dr, 680, 820, BLUE, 5)
    mx, my = 300, 1180; player(dr, mx, my, RED, 8)
    run = ease((lt - c3) / 2.5)
    ax, ay = 600, lerp(880, 640, run)
    kick = ease((lt - c3) / 2.0)
    player(dr, ax, ay, RED, 9, glow=GREEN_OK if lt > c3 else None)
    ball(dr, lerp(mx + 30, 640, kick), lerp(my - 30, 600, kick))
    if c2 < lt < c3 + 0.6:
        f = 0.5 + 0.5 * math.sin(lt * 10)
        dr.rectangle([PX0, PY0, PX1, PY1], outline=(255, int(214 * f), 0), width=14)
        pill(dr, 540, 1250, "PASS-MOMENT zählt!", 52)
    if lt > c3 + 0.6:
        check(dr, 760, 900); pill(dr, 540, 1250, "Beim Pass: korrekt", 46, WHITE, (20, 140, 70))

def g_gleich(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.55)); dr = ImageDraw.Draw(im)
    c2 = sc["clips"][1]["start"] - sc["start"]; c3 = sc["clips"][2]["start"] - sc["start"]
    def fig(x, col, arm=False):
        dr.ellipse([x - 45, 560, x + 45, 650], fill=col, outline=WHITE, width=4)
        dr.rounded_rectangle([x - 60, 665, x + 60, 900], radius=30, fill=col, outline=WHITE, width=4)
        dr.rounded_rectangle([x - 50, 905, x - 10, 1120], radius=18, fill=col, outline=WHITE, width=4)
        dr.rounded_rectangle([x + 10, 905, x + 50, 1120], radius=18, fill=col, outline=WHITE, width=4)
        if arm: dr.rounded_rectangle([x - 300, 690, x - 70, 730], radius=18, fill=col, outline=WHITE, width=4)
        else: dr.rounded_rectangle([x - 100, 690, x - 64, 880], radius=18, fill=col, outline=WHITE, width=4)
    # Seitenansicht: Torlinie links, beide auf gleicher Höhe
    fig(420, BLUE); fig(650, RED, arm=lt > c3)
    dr.text((60, 520), "<- TOR", font=F(40), fill=WHITE)
    if lt < c2 + 0.3:
        dr.line([(360, 520), (360, 1170)], fill=YEL, width=8)
        dr.line([(590, 520), (590, 1170)], fill=YEL, width=8)
        pill(dr, 540, 1260, "Gleiche Höhe = KEIN Abseits", 44, WHITE, (20, 140, 70))
    elif lt < c3:
        for i, (y, t_) in enumerate([(605, "Kopf"), (780, "Körper"), (1080, "Füße")]):
            if lt > c2 + 0.4 + i * 0.9:
                dr.text((780, y), t_, font=F(46), fill=WHITE, anchor="lm", stroke_width=4, stroke_fill=DARK); check(dr, 990, y, 26)
        pill(dr, 540, 1260, "Zählt: alles, womit du ein Tor schießt", 36)
    else:
        dr.text((470, 650), "Arm", font=F(46), fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=DARK)
        cross(dr, 300, 640, 26)
        pill(dr, 540, 1260, "Arme & Hände zählen NICHT", 44, WHITE, RED)

def g_aus(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.7)); dr = ImageDraw.Draw(im)
    c2 = sc["clips"][1]["start"] - sc["start"]; c3 = sc["clips"][2]["start"] - sc["start"]
    items = [(c2, "Eigene Hälfte"), (c3, "Einwurf"), (c3 + 1.0, "Eckstoß"), (c3 + 1.9, "Abstoß")]
    for i, (ts, txt) in enumerate(items):
        k = ease((lt - ts) / 0.4)
        if k <= 0: continue
        y = 560 + i * 185; x = lerp(1300, 540, k)
        dr.rounded_rectangle([x - 420, y - 70, x + 420, y + 70], radius=30, fill=(16, 50, 32), outline=GREEN_OK, width=5)
        dr.text((x - 360, y), txt, font=F(56), fill=WHITE, anchor="lm")
        check(dr, x + 330, y, 34)

def g_aktiv(im, dr, p, lt, sc):
    cs = [c["start"] - sc["start"] for c in sc["clips"]]
    dashed(dr, 860, RED)
    player(dr, 540, 500, BLUE, 1); player(dr, 380, 860, BLUE, 4); player(dr, 720, 860, BLUE, 5)
    player(dr, 760, 640, RED, 11, glow=YEL)  # im Abseits, passiv
    if lt < cs[2]:
        pill(dr, 540, 1250, "Abseitsposition ≠ verboten", 44)
    elif lt < cs[3]:
        bl = [(cs[2], "Ball spielen"), (cs[2] + 1.6, "Sicht nehmen"), (cs[2] + 3.4, "Abpraller nutzen")]
        for i, (ts, t_) in enumerate(bl):
            if lt > ts:
                pill(dr, 540, 1040 + i * 105, t_ + "  = PFIFF", 40, WHITE, RED)
        if lt > cs[2] + 1.6:
            dr.line([(760, 640), (540, 500)], fill=YEL, width=6)
    else:
        check(dr, 860, 600); pill(dr, 540, 1250, "Unbeteiligt? Weiterspielen!", 44, WHITE, (20, 140, 70))
        player(dr, 400, 1150, RED, 8); ball(dr, 440, 1110)

def g_tech(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.35)); dr = ImageDraw.Draw(im)
    sweep = ease(lt / 3)
    # Kamera-Ecken
    for (x, y, sx, sy) in [(PX0, PY0, 1, 1), (PX1, PY0, -1, 1), (PX0, PY1, 1, -1), (PX1, PY1, -1, -1)]:
        dr.line([(x, y), (x + 70 * sx, y)], fill=WHITE, width=8); dr.line([(x, y), (x, y + 70 * sy)], fill=WHITE, width=8)
    # Skelett-Punkte
    for (x, y, col) in [(450, 800, BLUE), (640, 790, RED)]:
        pts = [(x, y - 120), (x, y - 60), (x - 40, y - 20), (x + 40, y - 20), (x, y + 20), (x - 30, y + 90), (x + 30, y + 90)]
        for a, b in [(0, 1), (1, 2), (1, 3), (1, 4), (4, 5), (4, 6)]:
            dr.line([pts[a], pts[b]], fill=col, width=6)
        for q in pts: dr.ellipse([q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9], fill=WHITE)
    ly = lerp(PY0, 880, sweep)
    dr.line([(PX0, ly), (PX1, ly)], fill=(0, 230, 255), width=8)
    dr.line([(PX0, ly - 6), (PX1, ly - 6)], fill=RED, width=4) if sweep > 0.99 else None
    c3 = sc["clips"][2]["start"] - sc["start"]
    if lt > c3:
        # Zoom-Box Fußspitze
        dr.rounded_rectangle([600, 960, 1000, 1220], radius=20, fill=DARK, outline=YEL, width=6)
        dr.line([(620, 1090), (980, 1090)], fill=(0, 230, 255), width=6)
        dr.polygon([(700, 1060), (850, 1060), (900, 1105), (700, 1105)], fill=RED)
        dr.text((800, 1180), "3 cm!", font=F(48), fill=YEL, anchor="mm")
        pill(dr, 300, 1100, "Fußspitze", 40)
    else:
        pill(dr, 540, 1250, "Halbautomatisches Abseits", 44, WHITE, (0, 120, 160))

def g_strafe(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.55)); dr = ImageDraw.Draw(im)
    x, y = 540, 760
    dr.ellipse([x - 50, y - 210, x + 50, y - 110], fill=(30, 30, 30), outline=WHITE, width=4)
    dr.rounded_rectangle([x - 75, y - 100, x + 75, y + 170], radius=30, fill=(30, 30, 30), outline=WHITE, width=4)
    dr.rounded_rectangle([x + 55, y - 330, x + 100, y - 70], radius=20, fill=(30, 30, 30), outline=WHITE, width=4)  # Arm hoch
    dr.text((x + 200, y - 260), "PFIFF!", font=F(54), fill=YEL, anchor="mm", stroke_width=5, stroke_fill=DARK)
    pill(dr, 540, 1080, "Indirekter Freistoß", 60)
    dr.text((540, 1200), "für den Gegner – am Ort des Vergehens", font=F(38, False), fill=WHITE, anchor="mm")

def g_outro(im, dr, p, lt, sc):
    im.paste(overlay(BG, 0.6)); dr = ImageDraw.Draw(im)
    c2 = sc["clips"][1]["start"] - sc["start"]
    if lt < c2:
        dr.text((540, 820), "Jetzt kannst du", font=F(70), fill=WHITE, anchor="mm")
        dr.text((540, 920), "MITREDEN", font=F(120), fill=YEL, anchor="mm", stroke_width=6, stroke_fill=DARK)
    else:
        dr.text((540, 640), "MORGEN:", font=F(64), fill=WHITE, anchor="mm")
        dr.text((540, 790), "HANDSPIEL", font=F(130), fill=YEL, anchor="mm", stroke_width=6, stroke_fill=DARK)
        # Hand-Symbol
        hx, hy = 540, 1000
        dr.rounded_rectangle([hx - 70, hy - 20, hx + 70, hy + 110], radius=40, fill=(245, 205, 170))
        for i, fx in enumerate([-60, -25, 10, 45]):
            dr.rounded_rectangle([hx + fx, hy - 110 + abs(i - 1.5) * 15, hx + fx + 30, hy], radius=15, fill=(245, 205, 170))
        dr.rounded_rectangle([hx + 60, hy + 10, hx + 130, hy + 45], radius=18, fill=(245, 205, 170))
        pulse = 1 + 0.05 * math.sin(lt * 6)
        pill(dr, 540, 1240, "FOLGEN + nichts verpassen", int(44 * pulse), WHITE, RED)

G = {"hook": g_hook, "grundregel": g_grund, "moment": g_moment, "gleichehoehe": g_gleich, "ausnahmen": g_aus,
     "aktiv": g_aktiv, "technik": g_tech, "strafe": g_strafe, "outro": g_outro}

# ---- Untertitel in Häppchen
def chunks(text, n=4):
    w = text.split(); return [" ".join(w[i:i + n]) for i in range(0, len(w), n)]
for c in clips:
    parts = chunks(c["text"]); tot = sum(len(x) + 3 for x in parts); acc = c["start"]; c["parts"] = []
    for x in parts:
        dd = c["dur"] * (len(x) + 3) / tot; c["parts"].append((acc, acc + dd, x)); acc += dd

def wrap(dr, text, font, maxw):
    lines, cur = [], ""
    for w_ in text.split():
        t_ = (cur + " " + w_).strip()
        if dr.textlength(t_, font=font) <= maxw: cur = t_
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def frame(tt):
    si = max(i for i, s in enumerate(scenes) if s["start"] <= tt) if tt >= scenes[0]["start"] else 0
    sc = scenes[si]; lt = tt - sc["start"]; p = lt / (sc["end"] - sc["start"])
    im = BG.copy(); dr = ImageDraw.Draw(im)
    G[d["szenen"][si]["grafik"]](im, dr, p, lt, sc)
    dr = ImageDraw.Draw(im)
    # Kopfzeile
    dr.rectangle([0, 0, W, 330], fill=DARK)
    dr.text((540, 120), "FUSSBALL EINFACH ERKLÄRT", font=F(44), fill=YEL, anchor="mm")
    lab = d["szenen"][si]["label"]
    k = ease(lt / 0.35)
    fs = 70
    while dr.textlength(lab, font=F(fs)) > 1000: fs -= 2
    dr.text((540, 230), lab, font=F(fs), fill=WHITE, anchor="mm") if k > 0.5 else None
    dr.rectangle([0, 320, int(W * tt / TOTAL), 330], fill=YEL)  # Fortschritt
    # Untertitel
    cur = None
    for c in clips:
        for a, b, x in c["parts"]:
            if a <= tt < b + 0.15: cur = x
    dr.rectangle([0, 1400, W, H], fill=DARK)
    if cur:
        f = F(72)
        lines = wrap(dr, cur, f, 960)
        y0 = 1510 - (len(lines) - 1) * 45
        for i, l in enumerate(lines):
            dr.text((540, y0 + i * 92), l, font=f, fill=WHITE if i else YEL, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    dr.text((540, 1850), "Regel 11 · IFAB Spielregeln", font=F(30, False), fill=(150, 170, 160), anchor="mm")
    # Szenenwechsel-Blende
    fade = min(1, lt / 0.25)
    if fade < 1: im = Image.blend(Image.new("RGB", (W, H), DARK), im, fade)
    return im

if __name__ == "__main__":
    n = int(TOTAL * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", f"{S}/build/audio.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print("dauer", TOTAL)
    # Kontrollbilder
    for s_i, s in enumerate(scenes):
        frame(s["start"] + (s["end"] - s["start"]) * 0.7).resize((540, 960)).save(f"{S}/build/check{s_i}.png")
