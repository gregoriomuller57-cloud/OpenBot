"""Rendert ein Hochformat-Erklärvideo (1080x1920) aus skript.json.

Aufruf: python3 render.py <ordner> [Tag-Nummer]
Wenn <ordner>/voice/NN.wav (oder .mp3) existiert, wird die Stimme eingemischt und die
Segmentlänge an die Audiolänge angepasst. Sonst richtet sich die Länge nach der Lesezeit.
"""
import json, math, os, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
F = "/usr/share/fonts/opentype/inter/"
def font(n, s): return ImageFont.truetype(F + n, s)
BLACK, XB, BOLD, SEMI = (font("InterDisplay-Black.otf", 1), "Inter-ExtraBold.otf", "Inter-Bold.otf", "Inter-SemiBold.otf")
_fc = {}
def f(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = font(name if isinstance(name, str) else "InterDisplay-Black.otf", size)
    return _fc[k]
D = "InterDisplay-Black.otf"

YELLOW, WHITE, RED, GREEN_D, GREEN_L, INK = (255, 214, 0), (255, 255, 255), (235, 52, 64), (9, 64, 38), (22, 120, 66), (12, 18, 16)

folder = sys.argv[1]
day = sys.argv[2] if len(sys.argv) > 2 else "1"
segs = json.load(open(os.path.join(folder, "skript.json")))

def audio_len(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    return float(out.strip())

voice = []
for i, s in enumerate(segs):
    p = next((os.path.join(folder, "voice", f"{i:02d}.{e}") for e in ("wav", "mp3") if os.path.exists(os.path.join(folder, "voice", f"{i:02d}.{e}"))), None)
    voice.append(p)
    s["dur"] = (audio_len(p) + 0.45) if p else max(4.0, len(s["say"].split()) / 2.2 + 1.2)
total = sum(s["dur"] for s in segs)

# ---------- Hintergrund (Rasen mit Streifen + Linien) ----------
def make_bg():
    im = Image.new("RGB", (W, H), GREEN_D)
    d = ImageDraw.Draw(im)
    for i in range(0, H, 160):
        d.rectangle([0, i, W, i + 80], fill=(12, 74, 44))
    lc = (40, 120, 80)
    d.ellipse([W/2-260, H/2-260, W/2+260, H/2+260], outline=lc, width=8)
    d.line([0, H/2, W, H/2], fill=lc, width=8)
    vign = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vign)
    for r in range(0, 38):
        vd.rectangle([r*14, r*20, W-r*14, H-r*20], fill=int(r*5.5))
    vign = vign.filter(ImageFilter.GaussianBlur(60))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(im, dark, vign)
BG = make_bg()

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3

def center_text(d, y, txt, fnt, fill, stroke=0, sfill=INK):
    for line in txt.split("\n"):
        w = d.textlength(line, font=fnt)
        d.text(((W - w) / 2, y), line, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=sfill)
        y += fnt.size * 1.12
    return y

def pill(d, cx, cy, txt, fnt, bg, fg):
    w = d.textlength(txt, font=fnt)
    d.rounded_rectangle([cx - w/2 - 34, cy - fnt.size*0.75, cx + w/2 + 34, cy + fnt.size*0.75], radius=fnt.size, fill=bg)
    d.text((cx - w/2, cy - fnt.size*0.62), txt, font=fnt, fill=fg)

def ball(d, cx, cy, r):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=WHITE, outline=INK, width=max(3, r//14))
    pts = [(cx + r*0.42*math.cos(a), cy + r*0.42*math.sin(a)) for a in [math.radians(-90 + 72*k) for k in range(5)]]
    d.polygon(pts, fill=INK)
    for a in [math.radians(-90 + 72*k) for k in range(5)]:
        d.line([(cx + r*0.42*math.cos(a), cy + r*0.42*math.sin(a)), (cx + r*0.98*math.cos(a), cy + r*0.98*math.sin(a))], fill=INK, width=max(3, r//14))

def clock(d, cx, cy, r, frac, col):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255, 255, 255, 30), outline=WHITE, width=12)
    d.pieslice([cx-r+22, cy-r+22, cx+r-22, cy+r-22], -90, -90 + 360*frac, fill=col)

def flag(d, x, y, s, t):
    d.rectangle([x, y, x+14, y+s], fill=WHITE)
    wav = math.sin(t*6) * 14
    d.polygon([(x+14, y), (x+14+s*0.55, y+s*0.12+wav), (x+14, y+s*0.3)], fill=RED)

def person(d, cx, cy, s, col):
    d.ellipse([cx-s*0.22, cy-s, cx+s*0.22, cy-s*0.56], fill=col)
    d.rounded_rectangle([cx-s*0.32, cy-s*0.5, cx+s*0.32, cy+s*0.2], radius=int(s*0.15), fill=col)

# ---------- Segment-Grafiken (Mitte des Bildes, y ca. 520..1250) ----------
def visual(img, d, s, lt, dur):
    t = s["t"]; a = ease(lt / 0.5)
    cy = 880
    if t == "hook":
        flag(d, 300, cy - 260, 380, lt)
        f2 = f(D, int(300 * (0.6 + 0.4*a)))
        center_text(d, cy - 140, "?!", f2, YELLOW, 10)
        ball(d, 760, cy + 140, 90)
    elif t == "intro":
        r = int(260 * a)
        d.ellipse([W/2-r, cy-r, W/2+r, cy+r], fill=YELLOW)
        if a > 0.3: center_text(d, cy - 190, "8", f(D, 360), INK)
        pill(d, W/2, cy + 330, "NEU SEIT 2025", f(XB, 52), RED, WHITE)
    elif t == "old":
        clock(d, W/2 - 200, cy, 170, 6/60, YELLOW)
        center_text(d, cy + 200, "", f(D, 10), WHITE)
        d.text((W/2 - 280, cy + 200), "6 s Regel", font=f(XB, 54), fill=WHITE)
        frac = min(1, lt / dur * 1.6) * 20 / 60
        clock(d, W/2 + 220, cy, 170, frac, RED)
        d.text((W/2 + 100, cy + 200), f"{int(frac*60)} s real", font=f(XB, 54), fill=RED)
        if lt > 1.2:
            d.line([W/2-400, cy-200, W/2, cy+200], fill=RED, width=18)
    elif t == "old2":
        bx = 160; d.rectangle([bx, cy - 240, W - bx, cy + 200], outline=WHITE, width=10)
        d.rectangle([W/2 - 200, cy - 240, W/2 + 200, cy - 110], outline=WHITE, width=10)
        for k in range(7):
            person(d, W/2 - 270 + k*90, cy - 140 + 50*math.sin(lt*3 + k)*0.2, 90, (230, 60, 70) if k % 2 else (70, 140, 255))
        ball(d, W/2, cy + 80, 40)
        pill(d, W/2, cy + 320, "INDIREKTER FREISTOSS", f(XB, 50), WHITE, INK)
    elif t == "new":
        s1 = f(D, int(330 * (0.7 + 0.3*a)))
        center_text(d, cy - 260, "8", s1, YELLOW, 10)
        center_text(d, cy + 110, "SEKUNDEN", f(D, 130), WHITE, 6)
    elif t == "count":
        n = max(0, 8 - int(lt / max(1, (dur - 1.2)) * 8))
        frac = n / 8
        clock(d, W/2, cy - 40, 300, frac, YELLOW if n > 5 else RED)
        center_text(d, cy - 200, str(n) if n else "!", f(D, 300), WHITE, 12)
        if 0 < n <= 5:
            pill(d, W/2, cy + 340, f"SCHIRI ZEIGT: {n} FINGER", f(XB, 50), RED, WHITE)
        else:
            pill(d, W/2, cy + 340, "UHR LÄUFT AB KONTROLLE", f(XB, 50), WHITE, INK)
    elif t == "corner":
        d.line([140, cy + 300, W - 120, cy + 300], fill=WHITE, width=10)
        d.line([W - 140, cy + 300, W - 140, cy - 320], fill=WHITE, width=10)
        d.arc([W - 260, cy + 180, W - 20, cy + 420], 180, 270, fill=WHITE, width=10)
        flag(d, W - 150, cy + 60, 240, lt)
        bxp = W - 200 - 500 * (1 - a)
        ball(d, int(bxp), cy + 250, 46)
        sc = 1 + 0.06*math.sin(lt*5)
        center_text(d, cy - 330, "ECKE!", f(D, int(200*sc)), YELLOW, 10)
        center_text(d, cy - 90, "für den Gegner", f(XB, 70), WHITE, 4)
    elif t == "why":
        clock(d, W/2, cy - 60, 220, (lt % 3) / 3, YELLOW)
        pill(d, W/2, cy + 260, "ZEITSCHINDEN", f(XB, 66), RED, WHITE)
        if lt > 0.8:
            d.line([W/2 - 300, cy + 260, W/2 + 300, cy + 260], fill=WHITE, width=14)
        center_text(d, cy + 360, "mehr echte Spielzeit", f(XB, 60), YELLOW, 4)
    elif t == "tip":
        items = [("Torwart liegt am Boden", False), ("Gegner bedrängt ihn", False), ("Ball ruhig in den Händen", True)]
        for k, (txt, on) in enumerate(items):
            ak = ease((lt - 0.6*k) / 0.4)
            if ak <= 0: continue
            y = cy - 260 + k*210; x0 = 110 + int((1-ak)*-400)
            d.rounded_rectangle([x0, y, W - 110, y + 160], radius=40, fill=(255, 255, 255) if on else (20, 30, 26))
            d.text((x0 + 40, y + 28), "UHR LÄUFT" if on else "STOPP", font=f(XB, 40), fill=RED if not on else (20, 120, 60))
            d.text((x0 + 40, y + 80), txt, font=f(BOLD, 52), fill=INK if on else WHITE)
    elif t == "summary":
        d.ellipse([W/2-360-150, cy-150, W/2-360+150, cy+150], fill=YELLOW)
        center_text(d, cy - 120, "", f(D, 10), INK)
        d.text((W/2 - 360 - 60, cy - 140), "8", font=f(D, 220), fill=INK)
        if a > 0.2: d.polygon([(W/2-150, cy-40), (W/2+20, cy-40), (W/2+20, cy-90), (W/2+120, cy), (W/2+20, cy+90), (W/2+20, cy+40), (W/2-150, cy+40)], fill=WHITE)
        if lt > 0.6: flag(d, W/2 + 230, cy - 160, 300, lt)
        center_text(d, cy + 230, "8 Sek. halten\nsonst Ecke", f(D, 96), WHITE, 6)
    elif t == "outro":
        ball(d, W/2, cy - 120 + int(40*abs(math.sin(lt*3))), 150)
        pill(d, W/2, cy + 180, "FOLGEN", f(D, 90), RED, WHITE)
        center_text(d, cy + 300, "Morgen: die nächste Regel", f(XB, 62), YELLOW, 4)

def wrap_sub(txt, fnt, d, maxw=920):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=fnt) > maxw and cur: lines.append(cur); cur = w
        else: cur = test
    if cur: lines.append(cur)
    return lines

def chunks(say):
    # Untertitel in Häppchen von max. 2 Zeilen
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = wrap_sub(say, f(XB, 62), tmp)
    return [lines[i:i+2] for i in range(0, len(lines), 2)]

for s in segs: s["chunks"] = chunks(s["say"])

def frame(tg):
    acc = 0
    for i, s in enumerate(segs):
        if tg < acc + s["dur"] or i == len(segs) - 1: break
        acc += s["dur"]
    lt = tg - acc
    img = BG.copy(); d = ImageDraw.Draw(img, "RGBA")
    # Kopfzeile
    pill(d, W/2, 150, f"FUSSBALL ERKLÄRT · TAG {day}", f(XB, 40), YELLOW, INK)
    a = ease(lt / 0.4)
    ty = 250 - int((1 - a) * 40)
    tsz = 84 if "\n" in s["title"] else 92
    while max(d.textlength(l, font=f(D, tsz)) for l in s["title"].split("\n")) > 980: tsz -= 4
    center_text(d, ty, s["title"], f(D, tsz), WHITE, 6)
    visual(img, d, s, lt, s["dur"])
    # Untertitel
    ch = s["chunks"]; words = [len(" ".join(c).split()) for c in ch]; tot = sum(words)
    usable = s["dur"] - 0.3; t0 = 0; idx = 0
    for k, n in enumerate(words):
        if lt < t0 + usable * n / tot: idx = k; break
        t0 += usable * n / tot; idx = k
    lines = ch[idx]; fs = f(XB, 62)
    y0 = 1420
    d.rounded_rectangle([60, y0 - 30, W - 60, y0 + 2*78 + 20], radius=36, fill=(0, 0, 0, 150))
    yy = y0 + (39 if len(lines) == 1 else 0)
    for ln in lines:
        w = d.textlength(ln, font=fs); d.text(((W - w)/2, yy), ln, font=fs, fill=WHITE); yy += 78
    # Fortschrittsbalken
    d.rectangle([0, H - 14, W, H], fill=(0, 0, 0, 120))
    d.rectangle([0, H - 14, int(W * tg / total), H], fill=YELLOW)
    return img

out = os.path.join(folder, "video_tiktok.mp4")
silent = os.path.join(folder, "_silent.mp4")
nfr = int(total * FPS)
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
for i in range(nfr):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close(); p.wait()

if any(voice):
    # Stimme segmentweise mit Pausen zusammensetzen
    parts, acc = [], 0
    filt = []
    inputs = []
    for i, (s, v) in enumerate(zip(segs, voice)):
        if v:
            inputs += ["-i", v]
            filt.append(f"[{len(inputs)//2}:a]adelay={int(acc*1000)}|{int(acc*1000)}[a{i}]")
            parts.append(f"[a{i}]")
        acc += s["dur"]
    fc = ";".join(filt) + ";" + "".join(parts) + f"amix=inputs={len(parts)}:normalize=0,apad[aout]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(silent)
else:
    os.replace(silent, out)
print(f"fertig: {out} ({total:.1f}s, Stimme: {'ja' if any(voice) else 'nein'})")
