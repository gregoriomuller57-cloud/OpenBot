import json, math, os, subprocess, wave, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.abspath(__file__))
OUT = "/home/user/OpenBot/fussball-video/2026-12-25-vorteilsregel"
os.makedirs(OUT, exist_ok=True)
VOICE = "/tmp/voices/de-thorsten-low.onnx"
W, H, FPS = 1080, 1920, 25
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F = lambda s, b=True: ImageFont.truetype(B if b else R, s)

GREEN1, GREEN2 = (34, 120, 60), (40, 135, 68)
DARK = (14, 20, 30)
YEL = (255, 210, 0)
RED = (230, 45, 45)
WHITE = (255, 255, 255)
BLUE = (40, 120, 255)

# Szenen: (id, [Sätze])
SCENES = [
 ("hook", ["Stell dir vor: Dein Stürmer wird gefoult.",
           "Der Schiri pfeift nicht, und das ganze Stadion rastet aus.",
           "Aber Moment! Er streckt beide Arme nach vorne.",
           "Was heißt das? Genau darum geht's heute: die Vorteilsregel."]),
 ("boxing", ["Passt übrigens perfekt zu Weihnachten.",
             "Morgen ist Boxing Day, und in England wird traditionell voll durchgespielt, während die Bundesliga Winterpause macht.",
             "Volle Stadien, viele Spiele, und ganz sicher die ein oder andere Vorteilsszene. Also, pass auf."]),
 ("regel", ["Der Vorteil steht in Regel fünf, bei den Aufgaben des Schiedsrichters.",
            "Ganz einfach gesagt: Wird eine Mannschaft gefoult, ist aber trotzdem besser dran, wenn's weiterläuft, dann lässt der Schiri laufen.",
            "Denn mal ehrlich, was bringt dir ein Freistoß an der Mittellinie, wenn dein Kollege gerade alleine aufs Tor zuläuft?",
            "Eben. Gar nichts."]),
 ("signal", ["Das Zeichen dafür kennst du bestimmt: Beide Arme nach vorne gestreckt.",
             "So nach dem Motto: Weiter, weiter!",
             "Oft ruft er's auch noch laut dazu: Vorteil!"]),
 ("sekunden", ["Und jetzt kommt der Teil, den viele nicht kennen.",
               "Der Schiri darf den Vorteil wieder zurücknehmen.",
               "Wenn der erwartete Vorteil nicht sofort oder innerhalb von ein paar Sekunden kommt, zum Beispiel weil der Ball direkt wieder weg ist, dann pfeift er nachträglich.",
               "Und es gibt doch noch den Freistoß für das ursprüngliche Foul.",
               "Nach einer Minute geht das aber nicht mehr. Dann ist die Chance vorbei."]),
 ("karten", ["Und was ist mit der Karte? Die ist nicht vergessen!",
             "War das Foul eigentlich Gelb oder Rot wert, holt der Schiri das in der nächsten Spielunterbrechung nach.",
             "Kleiner Sonderfall: Hat das Foul eine klare Torchance verhindert, und der Schiri lässt trotzdem Vorteil laufen, dann gibt's statt Rot nur Gelb.",
             "Die Chance wurde ja nicht wirklich zerstört."]),
 ("brutal", ["Und bei richtig groben Fouls?",
             "Da soll der Schiri eher abpfeifen und sich um den Spieler und die Strafe kümmern.",
             "Außer, es läuft gerade eine glasklare Torchance. Dann darf er auch da kurz laufen lassen."]),
 ("outro", ["Also merk dir: Arme nach vorne heißt nicht, der Schiri hat nichts gesehen.",
            "Er hat's gesehen. Er gönnt deinem Team nur was Besseres.",
            "Morgen erklär ich dir die nächste Sache rund um den Fußball.",
            "Folgen nicht vergessen, und frohe Weihnachten!"]),
]

# ---------- Audio ----------
def tts(text, path, ls):
    subprocess.run(["python3", "-m", "piper", "-m", VOICE, "-f", path,
                    "--length-scale", str(ls), "--noise-scale", "0.7", "--noise-w-scale", "0.9",
                    "--sentence-silence", "0"],
                   input=text.encode(), check=True, stderr=subprocess.DEVNULL)

def wav_len(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()

random.seed(7)
timeline = []  # (scene, sentence, start, end)
parts = []
t = 0.6
parts.append(("sil", 0.6))
for si, (sid, sents) in enumerate(SCENES):
    for k, s in enumerate(sents):
        p = f"{S}/a_{si}_{k}.wav"
        ls = 1.0 + random.uniform(-0.04, 0.04)  # leicht variierendes Tempo wirkt natürlicher
        tts(s, p, ls)
        d = wav_len(p)
        timeline.append((si, s, t, t + d))
        parts.append((p, d))
        gap = 0.38 if k < len(sents) - 1 else 0.7
        parts.append(("sil", gap))
        t += d + gap
TOTAL = t + 0.8
parts.append(("sil", 0.8))

# Concat via ffmpeg
lst = []
for i, (p, d) in enumerate(parts):
    if p == "sil":
        sp = f"{S}/sil_{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
                        "-t", f"{d:.3f}", sp], check=True)
        p = sp
    lst.append(f"file '{p}'")
open(f"{S}/list.txt", "w").write("\n".join(lst))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{S}/list.txt",
                "-ar", "16000", "-ac", "1", f"{S}/voice_raw.wav"], check=True)
# Stimme wärmer & präsenter machen
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{S}/voice_raw.wav", "-af",
                "aresample=48000,highpass=f=75,equalizer=f=180:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.2:g=2.5,"
                "equalizer=f=7000:t=q:w=1:g=-2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,"
                "aecho=0.8:0.5:22:0.06,loudnorm=I=-15:TP=-1.5:LRA=9",
                f"{S}/voice.wav"], check=True)
# leiser Musikteppich (warme Akkorde) + Pfiff
mus = ("aevalsrc='0.05*(sin(2*PI*130.8*t)+0.7*sin(2*PI*196*t)+0.6*sin(2*PI*261.6*t)+0.4*sin(2*PI*329.6*t))"
       "*(0.75+0.25*sin(2*PI*0.25*t))':s=48000:d=" + f"{TOTAL:.2f}")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", mus, "-af", "lowpass=f=1800,volume=0.5",
                f"{S}/music.wav"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                "aevalsrc='0.5*sin(2*PI*(2900+120*sin(2*PI*28*t))*t)*lt(t\\,0.45)*min(1\\,t*40)':s=48000:d=0.5",
                f"{S}/whistle.wav"], check=True)
whistle_at = timeline[0][3] + 0.05
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{S}/voice.wav", "-i", f"{S}/music.wav",
                "-i", f"{S}/whistle.wav", "-filter_complex",
                f"[2]adelay={int(whistle_at*1000)}|{int(whistle_at*1000)},volume=0.35[w];"
                "[0][1][w]amix=inputs=3:duration=longest:normalize=0[a]", "-map", "[a]", "-t", f"{TOTAL:.2f}",
                f"{S}/mix.wav"], check=True)

scene_start = {}
scene_end = {}
for si, s, a, b in timeline:
    scene_start.setdefault(si, a - (0.6 if si == 0 else 0.35))
    scene_end[si] = b + 0.35
scene_start[0] = 0
json.dump({"timeline": timeline, "total": TOTAL}, open(f"{S}/timeline.json", "w"), ensure_ascii=False, indent=1)

# ---------- Grafik-Helfer ----------
def ease(x):
    x = max(0, min(1, x)); return x * x * (3 - 2 * x)

def ctext(d, y, txt, size, fill=WHITE, stroke=0, sfill=(0, 0, 0), bold=True):
    f = F(size, bold)
    w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)

def wrap(d, txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for wd in words:
        tst = (cur + " " + wd).strip()
        if d.textlength(tst, font=f) <= maxw: cur = tst
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def bg(color_top=(10, 30, 22), color_bot=(6, 12, 20)):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 8):
        k = y / H
        c = tuple(int(color_top[i] * (1 - k) + color_bot[i] * k) for i in range(3))
        d.rectangle([0, y, W, y + 8], fill=c)
    return im

BG = bg()

def pitch(d, x0, y0, x1, y1):
    n = 8
    for i in range(n):
        yy = y0 + (y1 - y0) * i / n
        d.rectangle([x0, yy, x1, yy + (y1 - y0) / n], fill=GREEN1 if i % 2 else GREEN2)
    lw = 5
    d.rectangle([x0 + 20, y0 + 20, x1 - 20, y1 - 20], outline=WHITE, width=lw)
    my = (y0 + y1) / 2
    d.line([x0 + 20, my, x1 - 20, my], fill=WHITE, width=lw)
    cx = (x0 + x1) / 2
    d.ellipse([cx - 90, my - 90, cx + 90, my + 90], outline=WHITE, width=lw)
    # Strafraum oben
    d.rectangle([cx - 230, y0 + 20, cx + 230, y0 + 190], outline=WHITE, width=lw)
    d.rectangle([cx - 100, y0 + 20, cx + 100, y0 + 80], outline=WHITE, width=lw)
    d.rectangle([cx - 60, y0 + 2, cx + 60, y0 + 20], outline=WHITE, width=lw)
    d.rectangle([cx - 230, y1 - 190, cx + 230, y1 - 20], outline=WHITE, width=lw)

def player(d, x, y, col, label=None, r=30):
    d.ellipse([x - r + 4, y - r + 8, x + r + 4, y + r + 8], fill=(0, 0, 0, 90))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=WHITE, width=4)
    if label:
        f = F(26); w = d.textlength(label, font=f)
        d.text((x - w / 2, y - 15), label, font=f, fill=WHITE)

def ball(d, x, y, r=13):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=(0, 0, 0), width=3)

def lerp(a, b, k): return a + (b - a) * k

def arrow(d, x0, y0, x1, y1, col=YEL, w=8):
    d.line([x0, y0, x1, y1], fill=col, width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    for s in (2.6, -2.6):
        d.line([x1, y1, x1 + 34 * math.cos(ang + s), y1 + 34 * math.sin(ang + s)], fill=col, width=w)

def pill(d, x, y, txt, size, fill, tcol=DARK, pad=22):
    f = F(size); w = d.textlength(txt, font=f)
    if x is None: x = (W - w) / 2 - pad
    d.rounded_rectangle([x, y, x + w + 2 * pad, y + size + 2 * pad * 0.8], radius=(size + pad) // 2, fill=fill)
    d.text((x + pad, y + pad * 0.7), txt, font=f, fill=tcol)

def card(im, x, y, col, ang, w=170, h=240):
    c = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(c)
    cd.rounded_rectangle([20, 20, 20 + w, 20 + h], radius=18, fill=col + (255,), outline=WHITE, width=5)
    c = c.rotate(ang, expand=True, resample=Image.BICUBIC)
    im.paste(c, (int(x - c.width / 2), int(y - c.height / 2)), c)

def referee(d, cx, cy, arms_k, scale=1.0, col=(20, 20, 20)):
    s = scale
    # Kopf
    d.ellipse([cx - 55 * s, cy - 260 * s, cx + 55 * s, cy - 150 * s], fill=(240, 200, 160), outline=WHITE, width=4)
    # Körper (Trikot)
    d.rounded_rectangle([cx - 85 * s, cy - 145 * s, cx + 85 * s, cy + 90 * s], radius=int(30 * s), fill=col, outline=WHITE, width=4)
    d.text((cx - 35 * s, cy - 110 * s), "SR", font=F(int(52 * s)), fill=YEL)
    # Beine
    d.rectangle([cx - 70 * s, cy + 90 * s, cx - 15 * s, cy + 260 * s], fill=col)
    d.rectangle([cx + 15 * s, cy + 90 * s, cx + 70 * s, cy + 260 * s], fill=col)
    # Arme: von unten (k=0) nach vorne/schräg hoch (k=1)
    for side in (-1, 1):
        sx, sy = cx + side * 85 * s, cy - 120 * s
        a0 = math.radians(95)  # hängend
        a1 = math.radians(-20)
        a = lerp(a0, a1, arms_k)
        ex = sx + side * 200 * s * math.cos(a)
        ey = sy + 200 * s * math.sin(a)
        d.line([sx, sy, ex, ey], fill=col, width=int(46 * s))
        d.ellipse([ex - 26 * s, ey - 26 * s, ex + 26 * s, ey + 26 * s], fill=(240, 200, 160))

# ---------- Szenen ----------
PX0, PY0, PX1, PY1 = 90, 430, 990, 1420

def header(d, txt, col=YEL):
    pill(d, None, 150, txt, 54, col)

def s_hook(im, d, t, dur):
    pitch(d, PX0, PY0, PX1, PY1)
    k = ease(t / 2.4)
    ax, ay = lerp(540, 520, k), lerp(1250, 980, k)
    dx, dy = lerp(330, 500, ease(t / 2.4)), lerp(1050, 990, ease(t / 2.4))
    if t > 2.4:
        k2 = ease((t - 2.6) / 3)
        ax, ay = 520 + 30 * k2, 980 - 340 * k2
        dx, dy = 500 - 15 * ease((t - 2.4) / 0.4), 990 + 20 * ease((t - 2.4) / 0.4)
        bx, by = ax + 35, ay - 35
    else:
        bx, by = ax + 35, ay - 35
    player(d, dx, dy, RED, "4")
    player(d, ax, ay, BLUE, "9")
    ball(d, bx, by)
    if 2.3 < t < 4.2:
        f = F(70); d.text((590, 900), "FOUL!", font=f, fill=YEL, stroke_width=6, stroke_fill=DARK)
    if 4.2 < t < dur * 0.62:
        ctext(d, 1240, "KEIN PFIFF?!", 96, YEL, 7, DARK)
    if t > dur * 0.62:
        k3 = ease((t - dur * 0.62) / 0.8)
        o = Image.new("RGBA", (W, H), (0, 0, 0, int(170 * k3)))
        im.paste(o, (0, 0), o)
        d2 = ImageDraw.Draw(im)
        referee(d2, 540, 1000, ease((t - dur * 0.62) / 1.2), 1.1)
        if t > dur * 0.78:
            ctext(d2, 330, "DIE", 80, WHITE, 6, DARK)
            ctext(d2, 420, "VORTEILSREGEL", 118, YEL, 8, DARK)

def s_boxing(im, d, t, dur):
    # Schnee
    random.seed(3)
    for i in range(140):
        x = (random.random() * W + 20 * math.sin(t + i)) % W
        y = (random.random() * H + t * (40 + random.random() * 80)) % H
        r = 2 + random.random() * 5
        d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 240, 255))
    # Kalenderblatt
    k = ease(t / 0.7)
    y = lerp(-500, 330, k)
    d.rounded_rectangle([290, y, 790, y + 560], radius=40, fill=WHITE)
    d.rounded_rectangle([290, y, 790, y + 150], radius=40, fill=RED)
    d.rectangle([290, y + 100, 790, y + 150], fill=RED)
    ctext(d, y + 35, "DEZEMBER", 66, WHITE)
    ctext(d, y + 170, "26", 280, DARK)
    if t > 1.0:
        ctext(d, 930, "BOXING DAY", 120, YEL, 8, DARK)
    if t > dur * 0.3:
        pill(d, 110, 1110, "England: volles Programm", 50, (60, 200, 120))
        pill(d, 110, 1230, "Bundesliga: Winterpause", 50, (170, 190, 220))

def s_regel(im0, d0, t, dur):
    header(d0, "REGEL 5  ·  DER SCHIEDSRICHTER")
    im = Image.new("RGB", (W, H), DARK); d = ImageDraw.Draw(im)
    pitch(d, PX0, PY0, PX1, PY1)
    T1 = dur * 0.25
    # Foul an der Mittellinie, Pass auf freien Mitspieler
    player(d, 440, 940, RED, "6")
    player(d, 520, 925, BLUE, "8")
    k = ease((t - T1) / 1.2)
    kr = ease((t - T1) / (dur * 0.6))
    rx, ry = 760, lerp(860, 560, kr)
    player(d, rx, ry, BLUE, "11")
    if t < T1:
        ball(d, 555, 905)
    else:
        bx, by = lerp(555, rx, k), lerp(905, ry - 40, k)
        if k >= 1: bx, by = rx + 10, ry - 45
        ball(d, bx, by)
        arrow(d, 560, 900, 740, 660, (255, 255, 255), 5)
    if t > 0.6:
        f = F(56); d.text((300, 990), "FOUL", font=f, fill=YEL, stroke_width=5, stroke_fill=DARK)
    if t > dur * 0.45:
        pass
    if True:
        lay = im.crop((PX0, PY0, PX1, PY1)); sc = 0.8
        lay = lay.resize((int(lay.width * sc), int(lay.height * sc)))
        im0.paste(lay, ((W - lay.width) // 2, 270))
        d = d0
    if t > dur * 0.45:
        y0 = 1110
        d.rounded_rectangle([90, y0, 520, y0 + 230], radius=30, fill=(60, 20, 25))
        d.rounded_rectangle([560, y0, 990, y0 + 230], radius=30, fill=(15, 60, 35))
        d.text((125, y0 + 30), "Freistoß", font=F(56), fill=WHITE)
        d.text((125, y0 + 110), "an der Mittellinie", font=F(36, False), fill=(230, 200, 200))
        d.text((595, y0 + 30), "Konter", font=F(56), fill=WHITE)
        d.text((595, y0 + 110), "allein aufs Tor", font=F(36, False), fill=(200, 240, 210))
        d.text((420, y0 + 150), "✗", font=F(70), fill=RED)
        d.text((890, y0 + 150), "✓", font=F(70), fill=(80, 230, 120))

def s_signal(im, d, t, dur):
    header(d, "DAS ZEICHEN")
    a = 0.5 + 0.5 * math.sin(min(t, dur) * 1.6 - 1.6)
    referee(d, 540, 990, ease(t / 1.0) if t < 1.6 else 0.85 + 0.15 * a, 1.2)
    if t > 0.8:
        arrow(d, 260, 600, 160, 480, YEL, 10)
        arrow(d, 820, 600, 920, 480, YEL, 10)
        ctext(d, 290, "Beide Arme nach vorne", 60, WHITE, 4, DARK)
    if dur * 0.35 < t <= dur * 0.65:
        ctext(d, 1290, "„Weiter, weiter!“", 80, WHITE, 6, DARK)
    if t > dur * 0.65:
        s = 1 + 0.06 * math.sin(t * 9)
        ctext(d, 1270, "VORTEIL!", int(140 * s), YEL, 9, DARK)

def s_sekunden(im, d, t, dur):
    header(d, "WIE LANGE GILT DER VORTEIL?")
    ctext(d, 330, "Der Schiri kann ihn zurücknehmen", 50, WHITE, 4, DARK)
    cx, cy, r = 540, 690, 230
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(25, 35, 50), outline=(70, 90, 120), width=10)
    T0 = dur * 0.25
    span = dur * 0.35
    k = max(0, min(1, (t - T0) / span))
    if k > 0:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * k, fill=YEL if k < 1 else RED, width=26)
    txt = "ein paar" if k < 1 else "PFIFF!"
    ctext(d, cy - 90, txt, 74 if k < 1 else 100, WHITE if k < 1 else RED, 5, DARK)
    if k < 1: ctext(d, cy + 10, "Sekunden", 74, WHITE, 5, DARK)
    if t > T0 + span + 0.2:
        pill(d, None, 980, "Freistoß fürs ursprüngliche Foul", 52, YEL)
    if t > dur * 0.83:
        d.rounded_rectangle([140, 1130, 940, 1340], radius=30, fill=(60, 20, 25))
        ctext(d, 1160, "Nach 1 Minute?", 62, WHITE)
        ctext(d, 1250, "Zu spät. Chance vorbei.", 54, (255, 170, 170), bold=False)

def s_karten(im, d, t, dur):
    header(d, "UND DIE KARTE?")
    k = ease(t / 0.8)
    card(im, lerp(-200, 380, k), 540, YEL, 12)
    card(im, lerp(1300, 700, k), 540, RED, -10)
    d = ImageDraw.Draw(im)
    if t > dur * 0.12:
        ctext(d, 760, "wird nachgeholt:", 60, WHITE, 4, DARK)
        ctext(d, 840, "bei der nächsten Unterbrechung", 52, YEL, 4, DARK)
    if t > dur * 0.42:
        y0 = 950
        d.rounded_rectangle([90, y0, 990, y0 + 440], radius=36, fill=(25, 35, 50), outline=YEL, width=5)
        ctext(d, y0 + 30, "SONDERFALL", 54, YEL)
        ctext(d, y0 + 105, "Klare Torchance verhindert,", 46, WHITE, bold=False)
        ctext(d, y0 + 160, "aber Vorteil gespielt", 46, WHITE, bold=False)
        if t > dur * 0.58:
            card(im, 360, y0 + 320, RED, 0, 90, 130)
            card(im, 720, y0 + 320, YEL, 0, 90, 130)
            d = ImageDraw.Draw(im)
            arrow(d, 450, y0 + 320, 630, y0 + 320, WHITE, 9)

def s_brutal(im, d, t, dur):
    header(d, "AUSNAHME", RED)
    k = ease(t / 0.6)
    cx, cy, r = 540, 620, 280 * (0.6 + 0.4 * k)
    d.polygon([(cx, cy - r), (cx + r * 1.05, cy + r * 0.8), (cx - r * 1.05, cy + r * 0.8)], fill=YEL, outline=DARK)
    ctext(d, cy - r * 0.35, "!", int(260 * (0.6 + 0.4 * k)), DARK)
    if t > dur * 0.15:
        ctext(d, 940, "Grobes Foulspiel", 80, WHITE, 6, DARK)
        ctext(d, 1045, "lieber abpfeifen", 66, RED, 5, DARK)
    if t > dur * 0.55:
        pill(d, None, 1200, "außer: glasklare Torchance", 54, (60, 200, 120))

def s_outro(im, d, t, dur):
    referee(d, 540, 560, 0.85 + 0.15 * math.sin(t * 2), 0.75)
    lines = [("Arme nach vorne ≠ nichts gesehen", 0.0), ("Vorteil = Spiel läuft weiter", 0.12),
             ("Kein Vorteil? Pfiff wird nachgeholt", 0.24), ("Karte kommt später trotzdem", 0.36)]
    for i, (ln, st) in enumerate(lines):
        if t > dur * st:
            kk = ease((t - dur * st) / 0.5)
            y = 820 + i * 100
            d.rounded_rectangle([lerp(-900, 70, kk), y, lerp(-900, 70, kk) + 940, y + 86], radius=22, fill=(25, 35, 50))
            d.text((lerp(-900, 70, kk) + 30, y + 18), ln, font=F(44), fill=WHITE)
    if t > dur * 0.62:
        pill(d, None, 1240, "FOLGEN = jeden Tag eine neue Regel", 46, YEL)
    if t > dur * 0.8:
        ctext(d, 150, "Frohe Weihnachten!", 70, (255, 120, 120), 6, DARK)

RENDER = [s_hook, s_boxing, s_regel, s_signal, s_sekunden, s_karten, s_brutal, s_outro]

def scene_at(tt):
    for si in range(len(SCENES)):
        end = scene_start[si + 1] if si + 1 < len(SCENES) else TOTAL
        if tt < end: return si, tt - scene_start[si], end - scene_start[si]
    return len(SCENES) - 1, tt - scene_start[len(SCENES) - 1], TOTAL - scene_start[len(SCENES) - 1]

def subtitle(im, tt):
    cur = None
    for si, s, a, b in timeline:
        if a - 0.1 <= tt <= b + 0.25: cur = (s, a, b)
    if not cur: return
    s, a, b = cur
    d = ImageDraw.Draw(im, "RGBA")
    f = F(50)
    words_all = s.split()
    n = len(words_all)
    nch = max(1, math.ceil(n / 7))
    per = math.ceil(n / nch)
    chunks = [" ".join(words_all[i:i + per]) for i in range(0, n, per)]
    tot = sum(len(c) for c in chunks)
    acc, ci, ca = 0, 0, 0
    pr = (tt - a) / max(0.1, b - a)
    for i, c in enumerate(chunks):
        if pr * tot >= acc: ci = i; ca = acc
        acc += len(c)
    s = chunks[ci]
    a2 = a + (b - a) * ca / tot
    b = a2 + (b - a) * len(s) / tot
    a = a2
    lines = wrap(d, s, f, 900)
    # Wort-Hervorhebung (gleichmäßig verteilt über die Satzdauer)
    words = s.split()
    prog = max(0, min(1, (tt - a) / max(0.1, b - a)))
    widx = int(prog * len(words))
    y = 1470
    d.rounded_rectangle([50, y - 20, W - 50, y + 62 * len(lines) + 10], radius=24, fill=(0, 0, 0, 165))
    n = 0
    for ln in lines:
        ws = ln.split()
        x = (W - d.textlength(ln, font=f)) / 2
        for wd in ws:
            col = YEL if n == widx else WHITE
            d.text((x, y), wd, font=f, fill=col)
            x += d.textlength(wd + " ", font=f)
            n += 1
        y += 62

def progress(d, tt):
    d.rectangle([0, 0, W * tt / TOTAL, 12], fill=YEL)
    d.text((40, 40), "FUSSBALL ERKLÄRT", font=F(34), fill=(255, 255, 255))
    d.text((W - 340, 40), "Regel 5 · Vorteil", font=F(34, False), fill=(200, 210, 220))

nframes = int(TOTAL * FPS)
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-i", f"{S}/mix.wav", "-c:v", "libx264", "-preset", "medium",
                       "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                       "-movflags", "+faststart", f"{OUT}/video_tiktok_vorteilsregel.mp4"], stdin=subprocess.PIPE)
prev_si = -1
for fi in range(nframes):
    tt = fi / FPS
    si, lt, dur = scene_at(tt)
    im = BG.copy()
    d = ImageDraw.Draw(im)
    RENDER[si](im, d, lt, dur)
    d = ImageDraw.Draw(im)
    # Übergang: kurzer Flash am Szenenanfang
    if lt < 0.18 and si > 0:
        o = Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - lt / 0.18))))
        im.paste(o, (0, 0), o)
    progress(ImageDraw.Draw(im), tt)
    subtitle(im, tt)
    ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()

# ---------- Thumbnail / Anzeigebild ----------
im = bg((20, 60, 35), (5, 10, 20))
d = ImageDraw.Draw(im)
pitch(d, 60, 1100, 1020, 1900)
o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(o)
od.rectangle([0, 1100, W, H], fill=(0, 0, 0, 90))
im.paste(o, (0, 0), o)
d = ImageDraw.Draw(im)
referee(d, 540, 1150, 0.85, 1.6)
for (x0, y0, x1, y1) in [(230, 720, 110, 600), (850, 720, 970, 600)]:
    arrow(d, x0, y0, x1, y1, YEL, 14)
pill(d, None, 110, "PFIFF VERGESSEN?", 62, RED, WHITE)
ctext(d, 260, "NEIN!", 190, YEL, 12, DARK)
ctext(d, 470, "DAS IST", 90, WHITE, 8, DARK)
ctext(d, 1520, "VORTEIL", 200, YEL, 14, DARK)
ctext(d, 1760, "Die Regel, die keiner kennt", 54, WHITE, 6, DARK)
im.save(f"{OUT}/anzeigebild_vorteilsregel.jpg", quality=92)
print("TOTAL", TOTAL, "frames", nframes)
