"""All sounds are made from scratch here, so there is nothing to license."""
import numpy as np
SR = 44100
def _t(d): return np.arange(int(SR * d)) / SR
def _n(d, r): return r.uniform(-1, 1, int(SR * d))
def _lp(x, f):
    n = max(1, int(SR / f / 2)); return np.convolve(x, np.ones(n) / n, "same")
def click(r, p=1., g=1.):
    "plastic brick click: two short knocks with a bright body"
    t = _t(.09); f = 2100 * p * r.uniform(.92, 1.08); a = np.sin(2 * np.pi * f * t) * np.exp(-t * 90) * .5 + np.sin(2 * np.pi * f * 1.73 * t) * np.exp(-t * 130) * .3 + _n(.09, r) * np.exp(-t * 260) * .8
    b = np.zeros(len(t) + 900); b[:len(t)] += a; b[700:700 + len(t)] += a[:len(b) - 700] * .45; return b * g
def many(r, dur, n, curve=1., spread=.35):
    o = np.zeros(int(SR * (dur + .2)))
    for i in range(n): a = click(r, r.uniform(1 - spread, 1 + spread), r.uniform(.25, .8)); k = int(SR * dur * (i / n) ** curve); o[k:k + len(a)] += a[:len(o) - k]
    return o
def make(name, seed=0):
    r = np.random.default_rng(seed + 11)
    if name == "click": return click(r)
    if name == "snap": a = click(r, .8, 1.3); t = _t(.12); a[:min(len(a), len(t))] += (np.sin(2 * np.pi * 190 * t) * np.exp(-t * 45) * .7)[:len(a)]; return a
    if name == "step": return click(r, .55, .35)
    if name == "steps": return np.concatenate([np.pad(click(r, .55 + .06 * (i % 2), .4), (0, int(SR * .25) - 4869)) for i in range(4)])
    if name == "build": return many(r, 2., 34)
    if name == "crash": t = _t(1.6); o = many(r, 1.3, 90, 1.9); b = _lp(_n(1.6, r), 500) * np.exp(-t * 7) * 2.2; m = min(len(o), len(b)); return (o[:m] + b[:m])
    if name == "pour": return many(r, 1.2, 70)
    if name == "thud": t = _t(.4); return np.sin(2 * np.pi * (55 * t + 60 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * 11) * 1.4 + _n(.4, r) * np.exp(-t * 90) * .4
    if name == "pop": t = _t(.13); return np.sin(2 * np.pi * (350 * t + 3200 * t * t)) * np.exp(-t * 28)
    if name == "boom": t = _t(2.2); return np.tanh((np.sin(2 * np.pi * (34 * t + 70 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * 2.2) * 2 + _lp(_n(2.2, r), 300) * np.exp(-t * 4) * 2.5)) * 1.5
    if name == "riser": t = _t(1.6); return (_n(1.6, r) * .25 + np.sin(2 * np.pi * np.cumsum(180 + 700 * (t / 1.6) ** 2) / SR) * .4) * (t / 1.6) ** 2
    if name == "zap": t = _t(.7); return np.sign(np.sin(2 * np.pi * (240 * t + 20 * np.sin(2 * np.pi * 37 * t)))) * np.exp(-t * 4) * .35 + _n(.7, r) * np.exp(-t * 7) * .25
    if name == "whoosh": t = _t(.5); return (_lp(_n(.5, r), 1800) - _lp(_n(.5, r), 300)) * np.sin(np.pi * t / .5) ** 2 * 1.5
    if name == "ding": t = _t(1.1); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * g for f, d, g in ((1318, 4, .5), (2637, 6, .25), (3955, 9, .12)))
    if name == "boing": t = _t(.6); return np.sin(2 * np.pi * (170 * t + 7 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 3))) * np.exp(-t * 5)
    if name == "sad":
        o = [];
        for f, d in ((392, .3), (370, .3), (349, .3), (330, .9)): t = _t(d); o.append(sum(np.sin(2 * np.pi * f * h * t * (1 + .004 * np.sin(2 * np.pi * 6 * t))) / h for h in (1, 2, 3, 4)) * np.minimum(1, t * 40) * np.exp(-t * 2) * .4)
        return np.concatenate(o)
    if name == "squeak": t = _t(.22); return np.sin(2 * np.pi * (1500 * t + 700 * np.sin(2 * np.pi * 5 * t) / 31)) * np.sin(np.pi * t / .22) * .45
    if name == "magic":
        o = np.zeros(int(SR * 1.3))
        for i, f in enumerate((1047, 1319, 1568, 2093, 2637)): t = _t(.7); k = int(SR * .08 * i); o[k:k + len(t)] += np.sin(2 * np.pi * f * t) * np.exp(-t * 6) * .35
        return o
    if name == "engine": t = _t(1.8); p = np.cumsum(55 + 35 * t) / SR; return _lp(np.sign(np.sin(2 * np.pi * p)) * .5 + _n(1.8, r) * .2, 700) * np.minimum(1, np.minimum(t * 5, (1.8 - t) * 4))
    raise SystemExit(f"unknown sound {name!r}. Choose: click snap step steps build crash pour thud pop whoosh ding boing sad squeak magic engine boom riser zap")
MOODS = dict(happy=(112, [[60, 64, 67], [57, 60, 64], [65, 69, 72], [67, 71, 74]], [0, 2, 1, 2, 0, 2, 1, 2], True), sneaky=(96, [[57, 60, 64], [57, 60, 65], [55, 59, 62], [56, 59, 64]], [0, None, 1, None, 2, None, 1, None], True),
    sad=(70, [[57, 60, 64], [53, 57, 60], [60, 64, 67], [55, 59, 62]], [0, 1, 2, 1, 0, 1, 2, 1], False), epic=(128, [[50, 57, 62], [46, 53, 58], [53, 60, 65], [48, 55, 60]], [0, 0, 1, 0, 2, 0, 1, 2], True), calm=(82, [[60, 64, 67], [65, 69, 72], [57, 60, 64], [67, 71, 74]], [0, 1, 2, None, 2, 1, None, 1], False))
def music(mood, dur):
    if mood not in MOODS: raise SystemExit(f"MUSIC must be a file next to movie.py, None, or one of {list(MOODS)}")
    bpm, ch, pat, drum = MOODS[mood]; r = np.random.default_rng(3); e = 30 / bpm; o = np.zeros(int(SR * (dur + 2))); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def put(a, at, g): i = int(at * SR); a = a[:max(0, len(o) - i)]; o[i:i + len(a)] += a * g
    def pluck(f, d=.7): t = _t(d); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9) + .2 * np.sin(8 * np.pi * f * t) * np.exp(-t * 20)) * np.exp(-t * 6)
    i = 0
    while i * e < dur:
        c = ch[(i // 8) % 4]; p = pat[i % 8]
        if p is not None: put(pluck(hz(c[p] + 12)), i * e, .16)
        if i % 4 == 0: t = _t(e * 3.4); put(np.sin(2 * np.pi * hz(c[0] - 24 + (7 if i % 8 == 4 else 0)) * t) * np.exp(-t * 2.4) * np.minimum(1, t * 200), i * e, .32)
        if i % 8 == 0: t = _t(e * 8); [put(np.sin(2 * np.pi * hz(m) * t + np.sin(2 * np.pi * 5 * t) * .1) * np.sin(np.pi * t / t[-1]) ** .6, i * e, .035) for m in c]
        if drum:
            if i % 2 == 1: put(click(r, 1.4, .5), i * e, .22)     # the shaker is bricks too
            if i % 4 == 2: put(_n(.12, r) * np.exp(-_t(.12) * 38), i * e, .12)
            if i % 4 == 0: put(make("thud"), i * e, .14 if mood != "epic" else .3)
        i += 1
    return o[:int(SR * dur)]
