import numpy as np, wave, sys
SR = 44100
dur = float(sys.argv[1]) + 2
bpm = 96; beat = 60 / bpm
t = np.arange(int(SR * dur)) / SR
out = np.zeros_like(t)
rng = np.random.default_rng(1)
# chords (Am - F - C - G), soft pad
chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [130.81, 164.81, 196.0], [196.0, 246.94, 293.66]]
bar = beat * 4
for k in range(int(dur / bar) + 1):
    s = int(k * bar * SR); e = min(len(t), int((k + 1) * bar * SR))
    if s >= len(t): break
    tt = t[s:e] - t[s]
    env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.4)
    for f in chords[k % 4]:
        out[s:e] += 0.05 * env * (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*2*f*tt + 0.5))
# kick on 1 and 3, hat on offbeats, clap on 2 and 4
def hit(pos, sig):
    s = int(pos * SR); e = min(len(out), s + len(sig)); out[s:e] += sig[:e-s]
kt = np.arange(int(0.25 * SR)) / SR
kick = 0.5 * np.sin(2*np.pi*(50 + 90*np.exp(-kt*30))*kt) * np.exp(-kt*12)
ht = np.arange(int(0.05 * SR)) / SR
hat = 0.06 * rng.standard_normal(len(ht)) * np.exp(-ht*80)
ct = np.arange(int(0.15 * SR)) / SR
clap = 0.12 * rng.standard_normal(len(ct)) * np.exp(-ct*30)
n = 0; p = 0.0
while p < dur:
    if n % 2 == 0: hit(p, kick)
    else: hit(p, clap)
    hit(p + beat/2, hat)
    n += 1; p += beat
out = np.tanh(out * 1.2) * 0.6
fade = int(2 * SR); out[-fade:] *= np.linspace(1, 0, fade)
pcm = (out * 32767).astype(np.int16)
w = wave.open(sys.argv[2], "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
