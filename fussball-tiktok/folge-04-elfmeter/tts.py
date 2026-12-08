"""Erzeugt die Sprachspuren mit Piper (neuronale Stimme "Thorsten", CC0).
Neu ab Folge 04 (noch menschlicher als Folge 03):
- Sätze werden zusätzlich an Kommas in Sprechphrasen geteilt, mit kurzen Denkpausen dazwischen.
- Jede Phrase bekommt eine leicht andere Tonhöhe (±2 %) und ein anderes Tempo, damit die Stimme nicht "gleich" klingt.
- Das Satzende wird etwas langsamer gesprochen (wie ein Mensch, der zum Punkt kommt).
- Wärmerer Klang, sanfte Kompression, kleiner Raum.
Aufruf: python3.13 tts.py <arbeitsordner> <pfad/zu/de-thorsten-low.onnx>
"""
import json, random, re, subprocess, sys, wave
sys.path.insert(0, ".")
from piper import PiperVoice, SynthesisConfig
from segments import SEGMENTS
S, model = sys.argv[1], sys.argv[2]
random.seed(4)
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
    return [s.strip() for s in re.split(r"(?<=[.!?:])\s+", txt) if s.strip()]

def phrases(sent):
    parts = [p.strip() for p in re.split(r"(?<=,)\s+", sent) if p.strip()]
    # sehr kurze Stücke an das nächste hängen, sonst klingt es abgehackt
    out = []
    for p in parts:
        if out and len(out[-1].split()) < 3: out[-1] += " " + p
        else: out.append(p)
    return out

def silence(sec): return b"\x00\x00" * int(rate * sec)

def synth(text, ls, ns):
    cfg = SynthesisConfig(length_scale=ls, noise_scale=ns, noise_w_scale=0.9)
    return b"".join(c.audio_int16_bytes for c in voice.synthesize(text, syn_config=cfg))

def pitch(pcm, factor, tmp):
    """Tonhöhe um factor verschieben, Länge gleich lassen."""
    with wave.open(tmp + ".in.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp + ".in.wav", "-af",
                    f"asetrate={int(rate * factor)},aresample={rate},atempo={1 / factor:.5f}",
                    "-ac", "1", "-f", "s16le", tmp + ".out.raw"], check=True)
    return open(tmp + ".out.raw", "rb").read()

durs = []
for i, (_, _, txt) in enumerate(SEGMENTS):
    raw, out = f"{S}/raw{i:02d}.wav", f"{S}/seg{i:02d}.wav"
    pcm = b""
    for s in sentences(txt):
        ask = s.endswith(("?", "!"))
        ph = phrases(s)
        for k, p in enumerate(ph):
            last = k == len(ph) - 1
            ls = random.uniform(0.85, 0.92) if ask else random.uniform(0.89, 0.97)
            if last: ls += 0.04                                      # zum Satzende etwas ruhiger
            audio = synth(p, ls, random.uniform(0.62, 0.8))
            f = random.uniform(1.0, 1.035) if ask else random.uniform(0.975, 1.02)
            pcm += pitch(audio, f, f"{S}/ph")
            if not last: pcm += silence(random.uniform(0.07, 0.14))  # kurze Denkpause am Komma
        pcm += silence(random.uniform(0.32, 0.45) if s.endswith("?") else random.uniform(0.2, 0.32))
    with wave.open(raw, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
        "highpass=f=70,equalizer=f=150:t=q:w=1:g=3.5,equalizer=f=3000:t=q:w=1.4:g=2,equalizer=f=7000:t=q:w=1:g=-2.5,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90,"
        "aecho=0.9:0.85:24|41:0.1|0.06,aresample=44100,apad=pad_dur=0.2",
        "-ac", "1", out], check=True)
    durs.append(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", out])))
json.dump(durs, open(f"{S}/durs.json", "w"))
print([round(d, 1) for d in durs], round(sum(durs), 1))
