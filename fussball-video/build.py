"""Renders the vertical TikTok video (1080x1920) and the cover image from segments.json + audio/."""
import json, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F = lambda s, b=True: ImageFont.truetype(BOLD if b else REG, s)
GREEN1, GREEN2 = (12, 70, 38), (6, 38, 22)
YEL, WHITE, RED, BLACK = (255, 214, 0), (255, 255, 255), (230, 40, 50), (0, 0, 0)

segs = json.load(open("segments.json"))
for s in segs:
    s["dur"] = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", f"audio/{s['id']}.wav"]))
TOTAL = sum(s["dur"] for s in segs)


def background():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(GREEN1[i] * (1 - t) + GREEN2[i] * t) for i in range(3)))
    for i in range(0, H, 160):  # mown-grass stripes
        if (i // 160) % 2:
            ov = Image.new("RGBA", (W, 160), (255, 255, 255, 10))
            img.paste(ov, (0, i), ov)
    return img


BG = background()


def ctext(d, y, text, font, fill=WHITE, stroke=0, sfill=BLACK, spacing=12):
    bb = d.multiline_textbbox((0, 0), text, font=font, align="center", spacing=spacing, stroke_width=stroke)
    d.multiline_text(((W - (bb[2] - bb[0])) / 2, y), text, font=font, fill=fill, align="center",
                     spacing=spacing, stroke_width=stroke, stroke_fill=sfill)
    return bb[3] - bb[1]


def ease(x):
    x = max(0, min(1, x))
    return 1 - (1 - x) ** 3


# ---------- visualisations (centre area y≈620..1400) ----------
def viz_title(d, t, img):
    cx, cy = W // 2, 1010
    r = 190 + 8 * math.sin(t * 4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(20, 20, 20), outline=WHITE, width=10)
    # whistle
    d.ellipse([cx - 110, cy - 60, cx + 30, cy + 80], fill=(200, 200, 210))
    d.rectangle([cx - 20, cy - 60, cx + 130, cy - 5], fill=(200, 200, 210))
    d.ellipse([cx - 55, cy - 5, cx - 25, cy + 25], fill=(20, 20, 20))
    if t > 1.0:  # red cross
        a = ease((t - 1.0) * 3)
        L = 170 * a
        d.line([cx - L, cy - L, cx + L, cy + L], fill=RED, width=26)
        d.line([cx - L, cy + L, cx + L, cy - L], fill=RED, width=26)


def viz_book(d, t, img):
    s = ease(t * 2)
    x0, y0 = W // 2 - 230, 820 + (1 - s) * 200
    d.rounded_rectangle([x0, y0, x0 + 460, y0 + 380], 24, fill=(245, 240, 225), outline=YEL, width=8)
    d.text((x0 + 30, y0 + 25), "SPIELREGELN", font=F(42), fill=(30, 30, 30))
    d.text((x0 + 175, y0 + 85), "5", font=F(230), fill=GREEN1)
    d.text((x0 + 30, y0 + 320), "Der Schiedsrichter", font=F(34, False), fill=(60, 60, 60))


def pitch_base(d):
    x0, y0, x1, y1 = 140, 640, 940, 1400
    d.rectangle([x0, y0, x1, y1], outline=WHITE, width=5)
    d.line([x0, (y0 + y1) // 2, x1, (y0 + y1) // 2], fill=WHITE, width=5)
    d.ellipse([W // 2 - 90, (y0 + y1) // 2 - 90, W // 2 + 90, (y0 + y1) // 2 + 90], outline=WHITE, width=5)
    d.rectangle([W // 2 - 200, y0, W // 2 + 200, y0 + 150], outline=WHITE, width=5)
    d.rectangle([W // 2 - 90, y0 - 25, W // 2 + 90, y0], outline=WHITE, width=5)


def dot(d, x, y, col, r=26):
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=BLACK, width=3)


def lerp(a, b, k):
    return a + (b - a) * k


def viz_pitch(d, t, img):
    pitch_base(d)
    mid = (430, 1180)
    st0, st1 = (700, 980), (560, 720)
    foul = t > 3.0
    dot(d, 380 if not foul else 400, 1230, RED)  # defender
    dot(d, *mid, (40, 120, 255))
    k = ease((t - 6) / 2.5)
    sx, sy = lerp(st0[0], st1[0], k), lerp(st0[1], st1[1], k)
    dot(d, sx, sy, (40, 120, 255))
    dot(d, 760, 900, RED)
    if 3 < t < 6 and int(t * 4) % 2:
        d.text((300, 1270), "FOUL!", font=F(60), fill=YEL, stroke_width=4, stroke_fill=BLACK)
    if t < 5:
        bx, by = mid[0] + 30, mid[1] - 20
    else:
        kb = ease((t - 5) / 1.5)
        bx, by = lerp(mid[0] + 30, sx, kb), lerp(mid[1] - 20, sy - 30, kb)
    if t > 5:
        d.line([mid[0] + 30, mid[1] - 20, bx, by], fill=YEL, width=6)
    d.ellipse([bx - 14, by - 14, bx + 14, by + 14], fill=WHITE, outline=BLACK, width=3)
    if t > 9:
        d.text((600, 680), "TOR?!", font=F(64), fill=YEL, stroke_width=4, stroke_fill=BLACK)


def viz_ref(d, t, img):
    cx, base = W // 2, 1380
    d.ellipse([cx - 55, base - 560, cx + 55, base - 450], fill=(240, 200, 160), outline=BLACK, width=4)
    d.rectangle([cx - 80, base - 440, cx + 80, base - 200], fill=(20, 20, 20))
    d.line([cx - 40, base - 200, cx - 60, base], fill=(20, 20, 20), width=36)
    d.line([cx + 40, base - 200, cx + 60, base], fill=(20, 20, 20), width=36)
    a = ease((t - 0.8) / 1.0)
    ang = math.radians(lerp(80, 15, a))  # from hanging to pointing forward
    for sgn in (-1, 1):
        sx, sy = cx + sgn * 80, base - 420
        ex = sx + sgn * 230 * math.cos(ang) * (0.6 + 0.4 * a)
        ey = sy + 230 * math.sin(ang)
        d.line([sx, sy, ex, ey], fill=(20, 20, 20), width=34)
        d.ellipse([ex - 22, ey - 22, ex + 22, ey + 22], fill=(240, 200, 160))
    if a > 0.9:
        sc = 1 + 0.05 * math.sin(t * 8)
        f = F(int(80 * sc))
        ctext(d, 700, "VORTEIL!", f, fill=YEL, stroke=6)


def viz_timer(d, t, img):
    cx, cy, r = W // 2, 1010, 230
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 80), width=18)
    ph = (t % 4) / 3
    if ph <= 1:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * (1 - ph), fill=YEL, width=18)
        n = 3 - int(min(ph, 0.999) * 3)
        ctext(d, cy - 140, str(n), F(240), fill=WHITE)
    else:
        ctext(d, cy - 70, "PFIFF!", F(110), fill=RED, stroke=5)


def card(img, x, y, col, rot):
    c = Image.new("RGBA", (220, 310), (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle([0, 0, 219, 309], 20, fill=col + (255,), outline=(0, 0, 0, 255), width=5)
    c = c.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.paste(c, (int(x - c.width / 2), int(y - c.height / 2)), c)


def viz_cards(d, t, img):
    k = ease(t / 1.2)
    card(img, lerp(-200, 420, k), 1000, YEL, 8)
    if t > 2:
        d.text((570, 860), "beim\nnächsten\nStopp", font=F(56), fill=WHITE, spacing=10)
    if t > 9:
        k2 = ease((t - 9) / 1)
        card(img, lerp(1300, 800, k2), 1270, RED, -10)
        if t > 10:
            d.line([700, 1150, 900, 1390], fill=WHITE, width=14)
            d.line([700, 1390, 900, 1150], fill=WHITE, width=14)


def viz_box(d, t, img):
    x0, y0 = 160, 700
    d.rectangle([x0, y0, W - x0, y0 + 520], outline=WHITE, width=6)
    d.rectangle([W // 2 - 180, y0, W // 2 + 180, y0 + 180], outline=WHITE, width=6)
    d.rectangle([W // 2 - 110, y0 - 40, W // 2 + 110, y0], outline=WHITE, width=6)
    d.arc([W // 2 - 170, y0 + 520 - 110, W // 2 + 170, y0 + 520 + 110], 200, 340, fill=WHITE, width=6)
    sy = y0 + 330
    pulse = 18 + 6 * math.sin(t * 5)
    d.ellipse([W // 2 - pulse, sy - pulse, W // 2 + pulse, sy + pulse], fill=WHITE)
    ctext(d, sy + 40, "11 m", F(64), fill=YEL, stroke=4)


def viz_outro(d, t, img):
    sc = 1 + 0.06 * math.sin(t * 5)
    bw, bh = 560 * sc, 150 * sc
    d.rounded_rectangle([W / 2 - bw / 2, 860 - bh / 2, W / 2 + bw / 2, 860 + bh / 2], 75, fill=RED)
    ctext(d, 860 - 45, "FOLGEN", F(80))
    ctext(d, 1000, "Welche Regel als Nächstes?\n⬇ Schreib's in die Kommentare", F(46, False))


VIZ = dict(title=viz_title, book=viz_book, pitch=viz_pitch, ref=viz_ref, timer=viz_timer,
           cards=viz_cards, box=viz_box, outro=viz_outro)


def chunks(text, n=4):
    w = text.replace("…", "").split()
    return [" ".join(w[i:i + n]) for i in range(0, len(w), n)]


def frame(seg, t, gt):
    img = BG.copy()
    d = ImageDraw.Draw(img, "RGBA")
    # header
    d.rounded_rectangle([60, 110, W - 60, 200], 45, fill=(0, 0, 0, 140))
    ctext(d, 130, "FUSSBALL ERKLÄRT · REGEL DES TAGES", F(40), fill=YEL)
    # title pops in
    s = ease(t * 3)
    ctext(d, 260 + (1 - s) * 40, seg["title"], F(86 if "\n" in seg["title"] else 92), fill=WHITE, stroke=6)
    VIZ[seg["viz"]](d, t, img)
    d = ImageDraw.Draw(img, "RGBA")
    if seg["sub"]:
        ctext(d, 1440, seg["sub"], F(46), fill=WHITE, stroke=3)
    # captions
    cs = chunks(seg["text"])
    lens = [len(c) + 6 for c in cs]
    pos = t / seg["dur"] * sum(lens) * 1.02
    i, acc = 0, 0
    while i < len(cs) - 1 and acc + lens[i] < pos:
        acc += lens[i]
        i += 1
    cap = cs[i]
    f = F(58)
    bb = d.textbbox((0, 0), cap, font=f)
    cw = bb[2] - bb[0]
    d.rounded_rectangle([(W - cw) / 2 - 30, 1630, (W + cw) / 2 + 30, 1730], 20, fill=(0, 0, 0, 170))
    d.text(((W - cw) / 2, 1645), cap, font=f, fill=YEL)
    # progress bar
    d.rectangle([0, H - 14, W * gt / TOTAL, H], fill=YEL)
    return img


def render():
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "20", "-pix_fmt", "yuv420p", "build/video_noaudio.mp4"], stdin=subprocess.PIPE)
    gt = 0.0
    for seg in segs:
        n = round(seg["dur"] * FPS)
        for k in range(n):
            ff.stdin.write(frame(seg, k / FPS, gt + k / FPS).tobytes())
        gt += n / FPS
        print(seg["id"], "done", flush=True)
    ff.stdin.close()
    ff.wait()


def cover():
    img = BG.copy()
    d = ImageDraw.Draw(img, "RGBA")
    viz_ref(d, 3, img)
    d.rounded_rectangle([60, 110, W - 60, 200], 45, fill=(0, 0, 0, 160))
    ctext(d, 130, "REGEL DES TAGES", F(44), fill=YEL)
    ctext(d, 250, "FOUL –\nABER KEIN\nPFIFF?!", F(118), fill=WHITE, stroke=8, spacing=4)
    d.rounded_rectangle([90, 1460, W - 90, 1640], 30, fill=RED)
    ctext(d, 1480, "Die Vorteilsregel\nin 2 Minuten erklärt", F(62))
    ctext(d, 1700, "Das wissen die wenigsten!", F(50, False), fill=YEL)
    img.save("build/cover.png")


if __name__ == "__main__":
    import os
    os.makedirs("build", exist_ok=True)
    cover()
    if "cover" not in sys.argv:
        render()
