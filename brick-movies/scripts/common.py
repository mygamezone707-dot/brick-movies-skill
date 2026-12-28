import importlib.util, json, os, re, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def load(path):
    path = os.path.abspath(path); sp = importlib.util.spec_from_file_location("movie", path); m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m); m.FPS = getattr(m, "FPS", 12); m.SIZE = getattr(m, "SIZE", (1080, 1920)); m.CAST = getattr(m, "CAST", {}); m.DIR = os.path.dirname(path); m.OUT = os.path.join(m.DIR, "out"); os.makedirs(m.OUT, exist_ok=True)
    ids = [s.id for s in m.SHOTS]; assert len(set(ids)) == len(ids), "two shots share an id"; return m
def weights(text):
    ws = text.split(); return ws, [len(re.sub(r"\W", "", w)) + 1.6 + (3.5 if w[-1] in ".!?…" else 2 if w[-1] in ",;:—-" else 0) for w in ws]
def word_times(ln):
    ws, k = weights(ln["text"]); k[-1] -= 2 if ws[-1][-1] in ".!?…" else 0; tot = sum(k); a = ln["start"]; out = []
    for w, x in zip(ws, k): d = (ln["end"] - ln["start"]) * x / tot; out.append((w, a, a + d)); a += d
    return out
class Times:
    "handed to act() as T: T.dur, T.start(i), T.end(i), T.word(i, 'word')  (all seconds inside the shot; lines count from 1)"
    def __init__(s, d): s.d = d; s.dur = d["dur"]; s.lines = d["lines"]
    def start(s, i=1): return s.lines[i - 1]["start"]
    def end(s, i=1): return s.lines[i - 1]["end"]
    def word(s, i, w):
        n = lambda x: re.sub(r"\W", "", x.lower())
        for a, b, _ in word_times(s.lines[i - 1]):
            if n(a) == n(w): return b
        raise KeyError(f"word {w!r} is not in line {i}: {s.lines[i-1]['text']!r}")
    def when(s, w):
        if isinstance(w, (int, float)): return w
        if isinstance(w, tuple): return s.when(w[0]) + w[1]
        i, k = w.split(":", 1); return s.start(int(i)) if k == "start" else s.end(int(i)) if k == "end" else s.word(int(i), k)
def timing(m):
    p = os.path.join(m.OUT, "timing.json")
    if not os.path.exists(p): sys.exit("run voice.py first (it makes out/timing.json); use --silent for a movie without speech")
    d = json.load(open(p)); 
    for s in m.SHOTS:
        got = d.get(s.id)
        if not got or [l["text"] for l in got["lines"]] != [t for _, t in s.lines]: sys.exit(f"lines of shot {s.id} changed since voice.py ran - run it again")
    return d
