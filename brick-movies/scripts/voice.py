"""python voice.py movie.py [--silent]   speak every line, write out/voice/*.wav and out/timing.json"""
import sys, os, json, hashlib, urllib.request, math
import numpy as np
from common import load
M = load(sys.argv[1]); silent = "--silent" in sys.argv; SR = 24000
CACHE = os.path.expanduser("~/.cache/brick-movies"); URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
engine = None
def speak(text, voice, speed):
    global engine
    if silent: return np.zeros(int(SR * (.35 + .33 * len(text.split()))), np.float32)
    if engine is None:
        os.makedirs(CACHE, exist_ok=True)
        for f in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
            p = f"{CACHE}/{f}"
            if not os.path.exists(p): print("downloading", f); urllib.request.urlretrieve(URL + f, p + ".part"); os.replace(p + ".part", p)
        from kokoro_onnx import Kokoro; engine = Kokoro(f"{CACHE}/kokoro-v1.0.int8.onnx", f"{CACHE}/voices-v1.0.bin")
    a, sr = engine.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us"); assert sr == SR
    idx = np.where(np.abs(a) > .012)[0]; return a[max(0, idx[0] - 400): idx[-1] + 1200]
import soundfile as sf
os.makedirs(f"{M.OUT}/voice", exist_ok=True); T = {}; total = 0
for s in M.SHOTS:
    t = s.pre; L = []
    for i, (who, text) in enumerate(s.lines):
        c = M.CAST.get(who, {}); v, sp, pitch = c.get("voice", "am_michael"), c.get("speed", 1.05), c.get("pitch", 1.0)
        # a real recording wins: put it in recordings/<shot>-<line>.wav next to movie.py
        rec = f"{M.DIR}/recordings/{s.id}-{i+1}.wav"; h = hashlib.md5(repr((text, v, sp, pitch, silent)).encode()).hexdigest()[:10]; p = f"{M.OUT}/voice/{h}.wav"
        if os.path.exists(rec): os.system(f'ffmpeg -v error -y -i "{rec}" -ac 1 -ar {SR} "{p}"')
        elif not os.path.exists(p):
            a = speak(text, v, sp / pitch)
            if pitch != 1: n = int(len(a) / pitch); a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)   # higher/lower toy voice, same length
            m = np.abs(a).max(); sf.write(p, (a / m * .85 if m > 0 else a).astype(np.float32), SR)
        a, _ = sf.read(p); d = len(a) / SR; n = SR // M.FPS; env = [float(np.sqrt(np.mean(a[k:k + n] ** 2))) for k in range(0, len(a), n)]; mx = max(env) or 1
        if silent: env = [.3 + .6 * (k % 2) for k in range(len(env))]; mx = 1
        L.append(dict(who=who, text=text, start=round(t, 3), end=round(t + d, 3), wav=p, env=[round(e / mx, 2) for e in env])); t += d + s.gap
    if L: t -= s.gap
    dur = max(t + s.post if L else 0, s.dur); assert dur > 0, f"shot {s.id} has no lines and no dur"
    dur = math.ceil(dur * M.FPS) / M.FPS; T[s.id] = dict(dur=dur, start=total, lines=L); total = round(total + dur, 5)
    print(f"{s.id:14} {T[s.id]['start']:6.2f}s  +{dur:.2f}s  " + " | ".join(f"{l['who']}: {l['text']}" for l in L))
json.dump(T, open(f"{M.OUT}/timing.json", "w"), indent=1); print(f"TOTAL {total:.1f}s = {round(total * M.FPS)} frames")
