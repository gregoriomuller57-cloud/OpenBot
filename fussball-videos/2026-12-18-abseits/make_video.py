#!/usr/bin/env python3
"""Baut das TikTok-Video (1080x1920) "Abseits in 2 Minuten".

Ablauf: Jeder Satz wird einzeln mit Piper (de, thorsten) gesprochen, damit
Untertitel und Grafiken exakt synchron sind. Die Grafiken werden Bild für Bild
mit Pillow gezeichnet und per ffmpeg zu einem MP4 zusammengesetzt.

Aufruf: python3 make_video.py <piper-model.onnx> <ausgabe-ordner>
"""
import math, os, subprocess, sys, wave, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

MODEL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 30
SR = 22050  # Piper low

F = "/usr/share/fonts/opentype/inter/"
def font(w, s): return ImageFont.truetype(F + f"Inter-{w}.otf", s)
DISP = lambda s: ImageFont.truetype(F + "InterDisplay-Bold.otf", s)

GRASS1, GRASS2 = (22, 110, 58), (26, 124, 66)
INK = (255, 255, 255)
ACC = (255, 214, 0)        # Gelb
RED = (235, 64, 64)        # Angreifer
BLUE = (60, 140, 255)      # Verteidiger
GK = (40, 40, 40)
OK = (60, 220, 120)
BAD = (255, 70, 70)

# ---------------------------------------------------------------- Skript
SCENES = [
 ("hook", [
  "Abseits. Die Regel, über die am Stammtisch am meisten gestritten wird.",
  "Und ganz ehrlich? So kompliziert ist die gar nicht. Gib mir zwei Minuten, und du kannst sie jedem erklären.",
 ]),
 ("warum", [
  "Erstmal: Warum gibt es Abseits überhaupt?",
  "Ohne die Regel würde sich ein Stürmer einfach die ganze Zeit vors gegnerische Tor stellen und auf lange Bälle warten.",
  "Langweilig, oder? Genau das soll Abseits verhindern.",
 ]),
 ("geschichte", [
  "Kleiner Ausflug in die Geschichte: Abseits gab es schon achtzehnhundertdreiundsechzig, in den allerersten Fußballregeln in England.",
  "Damals war jeder im Abseits, der vor dem Ball stand. Fast wie beim Rugby.",
  "Neunzehnhundertfünfundzwanzig kam die Regel mit zwei Gegenspielern, und erst neunzehnhundertneunzig wurde festgelegt: Gleiche Höhe ist kein Abseits.",
 ]),
 ("position", [
  "Also, wann stehst du im Abseits?",
  "Du bist in der Abseitsposition, wenn du in der gegnerischen Hälfte bist, und näher an der Torlinie als der Ball und der vorletzte Gegenspieler.",
  "Der letzte Gegenspieler ist meistens der Torwart. Du schaust also praktisch auf den letzten Abwehrspieler.",
 ]),
 ("moment", [
  "Und jetzt kommt der Punkt, den viele falsch verstehen.",
  "Entscheidend ist der Moment, in dem dein Mitspieler den Ball spielt. Nicht der Moment, in dem du ihn annimmst.",
  "Bist du beim Pass noch auf Höhe und startest dann durch, ist alles sauber.",
 ]),
 ("koerper", [
  "Welche Körperteile zählen? Alles, womit man ein Tor erzielen darf. Also Kopf, Rumpf und Füße.",
  "Die Arme zählen nicht. Die Grenze ist ungefähr die Unterkante der Achsel.",
  "Und ganz wichtig: Gleiche Höhe ist kein Abseits.",
 ]),
 ("ausnahmen", [
  "Es gibt auch Ausnahmen. Nach einem Einwurf, einem Abstoß oder einem Eckstoß kannst du gar nicht im Abseits stehen.",
  "Und in deiner eigenen Hälfte sowieso nicht.",
 ]),
 ("aktiv", [
  "Jetzt der Clou: Im Abseits zu stehen ist noch nicht verboten.",
  "Gepfiffen wird erst, wenn du aktiv ins Spiel eingreifst.",
  "Also wenn du den Ball spielst, einen Gegner störst, zum Beispiel dem Torwart die Sicht nimmst, oder dir einen Vorteil verschaffst, etwa nach einem Abpraller vom Pfosten.",
 ]),
 ("situation", [
  "Jetzt eine Situation, bei der selbst Profis diskutieren.",
  "Du stehst im Abseits, aber ein Verteidiger spielt den Ball absichtlich zu dir. Zum Beispiel ein verunglückter Rückpass.",
  "Dann ist dein Abseits aufgehoben. Du darfst weiterspielen!",
  "Aber Achtung: Wenn der Torwart oder ein Verteidiger den Ball nur abwehrt, also eine Parade macht, dann bleibt es Abseits.",
 ]),
 ("strafe", [
  "Und was passiert, wenn Abseits gepfiffen wird?",
  "Der Gegner bekommt einen indirekten Freistoß. Und zwar genau an der Stelle, an der du ins Spiel eingegriffen hast.",
  "Der Schiedsrichter zeigt das übrigens mit einem nach oben gestreckten Arm.",
 ]),
 ("technik", [
  "Und neben dem Platz? Da steckt inzwischen richtig viel Technik drin.",
  "Bei großen Turnieren und in einigen Ligen hilft die halbautomatische Abseitserkennung.",
  "Spezialkameras unterm Stadiondach verfolgen jeden Spieler, und ein Sensor im Ball meldet den genauen Moment des Passes.",
  "Der Videoschiedsrichter bekommt in Sekunden einen Vorschlag, und du siehst danach die drei D Animation auf der Leinwand.",
 ]),
 ("outro", [
  "So. Jetzt kannst du beim nächsten Abseitstor mitreden.",
  "Morgen geht es ums Handspiel. Da wird es richtig spannend. Also folgen, und bis morgen!",
 ]),
]
# Untertitel-Schreibweise (TTS-Schreibweise -> Anzeige)
CAPFIX = {"drei D Animation": "3D-Animation", "achtzehnhundertdreiundsechzig": "1863",
          "Neunzehnhundertfünfundzwanzig": "1925", "neunzehnhundertneunzig": "1990"}

# ---------------------------------------------------------------- Audio
def tts(text, path, i):
    rnd = random.Random(i)
    ls = 1.17 + rnd.uniform(-0.04, 0.04)          # leichtes Tempo-Variieren = lebendiger
    subprocess.run([sys.executable, "-m", "piper", "-m", MODEL, "-f", path,
                    "--length-scale", f"{ls:.3f}", "--noise-scale", "0.72",
                    "--noise-w", "0.9", "--sentence-silence", "0.0"],
                   input=text.encode(), check=True, capture_output=True)
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

timeline = []   # (scene, sent_idx_in_scene, text, t0, t1, scene_t0)
chunks, t, k = [], 0.35, 0
chunks.append(np.zeros(int(0.35 * SR), np.float32))
for si, (name, sents) in enumerate(SCENES):
    scene_t0 = t
    for j, s in enumerate(sents):
        a = tts(s, f"{OUT}/_s{k}.wav", k); k += 1
        # Stille an Anfang/Ende abschneiden
        nz = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, nz[0] - 400): nz[-1] + 1200] if len(nz) else a
        timeline.append((name, j, s, t, t + len(a) / SR, scene_t0))
        chunks.append(a); t += len(a) / SR
        gap = 0.75 if j == len(sents) - 1 else 0.38   # natürliche Atempausen
        chunks.append(np.zeros(int(gap * SR), np.float32)); t += gap
TOTAL = t + 0.8
voice = np.concatenate(chunks)
voice = np.pad(voice, (0, int(TOTAL * SR) - len(voice)))

def write_wav(path, x, sr):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
write_wav(f"{OUT}/_voice_raw.wav", voice, SR)

# Musikbett: ruhiger Beat (selbst erzeugt, lizenzfrei)
MSR = 44100
n = int(TOTAL * MSR); m = np.zeros(n, np.float32); bpm = 96; beat = 60 / bpm
tt = np.arange(int(0.25 * MSR)) / MSR
kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
hat = np.random.RandomState(1).randn(int(0.05 * MSR)) * np.exp(-np.arange(int(0.05 * MSR)) / MSR * 90) * 0.25
chords = [(220, 277.2, 329.6), (196, 246.9, 293.7), (174.6, 220, 261.6), (196, 246.9, 293.7)]
b = 0
while b * beat < TOTAL:
    p = int(b * beat * MSR)
    if b % 2 == 0: seg = kick[: n - p]; m[p:p + len(seg)] += seg * 0.55
    ph = int((b + 0.5) * beat * MSR)
    if ph < n: seg = hat[: n - ph]; m[ph:ph + len(seg)] += seg
    if b % 4 == 0:
        L = int(4 * beat * MSR); tp = np.arange(L) / MSR
        env = np.minimum(1, tp / 0.4) * np.minimum(1, (4 * beat - tp) / 0.6)
        pad = sum(np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(4 * np.pi * f * tp) for f in chords[(b // 4) % 4]) * 0.05 * env
        seg = pad[: n - p]; m[p:p + len(seg)] += seg
    b += 1
fade = np.minimum(1, np.minimum(np.arange(n) / MSR / 1.5, (TOTAL - np.arange(n) / MSR) / 2))
write_wav(f"{OUT}/_music.wav", m * fade * 0.5, MSR)

# Stimme wärmer/präsenter machen, Musik unter die Stimme ducken, mischen
subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
  "-i", f"{OUT}/_voice_raw.wav", "-i", f"{OUT}/_music.wav", "-filter_complex",
  "[0:a]aresample=44100,highpass=f=80,equalizer=f=180:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.2:g=3,"
  "equalizer=f=7000:t=q:w=1:g=-2,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,"
  "aecho=0.8:0.85:28:0.12,loudnorm=I=-14:TP=-1.5,asplit=2[v][sc];"
  "[1:a]volume=0.55[mu];[mu][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck];"
  "[v][duck]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,apad[out]", "-t", f"{TOTAL:.2f}",
  "-map", "[out]", "-ar", "44100", f"{OUT}/audio.wav"], check=True)

# ---------------------------------------------------------------- Grafik
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x): x = max(0, min(1, x)); return 1 + 0.25 * math.sin(math.pi * x) * (1 - x) if x < 1 else 1

BG = Image.new("RGB", (W, H))
d = ImageDraw.Draw(BG)
for i in range(0, H, 120):
    d.rectangle([0, i, W, i + 120], fill=GRASS1 if (i // 120) % 2 else GRASS2)
grad = Image.new("L", (1, H))
for y in range(H): grad.putpixel((0, y), int(150 * (abs(y - H / 2) / (H / 2)) ** 1.6))
BG = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), BG, grad.resize((W, H)))

# Spielfeld-Ausschnitt (gegnerische Hälfte, Tor oben)
PX0, PY0, PX1, PY1 = 90, 470, 990, 1330
def pitch(d, half=True):
    d.rectangle([PX0, PY0, PX1, PY1], outline=INK, width=5)
    cx = (PX0 + PX1) // 2
    d.rectangle([cx - 230, PY0, cx + 230, PY0 + 190], outline=INK, width=5)
    d.rectangle([cx - 100, PY0, cx + 100, PY0 + 70], outline=INK, width=5)
    d.rectangle([cx - 70, PY0 - 34, cx + 70, PY0], outline=INK, width=5)
    d.arc([cx - 150, PY0 + 110, cx + 150, PY0 + 270], 30, 150, fill=INK, width=5)
    if half:
        d.arc([cx - 150, PY1 - 150, cx + 150, PY1 + 150], 180, 360, fill=INK, width=5)
def player(d, x, y, col, label=None, r=30):
    d.ellipse([x - r - 4, y - r + 6, x + r + 4, y + r + 14], fill=(0, 0, 0, 90))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=INK, width=4)
    if label: ctext(d, label, x, y, font("Bold", 26))
def ball(d, x, y, r=16):
    d.ellipse([x - r, y - r, x + r, y + r], fill=INK, outline=(20, 20, 20), width=3)
    d.regular_polygon((x, y, r * 0.45), 5, fill=(20, 20, 20))
def dashed(d, y, col=ACC, a=1.0):
    x = PX0; L = int((PX1 - PX0) * a)
    while x < PX0 + L:
        d.line([x, y, min(x + 30, PX0 + L), y], fill=col, width=7); x += 48
def ctext(d, s, x, y, f, fill=INK, stroke=0):
    d.text((x, y), s, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0))
def pill(d, s, x, y, f, bg=ACC, fg=(10, 10, 10), pad=22, scale=1.0):
    bb = d.textbbox((0, 0), s, font=f); w, h = bb[2] - bb[0], bb[3] - bb[1]
    w, h = w * scale, h * scale
    d.rounded_rectangle([x - w / 2 - pad, y - h / 2 - pad * .7, x + w / 2 + pad, y + h / 2 + pad * .7], radius=22, fill=bg)
    ctext(d, s, x, y, f if scale == 1 else font("Bold", int(f.size * scale)), fg)
def check(d, x, y, s, col):
    d.line([x - s, y, x - s * .3, y + s * .7, x + s, y - s * .8], fill=col, width=int(s / 3.5), joint="curve")
def cross(d, x, y, s, col):
    d.line([x - s, y - s, x + s, y + s], fill=col, width=int(s / 3.5)); d.line([x - s, y + s, x + s, y - s], fill=col, width=int(s / 3.5))
def header(d, s, p):
    a = ease(p * 3)
    ctext(d, s, W // 2, 330 - int(40 * (1 - a)), DISP(84), stroke=4)
def lerp(a, b, x): x = ease(x); return a + (b - a) * x

def wrap(d, s, f, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t_ = (cur + " " + w_).strip()
        if d.textlength(t_, font=f) <= maxw: cur = t_
        else: lines.append(cur); cur = w_
    lines.append(cur); return lines

def draw_scene(img, d, name, ts, j, lt):
    """ts = Sekunden seit Szenenstart, j = Satz-Index, lt = Sekunden seit Satzstart."""
    cx = W // 2
    if name == "hook":
        s = pop(ts / 0.6)
        ctext(d, "ABSEITS", cx, 720, DISP(int(190 * s)), ACC, stroke=8)
        ctext(d, "in 2 Minuten erklärt", cx, 880, font("Bold", 64), stroke=4)
        if ts > 1.2:
            pill(d, "Regel 11", cx, 1010, font("Bold", 50), scale=pop((ts - 1.2) / .5))
        # Flagge des Linienrichters
        fx, fy = cx + 300, 470
        d.line([fx, fy, fx, fy + 220], fill=(230, 230, 230), width=12)
        wav = math.sin(ts * 6) * 14
        d.polygon([(fx, fy), (fx + 150, fy + 20 + wav), (fx + 150, fy + 110 + wav), (fx, fy + 90)], fill=(255, 60, 60))
        d.polygon([(fx, fy), (fx + 75, fy + 10 + wav / 2), (fx + 75, fy + 55 + wav / 2), (fx, fy + 45)], fill=ACC)
    elif name == "warum":
        header(d, "WARUM ABSEITS?", ts)
        pitch(d)
        player(d, 300, 1200, BLUE); player(d, 780, 1150, BLUE); player(d, 540, 520, GK, "TW")
        bob = math.sin(ts * 3) * 6
        player(d, 640, 560 + bob, RED, "9")
        if ts > 1.0: pill(d, "„Torparker“", 640, 640, font("Bold", 40), bg=INK)
        if j >= 1:
            p = (lt % 2.2) / 1.4
            if p <= 1:
                bx, by = lerp(540, 640, p), lerp(1280, 560, p) - math.sin(math.pi * min(p, 1)) * 160
                ball(d, bx, by)
            player(d, 540, 1280, RED, "8")
        if j >= 2:
            cross(d, 640, 560, 110 * pop(lt / .5), BAD)
    elif name == "geschichte":
        header(d, "SEIT 1863", ts)
        d.line([200, 560, 200, 1300], fill=INK, width=8)
        ev = [("1863", "vor dem Ball = Abseits", 0), ("1925", "2 Gegenspieler-Regel", 2), ("1990", "gleiche Höhe = OK", 2)]
        for i, (yr, tx, jj) in enumerate(ev):
            if j < jj or (i == 2 and lt < 3.5 and j == 2): continue
            y = 640 + i * 260
            a = ease(((ts if i == 0 else lt - (0 if i == 1 else 3.5))) / .5)
            d.ellipse([175, y - 25, 225, y + 25], fill=ACC)
            d.text((270 - int(80 * (1 - a)), y - 20), yr, font=DISP(96), fill=ACC, anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0))
            d.text((270, y + 60), tx, font=font("Bold", 44), fill=INK, anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0))
        if j == 1: pill(d, "fast wie Rugby", 600, 1000, font("Bold", 44), bg=INK)
    elif name == "situation":
        header(d, "PROFI-FRAGE", ts)
        pitch(d)
        line_y = 800
        dashed(d, line_y)
        player(d, 540, 520, GK, "TW"); player(d, 380, line_y, BLUE, "4")
        player(d, 700, 660, RED, "9")
        if j in (1, 2):
            p = (lt % 3.0) / 1.5
            player(d, 380, line_y, BLUE, "4")
            ball(d, lerp(400, 690, min(p, 1)), lerp(line_y - 20, 680, min(p, 1)))
            pill(d, "absichtlich gespielt", 380, line_y + 80, font("Bold", 34))
            if j == 2:
                check(d, 850, 560, 60, OK); pill(d, "Abseits aufgehoben", 700, 1000, font("Bold", 44), bg=OK)
        if j == 3:
            p = (lt % 3.0) / 1.2
            bx, by = lerp(560, 640, min(p, 1)), lerp(1100, 540, min(p, .5) * 2)
            if p > .5: bx, by = lerp(560, 700, (p - .5) * 2), lerp(540, 640, (p - .5) * 2)
            ball(d, bx, by)
            pill(d, "PARADE", 540, 440, font("Bold", 40), bg=INK)
            cross(d, 850, 560, 55, BAD); pill(d, "bleibt Abseits", 700, 1000, font("Bold", 44), bg=BAD, fg=INK)
    elif name == "strafe":
        header(d, "DIE STRAFE", ts)
        x0, y0 = cx, 650
        d.ellipse([x0 - 55, y0, x0 + 55, y0 + 110], fill=(30, 30, 30))
        d.rounded_rectangle([x0 - 90, y0 + 125, x0 + 90, y0 + 400], 35, fill=(30, 30, 30))
        d.rounded_rectangle([x0 - 80, y0 + 410, x0 - 15, y0 + 640], 30, fill=(30, 30, 30))
        d.rounded_rectangle([x0 + 15, y0 + 410, x0 + 80, y0 + 640], 30, fill=(30, 30, 30))
        d.rounded_rectangle([x0 - 160, y0 + 140, x0 - 100, y0 + 380], 28, fill=(30, 30, 30))
        up = ease(lt / .6) if j == 2 else 0
        d.rounded_rectangle([x0 + 100, lerp(y0 + 140, y0 - 230, up), x0 + 160, lerp(y0 + 380, y0 + 180, up)], 28, fill=(30, 30, 30))
        if j >= 1:
            pill(d, "indirekter Freistoß", cx, 1380, font("Bold", 52), scale=pop(lt / .5) if j == 1 else 1)
            pill(d, "am Ort des Eingreifens", cx, 1470, font("Bold", 34), bg=INK)
        if j == 2: pill(d, "Arm nach oben", x0 + 260, y0 - 120, font("Bold", 36), bg=INK)
    elif name == "position":
        header(d, "ABSEITSPOSITION", ts)
        pitch(d)
        line_y = 790
        player(d, 540, 520, GK, "TW")
        player(d, 330, line_y, BLUE, "4"); player(d, 760, 860, BLUE, "5")
        player(d, 520, 1150, RED, "8"); ball(d, 560, 1170)
        player(d, 650, 690, RED, "9")
        if j >= 1:
            a = ease(lt / 1.2) if j == 1 else 1
            dashed(d, line_y, a=a)
            if a > .9:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
                od.rectangle([PX0 + 3, PY0 + 3, PX1 - 3, line_y - 4], fill=(255, 60, 60, 60))
                img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"))
                d = ImageDraw.Draw(img); dashed(d, line_y)
                player(d, 540, 520, GK, "TW"); player(d, 650, 690, RED, "9"); player(d, 330, line_y, BLUE, "4")
                pill(d, "vorletzter Gegenspieler", 330, line_y + 75, font("Bold", 34))
                pill(d, "ABSEITS", 650, 610, font("Bold", 40), bg=BAD, fg=INK)
        if j >= 2:
            pill(d, "letzter = meist Torwart", 540, 435, font("Bold", 34), bg=INK)
        ctext(d, "1) gegnerische Hälfte  2) vor dem Ball  3) vor dem vorletzten Gegner",
              cx, 1400, font("SemiBold", 30), stroke=3)
    elif name == "moment":
        header(d, "DER MOMENT ZÄHLT", ts)
        pitch(d)
        line_y = 800
        player(d, 540, 520, GK, "TW"); player(d, 360, line_y, BLUE, "4"); player(d, 760, 840, BLUE, "5")
        cyc = 4.0; p = (ts % cyc)
        pass_t = 1.0
        # Stürmer läuft: vor dem Pass auf Höhe, danach durchstarten
        sy = line_y + 15 if p < pass_t else lerp(line_y + 15, 600, (p - pass_t) / 1.6)
        bx, by = (560, 1170) if p < pass_t else (lerp(560, 650, (p - pass_t) / 1.6), lerp(1170, 600, (p - pass_t) / 1.6))
        dashed(d, line_y)
        player(d, 520, 1150, RED, "8"); player(d, 650, sy, RED, "9"); ball(d, bx, by)
        if pass_t <= p < pass_t + 1.2:
            d.rectangle([PX0, PY0, PX1, PY1], outline=ACC, width=14)
            pill(d, "PASS!  ← dieser Moment", cx, 1000, font("Bold", 44))
        if p >= pass_t + 1.2:
            check(d, 850, 640, 55, OK); pill(d, "kein Abseits", 820, 730, font("Bold", 36), bg=OK)
        ctext(d, "nicht: wo du den Ball annimmst", cx, 1400, font("SemiBold", 36), stroke=3)
    elif name == "koerper":
        header(d, "WAS ZÄHLT?", ts)
        x0, y0 = cx, 560
        armcol = (150, 150, 150) if j >= 1 else (240, 240, 240)
        d.ellipse([x0 - 70, y0, x0 + 70, y0 + 140], fill=OK)
        d.rounded_rectangle([x0 - 110, y0 + 160, x0 + 110, y0 + 480], 40, fill=OK)
        d.rounded_rectangle([x0 - 200, y0 + 175, x0 - 120, y0 + 470], 35, fill=armcol)
        d.rounded_rectangle([x0 + 120, y0 + 175, x0 + 200, y0 + 470], 35, fill=armcol)
        d.rounded_rectangle([x0 - 100, y0 + 490, x0 - 15, y0 + 780], 35, fill=OK)
        d.rounded_rectangle([x0 + 15, y0 + 490, x0 + 100, y0 + 780], 35, fill=OK)
        pill(d, "Kopf ✓".replace("✓", ""), x0 - 300, y0 + 70, font("Bold", 38), bg=OK)
        pill(d, "Rumpf", x0 - 300, y0 + 330, font("Bold", 38), bg=OK)
        pill(d, "Füße", x0 - 300, y0 + 700, font("Bold", 38), bg=OK)
        if j >= 1:
            pill(d, "Arme zählen nicht", x0 + 250, y0 + 520, font("Bold", 34), bg=BAD, fg=INK)
            dashed_y = y0 + 190
            for x in range(x0 - 230, x0 + 240, 40): d.line([x, dashed_y, x + 22, dashed_y], fill=ACC, width=6)
            pill(d, "Achsel-Grenze", x0 + 300, dashed_y - 60, font("Bold", 30))
        if j >= 2:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 170)); img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"))
            d = ImageDraw.Draw(img)
            s = pop(lt / .5)
            ctext(d, "GLEICHE HÖHE", cx, 800, DISP(int(120 * s)), ACC, stroke=6)
            ctext(d, "= KEIN ABSEITS", cx, 940, DISP(int(110 * s)), OK, stroke=6)
            player(d, 420, 1110, BLUE, "4", r=40); player(d, 660, 1110, RED, "9", r=40)
            for x in range(300, 790, 48): d.line([x, 1110, x + 30, 1110], fill=ACC, width=7)
    elif name == "ausnahmen":
        header(d, "AUSNAHMEN", ts)
        items = [("Einwurf", "kein Abseits"), ("Abstoß", "kein Abseits"), ("Eckstoß", "kein Abseits"), ("eigene Hälfte", "nie Abseits")]
        for i, (a, b_) in enumerate(items):
            start = 0.8 * i if i < 3 else (99 if j < 1 else 0)
            tt_ = (ts if i < 3 else lt) - start
            if tt_ < 0: continue
            y = 560 + i * 210
            off = int(500 * (1 - ease(tt_ / .45)))
            d.rounded_rectangle([110 + off, y, 970 + off, y + 170], 34, fill=(255, 255, 255))
            d.text((170 + off, y + 85), a, font=DISP(66), fill=(15, 15, 15), anchor="lm")
            check(d, 880 + off, y + 85, 42, (20, 170, 80))
            d.text((740 + off, y + 85), b_, font=font("SemiBold", 30), fill=(90, 90, 90), anchor="rm")
    elif name == "aktiv":
        header(d, "STRAFBAR NUR WENN …", ts)
        if j == 0:
            s = pop(lt / .5)
            ctext(d, "Abseits stehen", cx, 800, DISP(int(96 * s)), stroke=5)
            ctext(d, "≠ verboten", cx, 930, DISP(int(110 * s)), ACC, stroke=5)
        else:
            items = ["Ball spielen", "Gegner stören", "Vorteil ziehen"]
            subs = ["du greifst ins Spiel ein", "z. B. Torwart die Sicht nehmen", "z. B. Abpraller vom Pfosten"]
            shown = 0 if j == 1 else min(3, 1 + int(lt / 2.6))
            if j == 1: ctext(d, "aktiv eingreifen = Pfiff", cx, 600, DISP(70), ACC, stroke=5)
            for i in range(shown):
                y = 640 + i * 240
                st = lt - (i * 2.6)
                off = int(400 * (1 - ease(st / .4)))
                d.rounded_rectangle([110, y + off, 970, y + 200 + off], 34, fill=(15, 15, 15))
                ctext(d, f"{i + 1}", 200, y + 100 + off, DISP(90), ACC)
                d.text((290, y + 70 + off), items[i], font=DISP(64), fill=INK, anchor="lm")
                d.text((290, y + 140 + off), subs[i], font=font("Medium", 34), fill=(200, 200, 200), anchor="lm")
    elif name == "technik":
        header(d, "NEBEN DEM PLATZ", ts)
        # Stadion von oben mit Kameras
        sx0, sy0, sx1, sy1 = 140, 520, 940, 1280
        d.ellipse([sx0, sy0, sx1, sy1], fill=(40, 40, 50), outline=(120, 120, 140), width=6)
        d.rectangle([310, 690, 770, 1110], fill=GRASS2, outline=INK, width=4)
        d.line([310, 900, 770, 900], fill=INK, width=4)
        ncam = 12
        for i in range(ncam):
            an = 2 * math.pi * i / ncam + 0.26
            x, y = cx + 370 * math.cos(an), 900 + 350 * math.sin(an)
            on = (ts * 3 + i) % 4 < 2.2
            d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=ACC if on else (90, 90, 90))
            if j >= 2 and on:
                d.line([x, y, cx + 60 * math.cos(ts), 900 + 60 * math.sin(ts)], fill=(255, 214, 0), width=2)
        player(d, cx + 60 * math.cos(ts), 900 + 60 * math.sin(ts), RED, r=20)
        player(d, cx - 90, 820, BLUE, r=20); player(d, cx + 120, 980, BLUE, r=20)
        if j >= 2:
            ball(d, cx - 30, 1000, 22)
            r_ = 30 + (lt * 60) % 60
            d.ellipse([cx - 30 - r_, 1000 - r_, cx - 30 + r_, 1000 + r_], outline=ACC, width=4)
            pill(d, "Sensor im Ball", cx, 1210, font("Bold", 34))
        if j >= 1: pill(d, "halbautomatische Abseitserkennung", cx, 460, font("Bold", 34), bg=INK)
        if j >= 3:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 175)); img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([140, 640, 940, 1160], 30, fill=(20, 24, 40), outline=ACC, width=6)
            ctext(d, "VAR", cx, 720, DISP(70), ACC)
            # Mini-3D-Ansicht: zwei Figuren + Ebene
            d.polygon([(220, 1080), (860, 1080), (760, 860), (320, 860)], fill=(60, 90, 160))
            yy = 960
            d.polygon([(250, yy + 40), (830, yy + 40), (800, yy - 20), (280, yy - 20)], fill=(255, 214, 0, 80), outline=ACC)
            for (px, col) in [(470, BLUE), (600, RED)]:
                d.rounded_rectangle([px - 22, 880, px + 22, 1000], 14, fill=col); d.ellipse([px - 20, 840, px + 20, 880], fill=col)
            pill(d, "Entscheidung in Sekunden", cx, 1100, font("Bold", 32), bg=OK)
    elif name == "outro":
        s = pop(ts / .6)
        ctext(d, "Jetzt kannst du", cx, 640, DISP(int(80 * s)), stroke=5)
        ctext(d, "mitreden.", cx, 740, DISP(int(80 * s)), ACC, stroke=5)
        if j >= 1:
            ctext(d, "MORGEN:", cx, 930, font("Bold", 56), stroke=4)
            pill(d, "HANDSPIEL", cx, 1040, DISP(90), bg=BAD, fg=INK, scale=pop(lt / .6))
            sb = 1 + 0.06 * math.sin(lt * 6)
            pill(d, "+ Folgen für jeden Tag eine Regel", cx, 1200, font("Bold", 40), bg=INK, scale=sb)

cap_font = font("ExtraBold", 54)
def frame(tsec):
    img = BG.copy(); d = ImageDraw.Draw(img)
    cur = timeline[0]
    for e in timeline:
        if e[3] <= tsec: cur = e
    name, j, text, t0, t1, st0 = cur
    draw_scene(img, d, name, tsec - st0, j, tsec - t0)
    d = ImageDraw.Draw(img)
    # Brand-Leiste oben
    d.rounded_rectangle([40, 90, 520, 170], 40, fill=(0, 0, 0))
    d.text((80, 130), "FUSSBALL ERKLÄRT", font=font("ExtraBold", 38), fill=ACC, anchor="lm")
    d.text((W - 60, 130), "Tag 1", font=font("Bold", 38), fill=INK, anchor="rm")
    # Untertitel mit Wort-Hervorhebung
    cap = text
    for a, b_ in CAPFIX.items(): cap = cap.replace(a, b_)
    lines = wrap(d, cap, cap_font, 900)
    words_total = sum(len(l.split()) for l in lines)
    prog = (tsec - t0) / max(0.1, (t1 - t0)) if tsec <= t1 else 1.0
    hi = int(prog * words_total)
    # Nur max. 3 Zeilen um das aktuelle Wort zeigen
    idx, line_of = 0, []
    for li, l in enumerate(lines):
        for _ in l.split(): line_of.append(li)
    cl = line_of[min(hi, len(line_of) - 1)]
    first = max(0, min(cl - 1, len(lines) - 3))
    show = lines[first:first + 3]
    wi = sum(len(l.split()) for l in lines[:first])
    y = 1560
    box_h = len(show) * 78 + 40
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle([50, y - 40, W - 50, y - 40 + box_h], 30, fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(img)
    for l in show:
        ws = l.split(); total = d.textlength(l, font=cap_font); x = (W - total) / 2
        for w_ in ws:
            col = ACC if wi == hi else INK
            d.text((x, y), w_, font=cap_font, fill=col, stroke_width=3, stroke_fill=(0, 0, 0))
            x += d.textlength(w_ + " ", font=cap_font); wi += 1
        y += 78
    # Fortschrittsbalken
    d.rectangle([0, H - 14, int(W * tsec / TOTAL), H], fill=ACC)
    return img

nframes = int(TOTAL * FPS)
proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{OUT}/audio.wav",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-t", f"{TOTAL:.2f}", "-movflags", "+faststart", f"{OUT}/abseits_tiktok.mp4"],
    stdin=subprocess.PIPE)
for i in range(nframes):
    proc.stdin.write(frame(i / FPS).tobytes())
proc.stdin.close(); proc.wait()

# ---------------------------------------------------------------- Thumbnail / Anzeigebild
th = BG.copy(); d = ImageDraw.Draw(th)
pitch(d)
dashed(d, 800)
player(d, 540, 520, GK, "TW", r=40); player(d, 360, 800, BLUE, "4", r=40); player(d, 660, 700, RED, "9", r=40)
ov = Image.new("RGBA", (W, H), (0, 0, 0, 120)); th = Image.alpha_composite(th.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(th)
ctext(d, "ABSEITS?", W // 2, 360, DISP(200), ACC, stroke=10)
ctext(d, "Die meisten verstehen", W // 2, 1000, DISP(78), stroke=6)
ctext(d, "DAS falsch!", W // 2, 1100, DISP(110), BAD, stroke=7)
pill(d, "in 2 Minuten erklärt", W // 2, 1330, font("ExtraBold", 60))
d.rounded_rectangle([40, 90, 520, 170], 40, fill=(0, 0, 0))
d.text((80, 130), "FUSSBALL ERKLÄRT", font=font("ExtraBold", 38), fill=ACC, anchor="lm")
d.text((W - 60, 130), "Tag 1", font=font("Bold", 38), fill=INK, anchor="rm")
fx, fy = 860, 1480
d.line([fx, fy, fx, fy + 250], fill=(230, 230, 230), width=14)
d.polygon([(fx, fy), (fx + 160, fy + 25), (fx + 160, fy + 125), (fx, fy + 100)], fill=(255, 60, 60))
d.polygon([(fx, fy), (fx + 80, fy + 12), (fx + 80, fy + 62), (fx, fy + 50)], fill=ACC)
th.save(f"{OUT}/abseits_thumbnail.png")

for f_ in os.listdir(OUT):
    if f_.startswith("_"): os.remove(os.path.join(OUT, f_))
print(f"fertig: {TOTAL:.1f}s")
