#!/usr/bin/env python3
"""Baut das tägliche Fußball-Regel-Video (TikTok, 1080x1920) aus script.json.

Benötigt: pico2wave (libttspico-utils), ffmpeg, Pillow, numpy.
Aufruf: python3 make_video.py <script.json> <ausgabe-ordner>
"""
import json, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
SR = 44100
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_fc = {}


def font(sz, bold=True):
    k = (sz, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT_B if bold else FONT_R, sz)
    return _fc[k]


GREEN_D, GREEN_L = (8, 60, 32), (18, 110, 58)
YELLOW, RED, BLUE, WHITE = (255, 214, 10), (235, 59, 59), (52, 120, 246), (255, 255, 255)
OKGREEN = (46, 204, 113)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- Audio
def tts(text, path):
    raw = path + ".raw.wav"
    subprocess.run(["pico2wave", "-l", "de-DE", "-w", raw, text], check=True)
    # Stimme wärmer und natürlicher: leicht tiefer, etwas langsamer, EQ, Kompressor, kleiner Raum
    af = ("aresample=44100,asetrate=44100*0.94,aresample=44100,atempo=1.11,"
          "highpass=f=80,equalizer=f=180:t=q:w=1:g=3,equalizer=f=3500:t=q:w=1.5:g=2,"
          "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
          "aecho=0.8:0.5:35:0.12,loudnorm=I=-16:TP=-1.5")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af,
                    "-ac", "1", "-ar", str(SR), path], check=True)
    os.remove(raw)
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def music(dur, path):
    """Leichter Lo-Fi-Loop als Hintergrundmusik (selbst synthetisiert, lizenzfrei)."""
    t = np.arange(int(dur * SR)) / SR
    bpm = 92
    beat = 60 / bpm
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    out = np.zeros_like(t)
    bar = beat * 4
    for i, ch in enumerate(chords * int(dur / (bar * 4) + 2)):
        s = i * bar
        if s > dur:
            break
        idx = (t >= s) & (t < s + bar)
        tt = t[idx] - s
        env = np.minimum(1, tt / 0.3) * np.exp(-tt / 3.0)
        for n in ch:
            f = 440 * 2 ** ((n - 69) / 12)
            out[idx] += 0.05 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
    nb = int(dur / beat) + 1
    for b in range(nb):
        s = b * beat
        n0 = int(s * SR)
        L = int(0.25 * SR)
        tt = np.arange(L) / SR
        if b % 2 == 0:  # Kick
            k = 0.35 * np.sin(2 * np.pi * (50 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
        else:  # leiser Snare/Hat
            k = 0.06 * np.random.randn(L) * np.exp(-tt * 25)
        e = min(len(out), n0 + L)
        out[n0:e] += k[: e - n0]
    fade = np.minimum(1, np.minimum(t / 2, (dur - t) / 2))
    out = out * fade
    out = np.int16(np.clip(out, -1, 1) * 32767 * 0.9)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(out.tobytes())


# ---------------------------------------------------------------- Zeichnen
def background():
    img = Image.new("RGB", (W, H))
    a = np.linspace(0, 1, H)[:, None]
    arr = (np.array(GREEN_D) * (1 - a) + np.array(GREEN_L) * a * 0.6 + np.array(GREEN_D) * a * 0.4)
    arr = np.repeat(arr[:, None, :], W, axis=1).reshape(H, W, 3)
    # Rasenstreifen
    for i in range(0, H, 160):
        if (i // 160) % 2 == 0:
            arr[i:i + 160] *= 1.08
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return img


BG = None


def text_c(d, y, s, sz, fill=WHITE, bold=True, stroke=0, sfill=(0, 0, 0)):
    f = font(sz, bold)
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def wrap(d, s, sz, maxw, bold=True):
    f = font(sz, bold)
    words, lines, cur = s.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur:
        lines.append(cur)
    return lines


def header(d, topic, n):
    d.rounded_rectangle((60, 90, W - 60, 210), 30, fill=(0, 0, 0, 150))
    f = font(46)
    s = f"REGEL DES TAGES  ·  #{n}"
    d.text((100, 120), s, font=f, fill=YELLOW)
    tw = d.textlength(topic, font=font(46))
    d.text((W - 100 - tw, 120), topic, font=font(46), fill=WHITE)


def subtitle(d, s):
    lines = wrap(d, s, 54, W - 160)
    y0 = 1500
    for i, ln in enumerate(lines[:4]):
        f = font(54)
        w = d.textlength(ln, font=f)
        x = (W - w) / 2
        d.rounded_rectangle((x - 22, y0 + i * 78 - 8, x + w + 22, y0 + i * 78 + 66), 16, fill=(0, 0, 0, 170))
        d.text((x, y0 + i * 78), ln, font=f, fill=WHITE)


def pitch(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 20, fill=(24, 130, 66), outline=WHITE, width=6)
    for i in range(6):
        if i % 2 == 0:
            yy = y0 + (y1 - y0) * i / 6
            d.rectangle((x0 + 6, yy, x1 - 6, yy + (y1 - y0) / 6), fill=(30, 142, 74))
    d.rounded_rectangle(box, 20, outline=WHITE, width=6)
    cx = (x0 + x1) / 2
    # Tor oben, Strafraum
    d.rectangle((cx - 260, y0, cx + 260, y0 + 230), outline=WHITE, width=5)
    d.rectangle((cx - 110, y0, cx + 110, y0 + 80), outline=WHITE, width=5)
    d.rectangle((cx - 70, y0 - 24, cx + 70, y0), outline=WHITE, width=5)
    # Mittellinie unten
    d.line((x0, y1 - 4, x1, y1 - 4), fill=WHITE, width=6)
    d.arc((cx - 140, y1 - 140, cx + 140, y1 + 140), 180, 360, fill=WHITE, width=5)


def player(d, x, y, col, label=""):
    d.ellipse((x - 34, y - 34, x + 34, y + 34), fill=col, outline=WHITE, width=5)
    if label:
        f = font(30)
        w = d.textlength(label, font=f)
        d.text((x - w / 2, y - 17), label, font=f, fill=WHITE)


def ball(d, x, y):
    d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=WHITE, outline=(0, 0, 0), width=3)


def dashed(d, y, x0, x1, col):
    x = x0
    while x < x1:
        d.line((x, y, min(x + 30, x1), y), fill=col, width=6)
        x += 50


def badge(d, cx, cy, s, col, sc=1.0):
    f = font(int(64 * sc))
    w = d.textlength(s, font=f)
    d.rounded_rectangle((cx - w / 2 - 34, cy - 50 * sc, cx + w / 2 + 34, cy + 50 * sc), 26, fill=col)
    d.text((cx - w / 2, cy - 38 * sc), s, font=f, fill=WHITE)


# ---- Szenen: p = 0..1 Fortschritt, t = Sekunden
def sc_title(d, p, t, sc):
    s = 0.85 + 0.15 * ease(p * 4)
    text_c(d, 470, sc.get("kicker", ""), 56, YELLOW)
    sz = int(190 * s)
    text_c(d, 640 - (sz - 190) / 2, sc["big"], sz, WHITE, stroke=8, sfill=(0, 0, 0))
    text_c(d, 880, sc.get("small", ""), 64, WHITE)
    # pulsierender Ball
    r = 70 + 8 * math.sin(t * 5)
    d.ellipse((W / 2 - r, 1130 - r, W / 2 + r, 1130 + r), fill=WHITE, outline=(0, 0, 0), width=6)
    d.regular_polygon((W / 2, 1130, r * 0.38), 5, fill=(0, 0, 0))


def sc_pitch(d, p, t, sc):
    box = (90, 300, W - 90, 1380)
    pitch(d, box)
    mode = sc["mode"]
    line_y = 760
    gk = (W / 2, 360)
    if mode == "offside":
        df = (380, line_y)
        att = (720, 640)
        passer = (500, 1180)
        k = ease((p - 0.35) / 0.3)
        bx, by = passer[0] + (att[0] - passer[0]) * k, passer[1] + (att[1] - passer[1]) * k
        dashed(d, line_y, 96, W - 96, YELLOW)
        player(d, *gk, BLUE, "TW"); player(d, *df, BLUE, "V")
        player(d, *passer, RED, "10"); player(d, *att, RED, "9")
        ball(d, bx, by - 0 if k > 0 else by)
        d.text((110, line_y + 14), "vorletzter Gegenspieler", font=font(34), fill=YELLOW)
        if p > 0.3:
            if int(t * 4) % 2 == 0 or p > 0.6:
                badge(d, W / 2, 1300, "ABSEITS!", RED, 1.0)
    elif mode == "level":
        df = (380, line_y)
        att = (720, line_y)
        passer = (500, 1180)
        dashed(d, line_y, 96, W - 96, YELLOW)
        player(d, *gk, BLUE, "TW"); player(d, *df, BLUE, "V")
        player(d, *passer, RED, "10"); player(d, *att, RED, "9")
        k = ease((p - 0.3) / 0.3)
        ball(d, passer[0] + (att[0] - passer[0]) * k, passer[1] + (line_y + 40 - passer[1]) * k)
        if p > 0.45:
            badge(d, W / 2, 1300, "GLEICHE HÖHE = KEIN ABSEITS", OKGREEN, 0.7)
    elif mode == "run":
        # Stürmer startet erst nach dem Pass -> kein Abseits
        df = (380, line_y)
        passer = (500, 1180)
        k_run = ease((p - 0.35) / 0.5)
        att = (720, line_y + 120 - 420 * k_run)
        dashed(d, line_y, 96, W - 96, YELLOW)
        player(d, *gk, BLUE, "TW"); player(d, *df, BLUE, "V")
        player(d, *passer, RED, "10"); player(d, *att, RED, "9")
        k = ease((p - 0.3) / 0.5)
        ball(d, passer[0] + (720 - passer[0]) * k, passer[1] + (480 - passer[1]) * k)
        if p > 0.55:
            badge(d, W / 2, 1300, "ABSEITS ODER NICHT?", (230, 126, 34), 0.8)


def sc_body(d, p, t, sc):
    cx, top = W / 2, 330
    good, bad = OKGREEN, RED
    blink = 0.5 + 0.5 * math.sin(t * 6)
    # Kopf
    d.ellipse((cx - 85, top, cx + 85, top + 170), fill=good)
    # Rumpf
    d.rounded_rectangle((cx - 150, top + 190, cx + 150, top + 620), 50, fill=good)
    # Arme
    acol = tuple(int(c * (0.6 + 0.4 * blink)) for c in bad) if p > 0.35 else (200, 200, 200)
    d.rounded_rectangle((cx - 255, top + 220, cx - 165, top + 620), 40, fill=acol)
    d.rounded_rectangle((cx + 165, top + 220, cx + 255, top + 620), 40, fill=acol)
    # Beine
    d.rounded_rectangle((cx - 140, top + 640, cx - 20, top + 1040), 40, fill=good)
    d.rounded_rectangle((cx + 20, top + 640, cx + 140, top + 1040), 40, fill=good)
    # Achsel-Linie
    if p > 0.5:
        dashed(d, top + 255, 120, W - 120, YELLOW)
        d.text((120, top + 268), "Grenze: unten an der Achsel", font=font(36), fill=YELLOW)
    d.text((90, top + 60), "ZÄHLT ✓", font=font(52), fill=good)
    tw = d.textlength("ZÄHLT NICHT ✗", font=font(52))
    if p > 0.35:
        d.text((W - 90 - tw, top + 60), "ZÄHLT NICHT ✗", font=font(52), fill=bad)


def sc_cards(d, p, t, sc):
    items = sc["items"]
    text_c(d, 300, sc["title"], 56, YELLOW)
    n = len(items)
    for i, it in enumerate(items):
        appear = ease((p - (0.06 + 0.6 * i / n)) / 0.08)
        if appear <= 0:
            continue
        y = 440 + i * (980 / max(n, 4))
        x_off = (1 - appear) * 300
        h = min(190, 900 / n - 30)
        d.rounded_rectangle((100 + x_off, y, W - 100 + x_off, y + h), 30, fill=(0, 0, 0, 160))
        ic, col = it.get("icon", "✓"), OKGREEN if it.get("ok", True) else RED
        d.ellipse((130 + x_off, y + h / 2 - 50, 230 + x_off, y + h / 2 + 50), fill=col)
        fw = font(56)
        iw = d.textlength(ic, font=fw)
        d.text((180 + x_off - iw / 2, y + h / 2 - 34), ic, font=fw, fill=WHITE)
        lines = wrap(d, it["text"], 50, W - 420)
        for j, ln in enumerate(lines[:2]):
            d.text((265 + x_off, y + h / 2 - 30 * len(lines[:2]) + j * 60), ln, font=font(50), fill=WHITE)


def sc_var(d, p, t, sc):
    badge(d, W / 2, 380, "INDIREKTER FREISTOSS", BLUE, 0.85)
    text_c(d, 470, "an der Stelle des Eingreifens", 46, WHITE, bold=False)
    # Kamera-Linien-Grafik
    box = (110, 600, W - 110, 1300)
    d.rounded_rectangle(box, 24, fill=(20, 20, 30))
    for i in range(1, 8):
        d.line((box[0] + i * 120, box[1], box[0] + i * 120 - 60, box[3]), fill=(40, 60, 80), width=2)
    k = ease(p * 1.6)
    yd = 1000
    ya = 1000 - 18 * k
    d.line((box[0], yd, box[2], yd), fill=BLUE, width=8)
    d.line((box[0], ya, box[2], ya), fill=RED, width=8)
    d.text((140, yd + 16), "Abwehr", font=font(36), fill=BLUE)
    d.text((140, ya - 56), "Angreifer", font=font(36), fill=RED)
    d.text((W - 520, 640), "SEMI-AUTO  ●  REC", font=font(36), fill=RED if int(t * 2) % 2 else (120, 30, 30))
    text_c(d, 1180, "Kameras verfolgen Spieler & Ball", 44, WHITE, bold=False)


def sc_outro(d, p, t, sc):
    text_c(d, 300, "KURZ GESAGT", 70, YELLOW)
    for i, s in enumerate(sc["summary"]):
        if p > 0.05 + i * 0.1:
            d.text((120, 420 + i * 95), "✓  " + s, font=font(46), fill=WHITE)
    if p > 0.35:
        d.rounded_rectangle((90, 760, W - 90, 1130), 30, fill=(0, 0, 0, 170), outline=YELLOW, width=5)
        text_c(d, 790, "QUIZ", 60, YELLOW)
        for j, ln in enumerate(wrap(d, sc["quiz"], 48, W - 260)):
            text_c(d, 880 + j * 62, ln, 48, WHITE)
    if p > 0.7:
        badge(d, W / 2, 1260, sc["next"], RED, 0.75)


SCENES = {"title": sc_title, "pitch": sc_pitch, "body": sc_body, "cards": sc_cards,
          "var": sc_var, "outro": sc_outro}


def sentences(s):
    parts = re.split(r"(?<=[.!?:])\s+", s.strip())
    out = []
    for p_ in parts:  # lange Sätze an Kommas teilen
        if len(p_) > 90:
            sub = re.split(r"(?<=,)\s+", p_)
            cur = ""
            for x in sub:
                if len(cur) + len(x) > 90 and cur:
                    out.append(cur); cur = x
                else:
                    cur = (cur + " " + x).strip()
            if cur:
                out.append(cur)
        else:
            out.append(p_)
    return out


def subs_for(text, dur):
    ss = sentences(text)
    tot = sum(len(x) for x in ss)
    res, t0 = [], 0.0
    for x in ss:
        dt = dur * len(x) / tot
        res.append((t0, t0 + dt, x)); t0 += dt
    return res


def main():
    cfg = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, "tmp"); os.makedirs(tmp, exist_ok=True)
    gap = 0.35
    segs = []
    for i, sc in enumerate(cfg["scenes"]):
        p = os.path.join(tmp, f"v{i}.wav")
        dur = tts(sc["say"], p)
        segs.append((sc, p, dur + gap))
        print(f"Szene {i}: {dur:.1f}s", flush=True)
    total = sum(s[2] for s in segs)
    # Sprachspur zusammensetzen
    voice = np.zeros(int((total + 0.5) * SR), dtype=np.float32)
    pos = 0.0
    for sc, p, dur in segs:
        with wave.open(p) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32767
        i0 = int(pos * SR)
        voice[i0:i0 + len(a)] += a[: len(voice) - i0]
        pos += dur
    vpath = os.path.join(tmp, "voice.wav")
    with wave.open(vpath, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.int16(np.clip(voice, -1, 1) * 32767).tobytes())
    mpath = os.path.join(tmp, "music.wav")
    music(total + 0.5, mpath)
    apath = os.path.join(tmp, "mix.m4a")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", mpath, "-filter_complex",
                    "[1]volume=0.22[m];[m][0]sidechaincompress=threshold=0.05:ratio=4:release=400[md];"
                    "[0][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5",
                    "-c:a", "aac", "-b:a", "192k", apath], check=True)

    global BG
    BG = background()
    vid = os.path.join(out, cfg["file"])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", apath,
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "copy", "-shortest", "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    for sc, p, dur in segs:
        nf = int(round(dur * FPS))
        subs = subs_for(sc["say"], dur - gap)
        for f in range(nf):
            t = f / FPS
            img = BG.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            if sc["type"] != "title":
                header(d, cfg["topic"], cfg["number"])
            SCENES[sc["type"]](d, t / dur, t, sc)
            cur = next((s for a, b, s in subs if a <= t < b), subs[-1][2])
            subtitle(d, cur)
            # Fortschrittsbalken
            d.rectangle((0, H - 14, W * (f / nf), H), fill=YELLOW)
            img.paste(ov, (0, 0), ov)
            ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    print("fertig:", vid, f"{total:.1f}s")


if __name__ == "__main__":
    main()
