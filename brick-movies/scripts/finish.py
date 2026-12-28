"""python finish.py movie.py [--quality standard] [--no-captions]   sound + captions + MP4"""
import sys, os, json, subprocess, argparse, math
import numpy as np, soundfile as sf
from common import load, timing, Times, word_times
import sound
ap = argparse.ArgumentParser(); ap.add_argument("movie"); ap.add_argument("--quality", default="standard"); ap.add_argument("--no-captions", action="store_true"); A = ap.parse_args()
M = load(A.movie); T = timing(M); SR = sound.SR; total = sum(T[s.id]["dur"] for s in M.SHOTS); N = int(total * SR)
voice, fx = np.zeros(N + SR), np.zeros(N + SR)
def put(bus, a, at, g=1.):
    i = max(0, int(at * SR)); a = a[:len(bus) - i]; bus[i:i + len(a)] += a * g
for s in M.SHOTS:
    d = T[s.id]; tm = Times(d)
    for l in d["lines"]: a, r = sf.read(l["wav"]); put(voice, np.interp(np.arange(int(len(a) * SR / r)) * r / SR, np.arange(len(a)), a), d["start"] + l["start"])
    for j, e in enumerate(s.sfx): put(fx, sound.make(e[1], j), d["start"] + tm.when(e[0]), (e[2] if len(e) > 2 else 1) * .5)
mus = getattr(M, "MUSIC", "happy"); bed = np.zeros(N + SR)
if mus:
    if os.path.exists(os.path.join(M.DIR, mus)):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", os.path.join(M.DIR, mus), "-t", str(total), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout; b = np.frombuffer(raw, np.float32).astype(float); b = b / (np.abs(b).max() + 1e-9) * .5
    else: b = sound.music(mus, total)
    bed[:min(len(b), N)] = b[:N]
w = int(.12 * SR); e = np.sqrt(np.convolve(voice ** 2, np.ones(w) / w, "same")); duck = 1 - .62 * np.clip(e / .06, 0, 1); k = int(.2 * SR); duck = np.convolve(duck, np.ones(k) / k, "same")
mix = voice * .9 + fx + bed * duck * getattr(M, "MUSIC_VOLUME", .5); f = int((.03 if getattr(M, "LOOP", False) else .6) * SR); mix = mix[:N]      # LOOP = True: no fade, so the Short restarts without a gap; mix[-f:] *= np.linspace(1, 0, f); mix = np.tanh(mix)
sf.write(f"{M.OUT}/mix.wav", mix, SR)
W, H = M.SIZE; B = getattr(M, "BARS", None) or H; vert = H > W; fs = int(H * .036) if vert else int(B * (.045 if B > H else .062)); font = getattr(M, "CAPTION_FONT", None)
if not font:
    have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    font = next((x for x in ("Lilita One", "Baloo 2", "Fredoka", "Poppins", "Montserrat", "Lato", "Liberation Sans", "DejaVu Sans") if x in have), "Sans")
ts = lambda t: f"{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}"
ass = f"""[Script Info]
PlayResX: {W}
PlayResY: {B}
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: C,{font},{fs},&H00FFFFFF,&H00141414,&H80000000,-1,1,{fs*.11:.1f},{fs*.05:.1f},5,60,60,0
[Events]
Format: Layer,Start,End,Style,Text
"""
y = int(B * (.70 if vert else .935 if B > H else .88)); hexc = lambda c: "&H00%s%s%s&" % (c[5:7], c[3:5], c[1:3])
for s in M.SHOTS:
    for l in T[s.id]["lines"]:
        ws = word_times(l); g = []; out = []
        for x in ws:
            if g and (len(g) == 3 or sum(len(a[0]) + 1 for a in g) + len(x[0]) > (17 if vert else 30) or g[-1][0][-1] in ".!?,"): out.append(g); g = []
            g.append(x)
        out.append(g); col = M.CAST.get(l["who"], {}).get("caption", "#ffffff")
        for i, g in enumerate(out):
            a = T[s.id]["start"] + g[0][1]; b = T[s.id]["start"] + (out[i + 1][0][1] if i + 1 < len(out) else min(l["end"] + .15, T[s.id]["dur"])); tx = " ".join(x[0] for x in g).upper().replace("{", "(").replace("}", ")")
            ass += f"Dialogue: 0,{ts(a)},{ts(b)},C,{{\\pos({W//2},{y})\\c{hexc(col)}\\fscx82\\fscy82\\t(0,90,\\fscx100\\fscy100)}}{tx}\n"
hook = getattr(M, "HOOK", None)      # big words at the top for the first seconds; "\n" starts a new line
if hook:
    rows_ = hook.upper().replace("{", "(").replace("}", ")").split("\n"); hs = int(min(H * .085 if vert else B * .12, W * .84 / (max(map(len, rows_)) * .42)))
    ass += f"Dialogue: 1,{ts(0)},{ts(min(getattr(M, 'HOOK_TIME', 2.2), total))},C,{{\\pos({W//2},{int(B * .19)})\\fs{hs}\\bord{hs*.13:.1f}}}" + "\\N".join(rows_) + "\n"
open(f"{M.OUT}/captions.ass", "w").write(ass)
D = f"{M.OUT}/frames_{A.quality}"; lst = []; miss = []
for s in M.SHOTS:
    for i in range(round(T[s.id]["dur"] * M.FPS)):
        p = f"{D}/{s.id}_{i:04d}.jpg"; (lst if os.path.exists(p) else miss).append(p)
if miss: sys.exit(f"{len(miss)} frames are not drawn yet, first: {os.path.basename(miss[0])}")
open(f"{M.OUT}/list.txt", "w").write("".join(f"file '{p}'\nduration {1/M.FPS:.6f}\n" for p in lst) + f"file '{lst[-1]}'\n")
name = "".join(c if c.isalnum() else "-" for c in getattr(M, "TITLE", "movie")).strip("-").lower(); out = f"{M.OUT}/{name}{'' if A.quality != 'draft' else '-draft'}.mp4"
bars = getattr(M, "BARS", None)      # BARS = 1080: cinema black bars up to that height
glow = f"split[a][b];[b]scale=iw/4:-2,format=gbrp,lutrgb=r='clip((val-190)*3,0,255)':g='clip((val-190)*3,0,255)':b='clip((val-190)*3,0,255)',gblur=9,scale={W}:{H}[g];[a]format=gbrp[c];[c][g]blend=all_mode=screen:all_opacity={getattr(M, 'BLOOM', .35)}" if getattr(M, "BLOOM", .35) else "null"
vf = f"fps=24,scale={W}:{H}:flags=lanczos,{glow}" + (f",pad={W}:{bars}:0:(oh-ih)/2" if bars else "") + ("" if A.no_captions else ",ass=captions.ass") + ",format=yuv420p"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-i", "mix.wav", "-vf", vf, "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True, cwd=M.OUT)
print(out, f"{total:.1f}s {W}x{H} font={font}")
