"""Erzeugt die Sprachspuren mit Piper (neuronale Stimme "Thorsten", CC0).
Neu in Folge 11 (noch menschlicher):
- Nebenbemerkungen: Text in (Klammern) wird wie ein Einschub gesprochen – leiser, etwas schneller, minimal tiefer,
  mit kurzer Mini-Pause davor und danach, so wie man im Gespräch kurz etwas „nebenbei“ sagt.
- Phrasen innerhalb eines Satzes überlappen sich um ein paar Millisekunden (weicher Übergang statt Stückel-Sprechen).
- Pro Szene ein leicht anderes Grundtempo (Tagesform), damit das Video nicht wie aus einem Guss vorgelesen klingt.
Aus Folge 10 übernommen:
- Schneller Satzanfang: die erste Phrase eines längeren Satzes kommt etwas zügiger, wie wenn man loslegt, die letzte ruhiger.
- Lebendige Tonhöhe: ein ganz feines, langsames Schwanken der Tonhöhe (kein „Roboter-Monoton“ mehr in langen Phrasen).
- Nahbesprechung: etwas mehr Wärme im Bass und weniger Raum – klingt, als würde jemand direkt ins Handy-Mikro reden.
- Zahlen und Jahreszahlen werden im Skript ausgeschrieben, damit sie natürlich gesprochen werden.
Aus Folge 09 übernommen:
- Weichere Zischlaute: ein De-Esser nimmt die scharfen S- und Sch-Laute der synthetischen Stimme zurück.
- Kurze Zögerer: vor manchen betonten Wörtern eine winzige Pause, wie wenn man kurz das richtige Wort sucht.
- Natürlicherer Satzabstand: nach Fragen und Ausrufen etwas längere, nach kurzen Sätzen kürzere Pausen.
- Im Mix (mix.sh) liegt ein ganz leiser Raumklang unter der Stimme, damit Pausen nicht „digital tot“ klingen.
Aus Folge 08 übernommen:
- Weiche Übergänge: jede Phrase wird kurz ein- und ausgeblendet, damit keine harten Schnitte und Klicks zwischen den Stücken zu hören sind.
- Lautstärke-Bogen: Sätze beginnen etwas kräftiger und werden zum Ende hin leiser, wie beim echten Ausatmen.
- Lächeln in der Stimme: Einstieg und Abschluss bekommen etwas mehr Glanz in den Höhen, Erklärteile klingen wärmer.
- Etwas mehr Zufall im Sprechtempo, damit nicht jeder Satz gleich klingt.
Aus Folge 07 übernommen (siehe dort):
- Satzende gedehnt: das letzte Wort jedes Satzes wird etwas langsamer und tiefer gesprochen, wie beim echten Ausatmen am Satzende.
- Stimmung je Szene: Einstieg und Auflösung lebhafter (schneller, höher), Erklärteile ruhiger, Zusammenfassung bedächtig.
- Kurze Einwürfe wie „Okay“, „Also“, „Hä?“ werden schneller und lockerer gesprochen, ohne Pause danach.
Aus Folge 06 übernommen: „…“ im Skript = hörbare Denkpause.
Aus Folge 05 übernommen:
- Betonung: Wörter in *Sternchen* werden langsamer, etwas höher und lauter gesprochen – wie ein Mensch, der etwas hervorhebt.
- Satzmelodie: Aussagesätze fallen zum Ende hin leicht ab, Fragen gehen nach oben.
- Atmer: vor längeren Sätzen ein leiser, kurzer Einatmer (aus gefiltertem Rauschen erzeugt).
- Alles aus Folge 04 bleibt: Phrasen an Kommas, Denkpausen, wechselndes Tempo, warmer Klang, kleiner Raum.
Aufruf: python3.13 tts.py <arbeitsordner> <pfad/zu/de-thorsten-low.onnx>
"""
import array, json, math, random, re, subprocess, sys, wave
sys.path.insert(0, ".")
from piper import PiperVoice, SynthesisConfig
from segments import SEGMENTS
S, model = sys.argv[1], sys.argv[2]
random.seed(11)
voice = PiperVoice.load(model)
# neuere espeak-Daten liefern "ç" (ich-Laut) zerlegt als "c" + Cedille; die Stimme kennt nur das fertige "ç"
_ph = voice.phonemize
def _fix(text):
    out = []
    for sent in _ph(text):
        res = []
        for p in sent:
            if p == "̧" and res and res[-1] == "c": res[-1] = "ç"
            elif p in voice.config.phoneme_id_map: res.append(p)
        out.append(res)
    return out
voice.phonemize = _fix
rate = voice.config.sample_rate

def sentences(txt):
    return [s.strip() for s in re.split(r"(?<=[.!?:…])\s+", txt) if s.strip()]

def phrases(sent):
    """Teilt an Kommas und um (Einschübe) herum; Einschübe bleiben als eigene Phrase mit Klammern erhalten."""
    parts = []
    for blk in re.split(r"\s*(\([^)]*\))\s*", sent):
        if blk.startswith("("): parts.append(blk); continue
        parts += [p.strip() for p in re.split(r"(?<=,)\s+", blk) if p.strip()]
    if len(parts) > 1 and any(p.startswith("(") for p in parts):
        return parts
    out = []
    for p in parts:
        if out and len(out[-1].replace("*", "").split()) < 3: out[-1] += " " + p
        else: out.append(p)
    return out

def pieces(phrase):
    """Teilt eine Phrase in (Text, betont?) – betonte Wörter werden einzeln gesprochen."""
    out = []
    for k, part in enumerate(re.split(r"\*([^*]+)\*", phrase)):
        part = part.strip()
        if part: out.append((part, k % 2 == 1))
    return out

def fade(pcm, ms_in=12, ms_out=28):
    """Weiche Ein-/Ausblendung einer Phrase gegen harte Schnitte und Klicks."""
    a = array.array("h"); a.frombytes(pcm)
    n_in, n_out = min(len(a), int(rate * ms_in / 1000)), min(len(a), int(rate * ms_out / 1000))
    for i in range(n_in): a[i] = int(a[i] * i / n_in)
    for i in range(n_out): a[-1 - i] = int(a[-1 - i] * i / n_out)
    return a.tobytes()

def join(pcm, nxt, ms=18):
    """Hängt nxt an pcm an und lässt beide ms Millisekunden überlappen (weicher Übergang)."""
    a, b = array.array("h"), array.array("h"); a.frombytes(pcm); b.frombytes(nxt)
    n = min(int(rate * ms / 1000), len(a), len(b))
    if n == 0: return pcm + nxt
    for i in range(n): a[len(a) - n + i] = max(-32768, min(32767, a[len(a) - n + i] + b[i]))
    return a.tobytes() + b[n:].tobytes()

def silence(sec): return b"\x00\x00" * int(rate * sec)

def breath(sec):
    """Leiser Einatmer: rosa-ähnliches Rauschen mit Hüllkurve, später durch Bandpass gefiltert."""
    n, out, last = int(rate * sec), array.array("h"), 0.0
    for i in range(n):
        last = 0.85 * last + 0.15 * random.uniform(-1, 1)
        env = math.sin(math.pi * i / n) ** 1.6
        out.append(int(last * env * 1100))
    return out.tobytes()

def synth(text, ls, ns):
    cfg = SynthesisConfig(length_scale=ls, noise_scale=ns, noise_w_scale=0.9)
    return b"".join(c.audio_int16_bytes for c in voice.synthesize(text, syn_config=cfg))

def shape(pcm, factor, gain, tmp, af_extra=""):
    """Tonhöhe um factor verschieben (Länge bleibt), Lautstärke anpassen."""
    with wave.open(tmp + ".in.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(pcm)
    af = f"asetrate={int(rate * factor)},aresample={rate},atempo={1 / factor:.5f},volume={gain:.3f}"
    if af_extra: af += "," + af_extra
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp + ".in.wav", "-af", af,
                    "-ac", "1", "-f", "s16le", tmp + ".out.raw"], check=True)
    return open(tmp + ".out.raw", "rb").read()

# Stimmung je Szene: (Tempo-Faktor auf length_scale, Tonhöhen-Versatz)
MOOD = {"hook": (0.93, 0.02), "intro": (0.96, 0.012), "wrong": (0.96, 0.012), "box": (0.97, 0.01),
        "recap": (1.04, -0.008), "outro": (0.97, 0.01)}
FILLERS = ("okay", "also", "hä", "ja", "so")

def lerp_arc(k, n):
    """Satzanfang etwas kräftiger, Satzende leiser."""
    return 1.06 if n == 1 else 1.06 - 0.14 * k / (n - 1)

# Lächeln in der Stimme: mehr Glanz bei Einstieg/Abschluss, wärmer in den Erklärteilen
SMILE = {"hook": "equalizer=f=4500:t=q:w=1.2:g=2.5,", "intro": "equalizer=f=4500:t=q:w=1.2:g=2,",
         "outro": "equalizer=f=4500:t=q:w=1.2:g=2,", "recap": "equalizer=f=220:t=q:w=1:g=1.5,"}

def split_last(p):
    """Trennt das letzte Wort einer Phrase ab (für die Dehnung am Satzende)."""
    if "*" in p: return p, None
    w = p.split()
    if len(w) < 4: return p, None
    return " ".join(w[:-1]), w[-1]

durs = []
for i, (sc, _, txt) in enumerate(SEGMENTS):
    m_ls, m_f = MOOD.get(sc, (1.0, 0.0))
    m_ls *= random.uniform(0.98, 1.02)                                     # Tagesform je Szene
    raw, out = f"{S}/raw{i:02d}.wav", f"{S}/seg{i:02d}.wav"
    pcm = b""
    for s in sentences(txt):
        ask, plain = s.endswith("?"), s.replace("*", "")
        dots = s.endswith("…"); s = s.rstrip("…").strip() or s
        if len(plain.split()) >= 9 and random.random() < 0.75:          # Atmer vor längeren Sätzen
            pcm += shape(breath(random.uniform(0.28, 0.38)), 1.0, 1.0, f"{S}/br", "bandpass=f=1800:width_type=h:w=2600")
            pcm += silence(0.05)
        ph = phrases(s)
        filler = len(plain.split()) <= 2 and plain.strip(".,!?: ").lower() in FILLERS
        for k, p in enumerate(ph):
            aside = p.startswith("(")
            if aside:                                                      # Nebenbemerkung: leiser, schneller, tiefer
                pcm += silence(0.07)
                audio = synth(p.strip("() "), random.uniform(0.82, 0.88) * m_ls, 0.6)
                pcm += fade(shape(audio, 0.985 + m_f, 0.72, f"{S}/ph"), 20, 40) + silence(0.09)
                continue
            last = k == len(ph) - 1
            base_ls = random.uniform(0.85, 0.93) if s.endswith(("?", "!")) else random.uniform(0.88, 0.97)
            arc = lerp_arc(k, len(ph))                                     # Lautstärke-Bogen im Satz
            base_ls *= m_ls * (0.9 if filler else 1.0) * (0.96 if k == 0 and len(ph) > 1 else 1.03 if last and len(ph) > 1 else 1.0)
            base_f = random.uniform(0.985, 1.02) + m_f
            if last and not ask: base_f -= 0.018                          # Aussage: Melodie fällt am Ende
            if last and ask: base_f += 0.03                               # Frage: geht nach oben
            parts = pieces(p)
            if last and not ask and not filler and len(parts) == 1 and not parts[0][1]:
                head, tail = split_last(parts[0][0])
                if tail: parts = [(head, False), (tail, "end")]
            for txtp, emph in parts:
                end = emph == "end"
                ls = base_ls + (0.04 if last else 0) + (0.14 if emph is True else 0) + (0.12 if end else 0)
                audio = synth(txtp, ls, random.uniform(0.62, 0.78))
                f = base_f + (0.045 if emph is True else 0) - (0.012 if end else 0)
                if emph is True and pcm and random.random() < 0.5: pcm += silence(random.uniform(0.05, 0.11))  # Zögerer
                piece = fade(shape(audio, f, arc * (1.18 if emph is True else 0.93 if end else 1.0), f"{S}/ph"))
                pcm = join(pcm, piece) if pcm and not emph is True else pcm + piece
                if emph is True: pcm += silence(0.06)
            if not last: pcm += silence(random.uniform(0.08, 0.15))
        if filler: pcm += silence(0.12); continue
        short = len(plain.split()) <= 5
        pcm += silence(random.uniform(0.55, 0.7) if dots else random.uniform(0.36, 0.5) if ask or s.endswith("!")
                       else random.uniform(0.16, 0.24) if short else random.uniform(0.22, 0.34))
    with wave.open(raw, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
        SMILE.get(sc, "equalizer=f=220:t=q:w=1:g=0.8,") + "highpass=f=70,vibrato=f=4.2:d=0.012,equalizer=f=150:t=q:w=1:g=4.5,equalizer=f=3000:t=q:w=1.4:g=2,equalizer=f=7000:t=q:w=1:g=-2.5,"
        "deesser=i=0.5:m=0.5:f=0.5,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90,"
        "aecho=0.9:0.85:19|33:0.07|0.04,aresample=44100,apad=pad_dur=0.2",
        "-ac", "1", out], check=True)
    durs.append(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", out])))
json.dump(durs, open(f"{S}/durs.json", "w"))
print([round(d, 1) for d in durs], round(sum(durs), 1))
