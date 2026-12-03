import json, math, os, subprocess, sys, wave, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SP = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
W, H, FPS = 1080, 1920, 30
VOICE = os.path.join(SP, "voice", "de-thorsten-low.onnx")
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def F(s, b=True): return ImageFont.truetype(FB if b else FR, s)

# (scene, [(spoken, caption)])
SEG = [
 ("hook", ["Stell dir vor: Dein Team schießt in der Nachspielzeit das Siegtor.",
           "Alle springen auf, Bier fliegt durch die Luft.",
           "Und dann hebt der Linienrichter die Fahne. Abseits!",
           "Und die halbe Kneipe fragt sich: Warum eigentlich?"]),
 ("rule", ["Keine Sorge. In den nächsten zwei Minuten wirst du zum Abseits-Profi.",
           "Das ist Regel Nummer elf im Regelbuch.",
           "Und ganz ehrlich: die meistdiskutierte Regel im ganzen Fußball."]),
 ("park", ["Die Grundidee ist eigentlich simpel.",
           "Kein Stürmer soll sich einfach vorne beim Torwart hinstellen und auf lange Bälle warten.",
           "Das wäre langweilig. Und ziemlich unfair."]),
 ("line", ["Also: Ein Spieler steht im Abseits, wenn er in dem Moment, in dem sein Mitspieler den Ball spielt,",
           "näher an der gegnerischen Torlinie ist als der Ball und als der vorletzte Gegenspieler.",
           "Wichtig: der vorletzte!",
           "Der letzte ist nämlich meistens der Torwart."]),
 ("moment", ["Und jetzt der Trick, den viele vergessen:",
             "Entscheidend ist der Moment der Ballabgabe.",
             "Nicht, wo der Stürmer steht, wenn er den Ball annimmt.",
             "Läuft er erst nach dem Pass los, ist alles sauber."]),
 ("except", ["Ein paar Ausnahmen gibt's auch.",
             "In der eigenen Hälfte kannst du nie im Abseits stehen.",
             "Bei Einwurf, Abstoß und Eckstoß gibt's überhaupt kein Abseits.",
             "Und gleiche Höhe? Ist kein Abseits. Im Zweifel für den Angreifer."]),
 ("active", ["Und noch was: Im Abseits zu stehen ist gar nicht verboten.",
             "Strafbar wird's erst, wenn du aktiv ins Spiel eingreifst.",
             "Also wenn du den Ball spielst, einen Gegner störst, zum Beispiel dem Torwart die Sicht nimmst,",
             "oder dir sonst einen Vorteil verschaffst."]),
 ("body", ["Welche Körperteile zählen eigentlich?",
           "Alles, womit man ein Tor erzielen darf. Kopf, Rumpf, Füße.",
           "Arme und Hände zählen nicht.",
           "Darum setzen sie die Linien beim Videobeweis immer an der Schulter oder an der Fußspitze an."]),
 ("tech", ["Und genau da wird's modern.",
           "Bei der WM 2026 hat wieder die halbautomatische Abseitstechnik mitgeholfen.",
           "Kameras unterm Stadiondach verfolgen jeden Spieler,",
           "und ein Sensor im Ball merkt auf die Millisekunde genau, wann gepasst wurde.",
           "Daraus entsteht diese 3D-Animation, die du im Fernsehen siehst."]),
 ("flag", ["Kleiner Fun Fact von neben dem Platz:",
           "Bei knappen Szenen lässt der Assistent an der Linie die Fahne absichtlich unten.",
           "Klingt komisch, ist aber clever.",
           "Pfeift man zu früh ab, ist die Torchance weg.",
           "Läuft das Spiel weiter, kann der VAR hinterher immer noch korrigieren."]),
 ("outro", ["Also, merk dir drei Dinge:",
            "Moment der Ballabgabe. Vorletzter Gegenspieler. Aktiv eingreifen.",
            "Damit gewinnst du ab jetzt jede Abseits-Diskussion.",
            "Morgen kommt die nächste Regel. Folg mir, damit du sie nicht verpasst. Ciao!"]),
]
SPOKEN_FIX = {"WM 2026": "WM zweitausendsechsundzwanzig", "3D-Animation": "drei-D-Animation",
              "VAR": "Fau-A-Er", "gibt's": "gibts", "wird's": "wirds"}

# ---------- audio ----------
AD = os.path.join(SP, "aud"); os.makedirs(AD, exist_ok=True)
SR = None
timeline = []  # (scene, start, end, [(caption, s, e)])
pcm = []
t = 0.0
rng = random.Random(7)
def silence(sec): return np.zeros(int(SR * sec), dtype=np.float32)
for si, (scene, sents) in enumerate(SEG):
    s0 = t; caps = []
    for k, cap in enumerate(sents):
        sp = cap
        for a, b in SPOKEN_FIX.items(): sp = sp.replace(a, b)
        fn = os.path.join(AD, f"{si:02d}_{k:02d}.wav")
        if not os.path.exists(fn):
            # slightly varied speed/expressiveness for a less robotic delivery
            ls = 1.0 + rng.uniform(-0.04, 0.04)
            subprocess.run([sys.executable, "-m", "piper", "-m", VOICE, "-f", fn,
                            "--length-scale", f"{ls:.3f}", "--noise-scale", "0.75",
                            "--noise-w-scale", "0.9", "--sentence-silence", "0.1"],
                           input=sp.encode(), check=True, capture_output=True)
        with wave.open(fn) as w:
            SR = w.getframerate()
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        d = len(a) / SR
        caps.append((cap, t, t + d))
        pcm.append(a); t += d
        gap = rng.uniform(0.28, 0.45) if k < len(sents) - 1 else 0.7
        pcm.append(silence(gap)); t += gap
    timeline.append((scene, s0, t, caps))
pcm.append(silence(1.0)); t += 1.0
TOTAL = t
voice = np.concatenate(pcm)
with wave.open(os.path.join(SP, "voice_raw.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(voice, -1, 1) * 32767).astype(np.int16).tobytes())

# music bed: soft chord pad + light beat, 96 BPM
MSR = 44100; n = int(TOTAL * MSR); tt = np.arange(n) / MSR
chords = [[220.0, 277.18, 329.63], [196.0, 246.94, 293.66], [174.61, 220.0, 261.63], [196.0, 246.94, 329.63]]
bar = 60 / 96 * 4
music = np.zeros(n, dtype=np.float32)
for i in range(int(TOTAL / bar) + 1):
    a, b = int(i * bar * MSR), min(n, int((i + 1) * bar * MSR))
    if a >= n: break
    seg = tt[a:b] - i * bar
    env = np.minimum(1, seg / 0.3) * np.minimum(1, (bar - seg) / 0.3)
    for f in chords[i % 4]:
        music[a:b] += 0.05 * env * (np.sin(2 * np.pi * f * tt[a:b]) + 0.3 * np.sin(4 * np.pi * f * tt[a:b]))
beat = 60 / 96
for i in range(int(TOTAL / beat)):
    a = int(i * beat * MSR); L = min(int(0.25 * MSR), n - a)
    x = np.arange(L) / MSR
    kick = np.sin(2 * np.pi * (50 + 80 * np.exp(-x * 30)) * x) * np.exp(-x * 14) * 0.25
    music[a:a + L] += kick.astype(np.float32)
    if i % 2 == 1:
        hat = np.random.default_rng(i).standard_normal(L) * np.exp(-x * 60) * 0.04
        music[a:a + L] += hat.astype(np.float32)
fade = np.minimum(1, np.minimum(tt / 1.5, (TOTAL - tt) / 2.0)).astype(np.float32)
music *= fade
with wave.open(os.path.join(SP, "music.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(MSR)
    w.writeframes((np.clip(music, -1, 1) * 32767).astype(np.int16).tobytes())

json.dump({"total": TOTAL, "timeline": timeline}, open(os.path.join(SP, "timeline.json"), "w"), ensure_ascii=False, indent=1)

# ---------- visuals ----------
GREEN1, GREEN2 = (22, 110, 52), (28, 128, 60)
WHITE, YEL, RED, BLUE, DARK = (255, 255, 255), (255, 214, 0), (230, 50, 50), (40, 110, 240), (12, 20, 16)
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x): x = max(0, min(1, x)); return 1 + 0.25 * math.sin(math.pi * x) * (1 - x) if x < 1 else 1

def grass():
    im = Image.new("RGB", (W, H), GREEN1); d = ImageDraw.Draw(im)
    for i in range(0, H, 160):
        if (i // 160) % 2: d.rectangle([0, i, W, i + 160], fill=GREEN2)
    return im
GRASS = grass()
VIG = Image.new("L", (W, H), 0)
dv = ImageDraw.Draw(VIG)
for r in range(40):
    dv.rectangle([r * 6, r * 9, W - r * 6, H - r * 9], outline=int(150 * (1 - r / 40)))
VIG = VIG.filter(ImageFilter.GaussianBlur(40))

def ctext(d, y, txt, size, fill=WHITE, stroke=8, sc=(0, 0, 0), x=W // 2, bold=True):
    f = F(size, bold)
    d.text((x, y), txt, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sc)

def wrap(txt, f, maxw, d):
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        tst = (cur + " " + w_).strip()
        if d.textlength(tst, font=f) <= maxw: cur = tst
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def chunks(cap, s, e):
    words = cap.split(); out = []; cur = []
    for w_ in words:
        cur.append(w_)
        if len(" ".join(cur)) > 26 or w_[-1] in ".:!?," and len(cur) >= 3:
            out.append(" ".join(cur)); cur = []
    if cur:
        if out and len(" ".join(cur)) < 8: out[-1] += " " + " ".join(cur)
        else: out.append(" ".join(cur))
    tot = sum(len(c) for c in out); res = []; t0 = s
    for c in out:
        d_ = (e - s) * len(c) / tot; res.append((c, t0, t0 + d_)); t0 += d_
    return res

CAPS = []
for _, _, _, caps in timeline:
    for c, s, e in caps: CAPS += chunks(c, s, e)

def draw_caption(im, tnow):
    for c, s, e in CAPS:
        if s <= tnow < e:
            d = ImageDraw.Draw(im); f = F(64)
            lines = wrap(c, f, 900, d)
            k = ease((tnow - s) / 0.12); y0 = 1330
            for i, ln in enumerate(lines):
                sz = int(64 * (0.85 + 0.15 * k))
                ctext(d, y0 + i * 80, ln, sz, fill=YEL if i == 0 else WHITE, stroke=9)
            return

def player(d, x, y, col, r=34, label=None, glow=None):
    if glow: d.ellipse([x - r - 14, y - r - 14, x + r + 14, y + r + 14], fill=glow)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=WHITE, width=5)
    if label: d.text((x, y), label, font=F(30), fill=WHITE, anchor="mm")

def ball(d, x, y, r=18):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=(0, 0, 0), width=3)
    d.regular_polygon((x, y, r * 0.45), 5, fill=(0, 0, 0))

def pitch_board(d, top=300, bot=1180):
    # half pitch, goal at top
    d.rectangle([60, top, W - 60, bot], outline=WHITE, width=6)
    d.rectangle([250, top, W - 250, top + 260], outline=WHITE, width=5)
    d.rectangle([390, top, W - 390, top + 100], outline=WHITE, width=5)
    d.rectangle([440, top - 40, W - 440, top], outline=WHITE, width=6)
    d.arc([380, bot - 160, W - 380, bot + 160], 180, 360, fill=WHITE, width=5)

def title(d, txt, tl, col=YEL):
    k = ease(tl / 0.4)
    ctext(d, 170 - int(60 * (1 - k)), txt, 76, fill=col, stroke=10)

def lerp(a, b, k): return a + (b - a) * k

def scene_frame(scene, tl, dur, tnow):
    im = GRASS.copy(); d = ImageDraw.Draw(im)
    if scene == "hook":
        s = pop(tl / 0.6) * ease(tl / 0.5)
        if tl > 0.05:
            ctext(d, 560, "ABSEITS?!", max(10, int(150 * s)), fill=YEL, stroke=14)
        ang = ease((tl - 5.5) / 0.6) if tl > 5.5 else 0
        fx, fy = 540, 1000
        ex, ey = fx + int(260 * math.sin(math.radians(-20 + 50 * ang))), fy - int(260 * math.cos(math.radians(-20 + 50 * ang)) * ang + 120 * (1 - ang))
        d.line([fx, fy, ex, ey], fill=(60, 40, 20), width=14)
        wav = 18 * math.sin(tnow * 8) * ang
        d.polygon([(ex, ey), (ex + 170, ey + 20 + wav), (ex + 150, ey + 120 + wav), (ex - 5, ey + 100)], fill=YEL, outline=(0, 0, 0))
        d.polygon([(ex, ey), (ex + 85, ey + 10 + wav / 2), (ex + 75, ey + 60 + wav / 2), (ex - 2, ey + 50)], fill=RED)
        ctext(d, 240, "Fußball erklärt", 58, stroke=7)
    elif scene == "rule":
        k = pop(tl / 0.5)
        r = int(230 * k)
        d.ellipse([540 - r, 620 - r, 540 + r, 620 + r], outline=YEL, width=16)
        ctext(d, 570, "REGEL", int(70 * k), fill=YEL)
        ctext(d, 680, "11", int(170 * k), fill=WHITE, stroke=12)
        ctext(d, 990, "Die meistdiskutierte", 60, stroke=7)
        ctext(d, 1070, "Regel im Fußball", 60, stroke=7)
        title(d, "Fußball erklärt #1", tl)
    elif scene == "park":
        title(d, "Die Grundidee", tl)
        pitch_board(d)
        player(d, 540, 350, (240, 160, 0), label="TW")
        x = lerp(540, 640, ease((tl - 1.0) / 1.2))
        player(d, x, lerp(900, 380, ease((tl - 1.0) / 1.2)), RED, label="9")
        ball(d, 300, 1050)
        if tl > 4:
            k = pop((tl - 4) / 0.5)
            c = (640, 390); L = int(110 * k)
            d.line([c[0] - L, c[1] - L, c[0] + L, c[1] + L], fill=RED, width=26)
            d.line([c[0] - L, c[1] + L, c[0] + L, c[1] - L], fill=RED, width=26)
            ctext(d, 620, "Torwart-Parken? Nö!", 62, stroke=8)
    elif scene in ("line", "moment"):
        title(d, "Wann ist es Abseits?" if scene == "line" else "Moment der Ballabgabe!", tl)
        pitch_board(d)
        defs = [(540, 345, (240, 160, 0), "TW"), (330, 640, BLUE, "4"), (760, 690, BLUE, "5")]
        lineY = 640
        if scene == "line":
            for x, y, c, l in defs: player(d, x, y, c, label=l)
            k = ease((tl - 3.0) / 1.0)
            if k > 0:
                for xx in range(60, int(lerp(60, W - 60, k)), 40):
                    d.line([xx, lineY, xx + 24, lineY], fill=YEL, width=8)
            ball(d, 260, 1000); player(d, 300, 1040, RED, label="8")
            hot = tl > 5.5
            player(d, 620, 520, RED, label="9", glow=(255, 80, 80) if hot and int(tnow * 4) % 2 else None)
            if tl > 3.5:
                d.text((70, lineY - 60), "Vorletzter Gegenspieler", font=F(42), fill=YEL, stroke_width=6, stroke_fill=(0, 0, 0))
            if hot:
                ctext(d, 450, "ABSEITS", 64, fill=RED, x=820, stroke=8)
            if dur - tl < dur * 0.45:
                                d.text((600, 330), "← letzter = Torwart", font=F(34), fill=WHITE, stroke_width=6, stroke_fill=(0, 0, 0))
        else:
            for x, y, c, l in defs: player(d, x, y, c, label=l)
            for xx in range(60, W - 60, 40): d.line([xx, lineY, xx + 24, lineY], fill=YEL, width=8)
            passT = 3.0
            if tl < passT:
                bx, by = 300, 1000
            else:
                k = ease((tl - passT) / 2.2); bx, by = lerp(300, 650, k), lerp(1000, 470, k)
            player(d, 300, 1040, RED, label="8")
            sy = 720 if tl < passT + 0.2 else lerp(720, 470, ease((tl - passT - 0.2) / 2.0))
            player(d, 600, sy, RED, label="9")
            ball(d, bx, by)
            if passT <= tl < passT + 0.25:
                im.paste((255, 255, 255), [0, 0, W, H], Image.new("L", (W, H), 120))
                d = ImageDraw.Draw(im)
            if passT <= tl < passT + 1.6:
                ctext(d, 900, "PASS!", 110, fill=YEL, stroke=12)
            if tl > passT + 2.5:
                k = pop((tl - passT - 2.5) / 0.5)
                d.ellipse([540 - 70 * k, 860 - 70 * k, 540 + 70 * k, 860 + 70 * k], fill=(30, 170, 70), outline=WHITE, width=6)
                d.line([505, 860, 530, 890, 580, 830], fill=WHITE, width=16)
                ctext(d, 990, "KEIN ABSEITS", 70, fill=WHITE, stroke=9)
    elif scene == "except":
        title(d, "Kein Abseits bei …", tl)
        items = ["Eigene Hälfte", "Einwurf", "Abstoß", "Eckstoß", "Gleiche Höhe"]
        times = [2.0, 6.0, 7.0, 8.0, 10.5]
        caps = [c for c in timeline if c[0] == "except"][0][3]
        s0 = timeline[[x[0] for x in timeline].index("except")][1]
        times = [caps[1][1] - s0, caps[2][1] - s0 + 1.0, caps[2][1] - s0 + 1.8, caps[2][1] - s0 + 2.6, caps[3][1] - s0 + 0.5]
        for i, (it, ti) in enumerate(zip(items, times)):
            if tl < ti: continue
            k = ease((tl - ti) / 0.35); y = 360 + i * 170
            x0 = int(lerp(-600, 110, k))
            d.rounded_rectangle([x0, y, x0 + 860, y + 130], 30, fill=(0, 0, 0, 0), outline=WHITE, width=5)
            d.rounded_rectangle([x0 + 6, y + 6, x0 + 854, y + 124], 26, fill=(15, 60, 30))
            d.ellipse([x0 + 25, y + 25, x0 + 105, y + 105], fill=(30, 170, 70))
            d.line([x0 + 45, y + 65, x0 + 62, y + 85, x0 + 90, y + 45], fill=WHITE, width=10)
            d.text((x0 + 140, y + 65), it, font=F(60), fill=WHITE, anchor="lm")
    elif scene == "active":
        title(d, "Erst strafbar, wenn …", tl)
        ctext(d, 330, "Abseits stehen ≠ verboten", 56, stroke=7)
        items = [("⚽", "Ball spielen"), ("✋", "Gegner stören"), ("★", "Vorteil ziehen")]
        caps = [c for c in timeline if c[0] == "active"][0][3]
        s0 = [x for x in timeline if x[0] == "active"][0][1]
        times = [caps[2][1] - s0, caps[2][1] - s0 + 2.0, caps[3][1] - s0]
        for i, ((ic, it), ti) in enumerate(zip(items, times)):
            if tl < ti: continue
            k = pop((tl - ti) / 0.5); y = 480 + i * 230
            cx = 540
            w2 = int(420 * k)
            d.rounded_rectangle([cx - w2, y, cx + w2, y + 190], 36, fill=(255, 255, 255), outline=(0, 0, 0), width=4)
            d.text((cx - w2 + 60, y + 95), f"{i + 1}", font=F(int(90 * k)), fill=RED, anchor="lm")
            d.text((cx - w2 + 170, y + 95), it, font=F(int(64 * k)), fill=DARK, anchor="lm")
    elif scene == "body":
        title(d, "Was zählt?", tl)
        cx, top = 540, 380
        caps = [c for c in timeline if c[0] == "body"][0][3]
        s0 = [x for x in timeline if x[0] == "body"][0][1]
        ok = tl > caps[1][1] - s0
        no = tl > caps[2][1] - s0
        g = (60, 220, 100) if ok else WHITE
        armc = (120, 120, 120) if no else WHITE
        d.ellipse([cx - 70, top, cx + 70, top + 140], fill=g, outline=(0, 0, 0), width=5)
        d.rounded_rectangle([cx - 110, top + 160, cx + 110, top + 520], 40, fill=g, outline=(0, 0, 0), width=5)
        d.line([cx - 115, top + 200, cx - 230, top + 480], fill=armc, width=50)
        d.line([cx + 115, top + 200, cx + 230, top + 480], fill=armc, width=50)
        d.line([cx - 60, top + 520, cx - 90, top + 860], fill=g, width=60)
        d.line([cx + 60, top + 520, cx + 90, top + 860], fill=g, width=60)
        if ok:
            ctext(d, top + 70, "", 10)
            d.text((cx + 260, top + 60), "Kopf ✓", font=F(48), fill=(60, 220, 100), stroke_width=6, stroke_fill=(0, 0, 0))
            d.text((cx + 260, top + 560), "Füße ✓", font=F(48), fill=(60, 220, 100), stroke_width=6, stroke_fill=(0, 0, 0))
            d.text((60, top + 560), "Rumpf ✓", font=F(48), fill=(60, 220, 100), stroke_width=6, stroke_fill=(0, 0, 0))
        if no:
            d.text((40, top + 260), "Arme ✗", font=F(48), fill=(255, 120, 120), stroke_width=6, stroke_fill=(0, 0, 0))
        if tl > caps[3][1] - s0:
            for xx in range(60, W - 60, 40): d.line([xx, top + 200, xx + 24, top + 200], fill=YEL, width=7)
            d.text((cx + 250, top + 150), "Schulter", font=F(44), fill=YEL, stroke_width=6, stroke_fill=(0, 0, 0))
    elif scene == "tech":
        im = Image.new("RGB", (W, H), (10, 16, 30)); d = ImageDraw.Draw(im)
        for i in range(0, H, 60): d.line([0, i, W, i], fill=(20, 40, 70), width=1)
        for i in range(0, W, 60): d.line([i, 0, i, H], fill=(20, 40, 70), width=1)
        title(d, "Abseits-Technik", tl, col=(80, 220, 255))
        d.arc([-200, 230, W + 200, 900], 200, 340, fill=(140, 160, 190), width=14)
        cams = [(150, 420), (330, 330), (540, 300), (750, 330), (930, 420)]
        for i, (x, y) in enumerate(cams):
            d.rectangle([x - 30, y - 18, x + 30, y + 18], fill=(200, 200, 210)); d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(40, 40, 60))
        pts = [(300, 900), (520, 860), (760, 940), (420, 1100), (650, 1080)]
        for i, (x, y) in enumerate(pts):
            x += 30 * math.sin(tnow * 1.3 + i); y += 20 * math.cos(tnow * 1.1 + i)
            for cx_, cy_ in cams:
                if (int(tnow * 3) + i) % 5 == cams.index((cx_, cy_)):
                    d.line([cx_, cy_, x, y], fill=(80, 220, 255), width=2)
            col = RED if i % 2 == 0 else BLUE
            player(d, x, y, col, r=30)
            for j in range(4):
                d.ellipse([x - 4 + 14 * math.cos(j * 1.57 + tnow), y - 4 + 14 * math.sin(j * 1.57 + tnow), x + 4 + 14 * math.cos(j * 1.57 + tnow), y + 4 + 14 * math.sin(j * 1.57 + tnow)], fill=(80, 220, 255))
        bx, by = 540, 760
        ball(d, bx, by, 30)
        for j in range(3):
            r = 40 + ((tnow * 80 + j * 40) % 120)
            d.ellipse([bx - r, by - r, bx + r, by + r], outline=(80, 220, 255), width=3)
        ctext(d, 1200, "Sensor im Ball erkennt jeden Kontakt", 44, fill=(80, 220, 255), stroke=6)
    elif scene == "flag":
        title(d, "FUN FACT", tl)
        ctext(d, 300, "Fahne bleibt unten?", 60, stroke=7)
        caps = [c for c in timeline if c[0] == "flag"][0][3]
        s0 = [x for x in timeline if x[0] == "flag"][0][1]
        up = tl > caps[4][1] - s0 + 2.5
        fx, fy = 540, 900
        ex, ey = (fx + 40, fy + 220) if not up else (fx + 60, fy - 300)
        d.line([fx, fy, ex, ey], fill=(60, 40, 20), width=14)
        d.polygon([(ex, ey), (ex + 150, ey + 30), (ex + 130, ey + 120), (ex - 5, ey + 90)], fill=YEL, outline=(0, 0, 0))
        if tl > caps[4][1] - s0:
            k = pop((tl - (caps[4][1] - s0)) / 0.5)
            d.rounded_rectangle([540 - 260 * k, 450, 540 + 260 * k, 620], 30, fill=(20, 20, 20), outline=(80, 220, 255), width=6)
            ctext(d, 535, "VAR-CHECK", int(80 * k), fill=(80, 220, 255), stroke=0)
        else:
            sec = int(tl) % 60
            ctext(d, 540, f"Spiel läuft … 0:{sec:02d}", 60, fill=WHITE, stroke=7)
    elif scene == "outro":
        title(d, "Merk dir:", tl)
        items = ["Moment der Ballabgabe", "Vorletzter Gegenspieler", "Aktiv eingreifen"]
        caps = [c for c in timeline if c[0] == "outro"][0][3]
        s0 = [x for x in timeline if x[0] == "outro"][0][1]
        t1 = caps[1][1] - s0; t2 = caps[1][2] - s0
        for i, it in enumerate(items):
            ti = t1 + (t2 - t1) * i / 3
            if tl < ti: continue
            k = ease((tl - ti) / 0.3); y = 330 + i * 170
            d.ellipse([90, y, 200, y + 110], fill=(30, 170, 70), outline=WHITE, width=5)
            d.line([118, y + 55, 140, y + 80, 175, y + 30], fill=WHITE, width=12)
            d.text((int(lerp(1100, 230, k)), y + 55), it, font=F(56), fill=WHITE, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        if tl > caps[3][1] - s0:
            k = pop((tl - (caps[3][1] - s0)) / 0.5)
            ctext(d, 940, "Morgen: Handspiel ✋", int(66 * k), fill=YEL, stroke=8)
            w2 = int(240 * k)
            d.rounded_rectangle([540 - w2, 1050, 540 + w2, 1170], 60, fill=(254, 44, 85))
            ctext(d, 1110, "+ Folgen", int(64 * k), stroke=0)
    return im

def frame(tnow):
    for scene, s, e, _ in timeline:
        if s <= tnow < e or (scene == "outro" and tnow >= s):
            tl, dur = tnow - s, e - s; break
    im = scene_frame(scene, tl, dur, tnow)
    # gentle punch-in zoom for energy
    z = 1.0 + 0.03 * min(1, tl / max(dur, 0.1))
    if z > 1.001:
        cw, ch = int(W / z), int(H / z)
        im = im.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
    # transition flash
    if tl < 0.15 and tnow > 0.2:
        im = Image.blend(im, Image.new("RGB", (W, H), WHITE), 0.5 * (1 - tl / 0.15))
    im.paste((0, 0, 0), [0, 0, W, H], VIG)
    draw_caption(im, tnow)
    # progress bar
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, int(W * tnow / TOTAL), 12], fill=YEL)
    return im

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "preview":
        for ts in [float(x) for x in sys.argv[3].split(",")]:
            frame(ts).save(os.path.join(SP, f"prev_{ts:06.1f}.png"))
        sys.exit()
    nfr = int(TOTAL * FPS)
    vid = os.path.join(SP, "video_noaudio.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(nfr):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 600 == 0: print("frame", i, "/", nfr, flush=True)
    p.stdin.close(); p.wait()
    print("TOTAL", TOTAL)
