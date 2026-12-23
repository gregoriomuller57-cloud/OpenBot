import json, subprocess, sys, wave, os
S=sys.argv[1]; J=sys.argv[2]
d=json.load(open(J))
out=[]; i=0
for si,sc in enumerate(d["szenen"]):
    for t in sc["text"]:
        f=f"{S}/build/s{i:03d}.wav"
        # natürlichere Stimme: leicht langsamer, mehr Variation in Rhythmus
        subprocess.run([sys.executable,"-m","piper","-m",f"{S}/voice/de-thorsten-low.onnx","-f",f,
            "--length-scale","1.02","--noise-scale","0.72","--noise-w-scale","0.9"],input=t.encode(),check=True,capture_output=True)
        w=wave.open(f); dur=w.getnframes()/w.getframerate(); w.close()
        out.append({"scene":si,"text":t,"file":f,"dur":dur}); i+=1
json.dump(out,open(f"{S}/build/clips.json","w"),indent=1)
print(sum(c["dur"] for c in out))
